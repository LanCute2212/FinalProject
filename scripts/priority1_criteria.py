"""Count approved P1 routing targets. This module never decides how to route text."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path

from src.sentiment_schema import LABELS, LABEL_MAP


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_review(decision, files, samples, review_rows):
    """Bind the project user's decision to the exact reviewed version and rules."""
    if (decision['status'] != 'user_reviewed_diagnostic' or decision['independent_acceptance']
            or decision['use_for_training'] or {f.name: sha(f) for f in files} != decision['sha256']):
        raise ValueError('Reviewed inputs have changed. Keep the original decision with its own version.')
    counts = {d: Counter(r['overall'] or r['status'] for r in samples.values() if r['dataset'] == d)
              for d in ('regression', 'challenge')}
    if counts != decision['counts'] or review_rows != [r for r in samples.values() if r['status'] == 'needs_review']:
        raise ValueError('Review coverage mismatch')
    if any(r['overall'] for r in review_rows):
        raise ValueError('An unresolved review must have blank Overall')
    other = set(decision['excluded_without_opinion'])
    if not other <= {k for k, r in samples.items() if r['status'] == 'excluded'}:
        raise ValueError('Invalid exclusion subgroup')


def ratio(n, total, percent=None, *, maximum=False):
    result = dict(count=n, total=total, fraction=n / total if total else None)
    if percent is not None:
        limit = total * percent // 100 if maximum else (total * percent + 99) // 100
        result.update(percent=percent, comparison='<=' if maximum else '>=', limit=limit,
                      passed=(n <= limit if maximum else n >= limit) if total else None)
    return result


def routing_metrics(rows, decision):
    rules = decision['criteria']
    valid = [r for r in rows if r['status'] == 'completed']
    review = [r for r in rows if r['status'] == 'needs_review']
    excluded = [r for r in rows if r['status'] == 'excluded']
    spam = [r for r in excluded if r['sample_id'] not in decision['excluded_without_opinion']]
    evidence_total = kept = extra = 0
    for row in review:
        target, actual = (json.loads(row[k]) for k in ('expected_absa', 'actual_absa'))
        evidence_total += len(target)
        kept += len(target.items() & actual.items())
        extra += len(actual.keys() - target.keys())
    return dict(
        spam_block=ratio(sum(r['routing_ok'] for r in spam), len(spam), rules['spam_block_min_percent']),
        all_excluded=ratio(sum(r['routing_ok'] for r in excluded), len(excluded)),
        review_referral=ratio(sum(r['routing_ok'] for r in review), len(review), rules['review_referral_min_percent']),
        review_forced_overall=sum(bool(r['actual']) for r in review),
        review_aspects_kept=ratio(kept, evidence_total), review_extra_aspects=extra,
        valid_false_reject=ratio(sum(r['model_status'] in ('excluded', 'not_eligible') for r in valid),
                                 len(valid), rules['valid_false_reject_max_percent'], maximum=True),
        valid_without_prediction=ratio(sum(not r['routing_ok'] for r in valid), len(valid)),
        valid_sent_to_review=sum(r['model_status'] == 'needs_review' for r in valid),
    )


def holdout_scores(test, predictions):
    """A blank prediction stays in the denominator, as in the runtime baseline."""
    scored = {r['review_id']: r for r in test if r['annotation_status'] == 'labelled'}
    if (not scored or len(scored) != sum(r['annotation_status'] == 'labelled' for r in test)
            or scored.keys() != predictions.keys()):
        raise ValueError('Holdout coverage mismatch')
    pairs = []
    for key, r in scored.items():
        p = predictions[key]
        if p['text_sha256'] != hashlib.sha256(r['text'].encode()).hexdigest():
            raise ValueError(f'Holdout text mismatch {key}')
        if p['sentiment_predicted'] not in ('', *LABELS):
            raise ValueError(f'Unknown holdout prediction {key}')
        pairs.append((LABEL_MAP[r['sentiment_manual']], p['sentiment_predicted']))
    f1 = []
    for label in LABELS:
        count = sum((truth == label) + (pred == label) for truth, pred in pairs)
        tp = sum(truth == pred == label for truth, pred in pairs)
        f1.append(2 * tp / count if count else 0)
    correct = sum(truth == pred for truth, pred in pairs)
    return dict(scored=len(pairs), correct=correct, accuracy=correct / len(pairs), macro_f1=sum(f1) / len(f1))


def report(outcomes, decision, runtime, holdout):
    allowed = decision['criteria']['holdout_max_drop_percentage_points'] / 100
    result = {'version': decision['version']}
    for dataset in ('regression', 'challenge', 'combined'):
        data = [r for r in outcomes.values() if dataset == 'combined' or r['dataset'] == dataset]
        result[dataset] = routing_metrics(data, decision)
    if holdout is not None and holdout['scored'] != runtime['scored']:
        raise ValueError('Changed holdout denominator')
    result['holdout'] = {'scored': runtime['scored'], 'evaluated': holdout is not None}
    for key in ('accuracy', 'macro_f1'):
        floor = runtime[key] - allowed
        result['holdout'][key] = dict(runtime=runtime[key], minimum=floor,
                                      value=holdout[key] if holdout is not None else None,
                                      passed=holdout[key] + 1e-12 >= floor if holdout is not None else None)
    return result
