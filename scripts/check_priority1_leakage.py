"""Check split intersections and flag similar texts without fitting a sentiment model."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.evaluate_priority1 import OUT, PRED, load_samples, inv

DATA = ROOT / 'data/processed'
normalize = inv.queue.normalize_text


def texts(r):
    return {normalize(r.get(k, '')) for k in ('text', 'text_model', 'comment_text_raw', 'comment_text',
                                              'comment_text_segmented', 'comment_text_clean', 'canonical_text')} - {''}


def overlaps(left, right):
    known = set().union(*(texts(r) for r in right))
    ids = {(normalize(r['platform']), r['review_id']) for r in right if r['review_id']}
    products = {(normalize(r['platform']), r['product_id']) for r in right if r.get('product_id')}
    result = {'review': [], 'text': [], 'product_count': 0}
    for r in left:
        key = r.get('sample_id', r['review_id'])
        if r['review_id'] and (normalize(r['platform']), r['review_id']) in ids:
            result['review'].append(key)
        if texts(r) & known:
            result['text'].append(key)
        if r.get('product_id') and (normalize(r['platform']), r['product_id']) in products:
            result['product_count'] += 1
    return result


def similar(left, right, same=False):
    # Diagnostic retrieval only. Ignore known within-pair changes.
    strings = [normalize(r.get('comment_text_raw') or r['text']) for r in left + right]
    matrix = TfidfVectorizer(analyzer='char', ngram_range=(3, 5), lowercase=False).fit_transform(strings)
    similarities = (matrix[:len(left)] @ matrix[len(left):].T).tocoo()
    hits = []
    for i, j, score in zip(similarities.row, similarities.col, similarities.data):
        if score < 0.85 or (same and i >= j):
            continue
        a, b = left[i], right[j]
        if a.get('pair_id') and a['pair_id'] == b.get('pair_id'):
            continue
        hits.append([a.get('sample_id', a['review_id']), b.get('sample_id', b['review_id']), round(float(score), 5)])
    return sorted(hits)


def report():
    samples = load_samples()
    predictions = inv.index(inv.read(PRED), 'sample_id')
    cases = inv.index(inv.read(inv.PLAN / 'case_inventory.csv'), 'case_uid')
    for key, row in samples.items():
        row.update(platform='tiki' if row['review_id'] else '',
                   product_id=cases.get(row['case_uid'], {}).get('product_id', ''),
                   comment_text_segmented=predictions[key]['comment_text_segmented'],
                   comment_text_clean=predictions[key]['comment_text_clean'])
    absa_dir = DATA / 'absa/e2bcfe7a5ed80655cabde78fce0ecfe571fa316944479eb8448e69303cf3dcd8'
    files = {'train': DATA / 'training_data.csv', 'test': DATA / 'test_data.csv',
             'reference': DATA / 'manual_labels_test.csv', 'absa_train': absa_dir / 'train_data.csv',
             'absa_test': absa_dir / 'test_data.csv'}
    splits = {name: inv.read(path) for name, path in files.items()}
    splits.update({d: [r for r in samples.values() if r['dataset'] == d] for d in ('regression', 'challenge')})
    checks = [('test', 'train'), ('absa_test', 'absa_train'), ('challenge', 'regression')]
    checks.extend((d, s) for d in ('regression', 'challenge') for s in files)
    intersections = {}
    for a, b in checks:
        hit = overlaps(splits[a], splits[b])
        intersections[a + '_vs_' + b] = hit
        if b != 'reference' and (hit['review'] or hit['text'] or (a.endswith('test') and hit['product_count'])):
            raise ValueError((a, b, hit))
    values = list(samples.values())
    near = {'all_vs_train': similar(values, splits['train']), 'all_vs_test': similar(values, splits['test']),
            'within_diagnostics': similar(values, values, True), 'test_vs_train': similar(splits['test'], splits['train'])}
    return dict(sources={s: inv.queue.sha256(f) for s, f in files.items()}, overlaps=intersections,
                metric='char 3-5 gram TF-IDF cosine >= 0.85 on normalized raw, paired variants omitted', similar=near)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path = OUT / 'leakage.json'
    data = report()
    if path.exists() or args.check:
        if json.loads(path.read_text('utf8')) != data:
            raise SystemExit('Leakage report differs')
    else:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
    print({k: len(v) for k, v in data['similar'].items()})
