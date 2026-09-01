from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "week10_robustness_and_central_goals.md"
OUTPUT = ROOT / "docs" / "第十周工作总结_稳健性分析与论文中心目标.docx"


def clean_inline(text: str) -> str:
    return text.replace("**", "").replace("`", "")


def set_run_font(run, size: float | None = None, bold: bool | None = None) -> None:
    run.font.name = "Microsoft YaHei"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def cell_shading(fill: str):
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    return shading


def add_markdown_table(document: Document, lines: list[str]) -> None:
    rows: list[list[str]] = []
    for line in lines:
        cells = [clean_inline(cell.strip()) for cell in line.strip().strip("|").split("|")]
        if cells and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        rows.append(cells)
    if not rows:
        return
    table = document.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    table.autofit = True
    for row_index, values in enumerate(rows):
        for column_index, value in enumerate(values):
            cell = table.cell(row_index, column_index)
            cell.text = value
            if row_index == 0:
                cell._tc.get_or_add_tcPr().append(cell_shading("D9EAF2"))
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(0)
                for run in paragraph.runs:
                    set_run_font(run, 8.0, row_index == 0)
    document.add_paragraph()


def build_document() -> Path:
    document = Document()
    section = document.sections[0]
    section.top_margin = Cm(1.6)
    section.bottom_margin = Cm(1.6)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)

    normal = document.styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.15

    for name, size, color in (
        ("Title", 19, "17365D"),
        ("Heading 1", 14, "17365D"),
        ("Heading 2", 12, "2F5597"),
    ):
        style = document.styles[name]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)

    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        if line.startswith("|"):
            table_lines = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            add_markdown_table(document, table_lines)
            continue
        if line.startswith("# "):
            paragraph = document.add_heading(clean_inline(line[2:]), level=0)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.startswith("## "):
            document.add_heading(clean_inline(line[3:]), level=1)
        elif line.startswith("### "):
            document.add_heading(clean_inline(line[4:]), level=2)
        elif re.match(r"^\d+\.\s", line):
            text = re.sub(r"^\d+\.\s+", "", line)
            paragraph = document.add_paragraph(clean_inline(text), style="List Number")
            for run in paragraph.runs:
                set_run_font(run)
        elif line.startswith("- "):
            paragraph = document.add_paragraph(clean_inline(line[2:]), style="List Bullet")
            for run in paragraph.runs:
                set_run_font(run)
        else:
            paragraph = document.add_paragraph(clean_inline(line.lstrip("> ")))
            for run in paragraph.runs:
                set_run_font(run)
        index += 1

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("毕业设计项目 | Week 10 | 2026-09-01")
    set_run_font(run, 8.5)
    run.font.color.rgb = RGBColor(100, 100, 100)

    document.core_properties.title = "第十周工作总结：稳健性分析与论文中心目标"
    document.core_properties.subject = "AR与面对面region-free凝视行为比较"
    document.core_properties.author = "Graduation Project"
    document.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    print(build_document())
