"""Replay P5 on the fixed P2 website models. Never train or alter the source datasets."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sys

import pandas as pd
from sklearn.metrics import f1_score
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_priority1_acceptance_test import MIN_CREATED_AT, local_times, reviews_on_or_after
from scripts.check_priority1_leakage import normalize, similar, texts
from scripts.evaluate_priority2 import RESULT, infer
from scripts.priority3_data import leakage_report
from scripts.priority3_runtime import aspects, locked_p2
from src.preprocessing.pipeline import PreprocessingPipeline
from src.sentiment_schema import LABEL_MAP, LABELS
from src.storage.sql_server_store import SQLServerStore
from ui.reporting import ASPECT_LABELS_VN, REVIEW_IDENTITY_COLUMNS, public_review_rows

OUT = ROOT / 'docs/full-check/2026-12-15-priority-5'
AUDIT = OUT.with_name('2026-12-13-customer-audit')
P3 = OUT.with_name('2026-12-15-priority-3') / 'results'
DATA = ROOT / 'data/processed'
LOCK = {
    AUDIT / 'semantic_review_all_8684.csv': 'ec029403214bac77be0b6f98fcd9f59e5381051714874fc75c8ca96aa1face10',
    AUDIT / 'priority-1-adjudication/batch_001_adjudicated.csv': 'bd449cdee746d76aa05a62423afb16712e68ae49d85051f379c40235f8997814',
    AUDIT / 'priority-1-adjudication/case_crosswalk.csv': '11afc62f9cbb9c3a195fa05b3d1408bfbefc412d33165b2c01b9f1709a23b844',
    OUT / 'diagnostic_inputs.csv': '275a02da03e6376dc83629c5685c347d7b013de40389e4505c458d1122c65c96',
    AUDIT / 'confirmed_examples.csv': 'bf298f425a07b15b3ae0608d208208c49009dbd207c19a3704a2b65b303dca73',
    AUDIT / 'website_review_audit_all_20616.csv': 'a3295bca66a5ef1d3308b8bfe952e2d11b84923f7ae3dd778aeba3a344b61513',
}
SIGNS = {'positive': '+', 'negative': '-', 'mixed': '~'}
ASPECT_VN = {name: a for a, name in ASPECT_LABELS_VN.items()}
HELD = ('needs_review', 'excluded')


def require(value, message):
    if not value:
        raise ValueError(message)


def read(path):
    if path in LOCK:
        require(hashlib.sha256(path.read_bytes()).hexdigest() == LOCK[path], f'Input changed: {path.name}')
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def csv_bytes(rows):
    buf = io.StringIO(newline='')
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode('utf-8-sig')


def compact(pairs):
    require(set(pairs) <= set(ASPECT_LABELS_VN) and set(pairs.values()) <= set(LABELS), 'Invalid aspects')
    return ' '.join(a + SIGNS[pairs[a]] for a in ASPECT_LABELS_VN if a in pairs)


def parse(value):
    labels = {v: k for k, v in SIGNS.items()}
    parsed = {}
    for item in value.split():
        a, sign = item[:-1], item[-1]
        require(a in ASPECT_LABELS_VN and sign in labels and a not in parsed, 'Bad or duplicate aspect')
        parsed[a] = labels[sign]
    return parsed


def proposed(row):
    labels = {**LABEL_MAP, 'Không có ý kiến hợp lệ': 'excluded'}
    expected = labels[row['proposed_overall_vn']]
    pairs = {}
    for s in filter(None, row['proposed_aspects_vn'].split('; ')):
        vn, label = s.split(': ')
        pairs[ASPECT_VN[vn]] = LABEL_MAP[label]
    return dict(id='audit-' + row['uid'], group='audit', text=row['text'], expected=expected, aspects=compact(pairs))


def route(label):
    return 'predicted' if label in LABELS else label


def score(case, result):
    expected = case['expected']
    target = parse(case['aspects'])
    require(expected in (*LABELS, *HELD) and (expected != 'excluded' or not target), 'Bad target')
    status = result['sentiment_status']
    actual = result['sentiment_predicted'] or status
    require(status == route(actual) and (status != 'predicted' or actual in LABELS), 'Invalid Overall state')
    require(result['absa_prediction_status'] != 'unavailable', 'Missing active ABSA')
    found = aspects(result)
    right = len(target.items() & found.items())
    return dict(id=case['id'], group=case['group'], expected=expected, expected_aspects=compact(target),
                actual=actual, actual_aspects=compact(found), reason=result['sentiment_reason'],
                absa_status=result['absa_prediction_status'], route_ok=route(expected) == status,
                overall_ok=expected == actual if expected in LABELS else None,
                exact_aspects=target == found, full_ok=expected == actual and target == found,
                tp=right, fp=len(found) - right, fn=len(target) - right,
                extra=len(found.keys() - target.keys()), missing=len(target.keys() - found.keys()),
                polarity=len(target.keys() & found.keys()) - right)


def summarize(rows):
    scored = [r for r in rows if r['overall_ok'] is not None]
    totals = {k: sum(r[k] for r in scored) for k in ('tp', 'fp', 'fn', 'extra', 'missing', 'polarity')}
    numerator = 2 * totals['tp']
    denominator = numerator + totals['fp'] + totals['fn']
    return dict(rows=len(rows), route_ok=sum(r['route_ok'] for r in rows), scored=len(scored),
                overall_ok=sum(r['overall_ok'] for r in scored), exact_aspects=sum(r['exact_aspects'] for r in scored),
                full_scored=sum(r['full_ok'] for r in scored), full_all=sum(r['full_ok'] for r in rows),
                **totals, micro_f1=numerator / denominator if denominator else None,
                outcomes=dict(Counter(r['actual'] for r in rows)))


def simulator_frame(cases):
    pipe = PreprocessingPipeline()
    inputs = []
    for case in cases:
        text = case['text']
        processed = pipe.process_single_text(text)
        inputs.append(dict(processed, comment_text_raw=text, is_valid_for_text_analysis=not processed.get('is_spam')))
    return pd.DataFrame(inputs)


def check_novelty(cases, source):
    left = [dict(text=r['text'], review_id=r['id']) for r in cases]
    require(len({normalize(r['text']) for r in left} - {''}) == len(cases), 'Duplicate diagnostic')
    pools = {
        'train': read(DATA / 'training_data.csv'), 'test': read(DATA / 'test_data.csv'),
        'manual': read(DATA / 'manual_labels_test.csv'), 'p3': read(P3 / 'comparison_501.csv'),
        'audit': read(AUDIT / 'semantic_review_all_8684.csv'), 'sql': source,
    }
    result = {}
    for name, rows in pools.items():
        known = {t for r in rows for t in texts(r)}
        hits = [r['review_id'] for r in left if texts(r) & known]
        require(not hits, f'Diagnostic overlaps {name}: {hits}')
        raw = [dict(review_id=str(i), text=r.get('comment_text_raw') or r.get('text') or r.get('comment_text'))
               for i, r in enumerate(rows)]
        candidates = [r for r in raw if r['text']]
        require(candidates, f'No comparable text in {name}')
        near = similar(left, candidates)
        result[name] = dict(rows=len(rows), texts_checked=len(candidates), exact=hits,
                            near_085=sorted({pair[0] for pair in near}))
    return result


def date_check(frame):
    values = local_times(frame['created_at'])
    return dict(rows=len(frame), latest=values.max().isoformat(), missing=int(values.isna().sum()),
                on_or_after=len(reviews_on_or_after(frame)))


def sensitivity(rows):
    # Diagnostic only. Exclude entire test IDs that have at least one near neighbor.
    near = leakage_report()['similar']['test_vs_train']
    ids = {r[0] for r in near}
    test = [r for r in rows if r['dataset'] == 'test']
    require(ids <= {r['id'] for r in test}, 'Unknown test neighbors')
    scored = [r for r in test if r['status'] == 'labelled' and r['overall'] in LABELS]
    def count(subset):
        variant = os.getenv('P5_MODEL_VARIANT', 'A')
        actual = [r[variant] for r in subset]
        expected = [r['overall'] for r in subset]
        hits = sum(a == e for a, e in zip(actual, expected, strict=True))
        return dict(n=len(subset), correct=hits, accuracy=hits / len(subset),
                    macro_f1=float(f1_score(expected, actual, labels=list(LABELS), average='macro')))
    all_test = count(scored)
    variant = os.getenv('P5_MODEL_VARIANT', 'A')
    metrics = json.loads((P3 / 'summary.json').read_text('utf8'))['variants'][variant]['test']
    require(len(test) == metrics['rows'] and all_test['n'] == metrics['scored']
            and all_test['correct'] == metrics['correct']
            and abs(all_test['macro_f1'] - metrics['macro_f1']) < 1e-9,
            'Active test result differs from P3')
    return dict(test_rows=len(test), neighbor_pairs=len(near), neighbor_ids=len(ids), all=all_test,
                without_neighbors=count([r for r in scored if r['id'] not in ids]))


def identity(row):
    return tuple(str(row[k]) for k in REVIEW_IDENTITY_COLUMNS)


def current_predictions(public, paths, bundle):
    # Previously stored predictions are not model inputs. Drop all such columns before infer().
    inputs = public.drop(columns=[k for k in public if k.startswith('sentiment_')]).reset_index(drop=True)
    inputs['comment_text_raw'] = inputs['comment_text_raw'].fillna('')
    frame = infer(inputs, paths, bundle)
    records = frame[[*REVIEW_IDENTITY_COLUMNS, 'comment_text_raw', *RESULT]].to_dict('records')
    index = {identity(r): r for r in records}
    require(len(index) == len(public), 'Repeated review key in SQL')
    return index


def compare_audit(old, current):
    require(len(old) == len(current) == len({identity(r) for r in old}), 'Audit key count mismatch')
    transitions, deltas = Counter(), []
    for past in old:
        now = current[identity(past)]
        require(normalize(past['comment_text_raw']) == normalize(now['comment_text_raw']), 'Review text changed')
        before, after = past['sentiment_status'], now['sentiment_status']
        transitions[f'{before} -> {after}'] += 1
        old_pairs = dict(item.split('=') for item in past['aspect_sentiment_predicted'].split('; ') if item)
        if (before, past['sentiment_predicted'], old_pairs) != (after, now['sentiment_predicted'], aspects(now)):
            deltas.append(dict(audit_row=past['audit_row'], uid=past['audit_uid'], before=before, after=after,
                               original=past['sentiment_predicted'], actual=now['sentiment_predicted'],
                               previous_aspects=compact(old_pairs), actual_aspects=compact(aspects(now)),
                               reason=now['sentiment_reason']))
    shared = [r for r in deltas if r['before'] == r['after'] == 'predicted']
    return dict(matched_keys=len(old), normalized_texts=len(old), transitions=dict(sorted(transitions.items())),
                changed=len(deltas), changed_among_shared_predictions=len(shared)), deltas


def check_examples(examples, old, current, typed_rows):
    lookup = {r['audit_row']: r for r in old}
    rows = []
    for example, typed in zip(examples, typed_rows, strict=True):
        prev = lookup[example['rows']]
        now = current[identity(prev)]
        case = proposed(example)
        require(normalize(example['text']) == normalize(now['comment_text_raw']) and
                prev['audit_uid'] == example['uid'] and prev['review_id'] == example['ids'], 'Example mismatch')
        row = score(case, now)
        pairs = compact(dict(x.split('=') for x in prev['aspect_sentiment_predicted'].split('; ') if x))
        original = prev['sentiment_predicted'] or prev['sentiment_status']
        rows.append(dict(row, audit_row=example['rows'], previous=original, previous_aspects=pairs,
                         previous_full_ok=(original, pairs) == (case['expected'], case['aspects']),
                         simulator=typed['actual'], simulator_aspects=typed['actual_aspects'],
                         same_as_simulator=(row['actual'], row['actual_aspects']) ==
                                           (typed['actual'], typed['actual_aspects'])))
    return rows


def audit_by_text(old, current):
    """One result per original text. Keep the prior representative status for duplicates."""
    old_by_row = {p['audit_row']: p for p in old}
    results, issues = [], Counter()
    for case in read(AUDIT / 'semantic_review_all_8684.csv'):
        members = [old_by_row[key] for key in case['rows'].split(' | ')]
        require(all(m['audit_uid'] == case['uid'] and m['comment_text_raw'] == case['text'] for m in members),
                'Audit members do not share the original text')
        comparable = [m for m in members if m['sentiment_status'] == case['status']]
        require(comparable, 'Original representative status disappeared')
        results_now = {(current[identity(m)]['sentiment_predicted'] or current[identity(m)]['sentiment_status'],
                        compact(aspects(current[identity(m)]))) for m in comparable}
        require(len(results_now) == 1, 'Duplicate contexts now differ. Review them separately.')
        label, pairs = results_now.pop()
        p = comparable[0]
        before = p['sentiment_predicted'] or p['sentiment_status']
        prev = compact(dict(q.split('=') for q in p['aspect_sentiment_predicted'].split('; ') if q))
        changed = (before, prev) != (label, pairs)
        outcome = ''
        if case['verdict_vn'] == 'Đề xuất có lỗi':
            if 'Chưa chốt' in case['proposed_aspects_vn']:
                outcome = 'open_aspects'
            else:
                target = proposed(case)
                wanted = target['expected'], target['aspects']
                if wanted == (label, pairs):
                    outcome = 'matched_before' if not changed else 'new_match'
                elif label == 'needs_review':
                    outcome = 'referred'
                elif label == 'not_eligible':
                    outcome = 'not_eligible'
                elif (before, prev) == wanted:
                    outcome = 'lost_match'
                elif changed:
                    outcome = 'changed_mismatch'
                else:
                    outcome = 'unchanged_mismatch'
            issues[outcome] += 1
        results.append(dict(uid=case['uid'], audit_row=p['audit_row'], members=len(members),
                            verdict=case['verdict_vn'], previous=before, previous_aspects=prev,
                            actual=label, actual_aspects=pairs, changed=changed, proposal_comparison=outcome))
    require(len(results) == len({r['uid'] for r in results}) and
            sum(r['members'] for r in results) == sum(bool(r['comment_text_raw']) for r in old),
            'Unique audit coverage differs')
    return results, dict(unique=len(results), with_text=sum(r['members'] for r in results),
                         changed=sum(r['changed'] for r in results), proposed_issues=dict(issues),
                         original_verdicts=dict(Counter(r['verdict'] for r in results)))


def pilot_replay(old, current):
    """All twelve adjudications, including the six exposed items, kept separate from test."""
    folder = AUDIT / 'priority-1-adjudication'
    crosswalk = {r['case_uid']: r for r in read(folder / 'case_crosswalk.csv')}
    by_uid = {r['audit_uid']: r for r in old if r['audit_uid']}
    rows = []
    for source in read(folder / 'batch_001_adjudicated.csv'):
        ref = crosswalk[source['case_uid']]
        original = by_uid[ref['audit_uid']]
        require(original['review_id'] == ref['source_review_ids'] and
                normalize(original['comment_text_raw']) == normalize(source['text']), 'Pilot identity changed')
        result = current[identity(original)]
        gold = source['final_overall'] or source['final_status']
        actual = result['sentiment_predicted'] or result['sentiment_status']
        known = {a for a in ASPECT_LABELS_VN if source[f'final_{a}_status'] in
                 ('confirmed', 'not_present', 'no_opinion')}
        target = {a: source[f'final_{a}_sentiment'] for a in known if source[f'final_{a}_status'] == 'confirmed'}
        found = aspects(result)
        rows.append(dict(id='pilot-' + source['case_uid'], uid=ref['audit_uid'],
                         train_overlap=ref['overlaps_train_text'], expected=gold, actual=actual,
                         route_ok=route(gold) == route(actual), overall_ok=gold == actual if gold in LABELS else None,
                         expected_aspects=compact(target), actual_aspects=compact(found),
                         known_cells=len(known), masked_aspects=' '.join(a for a in ASPECT_LABELS_VN if a not in known),
                         known_match=target == {a: v for a, v in found.items() if a in known} if known else None))
    completed = [r for r in rows if r['overall_ok'] is not None]
    return rows, dict(rows=len(rows), train_overlap=sum(r['train_overlap'] == 'True' for r in rows),
                      route_ok=sum(r['route_ok'] for r in rows), scored=len(completed),
                      overall_ok=sum(r['overall_ok'] for r in completed),
                      known_match=sum(r['known_match'] for r in completed),
                      both=sum(r['known_match'] and r['overall_ok'] for r in completed))


def raw_dates():
    source = ROOT / 'data/raw/tiki_raw'
    dates = pd.read_csv(source.with_suffix('.csv'), usecols=['created_at'])
    json_dates = pd.DataFrame({'created_at': [r['created_at'] for r in
                                              json.loads(source.with_suffix('.json').read_text('utf-8-sig'))]})
    require(Counter(dates['created_at']) == Counter(json_dates['created_at']), 'Raw date sources differ')
    return date_check(dates)


def build():
    cases = read(OUT / 'diagnostic_inputs.csv')
    examples = read(AUDIT / 'confirmed_examples.csv')
    old = read(AUDIT / 'website_review_audit_all_20616.csv')
    require(len(cases) == len({r['id'] for r in cases}) == 64 and len(examples) == 27, 'Unexpected input shape')
    all_cases = cases + [proposed(r) for r in examples]
    with SQLServerStore(initialize=False) as store:
        raw = store.load_reviews_dataframe(include_raw_payload=False)
    public = public_review_rows(raw)
    source = raw[['comment_text_raw', 'comment_text', 'comment_text_clean', 'comment_text_segmented']].fillna('')
    novelty = check_novelty(cases, source.to_dict('records'))
    acceptance = dict(cutoff=str(MIN_CREATED_AT), sql=date_check(public), tiki_csv_and_json=raw_dates(),
                      processed=date_check(pd.read_csv(DATA / 'reviews_processed.csv', usecols=['created_at'])))
    test = sensitivity(read(P3 / 'comparison_501.csv'))
    paths, bundle = locked_p2()
    with threadpool_limits(limits=1):
        typed = infer(simulator_frame(all_cases), paths, bundle)[RESULT].to_dict('records')
        scored = [score(case, pred) for case, pred in zip(all_cases, typed, strict=True)]
        current = current_predictions(public, paths, bundle)
    data, deltas = compare_audit(old, current)
    unique, text_summary = audit_by_text(old, current)
    pilot, pilot_summary = pilot_replay(old, current)
    revisited = check_examples(examples, old, current, scored[len(cases):])
    diagnostic = scored[:len(cases)]
    by_group = {g: summarize([r for r in diagnostic if r['group'] == g])
                for g in sorted({case['group'] for case in cases})}
    held = {k: summarize([r for r in diagnostic if r['expected'] == k]) for k in HELD}
    report = dict(model=os.getenv('P5_MODEL_VARIANT', 'A'), independent_acceptance=False, used_for_training=False,
                  inputs={p.name: h for p, h in LOCK.items()}, novelty=novelty, acceptance_source=acceptance,
                  test_sensitivity=test, audit=data, by_text=text_summary, pilot=pilot_summary,
                  examples=summarize(revisited),
                  previous_full_ok=sum(r['previous_full_ok'] for r in revisited),
                  matching_simulator=sum(r['same_as_simulator'] for r in revisited),
                  diagnostic=summarize(diagnostic), by_group=by_group, held=held)
    return {'summary.json': (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode(),
            'diagnostic_results.csv': csv_bytes(diagnostic), 'audit_replay.csv': csv_bytes(revisited),
            'audit_changes.csv': csv_bytes(deltas), 'pilot_replay.csv': csv_bytes(pilot),
            'audit_by_text.csv': csv_bytes(unique)}, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--write', action='store_true', help='Write only the P5 results')
    modes.add_argument('--check', action='store_true', help='Replay and compare to P5 files')
    args = parser.parse_args()
    outputs, report = build()
    for name, blob in outputs.items():
        dest = OUT / name
        if args.write:
            dest.write_bytes(blob)
        if args.check:
            require(dest.read_bytes() == blob, f'Replay differs: {name}')
    print('P5 replay', report['audit']['matched_keys'], 'reviews,', len(outputs), 'artifacts')
    for k in ('examples', 'diagnostic'):
        print(k, report[k])
    print('Only replay consistency is checked. Review the semantic differences separately.')


if __name__ == '__main__':
    main()
