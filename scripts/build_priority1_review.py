"""Render a read-only, offline view of the reviewed P1 diagnostics and fixed baseline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import evaluate_priority1 as ev


def build():
    samples = ev.load_samples()
    meta = json.loads((ev.OUT / 'evaluation.json').read_text('utf8'))
    if meta['sources']['review_decision.json'] != ev.criteria.sha(ev.DECISION):
        raise ValueError('Review decision differs')
    for name in ('outcomes.csv', 'criteria.json'):
        if meta['outputs'][name] != ev.criteria.sha(ev.OUT / name):
            raise ValueError(name)
    outcomes = ev.inv.index(ev.inv.read(ev.OUT / 'outcomes.csv'), 'sample_id')
    if samples.keys() != outcomes.keys():
        raise ValueError('Outcomes differ')
    data = [dict(**row, result=outcomes[key]) for key, row in samples.items()]
    checks = json.loads((ev.OUT / 'criteria.json').read_text('utf8'))
    payload = json.dumps([ev.inv.GROUPS, data, checks['combined']], ensure_ascii=False).replace('<', r'\u003c')
    template = Path(__file__).with_name('priority1_review.html').read_text('utf8')
    return template.replace('<!--DATA-->', payload).encode('utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    file = ev.OUT / 'review.html'
    html = build()
    if args.check:
        if file.read_bytes() != html:
            raise SystemExit('Review page differs')
    else:
        file.write_bytes(html)
    print('OK', file.name)
