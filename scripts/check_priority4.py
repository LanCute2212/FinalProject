"""Reconcile the seller dashboards against the read-only SQL snapshot and P2.

Run with no flags for an in-memory audit. --write saves aggregates only.
--check also checks the saved snapshot, so a new collection causes a drift error.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import asdict
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import sys

import pandas as pd
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.priority3_runtime import locked_p2
from scripts.run_eda import build_report, load_aspects
from src.modeling.absa_runtime import ASPECTS, absa_prediction_rows
from src.modeling.review_runtime import classify_reviews, predict_review_aspects
from src.product_metadata import report_products
from src.sentiment_schema import LABELS
from src.storage.sql_server_store import SQLServerStore
from ui.analysis_cache import cached_report
from ui.evidence import evidence_rows
from ui.filters import default_filters, filter_reviews, local_timestamps
from ui.presentation import status_label_vn
from ui.reporting import (
    ASPECT_LABELS_VN, REVIEW_IDENTITY_COLUMNS, attention_summary, category_summary,
    public_review_rows, reporting_status, review_attention_rows, review_signals, scope_metrics,
)
from ui.review_workflow import listing_csv
from ui.trained_absa import aspect_sentiment_counts

OUT = ROOT / 'docs/full-check/2026-12-15-priority-4'
DICTIONARY = ROOT / 'data/dictionaries/aspect_keywords.json'
KEY = list(REVIEW_IDENTITY_COLUMNS)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def keys(frame):
    return list(frame[KEY].itertuples(index=False, name=None))


def fingerprint(values):
    data = json.dumps(sorted(values), ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(data.encode('utf8')).hexdigest()


def same_rows(actual, expected, label):
    found = keys(actual)
    present = set(found)
    require(len(found) == len(present) and present == expected,
            f'{label} missing={len(expected - present)}, extra={len(present - expected)}, '
            f'duplicated={len(found) - len(present)}')


def verify_csv(frame, expected, groups, label):
    content = listing_csv(frame, ['rating', 'sentiment_display', 'comment_text_raw'])
    require(content.startswith(b'\xef\xbb\xbf'), label + ' missing UTF-8 BOM')
    records = list(csv.DictReader(io.StringIO(content.decode('utf-8-sig'), newline='')))
    seen = set()
    for row in records:
        key = row['Sàn'], row['Mã sản phẩm'], row['Mã đánh giá']
        require(key not in seen and key in expected and None not in row, label + ' CSV key')
        seen.add(key)
        require((row['Sản phẩm'], row['Ngành hàng']) == groups['metadata'][key], label + ' CSV metadata')
        require(row['Nguồn ý tiêu cực'] == groups['source'].get(key, ''), label + ' CSV source')
    require(seen == expected, label + ' incomplete CSV')


def reference(frame):
    """Count directly from raw routing states and polarities, independently of UI helpers."""
    result = defaultdict(set)
    result['metadata'] = {}
    result['source'] = {}
    result['stars'] = {}
    result['dates'] = {}
    result['months'] = defaultdict(set)
    result['opinions'] = {a: {s: set() for s in LABELS} for a in ASPECTS}
    result['products'] = defaultdict(set)
    result['categories'] = defaultdict(set)
    negative = {'mixed', 'negative'}
    for r in frame.itertuples(index=False):
        key = r.platform, r.product_id, r.review_id
        require(all(isinstance(v, str) and v.strip() for v in key) and key not in result['all'], 'Incomplete or duplicate identity')
        require(r.rating in range(1, 6), 'Invalid star value in SQL')
        result['all'].add(key)
        result['metadata'][key] = r.product_name, r.category
        result['products'][key[:2]].add(key)
        result['categories'][r.category].add(key)
        result['stars'][key] = int(r.rating)
        if pd.notna(r.created_at):
            result['dates'][key] = r.created_at.date()
        if r.sentiment_status != 'predicted':
            require(r.sentiment_status in {'needs_review', 'excluded', 'not_eligible'}, 'Unexpected P2 status')
            continue
        require(r.is_valid_for_analysis or r.review_restored, 'Predicted row lacks eligibility')
        require(r.sentiment_predicted in LABELS, 'Missing Overall prediction')
        result['valid'].add(key)
        result[r.sentiment_predicted].add(key)
        if key in result['dates']:
            result['months'][result['dates'][key].strftime('%Y-%m')].add(key)
        sources = []
        if r.sentiment_predicted in negative:
            sources.append('Cảm xúc chung')
            result['overall_negative'].add(key)
        if r.absa_prediction_status == 'predicted':
            result['absa'].add(key)
            for aspect in ASPECTS:
                label = getattr(r, f'pred_{aspect}_sentiment')
                if label in LABELS:
                    result['opinions'][aspect][label].add(key)
                    result['with_opinions'].add(key)
                    if label in negative:
                        sources.append(ASPECT_LABELS_VN[aspect])
        if sources:
            result['unfavorable'].add(key)
            result['source'][key] = ' · '.join(sources)
        if ((r.rating >= 4 and r.sentiment_predicted in negative) or
                (r.rating <= 2 and r.sentiment_predicted in {'mixed', 'positive'})):
            result['mismatch'].add(key)
        if r.like_count >= 5:
            result['liked'].add(key)
    result['overlap'] = result['unfavorable'] & result['mismatch']
    result['attention'] = result['unfavorable'] | result['mismatch']
    result['aspect_only'] = result['unfavorable'] - result['overall_negative']
    return result


def verify_scope(view, expected, refs, aspects, label, *, check_csv=True):
    same_rows(view, expected, label)
    eligible = expected & refs['valid']
    expected_sets = {k: expected & refs[k] for k in (
        'valid', *LABELS, 'absa', 'with_opinions', 'unfavorable', 'aspect_only', 'mismatch', 'overlap', 'attention')}
    counts = {k: len(v) for k, v in expected_sets.items()}
    pairs = sum(len(s & eligible) for states in refs['opinions'].values() for s in states.values())
    stars = [refs['stars'][k] for k in expected]
    metrics = scope_metrics(view)
    target = dict(total=len(expected), valid=len(eligible), mean_rating=sum(stars) / len(stars) if stars else None,
                  low_stars=sum(r <= 2 for r in stars), overall=len(eligible), scored=len(eligible), pairs=pairs,
                  **{key: counts[key] for key in ('absa', 'with_opinions', 'unfavorable', 'aspect_only')})
    require(asdict(metrics) == target, f'{label} wrong denominator {asdict(metrics)} vs {target}')
    details, summary = cached_report(view, aspects, build_report)
    require(summary['valid_reviews'] == len(eligible) and summary['total_reviews'] == len(expected), label + ' report scope')
    require(summary['rating_text_contradictions'] == counts['mismatch'], label + ' report contradictions')
    require(attention_summary(details) == dict(count=counts['attention'], low_rating_count=counts['unfavorable'],
                                                 mismatch_count=counts['mismatch'], overlap_count=counts['overlap']),
            label + ' attention counts')
    same_rows(review_attention_rows(details), expected_sets['attention'], label + ' attention')
    for kind, value, group in [('sentiment', 'unfavorable', 'unfavorable'), ('mismatch', '', 'mismatch'),
                               *(('sentiment', s, s) for s in LABELS)]:
        found = evidence_rows(view, {'kind': kind, 'value': value}, aspects)
        same_rows(found, expected_sets[group], label + ' ' + group)
    for aspect, coverage in summary['aspect_coverage'].items():
        hit = details.loc[details[f'aspect_{aspect}_matches'].ne('') & details.is_valid_for_analysis]
        require(len(hit) == coverage['reviews'], label + ' keyword count ' + aspect)
        same_rows(evidence_rows(view, {'kind': 'aspect', 'value': aspect}, aspects), set(keys(hit)), label + ' keyword ' + aspect)
    if check_csv:
        verify_csv(details, expected, refs, label)
    return {'n': len(view), **counts, 'pairs': pairs, 'stars_1_2': metrics.low_stars,
            'mean_stars': round(metrics.mean_rating, 6) if stars else None,
            'unfavorable_pct': round(metrics.unfavorable_rate, 6) if metrics.scored else None,
            **{'keyword_' + a: c['reviews'] for a, c in summary['aspect_coverage'].items()},
            'valid_ids_sha256': fingerprint(eligible), 'unfavorable_ids_sha256': fingerprint(expected_sets['unfavorable'])}



def verify_groups(frame, valid, refs, aspects, overview, field):
    rows = []
    table = category_summary(valid).set_index('category')
    for key, members in sorted(refs[field].items()):
        if field == 'products':
            platform, pid = key
            selection = {'product': json.dumps([platform, 'id', pid], ensure_ascii=False)}
            values = {refs['metadata'][k] for k in members}
            require(len(values) == 1, f'Conflicting metadata for {pid}')
            title, category = values.pop()
            require(title and category and '>' not in category and category.casefold() != title.casefold(), pid)
            metadata = dict(platform=platform, product_id=pid, product_name=title, category=category)
        else:
            selection = {'category': key}
            metadata = dict(category=key, products=len({k[:2] for k in members}))
        selected = filter_reviews(frame, selection)
        eligible = members & refs['valid']
        row = verify_scope(selected, eligible, refs, aspects, str(key))
        rows.append({**metadata, 'all_rows': len(members), **row})
        if field == 'categories':
            require((key in table.index) == bool(eligible), f'Category visibility {key}')
            if eligible:
                entry = table.loc[key]
                require((entry.total_reviews, entry.scored, entry.unfavorable, entry.low_rating) ==
                        (len(eligible), len(eligible), row['unfavorable'], row['stars_1_2']), f'Category table {key}')
                require(round(entry.unfavorable_rate, 6) == row['unfavorable_pct'] and
                        round(entry.avg_rating, 6) == row['mean_stars'], f'Category rate {key}')
            for kind, subset in [('category', eligible), ('category_unfavorable', eligible & refs['unfavorable'])]:
                same_rows(evidence_rows(valid, {'kind': kind, 'value': key}, aspects), subset, f'{kind} {key}')
    for item in ('n', *LABELS, 'valid', 'absa', 'with_opinions', 'pairs', 'unfavorable', 'aspect_only',
                 'mismatch', 'overlap', 'attention', 'stars_1_2', *('keyword_' + a for a in aspects)):
        require(sum(row[item] for row in rows) == overview[item], f'{field} total for {item}')
    print(f'Checked {len(rows)} {field}', flush=True)
    return rows


def verify_pairs(valid, refs, overview):
    long = absa_prediction_rows(valid)
    matrix = aspect_sentiment_counts(valid)
    require(len(long) == overview['pairs'] and long.source_position.nunique() == overview['with_opinions'],
            'ABSA coverage')
    by_aspect = []
    for aspect, states in refs['opinions'].items():
        row = {'aspect': aspect, 'label': ASPECT_LABELS_VN[aspect], 'keywords': overview['keyword_' + aspect]}
        for label, expected in states.items():
            hits = long.loc[long.aspect.eq(aspect) & long.sentiment.eq(label)]
            same_rows(hits, expected, f'ABSA {aspect} {label}')
            require(matrix.loc[aspect, label] == len(expected), f'ABSA matrix {aspect} {label}')
            row[label] = len(expected)
        row['n'] = sum(row[s] for s in LABELS)
        by_aspect.append(row)
    return by_aspect


def verify_other_filters(frame, valid, refs, aspects):
    for month, members in refs['months'].items():
        same_rows(evidence_rows(valid, {'kind': 'month', 'value': month}, aspects), members, month)
    for platform in valid.platform.unique():
        same_rows(evidence_rows(valid, {'kind': 'platform', 'value': platform}, aspects),
                  {k for k in refs['valid'] if k[0] == platform}, platform)
    for label in reporting_status(frame).map(status_label_vn).unique():
        target = set(keys(frame.loc[reporting_status(frame).map(status_label_vn).eq(label)]))
        same_rows(evidence_rows(frame, {'kind': 'status', 'value': label}, aspects), target, label)
    same_rows(evidence_rows(valid, {'kind': 'liked_unfavorable'}, aspects),
              refs['liked'] & refs['unfavorable'], 'popular negative')
    selections = [('all_stars', {'valid_only': False}),
                  ('one_star', {'ratings': (1, 1)}), ('five_stars', {'ratings': (5, 5)}),
                  ('dates_and_stars', {'platform': 'tiki', 'dates': (date(2022, 1, 1), date(2022, 12, 31)),
                                       'ratings': (2, 4)}),
                  ('single_day', {'dates': (date(2022, 3, 10),) * 2}),
                  ('empty', {'category': '__absent__'})]
    largest = max(refs['products'], key=lambda k: len(refs['products'][k] & refs['valid']))
    group = refs['products'][largest]
    category = refs['metadata'][min(group)][1]
    platform, pid = largest
    product_key = json.dumps([platform, 'id', pid], ensure_ascii=False)
    for valid_only in (True, False):
        selections.append((f'product_date_stars_{valid_only}', {'platform': platform, 'product': product_key,
                           'category': category, 'ratings': (3, 5), 'valid_only': valid_only,
                           'dates': (date(2021, 1, 1), date(2023, 12, 31))}))
    output = []
    for name, selection in selections:
        expected = refs['valid' if selection.get('valid_only', True) else 'all'].copy()
        if 'product' in selection:
            expected &= group
        if 'platform' in selection:
            expected = {k for k in expected if k[0] == selection['platform']}
        if 'category' in selection:
            expected = {k for k in expected if refs['metadata'][k][1] == selection['category']}
        if 'ratings' in selection:
            bottom, top = selection['ratings']
            expected = {k for k in expected if bottom <= refs['stars'][k] <= top}
        if 'dates' in selection:
            start, end = selection['dates']
            expected = {k for k in expected if k in refs['dates'] and start <= refs['dates'][k] <= end}
        view = filter_reviews(frame, selection)
        row = verify_scope(view, expected, refs, aspects, name)
        output.append({'scope': name, 'filters': json.dumps(selection, default=str, ensure_ascii=False), **row})
    return output


def run():
    with SQLServerStore(initialize=False) as store:
        raw = store.load_reviews_dataframe(include_raw_payload=False)
        catalog = store.load_product_catalog()
    public = public_review_rows(raw)
    data = report_products(public, catalog)
    data['created_at'] = local_timestamps(data['created_at'])
    data['rating'] = pd.to_numeric(data['rating'], errors='coerce')
    paths, bundle = locked_p2()
    aspects = load_aspects(str(DICTIONARY))
    with threadpool_limits(limits=1):
        frame = predict_review_aspects(classify_reviews(data, paths), bundle)
    refs = reference(frame)
    require(len(public) == len(refs['all']) and set(keys(public)) == refs['all'], 'Raw keys lost')
    valid = filter_reviews(frame, default_filters())
    overview = verify_scope(valid, refs['valid'], refs, aspects, 'overview')
    details, _ = cached_report(valid, aspects, build_report)
    alerts = review_attention_rows(details)
    verify_csv(alerts, refs['attention'], refs, 'attention')
    mismatches = evidence_rows(valid, {'kind': 'mismatch'}, aspects)
    verify_csv(mismatches, refs['mismatch'], refs, 'mismatch')
    negative = evidence_rows(valid, {'kind': 'sentiment', 'value': 'unfavorable'}, aspects)
    verify_csv(negative, refs['unfavorable'], refs, 'negative')
    require(set(keys(alerts.loc[alerts.like_count.ge(5)])) == refs['attention'] & refs['liked'], 'liked tab')
    by_aspect = verify_pairs(valid, refs, overview)
    print('Overview, CSV and ABSA verified', flush=True)
    products = verify_groups(frame, valid, refs, aspects, overview, 'products')
    categories = verify_groups(frame, valid, refs, aspects, overview, 'categories')
    scenarios = verify_other_filters(frame, valid, refs, aspects)
    summary = {
        'sql_rows': len(raw), 'mock_rows': len(raw) - len(public), 'public_rows': len(public),
        'public_keys_sha256': fingerprint(refs['all']),
        'source_categories': int(public.category.nunique()), 'categories': len(categories),
        'eligible_categories': int(valid.category.nunique()), 'products': len(products),
        'eligible_products': sum(bool(r['valid']) for r in products),
        'months_with_predictions': len(refs['months']), 'other_scopes': len(scenarios),
        'routing': dict(sorted(Counter(frame.sentiment_status).items())),
        'initially_valid': int(frame.is_valid_for_analysis.sum()),
        'recovered': int((~valid.is_valid_for_analysis).sum()),
        'absa_status_eligible': dict(sorted(Counter(valid.absa_prediction_status).items())),
        'overall_model_sha256': sorted(valid.sentiment_model_sha256.unique().tolist()),
        'absa_model_sha256': bundle['model_sha256'], 'keyword_sha256': hashlib.sha256(DICTIONARY.read_bytes()).hexdigest(),
        'attention_ids_sha256': fingerprint(refs['attention']), 'mismatch_ids_sha256': fingerprint(refs['mismatch']),
        'popular_attention': len(refs['attention'] & refs['liked']),
        'popular_unfavorable': len(refs['unfavorable'] & refs['liked']), 'default': overview,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    outputs = {'summary.json': (json.dumps(summary, ensure_ascii=False, indent=2) + '\n').encode('utf8')}
    for name, values in [('by_product', products), ('by_category', categories), ('by_aspect', by_aspect), ('scenarios', scenarios)]:
        outputs[name + '.csv'] = pd.DataFrame(values).to_csv(index=False, lineterminator='\n').encode('utf-8-sig')
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument('--check', action='store_true', help='Compare the saved aggregates without writing')
    flags.add_argument('--write', action='store_true', help='Save aggregate reports under docs/full-check')
    args = parser.parse_args()
    outputs = run()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for name, data in outputs.items():
            (OUT / name).write_bytes(data)
    if args.check:
        for name, data in outputs.items():
            require((OUT / name).read_bytes().replace(b'\r\n', b'\n') == data, 'Snapshot changed in ' + name)
    print('PASS P4')


if __name__ == '__main__':
    main()
