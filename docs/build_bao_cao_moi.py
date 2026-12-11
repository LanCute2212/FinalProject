"""Assemble report chapters and keep table/figure captions consistent."""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PARTS = HERE / 'bao_cao_moi_parts'
DEST = HERE / 'BAO_CAO_DO_AN_CUSTOMER_VOICE_ANALYTICS_MOI.md'


def prepare(name, source):
    lines = source.splitlines()
    chapter = {'00': '0', '01': '1', '02': '2', '03': '3', '04': '4'}.get(name[:2])
    counters = {}
    tables = []
    heading = ''
    annex = None
    for index, line in enumerate(lines):
        if line.startswith('#'):
            heading = line.lstrip('# ').strip()
            match = re.match(r'PHỤ LỤC ([A-Z])\.', heading)
            if match:
                annex = match[1]
        if line.startswith('|') and (not index or not lines[index-1].startswith('|')):
            prefix = chapter or annex or 'A'
            counters[prefix] = counters.get(prefix, 0) + 1
            number = f'{prefix}.{counters[prefix]}'
            previous = index - 1
            while previous >= 0 and not lines[previous].strip():
                previous -= 1
            old = re.match(r'^\*\*Bảng ([0-9A-Z]+\.\d+)\.\s*(?:\*\*)?\s*(.*?)\*?\*?$', lines[previous]) if previous >= 0 else None
            title = re.sub(r'^\d+(?:\.\d+)*\.\s*', '', heading).rstrip('.')
            if old:
                title = old[2].replace('**', '').strip().rstrip('.')
            tables.append((index, previous if old else None, old[1] if old else None, number, title))
    mapping = {old: new for _, _, old, new, _ in tables if old}
    source = re.sub(r'Bảng ([0-9A-Z]+\.\d+)', lambda m: 'Bảng ' + mapping.get(m[1], m[1]), source)
    lines = source.splitlines()
    for index, previous, old, number, title in reversed(tables):
        caption = f'**Bảng {number}.** {title}.'
        lead = f'Bảng {number} trình bày {title[0].lower() + title[1:]}.'
        if previous is not None:
            lines[previous:previous+1] = [lead, '', caption]
        else:
            lines[index:index] = [lead, '', caption, '']
    source = '\n'.join(lines)
    # Each figure is referenced in prose before its diagram.
    source = re.sub(
        r'(```mermaid\s*\n.*?```\s*\n\n)(\*\*Hình (\d+\.\d+)\.[^\n]+)',
        lambda m: f'Hình {m[3]} minh họa các thành phần và luồng tương tác tương ứng.\n\n' + m[1] + m[2],
        source, flags=re.S,
    )
    # Pandoc writes native Word equations using its dollar-math syntax.
    source = re.sub(r'\\\[\s*\n(.*?)\n\\\]', lambda m: '$$\n' + m[1] + '\n$$', source, flags=re.S)
    source = re.sub(r'\\\((.*?)\\\)', lambda m: '$' + m[1] + '$', source, flags=re.S)
    return source


def main():
    sections = [prepare(p.name, p.read_text(encoding='utf-8')) for p in sorted(PARTS.glob('*.md'))]
    report = '\n\n'.join(sections)
    figures, tables = [], []
    for line in report.splitlines():
        if line.startswith('**Hình '):
            figures.append('- ' + line.replace('**', ''))
        elif re.match(r'^\*\*Bảng [0-9A-Z]+\.\d+\.', line):
            tables.append('- ' + line.replace('**', ''))
    report = report.replace('<!-- AUTO_FIGURES -->', '\n'.join(figures))
    report = report.replace('<!-- AUTO_TABLES -->', '\n'.join(tables))
    assert not any(ord(c) < 32 and c not in '\n\r\t' for c in report)
    DEST.write_text(report, encoding='utf-8')
    print(f'Words: {len(report.split())}; figures: {len(figures)}; tables: {len(tables)}')


if __name__ == '__main__':
    main()
