"""Reproduce the P2 routing checks with the read-only P1 inputs and active models."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import pandas as pd
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import capture_priority1_baseline as baseline
from scripts import evaluate_priority1 as p1
from src.modeling.absa_runtime import load_active_absa
from src.modeling.review_runtime import (
    PARTIAL_SOURCE, ROUTING_INPUTS, classify_reviews, predict_review_aspects,
)

OUT = ROOT / 'docs/full-check/2026-12-15-priority-2'
SNAPSHOT = p1.inv.AUDIT / 'runtime_snapshot.csv'
ASPECT_COLS = [f'pred_{aspect}_sentiment' for aspect in p1.ASPECTS]
OVERALL = ['sentiment_predicted', 'sentiment_status', 'sentiment_reason']
RESULT = [*OVERALL, 'absa_prediction_status', 'absa_prediction_source', 'review_evidence_json', *ASPECT_COLS]


def infer(inputs, paths, bundle):
    predicted = predict_review_aspects(classify_reviews(inputs, paths), bundle)
    if not predicted[inputs.columns].equals(inputs):
        raise ValueError('Inference changed source columns')
    held = predicted.sentiment_status.isin(['excluded', 'needs_review'])
    if predicted.loc[held, 'sentiment_predicted'].ne('').any():
        raise ValueError('A withheld review was assigned an Overall label')
    for row in predicted.loc[held, ['comment_text_raw', *RESULT]].to_dict('records'):
        proof = json.loads(row['review_evidence_json'] or '{}')
        if not row['sentiment_reason'] or (row['sentiment_status'] == 'excluded' and proof):
            raise ValueError('Missing reason or leaked evidence')
        expected = {}
        for aspect, signs in proof.items():
            if (not signs or not set(signs) <= {'positive', 'negative'} or
                    not all(span and span in row['comment_text_raw'] for span in signs.values())):
                raise ValueError('Invalid literal evidence')
            expected[aspect] = 'mixed' if len(signs) == 2 else next(iter(signs))
        actual = {a: row[k] for a, k in zip(p1.ASPECTS, ASPECT_COLS) if row[k]}
        if (actual != expected or bool(proof) != (row['absa_prediction_source'] == PARTIAL_SOURCE)
                or row['absa_prediction_status'] != ('predicted' if proof else row['sentiment_status'])):
            raise ValueError('Unsubstantiated partial aspect')
    return predicted


def diagnostic(paths, bundle):
    samples = p1.inv.read(p1.LABEL_FILE)
    # Identity, text and source type only. The scoring script verifies the frozen labels separately.
    sources = [{k: r[k] for k in ('review_id', 'sample_id', 'dataset', 'text')} for r in samples]
    inputs, _ = baseline.model_frame(sources)
    for i, source in enumerate(sources):
        if source['dataset'] == 'challenge':
            # The simulator now uses the same eligibility as the batch preprocessor.
            inputs.at[i, 'is_valid_for_text_analysis'] = not inputs.at[i, 'is_spam']
    predicted = infer(inputs, paths, bundle)
    rows = [dict(sample_id=s['sample_id'], text_sha256=p1.digest(s['text']), **row)
            for s, row in zip(sources, predicted[RESULT].to_dict('records'), strict=True)]
    return p1.inv.csv_bytes(rows)


def holdout(paths):
    test = pd.DataFrame(p1.inv.read(p1.TEST))
    scored = test.loc[test.annotation_status.eq('labelled')]
    predicted = classify_reviews(scored[['text', 'text_model']], paths)
    rows = [dict(review_id=rid, text_sha256=p1.digest(text), **row)
            for rid, text, row in zip(scored.review_id, scored.text, predicted[OVERALL].to_dict('records'), strict=True)]
    return p1.inv.csv_bytes(rows), dict(total=len(test), scored=len(rows),
                                        statuses=dict(Counter(predicted.sentiment_status)))


def filter_audit(original, after):
    """Trace the earlier proposals by UID. They are not validated sentiment labels."""
    positions = {row: i for i, row in enumerate(original.audit_row)}
    if len(positions) != len(original) or not original.index.equals(after.index):
        raise ValueError('Ambiguous audit alignment')
    entries = []
    totals = {v: Counter() for v in (p1.inv.ISSUE, p1.inv.PENDING)}
    for review in p1.inv.read(p1.inv.AUDIT / 'semantic_review_all_8684.csv'):
        verdict = review['verdict_vn']
        if verdict not in totals or p1.inv.ERRORS[-1] not in review['errors_vn'].split('; '):
            continue
        indices = [positions[v] for v in review['rows'].split(' | ')]
        source, result = original.iloc[indices], after.iloc[indices]
        if not source.comment_text_raw.eq(review['text']).all():
            raise ValueError(f"Audit text mismatch for {review['uid']}")
        statuses = sorted(set(result.sentiment_status) - {'not_eligible'})
        status = '|'.join(statuses) or 'not_eligible'
        totals[verdict][status] += 1
        entries.append(dict(uid=review['uid'], verdict=verdict, prior_proposal=review['proposed_overall_vn'],
                            audit_rows=review['rows'], before='|'.join(sorted(set(source.sentiment_status))),
                            after=status, technical_rows=int(result.sentiment_status.eq('not_eligible').sum()),
                            reasons='|'.join(sorted(set(result.sentiment_reason) - {''})),
                            predictions='|'.join(sorted(set(result.sentiment_predicted) - {''}))))
    if len({r['uid'] for r in entries}) != len(entries):
        raise ValueError('Duplicate audit UID')
    return p1.inv.csv_bytes(entries), totals


def audit(paths, bundle):
    original = pd.DataFrame(p1.inv.read(SNAPSHOT))
    columns = [k for k in ROUTING_INPUTS if k in original] + ['comment_text_clean', 'comment_text_segmented']
    after = infer(original[columns], paths, bundle)
    before = original.sentiment_status
    after_status = after.sentiment_status
    common = before.eq('predicted') & after_status.eq('predicted')
    fields = ['sentiment_predicted', 'absa_prediction_status', *ASPECT_COLS]
    changed = (original.loc[common, fields] != after.loc[common, fields]).any(axis=1)
    if changed.any():
        raise ValueError('A previously scored review changed prediction while still scored')
    technical = original.is_duplicate.eq('True') | original.comment_text_raw.str.strip().eq('')
    if not (after_status[technical].eq('not_eligible').all()
            and after.loc[technical, 'absa_prediction_status'].eq('not_eligible').all()):
        raise ValueError('An empty or duplicate row was admitted')
    partial = after.absa_prediction_source.eq(PARTIAL_SOURCE)
    review_log, totals = filter_audit(original, after)
    return review_log, dict(snapshot_sha256=p1.inv.queue.sha256(SNAPSHOT), total=len(after),
                filter_proposals_by_uid=totals,
                transitions=pd.crosstab(before, after_status).T.to_dict(),
                status=dict(Counter(after_status)), reasons=dict(Counter(after.sentiment_reason[after.sentiment_reason.ne('')])),
                partial_rows=int(partial.sum()), partial_pairs=int(after.loc[partial, ASPECT_COLS].ne('').sum().sum()),
                original_spam_now_scored=int((after.review_restored & after_status.eq('predicted')).sum()),
                common_scored=int(common.sum()), changed_common=int(changed.sum()))


def capture():
    runtime = json.loads(p1.RUNTIME.read_text('utf8'))
    paths, model_id = baseline.active_paths()
    bundle = load_active_absa()
    if not bundle or (model_id, bundle['run_id']) != (runtime['bundle_id'], runtime['absa_run_id']):
        raise ValueError('Active models differ from P1')
    candidate = diagnostic(paths, bundle)
    test_predictions, test_summary = holdout(paths)
    with TemporaryDirectory() as folder:
        diag_file, test_file = Path(folder) / 'predictions.csv', Path(folder) / 'holdout_predictions.csv'
        diag_file.write_bytes(candidate)
        test_file.write_bytes(test_predictions)
        results = p1.artifacts(diag_file, test_file)
    results.update({'predictions.csv': candidate, 'holdout_predictions.csv': test_predictions})
    results['audit_filter_review.csv'], audit_summary = audit(paths, bundle)
    summary = dict(independent_acceptance=False, use_for_training=False,
                   sentiment_bundle_id=model_id, absa_run_id=bundle['run_id'], absa_sha256=bundle['model_sha256'],
                   holdout=test_summary, audit=audit_summary,
                   outputs={name: hashlib.sha256(data).hexdigest() for name, data in results.items()})
    results['summary.json'] = (json.dumps(summary, ensure_ascii=False, indent=2) + '\n').encode()
    return results


def verify_scores(report):
    combined = report['combined']
    preserved = combined['review_aspects_kept']
    if not (all(combined[key]['passed'] for key in ('spam_block', 'review_referral', 'valid_false_reject'))
            and not combined['review_forced_overall'] and preserved['count'] == preserved['total']
            and all(report['holdout'][key]['passed'] for key in ('accuracy', 'macro_f1'))):
        raise ValueError('P2 criteria failed. Inspect the printed measurements.')


def save(results, folder, *, check):
    # Refuse drift before creating any files. Never overwrite a reviewed measurement.
    for name, content in results.items():
        path = folder / name
        if (check or path.exists()) and (not path.is_file() or path.read_bytes() != content):
            raise ValueError(f'Missing or different P2 output: {path}')
    if not check:
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in results.items():
            path = folder / name
            if not path.exists():
                with path.open('xb') as stream:
                    stream.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Recompute and compare without writing reports')
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        outputs = capture()
    report = json.loads(outputs['criteria.json'])
    print(json.dumps({k: report[k] for k in ('combined', 'holdout')}, indent=2))
    print(json.dumps(json.loads(outputs['summary.json'])['audit'], indent=2))
    verify_scores(report)
    save(outputs, OUT, check=args.check)


if __name__ == '__main__':
    main()
