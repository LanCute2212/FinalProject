"""Create a Word copy of the current Markdown report without changing its source."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import pypandoc
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "BAO_CAO_DO_AN_CUSTOMER_VOICE_ANALYTICS.md"
DEST = SOURCE.with_suffix(".docx")
TEMP = Path(tempfile.gettempdir()) / "cva_word_export"
TEMP.mkdir(exist_ok=True)
CLI = Path(tempfile.gettempdir()) / "cva_report_mermaid_check/node_modules/@mermaid-js/mermaid-cli/src/cli.js"
BROWSER = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
if not BROWSER.exists():
    BROWSER = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def setup_reference() -> Path:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2.2), Cm(2.2)
    sec.left_margin, sec.right_margin = Cm(3), Cm(2)
    sec.header_distance, sec.footer_distance = Cm(1), Cm(1)
    for name in ["Normal", "Body Text", "First Paragraph", "Compact"]:
        st = doc.styles[name] if name in doc.styles else doc.styles.add_style(name, 1)
        st.font.name, st.font.size = "Times New Roman", Pt(13)
        st.paragraph_format.line_spacing = 1.3
        st.paragraph_format.space_after = Pt(5)
        st.paragraph_format.widow_control = True
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for level, size in [(1, 16), (2, 14), (3, 13)]:
        st = doc.styles[f"Heading {level}"]
        st.font.name, st.font.size = "Times New Roman", Pt(size)
        st.font.color.rgb, st.font.bold = RGBColor(0, 0, 0), True
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(7)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.keep_together = True
        if level == 1:
            st.paragraph_format.page_break_before = True
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for name in ["Caption", "Image Caption", "Table Caption"]:
        st = doc.styles[name] if name in doc.styles else doc.styles.add_style(name, 1)
        st.font.name, st.font.size = "Times New Roman", Pt(11)
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.core_properties.title = "Báo cáo đồ án Customer Voice Analytics"
    doc.core_properties.author = "Nhóm 03"
    path = TEMP / "reference.docx"
    doc.save(path)
    return path


def render_one(item: tuple[int, str]) -> tuple[int, Path]:
    index, diagram = item
    inp, out = TEMP / f"diagram_{index:02d}.mmd", TEMP / f"diagram_{index:02d}.png"
    inp.write_text(diagram, encoding="utf-8")
    signature = hashlib.sha256(diagram.encode("utf-8")).hexdigest()
    hashfile = out.with_suffix(".sha256")
    if out.exists() and hashfile.exists() and hashfile.read_text() == signature:
        return index, out
    command = ["node", str(CLI), "-i", str(inp), "-o", str(out),
               "-p", str(TEMP / "puppeteer.json"), "-c", str(TEMP / "mermaid.json"),
               "--size", "1800", "-s", "2", "-b", "white"]
    result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", timeout=100)
    if result.returncode or not out.exists():
        raise RuntimeError(f"Diagram {index}: {result.stderr[-4000:]}")
    hashfile.write_text(signature)
    return index, out


def convert_markdown(text: str) -> tuple[str, int]:
    (TEMP / "puppeteer.json").write_text(json.dumps({
        "executablePath": str(BROWSER), "headless": True,
        "args": ["--no-sandbox", "--disable-dev-shm-usage"],
    }), encoding="utf-8")
    (TEMP / "mermaid.json").write_text(json.dumps({
        "theme": "neutral", "securityLevel": "strict",
        "themeVariables": {"fontFamily": "Times New Roman", "fontSize": "18px"},
        "flowchart": {"htmlLabels": False, "curve": "linear"},
        "sequence": {"wrap": True, "mirrorActors": False},
    }), encoding="utf-8")
    blocks = re.findall(r"```mermaid\s*\n(.*?)```", text, flags=re.S)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        rendered = dict(pool.map(render_one, enumerate(blocks, 1)))
    iterator = iter(range(1, len(blocks) + 1))
    def image_block(_):
        index = next(iterator)
        return f"![]({rendered[index].as_posix()}){{width=6.2in}}"
    text = re.sub(r"```mermaid\s*\n(.*?)```", image_block, text, flags=re.S)
    # Replace the manually listed contents with a native Word TOC at the same location.
    text = re.sub(r"(# MỤC LỤC\s*\n).*?(?=\n# DANH MỤC HÌNH ẢNH)",
                  r"\1\nCVANATIVETOCPLACEHOLDER\n", text, count=1, flags=re.S)
    # Pandoc's OMML writer handles ordinary mathematics; preserve equation tags as visible numbers.
    text = re.sub(r"\\tag\{(2\.\d+)\}", lambda m: r"\qquad\text{(" + m[1] + ")}", text)
    text = text.replace("(bao_cao_assets/confusion_matrix.svg)",
                        f"({(SOURCE.parent / 'bao_cao_assets/confusion_matrix.png').as_posix()})")
    return text, len(blocks)


def add_toc(paragraph):
    paragraph.clear()
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), 'TOC \\o "1-3" \\h \\z \\u')
    run = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "Cập nhật mục lục trong Microsoft Word."
    run.append(t)
    field.append(run)
    paragraph._p.append(field)


def style_docx():
    doc = Document(DEST)
    doc.core_properties.author = "Nhóm 03"
    doc.core_properties.last_modified_by = "Nhóm 03"
    in_cover = True
    display_equations = 0
    for p in doc.paragraphs:
        text = p.text.strip()
        if text == "NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN":
            in_cover = False
        if in_cover:
            if p.style.name == "Heading 1":
                p.style = doc.styles["Title"]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.line_spacing = 1.15
            for r in p.runs:
                r.font.name, r.font.size = "Times New Roman", Pt(13)
                r.font.color.rgb = RGBColor(0, 0, 0)
            if text.startswith("ĐỀ TÀI:") or text == "ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC":
                for r in p.runs:
                    r.font.size = Pt(15)
                    r.font.bold = True
        if text == "CVANATIVETOCPLACEHOLDER":
            add_toc(p)
        if re.match(r"^(Hình|Bảng) (?:\d+|[A-D]|MĐ)\.\d+\.", text) and p.style.name not in ("Compact",):
            p.paragraph_format.keep_together = True
            p.paragraph_format.space_before = Pt(5)
            if text.startswith("Bảng "):
                p.paragraph_format.keep_with_next = True
            for r in p.runs:
                r.font.size = Pt(11)
        if p._p.xpath(".//m:oMathPara"):
            display_equations += len(p._p.xpath(".//m:oMathPara"))
            p.paragraph_format.keep_together = True
        if p._p.xpath(".//w:drawing"):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
    for table in doc.tables:
        table.autofit = True
        props = table._tbl.tblPr
        width = props.find(qn("w:tblW"))
        if width is not None:
            width.set(qn("w:w"), "5000")
            width.set(qn("w:type"), "pct")
        if table.rows:
            header = OxmlElement("w:tblHeader")
            table.rows[0]._tr.get_or_add_trPr().append(header)
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    p.paragraph_format.line_spacing = 1.05
                    p.paragraph_format.space_after = Pt(3)
                    for r in p.runs:
                        r.font.name, r.font.size = "Times New Roman", Pt(11)
        if table.rows:
            for cell in table.rows[0].cells:
                for p in cell.paragraphs:
                    for r in p.runs:
                        r.bold = True
    maxw, maxh = int(Cm(16)), int(Cm(21.5))
    for pic in doc.inline_shapes:
        scale = min(1.0, maxw / pic.width, maxh / pic.height)
        pic.width, pic.height = int(pic.width * scale), int(pic.height * scale)
    for section in doc.sections:
        p = section.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        field = OxmlElement("w:fldSimple")
        field.set(qn("w:instr"), "PAGE")
        p._p.append(field)
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    doc.settings.element.append(update)
    doc.save(DEST)
    xml = etree.fromstring(doc._element.xml.encode("utf-8"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
          "m": "http://schemas.openxmlformats.org/officeDocument/2006/math"}
    stats = {
        "source": str(SOURCE), "output": str(DEST),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "tables": len(doc.tables), "images": len(doc.inline_shapes),
        "native_display_equations": len(xml.xpath("//m:oMathPara", namespaces=ns)),
        "native_math_expressions": len(xml.xpath("//m:oMath", namespaces=ns)),
        "paragraphs": len(doc.paragraphs), "output_bytes": DEST.stat().st_size,
    }
    assert stats["tables"] == 48, stats
    assert stats["images"] == 10, stats
    assert stats["native_display_equations"] == 17, stats
    return stats


def main():
    source = SOURCE.read_text(encoding="utf-8")
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    reference = setup_reference()
    text, diagram_count = convert_markdown(source)
    converted = TEMP / "report_for_word.md"
    converted.write_text(text, encoding="utf-8")
    pypandoc.convert_file(
        str(converted), "docx",
        format="markdown+tex_math_single_backslash+tex_math_dollars+pipe_tables+table_captions",
        outputfile=str(DEST),
        extra_args=[f"--reference-doc={reference}", f"--resource-path={SOURCE.parent}",
                    "--standalone", "--wrap=none"],
    )
    stats = style_docx()
    stats["rendered_mermaid_diagrams"] = diagram_count
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash, "Source changed during export"
    (TEMP / "conversion_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
