"""Read the locked P1 snapshots and prepare a product-disjoint P3 experiment.

This module never queries SQL. The trainer reads only the existing training pool
and the frozen P1 intersection report. No test or diagnostic labels enter it.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.check_priority1_leakage import overlaps, similar
from scripts.evaluate_priority1 import OUT as P1, inv
from src.modeling.absa_data import ASPECTS, KEY_COLUMNS, load_absa_csv, validate_disjoint
from src.sentiment_schema import LABELS, LABEL_MAP

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/processed'
ABSA = DATA / 'absa/e2bcfe7a5ed80655cabde78fce0ecfe571fa316944479eb8448e69303cf3dcd8'
P2 = ROOT / 'docs/full-check/2026-12-15-priority-2'
P3 = ROOT / 'docs/full-check/2026-12-15-priority-3'
RUNS = ROOT / 'checkpoints/priority3'
LEAKAGE_SHA = 'fc7a8a2356545415dc1d229fe422a52bd6df90222c54a11e871e85b19cce9cda'
P2_SHA = 'b4f216f7a10167e3d9a18999f3ad112304afec6cee183b159fba50aa5bd88b66'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verified(path, digest):
    if sha(path) != digest:
        raise ValueError(f'Changed input: {path.name}')
    return path


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n').encode()


def leakage_report():
    return json.loads(verified(P1 / 'leakage.json', LEAKAGE_SHA).read_text('utf8'))


def load_source(*, test=False):
    """Require one-to-one alignment of the Overall and ABSA exports, including text."""
    src = leakage_report()['sources']
    split = 'test' if test else 'train'
    path = DATA / ('test_data.csv' if test else 'training_data.csv')
    records = inv.read(verified(path, src[split]))
    dataset = load_absa_csv(verified(ABSA / (split + '_data.csv'), src['absa_' + split]),
                            expected_rows=len(records))
    for record, key, raw, label in zip(records, dataset.keys, dataset.texts,
                                       dataset.frame.sentiment_manual, strict=True):
        if (tuple(record[k] for k in KEY_COLUMNS) != key or (record.get('comment_text_raw') or record['text']) != raw
                or record['sentiment_manual'] != label):
            raise ValueError('ABSA and Overall rows are out of sync')
        if not test and (record['eligible_for_training'] != 'True' or record['annotation_status'] != 'labelled'
                         or record['label'] != LABEL_MAP.get(label) or record['split'] not in ('train_pool', 'validation_pool')):
            raise ValueError('Training membership changed')
    return records, dataset


def targets(dataset):
    """0 is no opinion. -100 is unknown, never a negative training example."""
    overall = np.array([LABELS.index(LABEL_MAP[value]) for value in dataset.frame.sentiment_manual])
    aspect = np.where(dataset.presence_mask, 0, -100).astype(np.int64)
    for i, label in enumerate(LABELS, 1):
        aspect[dataset.sentiment_mask & (dataset.sentiment_y == label)] = i
    if not np.array_equal(aspect > 0, dataset.sentiment_mask):
        raise ValueError('Invalid aspect targets')
    return overall, aspect


def split_summary(dataset):
    y, a = targets(dataset)
    counts = {label: int((y == i).sum()) for i, label in enumerate(LABELS)}
    if min(counts.values()) == 0:
        raise ValueError('Missing Overall class')
    return dict(rows=len(y), products=len(set(dataset.products)), overall=counts,
                confirmed_pairs=int((a > 0).sum()), masked_cells=int((a == -100).sum()),
                pairs_by_aspect=dict(zip(ASPECTS, (a > 0).sum(axis=0).tolist(), strict=True)),
                key_order_sha256=hashlib.sha256(json_bytes(dataset.keys)).hexdigest())


def training_split():
    rows, dataset = load_source()
    report = leakage_report()
    if report['similar']['all_vs_train']:
        raise ValueError('New diagnostic overlaps')
    # The pre-existing test audit identifies train-side candidates without accessing test labels.
    test_neighbors = {pair[1] for pair in report['similar']['test_vs_train']}
    learning = [r for r in rows if r['split'] == 'train_pool']
    validation = [r for r in rows if r['split'] == 'validation_pool']
    if test_neighbors - {r['review_id'] for r in learning}:
        raise ValueError('A validation row would need to be removed')
    intersection = overlaps(validation, learning)
    if any(intersection.values()):
        raise ValueError('Overlap between the original pools')
    validation_neighbors = similar(validation, learning)
    removed = test_neighbors | {pair[1] for pair in validation_neighbors}
    clean = [r for r in learning if r['review_id'] not in removed]
    if similar(validation, clean):
        raise ValueError('Residual validation neighbors')
    fit = dataset.subset([r['split'] == 'train_pool' and r['review_id'] not in removed for r in rows])
    val = dataset.subset([r['split'] == 'validation_pool' for r in rows])
    separation = validate_disjoint(fit, val)
    if len(fit.keys) + len(val.keys) + len(removed) != len(rows):
        raise ValueError('Invalid split size')
    manifest = dict(sources={k: report['sources'][k] for k in ('train', 'absa_train')},
                    leakage_sha256=LEAKAGE_SHA, original_split=dict(Counter(r['split'] for r in rows)),
                    near_duplicate_rule=report['metric'], train_ids_skipped=sorted(removed),
                    near_validation_pairs=validation_neighbors, near_test_pairs=len(report['similar']['test_vs_train']),
                    exact_intersections=intersection, disjoint=separation, fit=split_summary(fit), validation=split_summary(val))
    return fit, val, manifest
