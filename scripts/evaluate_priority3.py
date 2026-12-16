"""Reproduce the 300 test and 201 diagnostic P3 comparisons without training or publication."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import evaluate_priority1 as p1, evaluate_priority2 as p2
from scripts import priority3_runtime as runtime
from scripts.priority3_data import P2, P3, P2_SHA, json_bytes, verified
from src.modeling.absa_data import ASPECTS, apply_review_mask
from src.modeling.absa_workflow import REVIEW_MASK
from src.sentiment_schema import LABELS, LABEL_MAP

OUT = P3 / 'results'
VARIANTS = runtime.VARIANTS
csv_bytes = p1.inv.csv_bytes


def digest(data):
    return hashlib.sha256(data).hexdigest()


def references(records, dataset, samples):
    """Construct scoring targets only after inference. Unknown cells stay unscored."""
    masked, details = apply_review_mask(dataset, REVIEW_MASK)
    refs = []
    for i, r in enumerate(records):
        target = LABEL_MAP[r['sentiment_manual']] if r['annotation_status'] == 'labelled' else ''
        known = [a for j, a in enumerate(ASPECTS) if masked.presence_mask[i, j]]
        signs = {a: masked.sentiment_y[i, j] for j, a in enumerate(ASPECTS) if masked.sentiment_mask[i, j]}
        if not signs.keys() <= set(known) or (masked.complete[i] and len(known) != len(ASPECTS)):
            raise ValueError('Contradictory test mask')
        refs.append(dict(id=r['review_id'], dataset='test', group='', pair_id='', text=r['text'],
                         source=r['sentiment_source'], status=r['annotation_status'], overall=target,
                         aspects=signs, known=known, complete=bool(masked.complete[i])))
    for r in samples:
        completed = r['status'] == 'completed'
        signs = {a: r[a] for a in ASPECTS if r[a] in LABELS}
        refs.append(dict(id=r['sample_id'], dataset=r['dataset'], group=r['focus_group'], pair_id=r['pair_id'],
                         text=r['text'], source=r['label_source'], status=r['status'], overall=r['overall'],
                         aspects=signs, known=list(ASPECTS) if completed else list(signs), complete=completed))
    if (len({r['id'] for r in refs}) != 501 or Counter(r['dataset'] for r in refs) !=
            {'test': 300, 'regression': 83, 'challenge': 118}):
        raise ValueError('Unexpected sample identities')
    return refs, details


def score_p1(refs, predictions):
    """Reuse P1's locked decision, full-route comparison, pair and holdout conventions."""
    test, scored, diag = [], [], []
    for ref, row in zip(refs, predictions, strict=True):
        sha = p1.digest(ref['text'])
        if ref['dataset'] == 'test':
            test.append(dict(review_id=ref['id'], text_sha256=sha, **row))
            if ref['overall']:
                scored.append(dict(review_id=ref['id'], text_sha256=sha, **{k: row[k] for k in p2.OVERALL}))
        else:
            diag.append(dict(sample_id=ref['id'], text_sha256=sha, **row))
    outputs = {'predictions.csv': csv_bytes(diag), 'test_predictions.csv': csv_bytes(test),
               'holdout_predictions.csv': csv_bytes(scored)}
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name in ('predictions.csv', 'holdout_predictions.csv'):
            (folder / name).write_bytes(outputs[name])
        outputs.update(p1.artifacts(folder / 'predictions.csv', folder / 'holdout_predictions.csv'))
    return outputs


def pair_stats(pairs):
    counts = Counter('tp' if gold == actual else 'extra' if not gold else 'missing' if not actual
                     else 'wrong_polarity' for gold, actual in pairs if gold or actual)
    tp, wrong = counts['tp'], counts['wrong_polarity']
    fp, fn = counts['extra'] + wrong, counts['missing'] + wrong
    return dict(tp=tp, fp=fp, fn=fn, support=tp+fn, extra=counts['extra'], missing=counts['missing'],
                wrong_polarity=wrong, precision=tp/(tp+fp) if tp+fp else None, recall=tp/(tp+fn) if tp+fn else None,
                f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)


