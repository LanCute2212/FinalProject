"""Inventory for P1 tasks 1–2. Reads fixed files only, never runs a model."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path

if __package__:
    from . import build_priority1_adjudication_queue as queue
else:
    import build_priority1_adjudication_queue as queue

AUDIT = queue.AUDIT_DIR
PILOT = queue.OUTPUT_DIR
PLAN = AUDIT / 'priority-1-regression'
SOURCE = PLAN / 'source'
GROUPS = {
    'negation': 'Phủ định', 'sarcasm': 'Mỉa mai, châm biếm',
    'humor': 'Nói đùa, nói quá', 'context': 'Phụ thuộc ngữ cảnh',
    'multi_clause': 'Nhiều vế', 'mixed': 'Trái chiều',
    'target': 'Đối tượng đánh giá', 'extra_aspect': 'Thừa hoặc nhầm khía cạnh',
    'spam_offtopic': 'Spam, lạc đề', 'incomplete': 'Thiếu nghĩa',
    'typo': 'Lỗi gõ, teencode', 'user_review': 'Cần người xem xét',
}
ERRORS = ['Cảm xúc toàn bình luận', 'Thiếu khía cạnh', 'Thừa / nhầm khía cạnh',
          'Cảm xúc khía cạnh', 'Lọc / không đủ nội dung']
ISSUE, PENDING = 'Đề xuất có lỗi', 'Cần phân xử'


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def index(rows, key):
    result = {r[key]: r for r in rows}
    if '' in result or len(result) != len(rows):
        raise ValueError(f'Trùng hoặc thiếu {key}')
    return result


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode('utf-8-sig')


def flags_for(tags, audit, pilot):
    flags = set(filter(None, tags.split('|')))
    if flags - (GROUPS.keys() - {'mixed', 'extra_aspect'}):
        raise ValueError(f'Cờ không hợp lệ: {tags}')
    # Pilot decisions take precedence over earlier Overall proposals.
    mixed = (pilot['final_status'] == 'completed' and pilot['final_overall'] == 'mixed'
             if pilot else audit['proposed_overall_vn'] == 'Hỗn hợp')
    if mixed:
        flags.add('mixed')
    if ERRORS[2] in audit['errors_vn'].split('; '):
        flags.add('extra_aspect')
    if pilot and pilot['final_status'] == 'needs_review':
        flags.add('user_review')
    return [g for g in GROUPS if g in flags]


def exposure(row, text, splits):
    platform = row['source_platform'].strip().casefold()
    ids = row['source_review_ids'].split(' | ')
    overlaps = set()
    for split, keys in splits.items():
        checks = {
            'review_id': any((platform, rid) in keys['review_keys'] for rid in ids),
            'text': queue.normalize_text(text) in keys['texts'],
            'product': (platform, row['source_product_id']) in keys['product_keys'],
        }
        for field, hit in checks.items():
            if row[f'overlaps_{split}_{field}'] != str(hit):
                raise ValueError(f'Sai cờ giao dữ liệu {row["case_uid"]} {split} {field}')
            if hit:
                overlaps.add((split, field))
    return overlaps


def inventory():
    manifest = json.loads((PILOT / 'manifest.json').read_text('utf-8-sig'))
    master = PILOT / 'batch_001_adjudicated.csv'
    crosswalk = PILOT / queue.CROSSWALK_NAME
    hashes = {queue.SOURCE: manifest['source_sha256'],
              crosswalk: manifest['output_sha256'][crosswalk.name],
              master: json.loads((PILOT / 'batch_001_adjudicated_check.json').read_text('utf-8-sig'))['master_sha256']}
    splits = queue.load_split_keys()
    for name, keys in splits.items():
        expected = manifest['active_split_sha256'][name]
        hashes[keys['path']] = expected
        hashes[queue.ROOT / 'data/processed' / keys['path'].name] = expected
    for path, expected in hashes.items():
        if queue.sha256(path) != expected:
            raise ValueError(f'Nguồn đã thay đổi: {path}')
    audit = index(read(queue.SOURCE), 'uid')
    cases = index(read(crosswalk), 'case_uid')
    pilot = index(read(master), 'case_uid')
    tags = index(read(SOURCE / 'phenomena.csv'), 'audit_uid')
    selected = index(read(SOURCE / 'regression_selection.csv') +
                     read(SOURCE / 'regression_additions.csv'), 'case_uid')
    pairs = read(SOURCE / 'challenge_pairs.csv')
    index(pairs, 'pair_id')
    all_texts = AUDIT / 'semantic_review_all_8684.csv'
    seen = {queue.normalize_text(r['text']) for r in read(all_texts)}
    for keys in splits.values():
        seen.update(keys['texts'])
    for pair in pairs:
        if (pair['focus_group'] not in GROUPS or not all(pair.values()) or
                pair['relation'] not in {'contrast', 'scope', 'invariance', 'clarify'}):
            raise ValueError(pair['pair_id'])
        for key in ('text_a', 'text_b'):
            text = queue.normalize_text(pair[key])
            if not text or text in seen:
                raise ValueError(f'Câu đối chứng rỗng hoặc trùng: {pair["pair_id"]}')
            seen.add(text)
    if not pilot.keys() <= cases.keys():
        raise ValueError('Pilot ngoài hàng đợi')
    excluded = Counter()
    pool = []
    chosen_texts = set()
    for cid, x in cases.items():
        uid = x['audit_uid']
        a = audit[uid]
        overlap = exposure(x, a['text'], splits)
        if any(field != 'product' for _, field in overlap):
            excluded['id' if any(field == 'review_id' for _, field in overlap) else 'text_only'] += 1
            continue
        if a['verdict_vn'] not in {ISSUE, PENDING}:
            raise ValueError(uid)
        p = pilot.get(cid)
        flags = flags_for(tags[uid]['review_flags'], a, p)
        pick = selected.get(cid)
        if pick:
            norm = queue.normalize_text(a['text'])
            if (pick['audit_uid'] != uid or pick['focus_group'] not in flags or
                    norm in chosen_texts or not pick['probe_vi'].strip()):
                raise ValueError(f'Kiểm tra lại lựa chọn {cid}')
            chosen_texts.add(norm)
        pool.append(dict(case_uid=cid, audit_uid=uid, review_ids=x['source_review_ids'],
                         source_rows=int(x['source_row_count']), product_id=x['source_product_id'],
                         product_overlap='+'.join(sorted(s for s, _ in overlap)) or 'none',
                         verdict=a['verdict_vn'], audit_errors=a['errors_vn'],
                         groups='|'.join(flags), pilot_status=p['final_status'] if p else '',
                         focus_group=pick['focus_group'] if pick else ''))
    if len(chosen_texts) != len(selected) or {r['audit_uid'] for r in pool} != tags.keys():
        raise ValueError('Sai phạm vi tệp chọn mẫu hoặc tệp cờ')
    paths = [*hashes, all_texts, *sorted(SOURCE.glob('*.csv'))]
    meta = dict(source_sha256={p.relative_to(queue.ROOT).as_posix(): queue.sha256(p) for p in paths},
                queue_cases=len(cases), excluded=dict(excluded), eligible_cases=len(pool),
                review_rows=sum(r['source_rows'] for r in pool), unique_raw=len(tags),
                normalized=len({queue.normalize_text(audit[u]['text']) for u in tags}),
                products=len({r['product_id'] for r in pool}),
                product_overlap=Counter(r['product_overlap'] for r in pool),
                audit_verdicts=Counter(r['verdict'] for r in pool),
                no_group=sum(not r['groups'] for r in pool),
                regression_cases=len(selected), challenge_pairs=len(pairs),
                relations=Counter(r['relation'] for r in pairs))
    return pool, audit, selected, pairs, meta


def summarize(pool, pairs):
    metrics = []
    for group, name in GROUPS.items():
        matching = [r for r in pool if group in r['groups'].split('|')]
        metrics.append(dict(group=group, name=name, cases=len(matching),
                            audit_uids=len({r['audit_uid'] for r in matching}),
                            review_rows=sum(r['source_rows'] for r in matching),
                            proposed_issue=sum(r['verdict'] == ISSUE for r in matching),
                            pending=sum(r['verdict'] == PENDING for r in matching),
                            distinct_product_cases=sum(r['product_overlap'] == 'none' for r in matching),
                            regression_focus=sum(r['focus_group'] == group for r in pool),
                            challenge_pairs=sum(r['focus_group'] == group for r in pairs)))
    return metrics


def error_counts(pool, audit):
    results = []
    for flag in ERRORS:
        raw = [r for r in audit.values() if flag in r['errors_vn'].split('; ')]
        kept = [r for r in pool if flag in r['audit_errors'].split('; ')]
        results.append(dict(error=flag, proposed_raw=sum(r['verdict_vn'] == ISSUE for r in raw),
                            pending_raw=sum(r['verdict_vn'] == PENDING for r in raw),
                            proposed_cases=sum(r['verdict'] == ISSUE for r in kept),
                            pending_cases=sum(r['verdict'] == PENDING for r in kept)))
    return results


def build():
    pool, audit, selected, pairs, meta = inventory()
    metrics = summarize(pool, pairs)
    # Attribute only co-occurrence. Audit flags do not establish causation.
    cross = []
    for group, name in GROUPS.items():
        proposed = [r for r in pool if r['verdict'] == ISSUE and group in r['groups'].split('|')]
        counts = Counter(flag for r in proposed for flag in r['audit_errors'].split('; '))
        cross.append(dict(group=group, name=name, proposed_cases=len(proposed),
                          **{flag: counts[flag] for flag in ERRORS}))
    files = {'group_counts.csv': csv_bytes(metrics), 'case_inventory.csv': csv_bytes(pool),
             'group_error_counts.csv': csv_bytes(cross),
             'audit_errors.csv': csv_bytes(error_counts(pool, audit))}
    lookup = index(read(PILOT / queue.CROSSWALK_NAME), 'case_uid')
    details = [dict(**r, text=audit[r['audit_uid']]['text'],
                    product=lookup[r['case_uid']]['source_product_name'],
                    probe=selected.get(r['case_uid'], {}).get('probe_vi', '')) for r in pool]
    payload = json.dumps([metrics, details, pairs], ensure_ascii=False).replace('<', r'\u003c')
    template = Path(__file__).with_name('priority1_inventory.html').read_text('utf-8')
    files['index.html'] = template.replace('<!--DATA-->', payload).encode('utf-8')
    meta['outputs'] = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    files['inventory.json'] = (json.dumps(meta, indent=2, ensure_ascii=False) + chr(10)).encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Compare without writing')
    args = parser.parse_args()
    files = build()
    for name, data in files.items():
        path = PLAN / name
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                raise SystemExit(f'Không khớp: {path}')
        else:
            path.write_bytes(data)
    print('OK', ', '.join(files))


if __name__ == '__main__':
    main()
