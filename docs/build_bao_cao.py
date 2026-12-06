r"""Ghép báo cáo Markdown và kiểm tra cấu trúc; không chạy pipeline dự án.

Chạy từ thư mục dự án: .\.venv\Scripts\python.exe docs/build_bao_cao.py
Matplotlib chỉ dùng để dựng lại hình từ ma trận có sẵn trong bản nguồn.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


DOCS = Path(__file__).resolve().parent
PARTS = DOCS / "bao_cao_parts"
ASSETS = DOCS / "bao_cao_assets"
SOURCE = DOCS / "bao_cao_nguon" / "BAO_CAO_NHOM_GOC_20261127.md"
OUTPUT = DOCS / "BAO_CAO_DO_AN_CUSTOMER_VOICE_ANALYTICS.md"
PART_NAMES = [
    "00_phan_dau.md", "01_chuong_I.md", "02_chuong_II.md",
    "03_chuong_III.md", "04_chuong_IV.md",
    "05_ket_luan_tai_lieu_phu_luc.md",
]


def visible_lines(text: str):
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            yield number, line


def anchor(text: str) -> str:
    # GitHub-compatible anchors retain Vietnamese letters and strip punctuation.
    return re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")


def draw_confusion_matrix():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    matrix = np.array([[13, 4, 5], [5, 8, 9], [9, 29, 184]])
    assert matrix.sum() == 266
    labels = ["Tiêu cực", "Trung tính", "Tích cực"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
    fig, ax = plt.subplots(figsize=(8.4, 6.8))
    img = ax.imshow(matrix, cmap="Blues", vmin=0)
    ax.set_xticks(range(3), labels)
    ax.set_yticks(range(3), labels)
    ax.set_xlabel("Lớp dự đoán", labelpad=12)
    ax.set_ylabel("Lớp thực", labelpad=12)
    ax.set_title("Ma trận nhầm lẫn cộng dồn của nested CV", pad=18)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, str(matrix[i, j]), ha="center", va="center",
                    color="white" if matrix[i, j] > matrix.max() / 2 else "#172033",
                    fontsize=17, fontweight="bold")
    fig.colorbar(img, ax=ax, shrink=0.8, label="Số mẫu")
    fig.text(0.5, 0.035,
             "Nguồn: bản nhóm, snapshot 27/11/2026; tổng 266 mẫu.\n"
             "Hàng: nhãn thật; cột: dự đoán. Không phải tập test độc lập.",
             ha="center", fontsize=10)
    fig.subplots_adjust(left=0.16, right=0.92, top=0.88, bottom=0.20)
    for extension in ("svg", "png"):
        fig.savefig(ASSETS / f"confusion_matrix.{extension}", dpi=220,
                    metadata={"Title": "Confusion matrix from original group report"})
    plt.close(fig)


def check_source_numbers(result_text: str, final_text: str) -> int:
    source_text = SOURCE.read_text(encoding="utf-8")
    rows = [line for line in result_text.splitlines() if line.startswith("|")]
    checked = 0
    for line in source_text.splitlines():
        if line.startswith("|") and (" ± " in line or line.startswith("| Số review |")):
            numbers = re.findall(r"\d+[,.]\d+|\b\d+\b", line)
            if line.startswith("| Số review |"):
                for rating, count in enumerate(numbers, 1):
                    if not any(re.findall(r"\d+[,.]\d+|\b\d+\b", row) == [str(rating), count] for row in rows):
                        raise ValueError(f"Rating count changed: rating={rating}, count={count}")
                checked += 1
                continue
            if not any(re.findall(r"\d+[,.]\d+|\b\d+\b", row) == numbers for row in rows):
                raise ValueError(f"Original numeric table row missing: {line}")
            checked += 1
    for fragment in (
        "20.644", "9.279", "10.645", "727", "266", "0,771 ± 0,041",
        "0,534 ± 0,074", "10.018", "692", "11.264", "739", "8.542", "56 test",
    ):
        if fragment not in source_text or fragment not in final_text:
            raise ValueError(f"Core source value missing: {fragment}")
    return checked


def main():
    ASSETS.mkdir(exist_ok=True)
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    texts = [(name, (PARTS / name).read_text(encoding="utf-8")) for name in PART_NAMES]
    body = "\n\n".join(text.strip() for _, text in texts) + "\n"
    headings = []
    figures = []
    tables = []
    for _, line in visible_lines(body):
        heading = re.match(r"^(#{1,3}) (.+)$", line)
        if heading:
            level, title = len(heading[1]), heading[2]
            if title.startswith(("CHƯƠNG", "PHẦN MỞ ĐẦU", "PHÂN CHIA", "KẾT LUẬN", "TÀI LIỆU", "PHỤ LỤC")) or level > 1:
                headings.append((level, title))
        caption = re.match(r"^\*\*(Hình|Bảng) ([A-ZĐ\d]+\.\d+)\. (.+?)\*\*$", line)
        if caption:
            (figures if caption[1] == "Hình" else tables).append((caption[2], caption[3]))
    toc = "\n".join(f'{"  " * (level - 1)}- [{title}](#{anchor(title)})' for level, title in headings)
    body = body.replace("<!-- AUTO_TOC -->", toc)
    body = body.replace("<!-- AUTO_FIGURES -->", "\n".join(f"- Hình {n}. {title}" for n, title in figures))
    body = body.replace("<!-- AUTO_TABLES -->", "\n".join(f"- Bảng {n}. {title}" for n, title in tables))

    draw_confusion_matrix()
    mermaid_blocks = re.findall(r"```mermaid\s*\n(.*?)```", body, flags=re.S)
    for i, block in enumerate(mermaid_blocks, 1):
        (ASSETS / f"diagram_{i:02d}.mmd").write_text(block, encoding="utf-8")

    errors = []
    for kind, entries in (("Hình", figures), ("Bảng", tables)):
        identifiers = [n for n, _ in entries]
        if len(identifiers) != len(set(identifiers)):
            errors.append(f"Duplicate {kind} caption identifier")
        chapters = sorted({n.split(".")[0] for n in identifiers})
        for chapter in chapters:
            actual = [int(n.split(".")[1]) for n in identifiers if n.startswith(chapter + ".")]
            if actual != list(range(1, len(actual) + 1)):
                errors.append(f"Non-consecutive {kind} {chapter}: {actual}")
    tags = re.findall(r"\\tag\{(2\.\d+)\}", body)
    if tags != [f"2.{i}" for i in range(1, len(tags) + 1)]:
        errors.append("Formula numbers are not consecutive")
    references = set(re.findall(r"(?m)^\[(\d+)\] ", body))
    cited = set(re.findall(r"(?<!^)\[(\d+)\]", body, flags=re.M))
    if cited - references:
        errors.append(f"Missing reference entries: {sorted(cited - references)}")
    for target in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", body):
        if not target.startswith(("https://", "http://")) and not (DOCS / target).exists():
            errors.append(f"Missing local image: {target}")
    if "<!-- AUTO_" in body or "\ufffd" in body:
        errors.append("Unresolved template or invalid Unicode")
    for name, text in texts:
        if text.count("```") % 2:
            errors.append(f"Unclosed code fence: {name}")
        for n, line in visible_lines(text):
            if re.match(r"^\*\*(Hình|Bảng) ", line) and not re.match(r"^\*\*(Hình|Bảng) [A-ZĐ\d]+\.\d+\. .+\*\*$", line):
                errors.append(f"Unexpected caption format: {name}:{n}")
    if errors:
        raise SystemExit("\n".join(errors))
    checked_rows = check_source_numbers(dict(texts)["04_chuong_IV.md"], body)
    OUTPUT.write_text(body, encoding="utf-8")
    manifest = {
        "compiled_on": "2026-12-06",
        "experimental_snapshot_date": "2026-11-27",
        "source_report": str(SOURCE.relative_to(DOCS)).replace("\\", "/"),
        "source_sha256": source_hash,
        "output_sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),
        "parts": [{"name": name, "whitespace_words": len(text.split())} for name, text in texts],
        "whitespace_words": len(body.split()),
        "tables": len(tables), "figures": len(figures),
        "mermaid_diagrams": len(mermaid_blocks), "numbered_equations": len(tags),
        "reference_entries": sorted(int(n) for n in references),
        "placeholder_figures": len(re.findall(r"\[HÌNH \d+\.\d+:", body)),
        "confusion_matrix": [[13, 4, 5], [5, 8, 9], [9, 29, 184]],
        "original_numeric_table_rows_checked": checked_rows,
        "checks": "passed: source numbers, captions, numbering, references, image targets, fences, Unicode",
        "page_count": None,
        "page_count_note": "Markdown has no fixed pages; 80–110 pages remains a Word layout target.",
    }
    (ASSETS / "report_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
