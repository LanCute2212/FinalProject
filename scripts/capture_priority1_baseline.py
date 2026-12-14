"""Read the active SQL selections without materializing or updating either model."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import build_priority1_inventory as inv
from src.modeling.absa_runtime import ASPECTS, apply_absa_model, load_active_absa
from src.modeling.sentiment_runtime import apply_sentiment_model
from src.sentiment_schema import LABEL_MAP, LABELS
from src.storage.sentiment_bundle_store import SentimentBundleStore

OUT = inv.PLAN / 'evaluation'
SAMPLES = OUT / 'proposals.csv'


def active_paths():
    with SentimentBundleStore(initialize=False) as store:
        bundle, digest, raw, meta = store.active_bundle()
    folder = inv.queue.ACTIVE_SHARED_DIR
    if not (bundle == digest == folder.name == hashlib.sha256(raw).hexdigest()):
        raise ValueError('SQL selection differs from audit snapshot')
    paths = dict(model=folder / 'sentiment_model.joblib', metadata=folder / 'sentiment_model_metadata.json',
                 approval=folder / 'deployment_manifest.json')
    for name in ('training_data.csv', 'test_data.csv', 'sentiment_model.joblib', 'sentiment_model_metadata.json'):
        if inv.queue.sha256(folder / name) != meta['files'][name]:
            raise ValueError(name)
    return paths, bundle


def model_frame(samples):
    from src.preprocessing.pipeline import PreprocessingPipeline
    pipeline = PreprocessingPipeline()
    audited = inv.AUDIT / 'runtime_snapshot.csv'
    snapshot = json.loads((inv.AUDIT / 'snapshot_manifest.json').read_text('utf8'))
    if inv.queue.sha256(audited) != snapshot['snapshot_sha256']:
        raise ValueError('Audit snapshot mismatch')
    wanted = {r['review_id'] for r in samples if r['review_id']}
    records = inv.index([r for r in inv.read(audited) if r['platform'] == 'tiki' and r['review_id'] in wanted], 'review_id')
    inputs = []
    for row in samples:
        if row['dataset'] == 'regression':
            orig = records[row['review_id']]
            if orig['comment_text_raw'] != row['text']:
                raise ValueError(row['sample_id'])
            rec = {k: orig[k] for k in ('comment_text_clean', 'comment_text_segmented', 'is_spam',
                                       'is_valid_for_text_analysis', 'spam_reason', 'low_information')}
        else:
            rec = pipeline.process_single_text(row['text'])
            rec['is_valid_for_text_analysis'] = not rec['is_spam'] and not rec['low_information']
        inputs.append(dict(comment_text_raw=row['text'], **rec))
    return pd.DataFrame(inputs), records


def capture():
    samples = inv.read(SAMPLES)
    model_paths, bundle = active_paths()
    absa = load_active_absa()
    if not absa:
        raise ValueError('ABSA unavailable')
    frame, records = model_frame(samples)
    predicted = apply_absa_model(apply_sentiment_model(frame, model_paths), absa)
    fields = ['sentiment_predicted', 'sentiment_status', 'absa_prediction_status',
              *[f'pred_{a}_sentiment' for a in ASPECTS]]
    results, changed = [], []
    for sample, row in zip(samples, predicted.to_dict('records'), strict=True):
        previous = records.get(sample['review_id'])
        if previous and any(row[k] != previous[k] for k in fields):
            changed.append(sample['sample_id'])
        results.append(dict(sample_id=sample['sample_id'], text_sha256=hashlib.sha256(sample['text'].encode()).hexdigest(),
                            **{k: row[k] for k in ['comment_text_clean', 'comment_text_segmented', *fields]}))
    test = pd.DataFrame(inv.read(inv.queue.ACTIVE_SHARED_DIR / 'test_data.csv'))
    scored = test.loc[test.annotation_status.eq('labelled')]
    truth = scored.sentiment_manual.map(LABEL_MAP)
    guesses = apply_sentiment_model(scored[['text', 'text_model']], model_paths).sentiment_predicted
    if truth.isna().any():
        raise ValueError('Unknown holdout label')
    direct = joblib.load(model_paths['model']).predict(scored.text_model)
    historical = json.loads((inv.queue.ACTIVE_SHARED_DIR / 'test_report.json').read_text('utf8'))
    direct_metrics = dict(correct=int(truth.eq(direct).sum()), accuracy=accuracy_score(truth, direct),
                          macro_f1=f1_score(truth, direct, labels=list(LABELS), average='macro'),
                          differs_from_runtime=scored.loc[guesses.ne(direct), 'review_id'].tolist())
    if any(abs(historical[key] - direct_metrics[key]) > 1e-10 for key in ('accuracy', 'macro_f1')):
        raise ValueError('Direct predictions do not reproduce the saved holdout report')
    info = dict(bundle_id=bundle, sentiment_sha256=inv.queue.sha256(model_paths['model']),
                direct=direct_metrics,
                absa_run_id=absa['run_id'], changed_from_audit=changed, reserved=len(test),
                scored=len(scored), correct=int(truth.eq(guesses).sum()), accuracy=accuracy_score(truth, guesses),
                macro_f1=f1_score(truth, guesses, labels=list(LABELS), average='macro'),
                f1=dict(zip(LABELS, f1_score(truth, guesses, labels=list(LABELS), average=None))))
    data = inv.csv_bytes(results)
    info['predictions_sha256'] = hashlib.sha256(data).hexdigest()
    return data, info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        data, info = capture()
    print(json.dumps(info, indent=2))
    for name, content in [('baseline.csv', data), ('runtime.json', (json.dumps(info, indent=2) + chr(10)).encode())]:
        dest = OUT / name
        if args.check or dest.exists():
            if dest.read_bytes() != content:
                raise SystemExit(f'Baseline differs: {dest}')
        else:
            with dest.open('xb') as stream:
                stream.write(content)


if __name__ == '__main__':
    main()
