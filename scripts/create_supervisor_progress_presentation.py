from __future__ import annotations

import csv
import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / ".tools" / "python-pptx"
if VENDOR.exists():
    sys.path.insert(0, str(VENDOR))

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


OUTPUT = ROOT / "docs" / "Supervisor_Progress_Review_Week6_2026-07-29.pptx"
W4_QUALITY = ROOT / "results" / "week4_quality_summary.csv"
W5_QUALITY = ROOT / "results" / "week5_angular_quality_summary.csv"

SLIDE_W = Inches(13.333333)
SLIDE_H = Inches(7.5)

NAVY = "102A43"
TEAL = "2A9D8F"
BLUE = "2F72C4"
CORAL = "F06F52"
AMBER = "E9C46A"
INK = "18324B"
MUTED = "617487"
WHITE = "FFFFFF"
BG = "F5F7FA"
LINE = "D6E0E8"
PALE_TEAL = "E7F4F1"
PALE_BLUE = "E9F1FB"
PALE_CORAL = "FDEDE8"
PALE_AMBER = "FFF6DE"
PALE_GREY = "EDF1F4"

FONT = "Aptos"
FONT_HEAD = "Aptos Display"


def rgb(hex_value: str) -> RGBColor:
    return RGBColor.from_string(hex_value)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def first_numeric(row: dict[str, str], names: tuple[str, ...]) -> float:
    for name in names:
        value = row.get(name)
        if value not in (None, ""):
            return float(value)
    raise KeyError(f"None of {names} found in row: {sorted(row)}")


def participant(row: dict[str, str]) -> str:
    return row.get("participant_id") or row.get("participant") or row.get("participantId") or ""


def condition(row: dict[str, str]) -> str:
    return (row.get("condition") or row.get("Condition") or "").upper()


def quality_values() -> tuple[list[str], list[float], list[float], list[float], list[float]]:
    w4 = read_csv(W4_QUALITY)
    w5 = read_csv(W5_QUALITY)
    people = ["P2", "P3", "P4", "P5"]

    def collect(rows: list[dict[str, str]], cond: str, fields: tuple[str, ...]) -> list[float]:
        output = []
        for person in people:
            match = next(row for row in rows if participant(row) == person and condition(row) == cond)
            value = first_numeric(match, fields)
            output.append(value * 100 if value <= 1.0 else value)
        return output

    week4_ar = collect(
        w4,
        "AR",
        ("recommended_cross_condition_quality_ratio", "resampled_valid_ratio", "coverage_ratio"),
    )
    week4_f2f = collect(
        w4,
        "F2F",
        ("recommended_cross_condition_quality_ratio", "resampled_valid_ratio", "coverage_ratio"),
    )
    week5_ar = collect(
        w5,
        "AR",
        ("angular_valid_ratio", "angular_analysis_valid_ratio", "coverage_ratio"),
    )
    week5_f2f = collect(
        w5,
        "F2F",
        ("angular_valid_ratio", "angular_analysis_valid_ratio", "coverage_ratio"),
    )
    return people, week4_ar, week4_f2f, week5_ar, week5_f2f


def set_background(slide, color: str = BG) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(color)