def describe(rows, name):
    """Hold abstentions in the denominator. Count only known aspect cells."""
    labels = [(r['overall'], r['models'][name]['overall']) for r in rows if r['overall']]
    counts = Counter(labels)
    confusion = {gold: {pred or 'withheld': counts[gold, pred] for pred in (*LABELS, '')} for gold in LABELS}
    f1 = {}
    for label in LABELS:
        total = sum((gold == label) + (pred == label) for gold, pred in labels)
        f1[label] = 2*counts[label, label]/total if total else 0
    correct = sum(counts[k, k] for k in LABELS)
    pairs = defaultdict(list)
    exact = []
    for r in rows:
        if r['dataset'] != 'test' and not r['overall']:
            continue
        result = r['models'][name]
        for a in r['known']:
            pairs[a].append((r['aspects'].get(a, ''), result['aspects'].get(a, '')))
        if r['complete']:
            exact.append(result['exact_absa'])
    full = [r['models'][name]['full_ok'] for r in rows if r['models'][name]['full_ok'] is not None]
    return dict(rows=len(rows), scored=len(labels), correct=correct, accuracy=correct/len(labels) if labels else None,
                macro_f1=sum(f1.values())/len(f1) if all(sum(confusion[k].values()) for k in LABELS) else None,
                f1=f1, confusion=confusion, statuses=dict(Counter(r['route'] for r in rows)),
                known_cells=sum(map(len, pairs.values())), exact_absa=sum(exact), complete=len(exact),
                absa=pair_stats(p for values in pairs.values() for p in values),
                aspects={a: pair_stats(pairs[a]) for a in ASPECTS},
                full_ok=sum(full), full_scored=len(full), truncated=sum(r['truncated'] for r in rows))


def decision(ref, row, outcome):
    actual, signs = row['sentiment_predicted'], runtime.aspects(row)
    overall_ok = actual == ref['overall'] if ref['overall'] else None
    exact = signs == ref['aspects'] if ref['complete'] else None
    if outcome is not None:
        full = bool(int(outcome['full_ok']))
        if ref['complete']:
            exact = bool(int(outcome['exact_absa']))
            if full != (exact and overall_ok):
                raise ValueError('Diagnostic exact score mismatch')
    else:
        full = (exact and overall_ok) if exact is not None and overall_ok is not None else None
    return dict(overall=actual, aspects=signs, overall_ok=overall_ok, exact_absa=exact, full_ok=full,
                absa_status=row['absa_prediction_status'])


def changes(rows, name, baseline):
    pairs = [(r['models'][baseline], r['models'][name]) for r in rows]
    return {key: dict(gained=sum(a[key] is False and b[key] is True for a, b in pairs),
                      lost=sum(a[key] is True and b[key] is False for a, b in pairs))
            for key in ('overall_ok', 'exact_absa', 'full_ok')}


def safe_cell(value):
    if isinstance(value, str) and (value.lstrip().startswith(('=', '+', '-', '@')) or value.startswith(('\t', '\r', '\n'))):
        return "'" + value
    return value


def comparison_csv(rows):
    def display(opinions):
        return ' | '.join(f'{k}={opinions[k]}' for k in ASPECTS if k in opinions)
    items = []
    for r in rows:
        row = {k: safe_cell(r[k]) for k in ('id', 'dataset', 'group', 'pair_id', 'text', 'source', 'status', 'overall')}
        row.update(expected_absa=display(r['aspects']), scored_aspects=' | '.join(r['known']),
                   route=r['route'], reason=r['reason'], truncated=r['truncated'])
        for name, result in r['models'].items():
            row[name] = result['overall']
            row[name + '_absa'] = display(result['aspects'])
            for k in ('overall_ok', 'exact_absa', 'full_ok'):
                row[name + '_' + k] = result[k]
        items.append(row)
    return csv_bytes(items)


