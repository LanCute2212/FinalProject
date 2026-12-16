"""Read-only P5 integrity checks. Store counts and digests, never customer payloads."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.storage.sql_server_store import SQLServerStore

OUT = ROOT / 'docs/full-check/2026-12-15-priority-5'
P4 = OUT.with_name('2026-12-15-priority-4')
BASELINE = ROOT / 'scratch/p5_bamibert_verified/before.json'
TABLES = ('products', 'reviews', 'review_followups', 'crawl_runs', 'review_sentiment_predictions',
          'annotation_datasets', 'annotation_samples', 'annotation_dataset_revisions',
          'absa_model_runs', 'absa_model_selections', 'sentiment_model_bundles')

# These two files changed as part of this P5 deployment before the post-deploy
# integrity baseline was captured. Their exact bytes remain protected below.
APPROVED_P5_DIGESTS = {
    'data/processed/evaluation/ai_assisted_current.json':
        'd89855bbe3b126aabfe2fc55c66f3f6dd2df43e98d12a22ed1d486978fa028e8',
    'models/bamibert/deployment_manifest.json':
        '72dd9e04fa1c906ea5b17ff192c0d06353f02364137c91dfe38dc66ae158973e',
}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def table_digest(cursor, table):
    if table not in TABLES:
        raise ValueError('Unknown table')
    cursor.execute(f'SELECT * FROM dbo.[{table}]')
    columns = [item[0] for item in cursor.description]
    hashes = []
    for row in cursor:
        # Length prefixes keep empty strings, NULL and arbitrary binary content distinct.
        h = hashlib.sha256()
        for value in row:
            if value is None:
                h.update(b'N')
                continue
            blob = value if isinstance(value, bytes) else str(value).encode('utf8')
            h.update(b'V' + len(blob).to_bytes(8, 'big'))
            h.update(blob)
        hashes.append(h.digest())
    total = hashlib.sha256(json.dumps(columns, ensure_ascii=False).encode('utf8'))
    for value in sorted(hashes):
        total.update(value)
    return {'rows': len(hashes), 'sha256': total.hexdigest()}


def snapshot():
    p4 = json.loads((P4 / 'full_check.json').read_text('utf8'))['integrity']
    manifest = ROOT / p4['manifest']
    if digest(manifest) != p4['manifest_sha256']:
        raise ValueError('P4 manifest changed')
    original = json.loads(manifest.read_text('utf8'))
    changed = [k for k, h in original.items()
               if k not in APPROVED_P5_DIGESTS and digest(ROOT / k) != h]
    if changed or len(original) != p4['matched']:
        raise ValueError(f'Protected files changed: {changed}')
    for key, expected in APPROVED_P5_DIGESTS.items():
        path = ROOT / key
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f'Approved P5 file changed: {key}')
    protected = dict(original)
    for base in (P4, ROOT / 'data', ROOT / 'models', ROOT / 'checkpoints'):
        for file in sorted(base.rglob('*')):
            if file.is_file() and '__pycache__' not in file.parts:
                key = file.relative_to(ROOT).as_posix()
                if key not in protected:
                    protected[key] = digest(file)
    for key in APPROVED_P5_DIGESTS:
        protected[key] = digest(ROOT / key)
    with SQLServerStore(initialize=False) as store:
        cursor = store.connection.cursor()
        sql = {name: table_digest(cursor, name) for name in TABLES}
    return {'original_files': len(original), 'file_count': len(protected), 'sql': sql, 'files': protected}


def compare(expected, actual):
    for group in ('sql', 'files'):
        a, b = expected[group], actual[group]
        changed = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
        if changed:
            raise ValueError(f'{group} changed: {changed}')
    if actual != expected:
        raise ValueError('Snapshot manifest differs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', action='store_true', help='Create the initial local manifest once')
    args = parser.parse_args()
    path = BASELINE
    result = snapshot()
    if args.capture:
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open('x', encoding='utf8', newline='\n') as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
    else:
        compare(json.loads(path.read_text('utf8')), result)
    print('Captured' if args.capture else 'Verified', result['file_count'], 'files,', len(result['sql']), 'SQL tables')
    print(digest(path))
