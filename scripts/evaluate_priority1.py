"""Score the user-reviewed P1 diagnostic sets without changing SQL, splits or models."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import build_priority1_inventory as inv
from scripts import priority1_criteria as criteria
from src.sentiment_schema import LABELS

OUT = inv.PLAN / 'evaluation'
ASPECTS = inv.queue.ASPECTS
PRED = OUT / 'baseline.csv'
LABEL_FILE = OUT / 'proposals.csv'
DECISION = OUT / 'review_decision.json'
TEST = ROOT / 'data/processed/test_data.csv'
RUNTIME = OUT / 'runtime.json'
RULES = [ROOT / 'docs/ANNOTATION_GUIDELINE.md', ROOT / 'docs/QUY_TAC_GAN_NHAN_ABSA_V3.md']


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def validate_label(r):
    key = r['sample_id']
    status = r['status']
    if status not in ('completed', 'excluded', 'needs_review') or not r['notes'].strip():
        raise ValueError(key)
    if (r['overall'] not in LABELS if status == 'completed' else bool(r['overall'])):
        raise ValueError(f'Overall {key}')
    proof = json.loads(r['evidence_json'])
    if set(proof) != {a for a in ASPECTS if r[a] in LABELS}:
        raise ValueError(f'Evidence keys {key}')
    for a in ASPECTS:
        if r[a] not in (*LABELS, 'not_present', 'no_opinion', 'excluded_polarity', 'ambiguous', 'needs_review', 'unscored'):
            raise ValueError(f'{key}: {a}')
        if status == 'completed' and r[a] in ('ambiguous', 'needs_review', 'unscored'):
            raise ValueError(f'Unresolved ABSA {key}')
        if status == 'excluded' and r[a] in LABELS:
            raise ValueError(f'Excluded opinion {key}')
        if a in proof:
            expected = {'positive', 'negative'} if r[a] == 'mixed' else {r[a]}
            if set(proof[a]) != expected or any(not v.strip() or v not in r['text'] for v in proof[a].values()):
                raise ValueError(f'Evidence {key}: {a}')


def load_samples():
    labels = inv.index(inv.read(LABEL_FILE), 'sample_id')
    _, audit, selected, pairs, _ = inv.inventory()
    cross = inv.index(inv.read(inv.PILOT / inv.queue.CROSSWALK_NAME), 'case_uid')
    master = inv.index(inv.read(inv.PILOT / 'batch_001_adjudicated.csv'), 'case_uid')
    expected = {}
    for cid, sel in selected.items():
        uid = sel['audit_uid']
        source = 'pilot_adjudicated' if cid in master else 'user_example' if uid in ('76', '8679') else 'ai_review'
        expected['R' + uid] = ('regression', sel['focus_group'], audit[uid]['text'], cross[cid]['source_product_name'],
                               uid, cid, cross[cid]['source_review_ids'], '', '', source)
    for h in pairs:
        for side in 'AB':
            expected[h['pair_id'] + side] = ('challenge', h['focus_group'], h['text_' + side.lower()], h['source_context'],
                                              '', '', '', h['pair_id'], h['relation'], 'ai_synthetic')
    if labels.keys() != expected.keys():
        raise ValueError('Missing or extra sample')
    for key, r in labels.items():
        if expected[key] != tuple(r[f] for f in ('dataset', 'focus_group', 'text', 'source_context', 'audit_uid',
                                                  'case_uid', 'review_id', 'pair_id', 'relation', 'label_source')):
            raise ValueError(f'Identity {key}')
        validate_label(r)
        if r['case_uid'] in master:
            p = master[r['case_uid']]
            proof = json.loads(r['evidence_json'])
            for a in ASPECTS:
                if r[a] != (p[f'final_{a}_sentiment'] or p[f'final_{a}_status'] or 'unscored'):
                    raise ValueError(f'Pilot {key}')
                for sign in ('positive', 'negative'):
                    if proof.get(a, {}).get(sign, '') != p[f'final_{a}_evidence_{sign}']:
                        raise ValueError(f'Pilot evidence {key}')
            if (r['status'], r['overall']) != (p['final_status'], p['final_overall']):
                raise ValueError(f'Pilot status {key}')
    review_file = OUT / 'needs_review.csv'
    criteria.verify_review(json.loads(DECISION.read_text('utf8')),
                           [LABEL_FILE, review_file, PRED, RUNTIME, TEST, *RULES],
                           labels, inv.read(review_file))
    return labels


def evaluate_row(r, p):
    if p['text_sha256'] != digest(r['text']):
        raise ValueError(f"Text mismatch {r['sample_id']}")
    guess = p['sentiment_predicted']
    predicted = {a: p[f'pred_{a}_sentiment'] for a in ASPECTS if p[f'pred_{a}_sentiment']}
    if guess not in ('', *LABELS) or any(p[f'pred_{a}_sentiment'] not in ('', *LABELS) for a in ASPECTS):
        raise ValueError('Unknown prediction')
    absa_ok = p['absa_prediction_status'] == 'predicted'
    if bool(guess) != (p['sentiment_status'] == 'predicted') or (predicted and not absa_ok):
        raise ValueError('Inconsistent prediction status')
    if any(p[k] not in ('predicted', 'no_vocabulary', 'not_eligible', 'needs_review', 'excluded')
           for k in ('sentiment_status', 'absa_prediction_status')):
        raise ValueError('Invalid or unavailable model')
    target = {a: r[a] for a in ASPECTS if r[a] in LABELS}
    completed = r['status'] == 'completed'
    # A silent model is not an explicit referral to a person.
    route = p['sentiment_status']
    if completed:
        route_ok = bool(guess)
    elif r['status'] == 'needs_review':
        route_ok = route == 'needs_review'
    else:
        route_ok = route in ('not_eligible', 'excluded') and not predicted
    tp = len(target.items() & predicted.items())
    aspect_ok = absa_ok and predicted == target
    ok = (guess == r['overall'] and aspect_ok) if completed else route_ok and target == predicted
    return dict(sample_id=r['sample_id'], dataset=r['dataset'], focus_group=r['focus_group'],
                label_source=r['label_source'], status=r['status'], expected=r['overall'], actual=guess,
                model_status=route, absa_status=p['absa_prediction_status'], routing_ok=int(route_ok),
                overall_ok=int(guess == r['overall']) if completed else '',
                expected_absa=json.dumps(target), actual_absa=json.dumps(predicted),
                exact_absa=int(aspect_ok) if completed else '', tp=tp if completed else '',
                fp=len(predicted)-tp if completed else '', fn=len(target)-tp if completed else '',
                extra=len(predicted.keys()-target.keys()) if completed else '',
                missing=len(target.keys()-predicted.keys()) if completed else '',
                wrong_polarity=len(target.keys() & predicted.keys())-tp if completed else '',
                full_ok=int(ok))


def divide(x, y):
    return round(x / y, 6) if y else ''


def summarize(data, group='all'):
    scored = [r for r in data if r['status'] == 'completed']
    excluded = [r for r in data if r['status'] == 'excluded']
    review = [r for r in data if r['status'] == 'needs_review']
    totals = {k: sum(r[k] for r in scored) for k in ['overall_ok', 'exact_absa', 'tp', 'fp', 'fn', 'extra',
                                                      'missing', 'wrong_polarity']}
    tp, fp, fn = [totals[k] for k in ('tp', 'fp', 'fn')]
    f1 = []
    for label in LABELS:
        actual = sum(r['actual'] == label for r in scored)
        support = sum(r['expected'] == label for r in scored)
        correct = sum(r['actual'] == r['expected'] == label for r in scored)
        if support:
            f1.append(2 * correct / (actual + support))
    return dict(dataset=data[0]['dataset'], group=group, rows=len(data), scored=len(scored), **totals,
                accuracy=divide(totals['overall_ok'], len(scored)),
                macro_f1=divide(sum(f1), 3) if len(f1) == 3 else '',
                pair_micro_f1=divide(2 * tp, 2 * tp + fp + fn),
                excluded=len(excluded), excluded_ok=sum(r['routing_ok'] for r in excluded),
                review=len(review), review_ok=sum(r['routing_ok'] for r in review),
                full_ok=sum(r['full_ok'] for r in data))


def compare_pair(key, relation, a, b):
    # Both exact outputs imply the annotated change. MV02 swaps components within quality.
    scoreable = key != 'MV02'
    return dict(pair_id=key, relation=relation, focus_group=a['focus_group'],
                a_ok=a['full_ok'], b_ok=b['full_ok'],
                pair_ok=int(a['full_ok'] and b['full_ok']) if scoreable else '',
                limit='' if scoreable else 'Cần bằng chứng cấp bộ phận')


def artifacts(prediction_file=PRED, holdout_file=None):
    baseline = prediction_file.resolve() == PRED.resolve()
    if baseline and holdout_file is not None:
        raise ValueError('The baseline already has verified holdout metrics')
    samples = load_samples()
    pred = inv.index(inv.read(prediction_file), 'sample_id')
    if samples.keys() != pred.keys():
        raise ValueError('Prediction coverage')
    runtime = json.loads(RUNTIME.read_text('utf8'))
    decision = json.loads(DECISION.read_text('utf8'))
    if runtime['predictions_sha256'] != inv.queue.sha256(PRED):
        raise ValueError('Baseline hash mismatch')
    holdout = runtime if baseline else None
    if holdout_file is not None:
        holdout = criteria.holdout_scores(inv.read(TEST), inv.index(inv.read(holdout_file), 'review_id'))
    outcomes = {k: evaluate_row(r, pred[k]) for k, r in samples.items()}
    pairs = [compare_pair(h['pair_id'], h['relation'], outcomes[h['pair_id']+'A'], outcomes[h['pair_id']+'B'])
             for h in inv.read(inv.SOURCE / 'challenge_pairs.csv')]
    references = {r['review_id'] for r in inv.read(ROOT / 'data/processed/manual_labels_test.csv')}
    metrics = []
    for dataset in ('regression', 'challenge'):
        data = [r for r in outcomes.values() if r['dataset'] == dataset]
        metrics.append(summarize(data))
        for group in inv.GROUPS:
            metrics.append(summarize([r for r in data if r['focus_group'] == group], group))
        if dataset == 'regression':
            metrics.append(summarize([r for r in data if samples[r['sample_id']]['review_id'] not in references],
                                     'without_reference_ids'))
            metrics.append(summarize([r for r in data if r['label_source'] == 'pilot_adjudicated'], 'pilot'))
    result = {'scores.csv': inv.csv_bytes(metrics), 'outcomes.csv': inv.csv_bytes(list(outcomes.values())),
              'pair_scores.csv': inv.csv_bytes(pairs)}
    checks = criteria.report(outcomes, decision, runtime, holdout)
    result['criteria.json'] = (json.dumps(checks, ensure_ascii=False, indent=2) + chr(10)).encode()
    if baseline:
        order = list(samples)
        random.Random(20261214).shuffle(order)
        blind = [dict(blind_id=digest('P1-' + k)[:16], context=samples[k]['source_context'], text=samples[k]['text'])
                 for k in order]
        result['blinded.csv'] = inv.csv_bytes(blind)
        result['blind_keys.csv'] = inv.csv_bytes([dict(blind_id=b['blind_id'], sample_id=k)
                                                   for b, k in zip(blind, order)])
        result['needs_review.csv'] = inv.csv_bytes([r for r in samples.values() if r['status'] == 'needs_review'])
    sources = [LABEL_FILE, inv.PLAN / 'inventory.json', *RULES, ROOT / 'data/processed/manual_labels_test.csv',
               DECISION, RUNTIME, TEST]
    hashes = {f.name: inv.queue.sha256(f) for f in sources}
    hashes['baseline.csv' if baseline else 'candidate_predictions'] = inv.queue.sha256(prediction_file)
    if holdout_file is not None:
        hashes['candidate_holdout'] = inv.queue.sha256(holdout_file)
    meta = dict(status=decision['status'], version=decision['version'], sources=hashes,
                counts=Counter(r['label_source'] for r in samples.values()),
                pairs=Counter(str(r['pair_ok']) or 'not_observable' for r in pairs),
                outputs={name: hashlib.sha256(data).hexdigest() for name, data in result.items()})
    result['evaluation.json'] = (json.dumps(meta, ensure_ascii=False, indent=2) + chr(10)).encode()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--predictions', type=Path, default=PRED)
    parser.add_argument('--holdout-predictions', type=Path, help='Candidate runtime output for the 283 labelled test IDs')
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    if args.predictions.resolve() != PRED.resolve() and args.output.resolve() == OUT.resolve():
        parser.error('Use a separate --output for candidate predictions')
    result = artifacts(args.predictions, args.holdout_predictions)
    if not args.check:
        args.output.mkdir(parents=True, exist_ok=True)
    for name, data in result.items():
        path = args.output / name
        if args.check or path.exists():
            if path.read_bytes() != data:
                raise SystemExit(f'Output differs: {path}')
        else:
            with path.open('xb') as stream:
                stream.write(data)
    print('OK', ', '.join(result))


if __name__ == '__main__':
    main()