def add_text(
    slide,
    text: str,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    size: float = 18,
    color: str = INK,
    bold: bool = False,
    font: str = FONT,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    margin: float = 0.02,
    fit: bool = False,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(margin)
    frame.margin_bottom = Inches(margin)
    frame.vertical_anchor = valign
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    # Avoid python-pptx system-font scanning, which can fail on malformed fonts.
    # The presentation uses fixed dimensions and conservative text sizes instead.
    return box


def add_rich_text(slide, runs, x, y, w, h, *, size=18, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.margin_left = Inches(0.03)
    frame.margin_right = Inches(0.03)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    frame.vertical_anchor = valign
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    for item in runs:
        run = paragraph.add_run()
        run.text = item[0]
        run.font.name = item[4] if len(item) > 4 else FONT
        run.font.size = Pt(item[3] if len(item) > 3 else size)
        run.font.bold = item[2]
        run.font.color.rgb = rgb(item[1])
    return box


def add_rect(slide, x, y, w, h, *, fill=WHITE, line=LINE, radius=False, line_width=1.0):
    kind = MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE if radius else MSO_AUTO_SHAPE_TYPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(line_width)
    if radius:
        try:
            shape.adjustments[0] = 0.08
        except (ValueError, IndexError):
            pass
    return shape


def add_line(slide, x1, y1, x2, y2, *, color=LINE, width=1.2):
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(x1),
        Inches(y1),
        Inches(x2),
        Inches(y2),
    )
    line.line.color.rgb = rgb(color)
    line.line.width = Pt(width)
    return line


def add_title(slide, title: str, subtitle: str | None = None, section: str | None = None) -> None:
    if section:
        add_text(slide, section.upper(), 0.58, 0.25, 2.2, 0.24, size=10, color=TEAL, bold=True)
    add_text(slide, title, 0.58, 0.54 if section else 0.34, 12.0, 0.52, size=26, color=NAVY, bold=True, font=FONT_HEAD)
    if subtitle:
        add_text(slide, subtitle, 0.58, 1.03 if section else 0.84, 12.0, 0.36, size=12.5, color=MUTED)
    add_line(slide, 0.58, 1.38 if subtitle else 1.12, 12.75, 1.38 if subtitle else 1.12, color=LINE, width=1.0)


def add_footer(slide, number: int, label: str = "AR vs F2F region-free gaze analysis") -> None:
    add_line(slide, 0.58, 7.12, 12.75, 7.12, color=LINE, width=0.8)
    add_text(slide, label, 0.58, 7.18, 8.0, 0.18, size=8.5, color=MUTED)
    add_text(slide, f"{number} / 10", 11.55, 7.17, 1.20, 0.22, size=8.5, color=MUTED, align=PP_ALIGN.RIGHT)


def add_bullets(slide, items, x, y, w, h, *, size=16, color=INK, bullet_color=None, spacing=5):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.margin_left = Inches(0.03)
    frame.margin_right = Inches(0.02)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    frame.word_wrap = True
    for index, item in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.text = item
        paragraph.level = 0
        paragraph.font.name = FONT
        paragraph.font.size = Pt(size)
        paragraph.font.color.rgb = rgb(color)
        paragraph.space_after = Pt(spacing)
        paragraph.bullet = True
    return box


def add_status_pill(slide, text, x, y, w, *, fill=TEAL, color=WHITE):
    add_rect(slide, x, y, w, 0.32, fill=fill, line=fill, radius=True, line_width=0.5)
    add_text(slide, text, x, y + 0.02, w, 0.24, size=10.5, color=color, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def set_notes(slide, notes: str) -> None:
    frame = slide.notes_slide.notes_text_frame
    frame.text = notes


def add_metric(slide, value, label, x, y, w, *, accent=TEAL):
    add_text(slide, value, x, y, w, 0.48, size=27, color=accent, bold=True, font=FONT_HEAD)
    add_text(slide, label, x, y + 0.5, w, 0.48, size=11.5, color=MUTED)


def add_chart(slide, categories, series, x, y, w, h, *, max_scale=100):
    data = CategoryChartData()
    data.categories = categories
    for name, values in series:
        data.add_series(name, values)
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED,
        Inches(x), Inches(y), Inches(w), Inches(h), data,
    ).chart
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    chart.legend.font.name = FONT
    chart.legend.font.size = Pt(10)
    chart.has_title = False
    chart.value_axis.minimum_scale = 0
    chart.value_axis.maximum_scale = max_scale
    chart.value_axis.major_unit = 20
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.major_gridlines.format.line.color.rgb = rgb(LINE)
    chart.value_axis.tick_labels.font.name = FONT
    chart.value_axis.tick_labels.font.size = Pt(9)
    chart.category_axis.tick_labels.font.name = FONT
    chart.category_axis.tick_labels.font.size = Pt(10)
    chart.category_axis.format.line.color.rgb = rgb(LINE)
    chart.value_axis.format.line.color.rgb = rgb(LINE)
    colors = [TEAL, BLUE, CORAL, AMBER]
    for idx, chart_series in enumerate(chart.series):
        chart_series.format.fill.solid()
        chart_series.format.fill.fore_color.rgb = rgb(colors[idx])
        chart_series.format.line.color.rgb = rgb(colors[idx])
    plot = chart.plots[0]
    plot.gap_width = 70
    plot.has_data_labels = True
    plot.data_labels.font.name = FONT
    plot.data_labels.font.size = Pt(8.5)
    plot.data_labels.font.color.rgb = rgb(INK)
    plot.data_labels.number_format = '0.0'
    return chart


def slide_1(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide, WHITE)
    add_rect(slide, 0, 0, 13.333, 3.9, fill=NAVY, line=NAVY)
    add_rect(slide, 0, 0, 0.18, 3.9, fill=TEAL, line=TEAL)
    add_text(slide, "PROGRESS REVIEW", 0.74, 0.66, 3.0, 0.25, size=11, color="8FD3C7", bold=True)
    add_text(slide, "AR vs Face-to-Face\nRegion-Free Gaze Analysis", 0.74, 1.08, 11.8, 1.55, size=32, color=WHITE, bold=True, font=FONT_HEAD)
    add_text(slide, "Work completed through Week 5 and the Week 6 validation plan", 0.76, 2.88, 11.2, 0.46, size=17, color="D8E5EF")
    add_text(slide, "Supervisor progress meeting", 0.76, 4.55, 5.4, 0.35, size=14, color=NAVY, bold=True)
    add_text(slide, "29 July 2026", 0.76, 4.98, 5.0, 0.30, size=12.5, color=MUTED)
    add_rect(slide, 7.35, 4.36, 5.0, 1.58, fill=PALE_TEAL, line=TEAL, radius=True)
    add_text(slide, "Current position", 7.7, 4.68, 2.0, 0.25, size=10.5, color=TEAL, bold=True)
    add_text(slide, "Detector validation before\nbehavioural comparison", 7.7, 5.02, 4.2, 0.65, size=19, color=NAVY, bold=True, font=FONT_HEAD)
    add_text(slide, "Research foundation  →  reproducible pipeline  →  validated metrics", 0.76, 6.72, 11.5, 0.24, size=10.5, color=MUTED)
    set_notes(slide, "开场：这次汇报重点不是宣布 AR 和面对面已经存在行为差异，而是说明分析基础已经完成到哪里，以及第六周如何验证事件检测器。控制在 30 秒。")
    return slide


def slide_2(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_title(slide, "Where the project stands", "Weeks 1–5 established the analysis foundation; Week 6 is the validation gate.", "Status")
    add_rect(slide, 0.58, 1.65, 12.17, 0.76, fill=PALE_TEAL, line=TEAL, radius=True)
    add_status_pill(slide, "CURRENT STATUS", 0.85, 1.86, 1.45, fill=TEAL)
    add_text(slide, "A reproducible cross-device pipeline now runs on all eight recordings.", 2.55, 1.82, 9.6, 0.34, size=19, color=NAVY, bold=True)

    steps = [
        ("1", "Audit", TEAL),
        ("2", "Methods", TEAL),
        ("3", "Schema", TEAL),
        ("4", "50 Hz baseline", TEAL),
        ("5", "Event prototype", TEAL),
        ("6", "Validate", CORAL),
    ]
    start_x = 0.72
    widths = [1.58, 1.58, 1.58, 1.93, 1.95, 1.72]
    gap = 0.18
    for index, (num, label, color) in enumerate(steps):
        x = start_x + sum(widths[:index]) + gap * index
        fill = color if index < 5 else PALE_CORAL
        line = color
        text_color = WHITE if index < 5 else CORAL
        add_rect(slide, x, 2.85, widths[index], 0.84, fill=fill, line=line, radius=True, line_width=1.5)
        add_text(slide, num, x + 0.12, 3.02, 0.26, 0.25, size=11, color=text_color, bold=True, align=PP_ALIGN.CENTER)
        add_text(slide, label, x + 0.4, 3.0, widths[index] - 0.48, 0.30, size=11.5, color=text_color, bold=True, valign=MSO_ANCHOR.MIDDLE)
        if index < len(steps) - 1:
            add_text(slide, "›", x + widths[index] + 0.01, 2.99, 0.18, 0.32, size=22, color=MUTED, align=PP_ALIGN.CENTER)

    add_metric(slide, "8", "recordings processed\n(P2–P5 × 2 conditions)", 0.84, 4.45, 2.3, accent=TEAL)
    add_metric(slide, "50 Hz", "common analysis grid\nwith no interpolation", 3.68, 4.45, 2.4, accent=BLUE)
    add_metric(slide, "48", "Week 5 detector summaries\n(6 settings × 8 recordings)", 6.55, 4.45, 2.6, accent=CORAL)
    add_metric(slide, "2", "detector families\nI-VT and I-DT", 9.73, 4.45, 2.0, accent=AMBER)

    add_rect(slide, 0.58, 6.2, 12.17, 0.55, fill=PALE_AMBER, line=AMBER, radius=True)
    add_text(slide, "Interpretation boundary", 0.85, 6.37, 1.8, 0.22, size=10.5, color=NAVY, bold=True)
    add_text(slide, "Week 5 outputs are method diagnostics, not evidence of an AR–F2F behavioural difference.", 2.65, 6.31, 9.4, 0.30, size=14, color=INK, bold=True)
    add_footer(slide, 2)
    set_notes(slide, "讲法：前五周已经把八段数据放进同一条可复现管线。现在所在的位置是从“原型能运行”进入“检测结果可信”之间的验证关口。强调 48 个摘要是 6 组参数乘 8 段记录，不是 48 个独立实验。")
    return slide


def slide_3(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_title(slide, "Twelve-week roadmap", "The project is on schedule, with Week 6 focused on detector validation.", "Timeline")

    labels = [
        ("W1", "Data audit"), ("W2", "Method selection"), ("W3", "Pipeline design"),
        ("W4", "Clean + align"), ("W5", "Event prototype"), ("W6", "Validate"),
        ("W7", "Core metrics"), ("W8", "Scanpath"), ("W9", "Statistics"),
        ("W10", "Robustness"), ("W11", "Writing"), ("W12", "Final checks"),
    ]
    x0, y0, box_w, gap = 0.58, 2.0, 0.91, 0.09
    for i, (week, label) in enumerate(labels):
        x = x0 + i * (box_w + gap)
        if i < 5:
            fill, line, text = TEAL, TEAL, WHITE
        elif i == 5:
            fill, line, text = PALE_CORAL, CORAL, CORAL
        else:
            fill, line, text = WHITE, BLUE, BLUE
        add_rect(slide, x, y0, box_w, 1.25, fill=fill, line=line, radius=True, line_width=1.5)
        add_text(slide, week, x, y0 + 0.18, box_w, 0.24, size=12, color=text, bold=True, align=PP_ALIGN.CENTER)
        add_text(slide, label, x + 0.04, y0 + 0.58, box_w - 0.08, 0.45, size=8.5, color=text if i < 6 else INK, bold=i == 5, align=PP_ALIGN.CENTER, fit=True)
    add_text(slide, "▲", 5.52, 1.60, 0.25, 0.24, size=15, color=CORAL, align=PP_ALIGN.CENTER)
    add_text(slide, "NOW", 5.34, 1.40, 0.62, 0.20, size=9.5, color=CORAL, bold=True, align=PP_ALIGN.CENTER)

    phases = [
        (0.58, 3.90, 2.92, "W1–3", "Research foundation", "Audit, literature and common schema", PALE_BLUE, BLUE),
        (3.66, 3.90, 1.92, "W4–5", "Reproducible baseline", "50 Hz alignment and event prototypes", PALE_TEAL, TEAL),
        (5.74, 3.90, 2.20, "W6", "Validation gate", "Freeze defensible detector settings", PALE_CORAL, CORAL),
        (8.10, 3.90, 4.65, "W7–12", "Analysis to submission", "Metrics, paired statistics, robustness and writing", WHITE, BLUE),
    ]
    for x, y, w, tag, title, body, fill, color in phases:
        add_rect(slide, x, y, w, 1.68, fill=fill, line=color, radius=True, line_width=1.3)
        add_text(slide, tag, x + 0.2, y + 0.20, w - 0.4, 0.22, size=10.5, color=color, bold=True)
        add_text(slide, title, x + 0.2, y + 0.55, w - 0.4, 0.58, size=16, color=NAVY, bold=True)
        add_text(slide, body, x + 0.2, y + 1.18, w - 0.4, 0.34, size=9.8, color=MUTED)

    add_rect(slide, 0.58, 6.13, 12.17, 0.58, fill=PALE_GREY, line=LINE, radius=True)
    add_text(slide, "Dependency", 0.85, 6.31, 1.1, 0.20, size=10.5, color=NAVY, bold=True)
    add_text(slide, "Behavioural comparison begins only after the detector, coordinate assumptions and QC rules are defensible.", 2.05, 6.25, 9.8, 0.30, size=13.5, color=INK)
    add_footer(slide, 3)
    set_notes(slide, "讲法：W1 到 W5 已完成。第六周是一个明确的 gate：如果检测器、坐标假设和质量规则没有冻结，后面的核心指标和统计比较都不能正式解释。")
    return slide


def slide_4(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_title(slide, "Work completed: Weeks 1–3", "From understanding the source data to a shared analysis design.", "Foundation")

    columns = [
        (0.58, "W1", "Dataset and schema audit", TEAL, [
            "Inventoried P2–P5 in both conditions",
            "Mapped time, gaze, validity, pupil and label fields",
            "Identified device and export differences",
        ]),
        (4.43, "W2", "Literature-led method selection", BLUE, [
            "Selected I-VT and I-DT as first candidates",
            "Prioritised fixation, saccade and main-sequence metrics",
            "Deferred microsaccades at 50–59 Hz sampling",
        ]),
        (8.28, "W3", "Canonical schema and pipeline", CORAL, [
            "Unified participant, condition, time and validity fields",
            "Preserved raw coordinates and provenance",
            "Designed sample, event, metric and QC outputs",
        ]),
    ]
    for x, tag, title, color, items in columns:
        add_rect(slide, x, 1.75, 3.59, 4.53, fill=WHITE, line=LINE, radius=True)
        add_rect(slide, x, 1.75, 0.10, 4.53, fill=color, line=color)
        add_status_pill(slide, tag, x + 0.28, 2.02, 0.58, fill=color)
        add_text(slide, title, x + 0.28, 2.52, 2.98, 0.62, size=19, color=NAVY, bold=True, font=FONT_HEAD)
        add_bullets(slide, items, x + 0.28, 3.42, 2.98, 1.95, size=13, color=INK, spacing=9)
        add_text(slide, "OUTPUT", x + 0.28, 5.66, 0.72, 0.20, size=9.5, color=color, bold=True)
        outputs = {
            "W1": "Data inventory + risk map",
            "W2": "Metric shortlist + rationale",
            "W3": "Schema + processing blueprint",
        }
        add_text(slide, outputs[tag], x + 1.02, 5.61, 2.28, 0.31, size=11.5, color=MUTED, bold=True)

    add_rect(slide, 0.58, 6.48, 11.29, 0.38, fill=PALE_TEAL, line=PALE_TEAL, radius=True)
    add_text(slide, "Key design principle: preserve raw data, make invalid gaze explicit, and retain processing provenance.", 0.86, 6.57, 10.75, 0.20, size=12, color=NAVY, bold=True)
    add_footer(slide, 4)
    set_notes(slide, "讲法：前三周的成果是研究基础，而不是提前做清洗。第一周理解数据，第二周用文献筛选方法，第三周才设计统一 schema 和分析管线。这里可以强调原始数据只读、所有转换可追踪。")
    return slide


def slide_5(prs: Presentation, people, week4_ar, week4_f2f):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_title(slide, "Work completed: Week 4", "A reproducible 50 Hz baseline with explicit quality accounting.", "Pipeline and quality")

    add_text(slide, "Processing rules", 0.58, 1.68, 3.7, 0.30, size=17, color=NAVY, bold=True)
    process = [
        ("1", "Read-only loading", "AR JSON and F2F TSV"),
        ("2", "Validity rules", "Finite, device-specific validity"),
        ("3", "Relative time", "Frame time / relative UTC ms"),
        ("4", "50 Hz matching", "Nearest valid sample within 10 ms"),
        ("5", "No interpolation", "Invalid grid points remain explicit"),
    ]
    y = 2.12
    for num, title, body in process:
        add_rect(slide, 0.58, y, 4.35, 0.62, fill=WHITE, line=LINE, radius=True)
        add_rect(slide, 0.58, y, 0.50, 0.62, fill=TEAL, line=TEAL, radius=True)
        add_text(slide, num, 0.58, y + 0.16, 0.50, 0.20, size=11, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
        add_text(slide, title, 1.27, y + 0.10, 1.55, 0.23, size=12.5, color=NAVY, bold=True)
        add_text(slide, body, 2.82, y + 0.10, 1.88, 0.35, size=10.3, color=MUTED)
        y += 0.76

    add_text(slide, "Common-grid valid coverage (%)", 5.35, 1.68, 4.6, 0.30, size=17, color=NAVY, bold=True)
    add_chart(slide, people, [("AR", week4_ar), ("F2F", week4_f2f)], 5.25, 2.02, 7.35, 3.72)
    avg_ar = sum(week4_ar) / len(week4_ar)
    avg_f2f = sum(week4_f2f) / len(week4_f2f)
    add_text(slide, f"Mean AR coverage: {avg_ar:.1f}%", 5.52, 5.74, 2.35, 0.24, size=10.5, color=TEAL, bold=True)
    add_text(slide, f"Mean F2F coverage: {avg_f2f:.1f}%", 8.02, 5.74, 2.55, 0.24, size=10.5, color=BLUE, bold=True)

    add_rect(slide, 0.58, 6.20, 12.17, 0.52, fill=PALE_CORAL, line=CORAL, radius=True)
    add_text(slide, "Quality finding", 0.84, 6.35, 1.28, 0.20, size=10.5, color=CORAL, bold=True)
    add_text(slide, "F2F P2 has the weakest shared-grid coverage (60.7%) and needs sensitivity handling.", 2.18, 6.29, 9.8, 0.28, size=13.5, color=INK, bold=True)
    add_footer(slide, 5)
    set_notes(slide, f"讲法：第 4 周正式进入清洗和时间对齐。两种设备统一到 50 Hz，每个网格点只在 10 ms 内匹配最近有效样本，不插值。平均有效覆盖率 AR 为 {avg_ar:.1f}%，F2F 为 {avg_f2f:.1f}%；P2 的 F2F 只有 60.7%，后面必须做质量协变量和排除敏感性分析。")
    return slide


def slide_6(prs: Presentation, people, week5_ar, week5_f2f):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_title(slide, "Work completed: Week 5", "Common angular representation and shared event-detection prototypes.", "Angular framework")

    add_rect(slide, 0.58, 1.72, 5.1, 1.13, fill=PALE_TEAL, line=TEAL, radius=True)
    add_status_pill(slide, "AR", 0.84, 1.93, 0.56, fill=TEAL)
    add_text(slide, "gazeForward vector", 1.62, 1.89, 1.64, 0.25, size=13, color=NAVY, bold=True)
    add_text(slide, "→", 3.28, 1.88, 0.35, 0.25, size=17, color=TEAL, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, "azimuth / elevation", 3.72, 1.89, 1.60, 0.25, size=13, color=NAVY, bold=True)
    add_text(slide, "Axis convention remains provisional", 1.62, 2.32, 3.63, 0.22, size=10.5, color=MUTED)

    add_rect(slide, 0.58, 3.02, 5.1, 1.13, fill=PALE_BLUE, line=BLUE, radius=True)
    add_status_pill(slide, "F2F", 0.84, 3.23, 0.68, fill=BLUE)
    add_text(slide, "1920×1080 pixels + FOV", 1.68, 3.19, 2.02, 0.25, size=12.5, color=NAVY, bold=True)
    add_text(slide, "→", 3.70, 3.18, 0.35, 0.25, size=17, color=BLUE, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, "azimuth / elevation", 4.08, 3.19, 1.40, 0.25, size=12.5, color=NAVY, bold=True)
    add_text(slide, "Rectilinear pinhole approximation; not recording-specific calibration", 1.68, 3.61, 3.78, 0.32, size=9.8, color=MUTED)

    add_rect(slide, 0.58, 4.39, 5.1, 1.32, fill=WHITE, line=LINE, radius=True)
    add_text(slide, "Detector prototypes", 0.84, 4.64, 1.65, 0.24, size=14, color=NAVY, bold=True)
    add_rich_text(slide, [("I-VT", TEAL, True, 13), ("  30 / 60 / 90°/s", INK, False, 12)], 0.84, 5.06, 2.15, 0.25)
    add_rich_text(slide, [("I-DT", BLUE, True, 13), ("  1.0 / 1.5 / 2.0°", INK, False, 12)], 3.05, 5.06, 2.25, 0.25)
    add_text(slide, "Minimum fixation duration: 100 ms", 0.84, 5.40, 3.0, 0.20, size=10.5, color=MUTED)

    add_text(slide, "Angular-analysis valid coverage (%)", 6.10, 1.68, 4.5, 0.30, size=17, color=NAVY, bold=True)
    add_chart(slide, people, [("AR", week5_ar), ("F2F", week5_f2f)], 5.96, 2.02, 6.64, 3.69)

    add_rect(slide, 0.58, 6.13, 12.17, 0.61, fill=PALE_CORAL, line=CORAL, radius=True)
    add_text(slide, "Priority diagnostics", 0.84, 6.32, 1.60, 0.20, size=10.5, color=CORAL, bold=True)
    add_text(slide, "F2F P2: 45.7% angular coverage, 1,339 valid segments, 20 ms median segment.  F2F P3: extreme velocity spikes.", 2.50, 6.24, 9.55, 0.34, size=12.3, color=INK, bold=True)
    add_footer(slide, 6)
    set_notes(slide, "讲法：第 5 周把两种条件转换到共同的方位角和仰角，再运行相同的 I-VT 和 I-DT 原型。F2F 的角度来自设备分辨率和官方视场角的 pinhole 近似，不是每次录制的标定。P2 的 F2F 角度有效覆盖率只有 45.7%，并且被切成 1339 段，中位每段只有 20 ms；P3 还出现异常高速度尖峰。")
    return slide


def slide_7(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_title(slide, "What the Week 5 results mean", "A clear boundary between technical evidence and behavioural claims.", "Interpretation")

    add_rect(slide, 0.58, 1.72, 5.85, 2.10, fill=PALE_TEAL, line=TEAL, radius=True)
    add_text(slide, "The results support", 0.88, 1.98, 2.60, 0.32, size=19, color=TEAL, bold=True, font=FONT_HEAD)
    add_bullets(slide, [
        "The end-to-end implementation runs on all recordings",
        "Coverage and fragmentation can be quantified",
        "Parameter sensitivity and priority failure cases are visible",
    ], 0.88, 2.48, 5.02, 1.05, size=12.8, color=INK, spacing=7)

    add_rect(slide, 6.90, 1.72, 5.85, 2.10, fill=PALE_CORAL, line=CORAL, radius=True)
    add_text(slide, "The results do not yet support", 7.20, 1.98, 3.55, 0.32, size=19, color=CORAL, bold=True, font=FONT_HEAD)
    add_bullets(slide, [
        "A behavioural difference between AR and F2F",
        "A frozen primary detector or threshold",
        "Recording-calibrated equivalence of the angular coordinates",
    ], 7.20, 2.48, 5.02, 1.05, size=12.8, color=INK, spacing=7)

    add_text(slide, "Risk to resolve", 0.58, 4.25, 2.0, 0.28, size=16.5, color=NAVY, bold=True)
    add_text(slide, "Week 6 response", 6.70, 4.25, 2.0, 0.28, size=16.5, color=NAVY, bold=True)
    risks = [
        ("Coordinate assumptions", "Confirm AR axes; document F2F approximation"),
        ("P2 fragmentation / P5 coverage", "Use QC summaries, covariates and leave-one-out checks"),
        ("Velocity spikes and noise", "Inspect distributions and decide whether smoothing is justified"),
        ("Threshold sensitivity", "Compare detectors and labels before freezing settings"),
    ]
    y = 4.70
    for risk, response in risks:
        add_rect(slide, 0.58, y, 5.65, 0.45, fill=WHITE, line=LINE, radius=True)
        add_rect(slide, 6.70, y, 6.05, 0.45, fill=WHITE, line=LINE, radius=True)
        add_text(slide, risk, 0.80, y + 0.11, 5.1, 0.20, size=11.4, color=INK, bold=True)
        add_text(slide, response, 6.92, y + 0.09, 5.62, 0.25, size=10.8, color=INK)
        y += 0.52

    add_footer(slide, 7)
    set_notes(slide, "讲法：这一页要主动划清解释边界。已经证明的是实现可运行、质量问题可量化、检测器对阈值敏感；还没有证明 AR 和 F2F 在行为上不同。这样可以避免把高事件数或高速度直接当成条件差异。")
    return slide


def slide_8(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_title(slide, "Week 6 plan: validate and freeze", "Turn a working prototype into a defensible analysis method.", "Next week")

    workstreams = [
        ("01", "Label sanity check", "Compare shared detector outputs with Dikablis fixation/saccade labels as a diagnostic reference.", TEAL),
        ("02", "Velocity diagnostics", "Plot angular-speed distributions, inspect extreme jumps and identify device-specific artefacts.", BLUE),
        ("03", "Smoothing decision", "Test whether smoothing improves stability without erasing real saccades; document the choice.", CORAL),
        ("04", "Threshold agreement", "Measure agreement across I-VT and I-DT settings and identify stable event summaries.", AMBER),
        ("05", "Freeze the method", "Select the primary detector and sensitivity settings, or record why the decision remains open.", TEAL),
    ]
    y = 1.72
    for num, title, body, color in workstreams:
        add_rect(slide, 0.58, y, 7.55, 0.83, fill=WHITE, line=LINE, radius=True)
        add_rect(slide, 0.58, y, 0.66, 0.83, fill=color, line=color, radius=True)
        add_text(slide, num, 0.58, y + 0.25, 0.66, 0.22, size=11, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
        add_text(slide, title, 1.45, y + 0.13, 2.08, 0.25, size=13, color=NAVY, bold=True)
        add_text(slide, body, 3.55, y + 0.11, 4.29, 0.46, size=10.5, color=MUTED)
        y += 0.94

    add_rect(slide, 8.50, 1.72, 4.25, 4.75, fill=NAVY, line=NAVY, radius=True)
    add_text(slide, "End-of-week deliverables", 8.84, 2.05, 3.55, 0.34, size=18.5, color=WHITE, bold=True, font=FONT_HEAD)
    deliverables = [
        "Detector validation report",
        "Velocity and jump diagnostic plots",
        "Documented smoothing decision",
        "Primary + sensitivity configurations",
        "Updated QC and exclusion rules",
    ]
    box = add_bullets(slide, deliverables, 8.84, 2.68, 3.45, 2.18, size=13, color=WHITE, spacing=11)
    add_line(slide, 8.84, 5.22, 12.35, 5.22, color="5A758D", width=1.0)
    add_text(slide, "SUCCESS CRITERION", 8.84, 5.48, 2.05, 0.20, size=9.5, color="8FD3C7", bold=True)
    add_text(slide, "The chosen method is reproducible, quality-aware and justified before Week 7 metrics begin.", 8.84, 5.82, 3.46, 0.48, size=12.2, color=WHITE, bold=True)
    add_footer(slide, 8)
    set_notes(slide, "讲法：第六周的目标不是继续增加新指标，而是验证并冻结方法。依次做标签 sanity check、速度分布、平滑判断、阈值一致性，然后形成主检测器和敏感性设置。若证据不够，也要明确记录为什么暂时不能冻结。")
    return slide


def slide_9(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_title(slide, "Decisions requested from the supervisor", "Four choices that affect the Week 6 validation and later statistical analysis.", "Discussion")

    questions = [
        ("1", "F2F angular mapping", "Is the official 116° × 60° FOV pinhole approximation acceptable if its limitation is disclosed?", "Working proposal: use as provisional angular mapping and carry the limitation into robustness checks.", TEAL),
        ("2", "AR coordinate convention", "Can +z forward and +y up for gazeForward be confirmed from the data-collection setup?", "Required before interpreting direction or amplitude across conditions.", BLUE),
        ("3", "Primary detector", "Should I-VT be primary, with I-DT used as a sensitivity analysis?", "Working proposal: I-VT for saccade amplitude/velocity; I-DT as a fixation-focused check.", CORAL),
        ("4", "Handling F2F P2", "Should P2 remain in the main paired analysis despite low coverage and fragmentation?", "Working proposal: retain with QC covariates, then report leave-one-out sensitivity.", AMBER),
    ]
    y = 1.72
    for num, title, question, proposal, color in questions:
        add_rect(slide, 0.58, y, 12.17, 1.05, fill=WHITE, line=LINE, radius=True)
        add_rect(slide, 0.58, y, 0.68, 1.05, fill=color, line=color, radius=True)
        add_text(slide, num, 0.58, y + 0.34, 0.68, 0.28, size=16, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
        add_text(slide, title, 1.48, y + 0.15, 2.18, 0.25, size=13.5, color=NAVY, bold=True)
        add_text(slide, question, 3.70, y + 0.12, 5.25, 0.48, size=11.2, color=INK, bold=True)
        add_text(slide, proposal, 9.18, y + 0.12, 3.22, 0.66, size=9.9, color=MUTED)
        y += 1.17

    add_rect(slide, 0.58, 6.98 - 0.48, 12.17, 0.38, fill=PALE_TEAL, line=PALE_TEAL, radius=True)
    add_text(slide, "Once these decisions are recorded, Week 6 can close with a frozen and transparent analysis specification.", 0.84, 6.59, 11.45, 0.20, size=12, color=NAVY, bold=True)
    add_footer(slide, 9)
    set_notes(slide, "讲法：最后把需要导师确认的问题具体化。每个问题旁边都有当前建议，避免只抛出问题。重点是 F2F 角度近似、AR 轴、主检测器选择，以及 P2 是否保留并做 leave-one-out。")
    return slide


def slide_10(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_background(slide)
    add_title(slide, "Concepts used in this presentation", "Appendix for discussion and questions.", "Appendix")

    concepts = [
        ("Region-free metrics", "Gaze behaviour measured without defining AOIs; e.g. fixation duration, saccade amplitude and scanpath properties.", TEAL),
        ("Canonical schema", "A shared table structure that retains condition-specific raw fields, validity and processing provenance.", BLUE),
        ("50 Hz common grid", "Both conditions are compared on 20 ms timestamps using nearest valid samples within 10 ms.", CORAL),
        ("No interpolation", "Missing gaze stays missing, so synthetic trajectories are not created across gaps.", AMBER),
        ("Azimuth / elevation", "Horizontal and vertical gaze angles used as a common head/camera-centred representation.", TEAL),
        ("Pinhole approximation", "Pixels are mapped to angles using resolution and FOV; useful but weaker than recording-specific calibration.", BLUE),
        ("I-VT", "Velocity-threshold identification: high angular speed indicates saccades; lower speed supports fixations.", CORAL),
        ("I-DT", "Dispersion-threshold identification: gaze points within a small angular window form a fixation.", AMBER),
        ("Sensitivity analysis", "Repeat analysis under alternative reasonable settings to check whether conclusions remain stable.", TEAL),
    ]
    x_positions = [0.58, 4.57, 8.56]
    y_positions = [1.72, 3.40, 5.08]
    for idx, (title, body, color) in enumerate(concepts):
        col, row = idx % 3, idx // 3
        x, y = x_positions[col], y_positions[row]
        add_rect(slide, x, y, 3.61, 1.42, fill=WHITE, line=LINE, radius=True)
        add_rect(slide, x, y, 0.08, 1.42, fill=color, line=color)
        add_text(slide, title, x + 0.24, y + 0.18, 3.08, 0.28, size=13.2, color=NAVY, bold=True)
        add_text(slide, body, x + 0.24, y + 0.58, 3.08, 0.60, size=9.9, color=MUTED)
    add_footer(slide, 10)
    set_notes(slide, "附录页：只有导师追问概念时再打开。可以用最简单的话解释：canonical schema 是统一表结构；common grid 是统一时间基线；I-VT 看速度，I-DT 看空间分散；sensitivity analysis 是换一组合理参数看结论是否稳定。")
    return slide


def main() -> None:
    people, week4_ar, week4_f2f, week5_ar, week5_f2f = quality_values()
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    prs.core_properties.title = "AR vs Face-to-Face Region-Free Gaze Analysis: Progress Review and Week 6 Plan"
    prs.core_properties.subject = "Supervisor progress meeting, 29 July 2026"
    prs.core_properties.author = "Graduation Project"
    prs.core_properties.keywords = "gaze analysis, AR, face-to-face, progress, Week 6"

    slide_1(prs)
    slide_2(prs)
    slide_3(prs)
    slide_4(prs)
    slide_5(prs, people, week4_ar, week4_f2f)
    slide_6(prs, people, week5_ar, week5_f2f)
    slide_7(prs)
    slide_8(prs)
    slide_9(prs)
    slide_10(prs)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUTPUT)
    print(f"Created: {OUTPUT}")
    print(f"Slides: {len(prs.slides)}")
    print(f"Week 4 AR coverage: {[round(v, 2) for v in week4_ar]}")
    print(f"Week 4 F2F coverage: {[round(v, 2) for v in week4_f2f]}")
    print(f"Week 5 AR coverage: {[round(v, 2) for v in week5_ar]}")
    print(f"Week 5 F2F coverage: {[round(v, 2) for v in week5_f2f]}")


if __name__ == "__main__":
    main()