def summarize(refs, outputs, meta, details):
    rows, files, measured = [], {}, {}
    for ref, (variants, traces, truncated) in zip(refs, outputs, strict=True):
        first = variants['A']
        if (set(variants) != set(VARIANTS) or any(v['sentiment_status'] != first['sentiment_status'] or
                (first['sentiment_status'] != 'predicted' and v != first) for v in variants.values())):
            raise ValueError('P2 routing or partial evidence drifted')
        rows.append(dict(ref, route=first['sentiment_status'], reason=first['sentiment_reason'],
                         evidence=json.loads(first['review_evidence_json'] or '{}'), truncated=truncated,
                         trace=traces, models={}))
    p2_ref = json.loads(verified(P2 / 'summary.json', P2_SHA).read_text('utf8'))
    for name in VARIANTS:
        predictions = [v[name] for v, _, _ in outputs]
        artifacts = score_p1(refs, predictions)
        if name == 'A':
            for filename, data in artifacts.items():
                if filename != 'test_predictions.csv' and digest(data) != p2_ref['outputs'][filename]:
                    raise ValueError('Replayed P2 differs from approved output ' + filename)
        files.update({name + '/' + k: data for k, data in artifacts.items()})
        outcomes = p1.inv.index(runtime.read_csv(artifacts['outcomes.csv']), 'sample_id')
        for row, prediction in zip(rows, predictions, strict=True):
            outcome = None if row['dataset'] == 'test' else outcomes[row['id']]
            row['models'][name] = decision(row, prediction, outcome)
        criteria = json.loads(artifacts['criteria.json'])
        scopes = {'test': rows[:300], 'hard': rows[300:],
                  **{d: [r for r in rows if r['dataset'] == d] for d in ('regression', 'challenge')}}
        scores = {k: describe(data, name) for k, data in scopes.items()}
        for key in ('accuracy', 'macro_f1'):
            if abs(scores['test'][key] - criteria['holdout'][key]['value']) > 1e-12:
                raise ValueError('Holdout mismatch ' + key)
        for r in runtime.read_csv(artifacts['scores.csv']):
            if r['group'] == 'all':
                result = scores[r['dataset']]
                if (int(r['overall_ok']) != result['correct'] or int(r['full_ok']) != result['full_ok']
                        or float(r['pair_micro_f1']) != round(result['absa']['f1'], 6)):
                    raise ValueError('Diagnostic metrics differ from P1')
        pairs = runtime.read_csv(artifacts['pair_scores.csv'])
        scores.update(pair_ok=sum(r['pair_ok'] == '1' for r in pairs),
                      observable=sum(bool(r['pair_ok']) for r in pairs), criteria=criteria,
                      vs_A={k: changes(data, name, 'A') for k, data in scopes.items()},
                      groups={k: describe([r for r in scopes['hard'] if r['group'] == k], name) for k in p1.inv.GROUPS})
        if name == 'C_context':
            scores['vs_C'] = {k: changes(data, name, 'C') for k, data in scopes.items()}
        measured[name] = scores
    if (measured['A']['test']['scored'], measured['A']['hard']['scored']) != (283, 165):
        raise ValueError('Wrong Overall denominators')
    summary = dict(run=meta['settings']['run'], checkpoint_sha256=meta['checkpoint_sha256'],
                   context_sha256=runtime.CONTEXT_SHA, run_sha256=runtime.RUN_SHA, p2_sha256=P2_SHA,
                   activated=False, independent_acceptance=False, use_for_training=False,
                   observed_rows=len(rows), encoder_rows=sum(r['route']=='predicted' for r in rows),
                   test_without_overall=dict(Counter(r['route'] for r in rows[:300] if not r['overall'])),
                   groups=p1.inv.GROUPS, aspects=list(ASPECTS), labels=list(LABELS), mask=details,
                   training={k: meta[k] for k in ('best', 'history', 'settings', 'split')}, variants=measured)
    files['summary.json'] = json_bytes(summary)
    files['details.json'] = json_bytes(rows)
    files['comparison_501.csv'] = comparison_csv(rows)
    files['manifest.json'] = json_bytes({k: digest(data) for k, data in files.items()})
    return files


def save(files, folder=OUT, *, check):
    """Check every path before writing. Never overwrite a result or its manifest."""
    for name, data in files.items():
        path = folder / name
        if not path.resolve().is_relative_to(folder.resolve()):
            raise ValueError('Invalid output path')
        if (check or path.exists()) and (not path.is_file() or path.read_bytes() != data):
            raise ValueError(f'Missing or different output {path}')
    if not check:
        for name, data in files.items():
            path = folder / name
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(data)


def capture():
    start = time.perf_counter()
    def log(message):
        print(f'{time.perf_counter()-start:.1f}s  {message}', flush=True)
    meta = runtime.metadata()
    log('Checking 300 test and 201 diagnostic inputs, running P2')
    records, dataset, samples, base = runtime.p2_batch()
    log('P2 complete. Loading frozen BamiBERT offline')
    texts = [r['text'] for r in records + samples]
    model = runtime.Bami()
    outputs = []
    for output in runtime.compare(texts, base, model):
        outputs.append(output)
        if len(outputs) % 96 == 0 or len(outputs) == len(texts):
            log(f'{len(outputs)}/{len(texts)}')
    del model
    refs, details = references(records, dataset, samples)
    files = summarize(refs, outputs, meta, details)
    log('Checked P2 replay, P1 scoring, masks and per-row results')
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Re-run inference and compare all reports without writing')
    args = parser.parse_args()
    files = capture()
    summary = json.loads(files['summary.json'])
    for name, scores in summary['variants'].items():
        print(name)
        for key in ('test', 'hard', 'regression', 'challenge'):
            s = scores[key]
            print(f"  {key:11s} {s['correct']}/{s['scored']}   Acc {s['accuracy']:.2%}   "
                  f"Macro-F1 {s['macro_f1']:.2%}   ABSA F1 {s['absa']['f1']:.2%}")
    save(files, check=args.check)
    print('Verified' if args.check else 'Saved', len(files), 'reports in', OUT)


if __name__ == '__main__':
    main()
