"""Create a self-contained read-only viewer from the verified P3 reports."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ui.priority3_report import ASPECTS, DATASETS, LABELS, NAMES, RESULTS, SHORT, html_table, pct, read_reports

OUT = RESULTS.parent / 'P3_501.html'


def render():
    report, rows, _ = read_reports()
    overview = []
    for key, measurement in report['variants'].items():
        line = [NAMES[key]]
        for scope in ('test', 'hard'):
            s = measurement[scope]
            line += [f"{s['correct']}/{s['scored']} · {pct(s['accuracy'])}", pct(s['macro_f1']), pct(s['absa']['f1'])]
        line += [str(measurement['hard']['full_ok'])+'/201']
        overview.append(line)
    table = html_table(['Phương án', 'Test · Overall', 'Macro-F1', 'ABSA F1', 'Khó · Overall', 'Macro-F1',
                        'ABSA F1', 'Đạt đủ câu khó'], overview)
    # Keep original text out of HTML markup. No scripts are built from review content.
    payload = dict(labels=LABELS, aspects=ASPECTS, names=SHORT, groups=report['groups'], sets=DATASETS,
                   rows=[{k:r[k] for k in ('id','text','dataset','group','pair_id','status','route','overall',
                                          'known','aspects','models','source','truncated')} for r in rows])
    data = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    template = Path(__file__).with_name('priority3_view.html').read_text('utf8')
    return template.replace('<!--SCORES-->', table).replace('<!--PAYLOAD-->', data).encode('utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify the existing offline report')
    args = parser.parse_args()
    body = render()
    if args.check or OUT.exists():
        if not OUT.is_file() or OUT.read_bytes() != body:
            raise SystemExit('Missing or different offline report. Keep prior results under a separate name.')
    else:
        with OUT.open('xb') as f:
            f.write(body)
    print('OK', OUT)


if __name__ == '__main__':
    main()
