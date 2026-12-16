"""Lightweight readers and presentation helpers for a frozen P3 comparison."""
from __future__ import annotations

import csv
import hashlib
from html import escape
import io
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / 'docs/full-check/2026-12-15-priority-3/results'
NAMES = {'A': 'A · Hiện tại', 'B': 'B · Hiện tại + ngữ cảnh', 'C': 'C · BamiBERT',
         'C_context': 'C+ · BamiBERT + ngữ cảnh'}
SHORT = {'A': 'A', 'B': 'B', 'C': 'C', 'C_context': 'C+'}
DATASETS = {'test': 'Test', 'hard': 'Câu khó', 'regression': 'Câu thật', 'challenge': 'Đối chứng'}
LABELS = {'positive': 'Tích cực', 'negative': 'Tiêu cực', 'mixed': 'Hỗn hợp', 'needs_review': 'Cần đọc',
          'predicted': 'Đã dự đoán', 'excluded': 'Loại', 'not_eligible': 'Bỏ qua', '': '—'}
ASPECTS = {'quality': 'Chất lượng', 'price': 'Giá cả', 'design': 'Thiết kế', 'durability': 'Độ bền',
           'packaging': 'Đóng gói', 'delivery': 'Giao hàng', 'service': 'Dịch vụ'}
REASONS = {'explicit_predicate': 'Lời khen hoặc chê trực tiếp', 'scoped_negation': 'Phủ định trong cùng vế',
           'explicit_arrival': 'Nhận xét về lúc giao hàng', 'non_evaluative_clause': 'Vế không có ý kiến',
           'negated_expression': 'Cụm từ phủ định', 'untried_or_hypothetical': 'Giả định hoặc chưa dùng',
           'early_arrival_or_hyperbole': 'Giao sớm hoặc nói quá về tốc độ',
           'promise_contradicted_by_delay': 'Lời khen trái với thời gian chờ', 'delayed_arrival': 'Giao trễ',
           'change_after_use': 'Thay đổi sau khi dùng', 'question': 'Câu hỏi',
           'other_target_or_reported_claim': 'Đối tượng khác hoặc lời thuật lại', 'symptom_relief': 'Giảm triệu chứng'}


def read_reports(folder=RESULTS):
    manifest = json.loads((folder / 'manifest.json').read_bytes())
    def checked(name):
        data = (folder / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != manifest[name]:
            raise ValueError('Tệp đã thay đổi ' + name)
        return data
    report = json.loads(checked('summary.json'))
    rows = json.loads(checked('details.json'))
    if (len(rows) != 501 or len({r['id'] for r in rows}) != 501 or set(report['variants']) != set(NAMES)
            or report['aspects'] != list(ASPECTS) or report['observed_rows'] != len(rows)):
        raise ValueError('Bộ kết quả P3 chưa đủ hoặc sai phiên bản.')
    return report, rows, checked('comparison_501.csv')


def pct(score):
    return '—' if score is None else f'{score:.2%}'.replace('.', ',')


def html_table(headers, rows):
    def cell(tag, text):
        return f'<{tag}>{escape(str(text))}</{tag}>'
    header = ''.join(cell('th', text) for text in headers)
    body = ''.join('<tr>' + ''.join(cell('td', x) for x in row) + '</tr>' for row in rows)
    return ('<div class="p3table"><table><thead><tr>' + header + '</tr></thead><tbody>'
            + body + '</tbody></table></div>')


def overall(row, name=None):
    if name is None:
        if row['dataset'] == 'test' and not row['overall']:
            return 'Không chấm'
        return LABELS[row['overall'] or row['status']]
    return LABELS[row['models'][name]['overall'] or row['route']]


def match(r, mode, name):
    m = r['models']
    result = m[name]
    if mode == 'Sai Overall':
        return result['overall_ok'] is False
    if mode == 'Sai ABSA':
        return any(r['aspects'].get(a) != result['aspects'].get(a) for a in r['known'])
    if mode == 'Sai ít nhất một phần':
        return result['full_ok'] is False or result['overall_ok'] is False or match(r, 'Sai ABSA', name)
    if mode == 'Đúng toàn bộ':
        return result['full_ok'] is True
    if mode == 'C và C+ khác Overall':
        return m['C']['overall'] != m['C_context']['overall']
    if mode == 'C+ sửa đúng Overall':
        return m['C']['overall_ok'] is False and m['C_context']['overall_ok'] is True
    if mode == 'C+ làm sai Overall':
        return m['C']['overall_ok'] is True and m['C_context']['overall_ok'] is False
    if mode == 'Cần người đọc':
        return r['route'] == 'needs_review'
    if mode == 'Bị loại':
        return r['route'] in ('excluded', 'not_eligible')
    if mode == 'Không chấm Overall':
        return not r['overall']
    if mode == 'Ví dụ giao hàng':
        return r['source'] == 'user_example'
    return mode == 'Tất cả kết quả'


def feedback_csv(entries):
    def safe(x):
        if x.lstrip().startswith(('=', '+', '-', '@')) or x.startswith(('\n', '\r', '\t')):
            return "'" + x
        return x
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=['id', 'text', 'preferred', 'note', *NAMES])
    writer.writeheader()
    for entry in entries:
        writer.writerow({k: safe(v) for k, v in entry.items()})
    return out.getvalue().encode('utf-8-sig')
