from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import create_gaze_methods_timeline_pdf as base


base.FONT_REGULAR = Path(r"C:\Windows\Fonts\segoeui.ttf")
base.FONT_BOLD = Path(r"C:\Windows\Fonts\segoeuib.ttf")

PAGE_W = base.PAGE_W
PAGE_H = base.PAGE_H
MARGIN = base.MARGIN
NAVY = base.NAVY
BLUE = base.BLUE
TEAL = base.TEAL
AMBER = base.AMBER
CORAL = base.CORAL
INK = base.INK
MUTED = base.MUTED
LINE = base.LINE
PALE_BLUE = base.PALE_BLUE
PALE_TEAL = base.PALE_TEAL
PALE_AMBER = base.PALE_AMBER
PALE_CORAL = base.PALE_CORAL
PAPER = base.PAPER
WHITE = base.WHITE

rgb = base.rgb
font = base.get_font
text_width = base.text_width
draw_wrapped = base.draw_wrapped
rounded_box = base.rounded_box
status_pill = base.status_pill


def new_page() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (PAGE_W, PAGE_H), rgb(PAPER))
    return image, ImageDraw.Draw(image)


def add_header(draw: ImageDraw.ImageDraw, title: str, subtitle: str) -> None:
    draw.rectangle((0, 0, PAGE_W, 18), fill=rgb(TEAL))
    draw.text((MARGIN, 48), title, font=font(42, bold=True), fill=rgb(NAVY))
    draw.text((MARGIN, 108), subtitle, font=font(23), fill=rgb(MUTED))
    draw.line((MARGIN, 158, PAGE_W - MARGIN, 158), fill=rgb(LINE), width=2)


def add_footer(draw: ImageDraw.ImageDraw, page_no: int) -> None:
    draw.line((MARGIN, PAGE_H - 62, PAGE_W - MARGIN, PAGE_H - 62), fill=rgb(LINE), width=2)
    draw.text(
        (MARGIN, PAGE_H - 48),
        "AR vs F2F region-free gaze analysis | Progress date: 28 July 2026",
        font=font(18),
        fill=rgb(MUTED),
    )
    page_text = f"{page_no} / 4"
    page_font = font(18, bold=True)
    draw.text(
        (PAGE_W - MARGIN - text_width(draw, page_text, page_font), PAGE_H - 48),
        page_text,
        font=page_font,
        fill=rgb(MUTED),
    )


def draw_method_card(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    week: str,
    title: str,
    body: str,
    status: str,
    kind: str,
    accent: str,
) -> None:
    x1, y1, x2, y2 = box
    rounded_box(draw, box, WHITE, LINE, radius=22, width=2)
    draw.rounded_rectangle((x1, y1, x1 + 13, y2), radius=7, fill=rgb(accent))
    draw.text((x1 + 32, y1 + 19), week, font=font(20, bold=True), fill=rgb(accent))
    pill_font = font(22, bold=True)
    pill_w = text_width(draw, status, pill_font) + 34
    status_pill(draw, x2 - pill_w - 20, y1 + 13, status, kind)
    draw.text((x1 + 32, y1 + 58), title, font=font(26, bold=True), fill=rgb(NAVY))
    draw_wrapped(
        draw,
        (x1 + 32, y1 + 104),
        body,
        font(19),
        INK,
        x2 - x1 - 62,
        line_gap=7,
        max_lines=5,
    )


def page_overview() -> Image.Image:
    image, draw = new_page()
    draw.rectangle((0, 0, PAGE_W, 238), fill=rgb(NAVY))
    draw.rectangle((0, 0, 24, 238), fill=rgb(TEAL))
    draw.text((MARGIN, 52), "Gaze Analysis Methods & Timeline", font=font(52, bold=True), fill=rgb(WHITE))
    draw.text(
        (MARGIN, 132),
        "AR vs Face-to-Face region-free gaze analysis | As of 28 July 2026",
        font=font(26),
        fill=rgb("#D6E4F0"),
    )

    rounded_box(draw, (MARGIN, 282, PAGE_W - MARGIN, 414), PALE_TEAL, TEAL, radius=24, width=2)
    status_pill(draw, MARGIN + 28, 309, "CURRENT", "done")
    draw.text(
        (MARGIN + 175, 302),
        "Weeks 1–5 completed; detector validation is next",
        font=font(31, bold=True),
        fill=rgb(NAVY),
    )
    draw.text(
        (MARGIN + 28, 357),
        "Week 5 I-VT/I-DT outputs are method diagnostics; formal AR–F2F behavioural statistics have not started.",
        font=font(21),
        fill=rgb(MUTED),
    )

    draw.text((MARGIN, 462), "12-week timeline", font=font(34, bold=True), fill=rgb(NAVY))
    labels = [
        ("W1", "Data audit"),
        ("W2", "Shortlist"),
        ("W3", "Pipeline"),
        ("W4", "Clean & align"),
        ("W5", "Event prototype"),
        ("W6", "Validate"),
        ("W7", "Core metrics"),
        ("W8", "Scanpath"),
        ("W9", "Statistics"),
        ("W10", "Robustness"),
        ("W11", "Write & plot"),
        ("W12", "Final QA"),
    ]
    gap = 12
    total_w = PAGE_W - 2 * MARGIN
    cell_w = (total_w - gap * 11) // 12
    y1, y2 = 530, 686
    for index, (week, label) in enumerate(labels):
        x1 = MARGIN + index * (cell_w + gap)
        x2 = x1 + cell_w
        completed = index < 5
        fill = TEAL if completed else WHITE
        outline = TEAL if completed else BLUE
        rounded_box(draw, (x1, y1, x2, y2), fill, outline, radius=18, width=3)
        draw.text((x1 + 15, y1 + 18), week, font=font(23, bold=True), fill=rgb(WHITE if completed else BLUE))
        draw_wrapped(
            draw,
            (x1 + 13, y1 + 65),
            label,
            font(18, bold=True),
            WHITE if completed else NAVY,
            cell_w - 24,
            line_gap=5,
            max_lines=3,
        )
    marker_x = MARGIN + 5 * (cell_w + gap) - gap // 2
    draw.line((marker_x, 502, marker_x, 716), fill=rgb(CORAL), width=5)
    draw.polygon([(marker_x - 12, 501), (marker_x + 12, 501), (marker_x, 519)], fill=rgb(CORAL))
    marker = "CURRENT"
    marker_font = font(18, bold=True)
    draw.text((marker_x - text_width(draw, marker, marker_font) // 2, 727), marker, font=marker_font, fill=rgb(CORAL))

    phases = [
        ("W1–3 | Research foundations", "Audit the data, shortlist methods, and define a common schema—without starting cleaning early.", PALE_BLUE, BLUE),
        ("W4 | Common time base", "50 Hz nearest-neighbour alignment, no interpolation, quality auditing, and reproducible outputs.", PALE_TEAL, TEAL),
        ("W5 | Angles & event prototype", "Angular mapping, gap segmentation, I-VT/I-DT prototypes, and threshold sensitivity.", PALE_AMBER, AMBER),
        ("W6–12 | Validation to submission", "Freeze the detector before metrics, statistics, robustness checks, writing, and final reproduction.", WHITE, BLUE),
    ]
    box_gap = 22
    box_w = (PAGE_W - 2 * MARGIN - 3 * box_gap) // 4
    y_top, y_bottom = 810, 1164
    for index, (title, body, fill, accent) in enumerate(phases):
        x1 = MARGIN + index * (box_w + box_gap)
        x2 = x1 + box_w
        rounded_box(draw, (x1, y_top, x2, y_bottom), fill, accent, radius=22, width=2)
        draw.rectangle((x1, y_top, x2, y_top + 12), fill=rgb(accent))
        draw_wrapped(draw, (x1 + 24, y_top + 35), title, font(24, bold=True), NAVY, box_w - 48, line_gap=7, max_lines=3)
        draw_wrapped(draw, (x1 + 24, y_top + 136), body, font(20), INK, box_w - 48, line_gap=9, max_lines=6)

    rounded_box(draw, (MARGIN, 1200, PAGE_W - MARGIN, 1375), PALE_CORAL, CORAL, radius=22, width=2)
    status_pill(draw, MARGIN + 25, 1224, "BOUNDARY", "warning")
    draw_wrapped(
        draw,
        (MARGIN + 190, 1217),
        "F2F angles use a device-specification approximation, and the AR axis convention remains provisional. Behavioural claims must wait for Week 6 validation, quality covariates, and Week 10 robustness checks.",
        font(22, bold=True),
        NAVY,
        PAGE_W - 2 * MARGIN - 220,
        line_gap=7,
        max_lines=4,
    )
    add_footer(draw, 1)
    return image


def page_applied_1_to_4() -> Image.Image:
    image, draw = new_page()
    add_header(draw, "Methods Applied | Weeks 1–4", "From dataset understanding to a common time base; cleaning began in Week 4")
    cards = [
        ("WEEK 1", "Dataset and schema audit", "Inventoried P2–P5 AR JSON, F2F TSV files, and videos; checked time, gaze, validity, pupil, and device-event fields.", "APPLIED", "done", BLUE),
        ("WEEK 1", "Descriptive signal-quality check", "Estimated sampling intervals, field availability, and valid-data availability; established a baseline without cleaning.", "APPLIED", "done", BLUE),
        ("WEEK 2", "Literature-guided shortlisting", "Selected I-VT/I-DT as first candidates and tiered fixation, saccade, main-sequence, and scanpath measures.", "DESIGN USED", "done", BLUE),
        ("WEEK 3", "Canonical schema + provenance", "Unified participant, condition, time, validity, raw/angular gaze, pupil, source, and processing-provenance fields.", "DESIGN USED", "done", BLUE),
        ("WEEK 4", "Validity masks and audit flags", "AR: valid status plus finite non-zero direction. F2F: finite X/Y, configurable (0,0) invalid rule. Retained cleaning_flags.", "APPLIED", "done", TEAL),
        ("WEEK 4", "Relative-timeline reconstruction", "AR uses frameNumber / nominal rate. F2F uses relative UTC milliseconds with rec_time as fallback.", "APPLIED", "done", TEAL),
        ("WEEK 4", "Conservative 50 Hz alignment", "20 ms grid; nearest valid sample within 10 ms; earlier sample wins a tie. No interpolation or smoothing.", "APPLIED", "done", TEAL),
        ("WEEK 4", "Comparable quality and reproducibility", "Compared common-grid valid coverage; retained invalid points; kept raw data read-only and independently validated v2 outputs.", "APPLIED", "done", TEAL),
    ]
    col_gap = 28
    card_w = (PAGE_W - 2 * MARGIN - col_gap) // 2
    row_gap = 24
    top = 194
    card_h = 284
    for index, card in enumerate(cards):
        col = index % 2
        row = index // 2
        x1 = MARGIN + col * (card_w + col_gap)
        y1 = top + row * (card_h + row_gap)
        draw_method_card(draw, (x1, y1, x1 + card_w, y1 + card_h), *card)
    add_footer(draw, 2)
    return image


def page_applied_week5() -> Image.Image:
    image, draw = new_page()
    add_header(draw, "Methods Applied | Week 5", "Common angles, gap segmentation, and detector prototypes; parameters are not frozen")
    cards = [
        ("WEEK 5", "Common angular representation", "AR: gazeForward to azimuth/elevation under provisional +z forward, +y up axes. F2F: 1920×1080, 116°×60° pinhole approximation.", "PENDING", "prototype", AMBER),
        ("WEEK 5", "F2F scene-frame bounds check", "Rejected coordinates outside the verified 1920×1080 scene frame for angular analysis without changing the Week 4 v2 baseline.", "APPLIED", "done", TEAL),
        ("WEEK 5", "Gap segmentation", "Any invalid 50 Hz point starts a new segment; maximum within-segment gap is 30 ms; sub-100 ms segments remain documented.", "APPLIED", "done", TEAL),
        ("WEEK 5", "Angular distance and velocity", "Both conditions share one great-circle angular-distance calculation, divided by the inter-sample interval.", "APPLIED", "done", TEAL),
        ("WEEK 5", "I-VT velocity threshold", "30/60/90°/s; 60°/s is only the diagnostic centre value; minimum fixation 100 ms and saccade 20 ms.", "PROTOTYPE", "prototype", AMBER),
        ("WEEK 5", "I-DT dispersion threshold", "1.0/1.5/2.0°; 1.5° is only the diagnostic centre value; minimum fixation 100 ms; outputs fixation only.", "PROTOTYPE", "prototype", AMBER),
        ("WEEK 5", "Threshold-sensitivity analysis", "Six candidate settings across eight recordings produced 48 recording-by-parameter summaries of detector dependence.", "APPLIED", "done", BLUE),
        ("CURRENT", "Behavioural interpretation disabled", "P2 is highly fragmented; P2/P5 lose angular coverage; some velocities contain extreme jumps. Event counts remain diagnostics.", "NO CLAIM", "warning", CORAL),
    ]
    col_gap = 28
    card_w = (PAGE_W - 2 * MARGIN - col_gap) // 2
    row_gap = 24
    top = 194
    card_h = 284
    for index, card in enumerate(cards):
        col = index % 2
        row = index // 2
        x1 = MARGIN + col * (card_w + col_gap)
        y1 = top + row * (card_h + row_gap)
        draw_method_card(draw, (x1, y1, x1 + card_w, y1 + card_h), *card)
    add_footer(draw, 3)
    return image


def draw_plan_row(
    draw: ImageDraw.ImageDraw,
    y: int,
    week: str,
    title: str,
    methods: str,
    output: str,
    gate: str,
    alternate: bool,
) -> None:
    widths = [132, 254, 690, 425, 421]
    height = 144
    fill = WHITE if not alternate else "#F1F5F9"
    x = MARGIN
    for width in widths:
        draw.rectangle((x, y, x + width, y + height), fill=rgb(fill), outline=rgb(LINE), width=2)
        x += width
    draw.text((MARGIN + 28, y + 49), week, font=font(25, bold=True), fill=rgb(BLUE))
    x = MARGIN + widths[0]
    draw_wrapped(draw, (x + 18, y + 16), title, font(20, bold=True), NAVY, widths[1] - 36, line_gap=6, max_lines=4)
    x += widths[1]
    draw_wrapped(draw, (x + 18, y + 12), methods, font(17), INK, widths[2] - 36, line_gap=5, max_lines=5)
    x += widths[2]
    draw_wrapped(draw, (x + 18, y + 12), output, font(17), INK, widths[3] - 36, line_gap=5, max_lines=5)
    x += widths[3]
    draw_wrapped(draw, (x + 18, y + 12), gate, font(17), MUTED, widths[4] - 36, line_gap=5, max_lines=5)


def page_future() -> Image.Image:
    image, draw = new_page()
    add_header(draw, "Planned Methods & Timeline | Weeks 6–12", "Not yet executed; inferential methods will be frozen after detector and study-design decisions")
    widths = [132, 254, 690, 425, 421]
    headers = ["Week", "Stage", "Planned methods", "Expected deliverable", "Condition before progression"]
    x = MARGIN
    y = 190
    for width, label in zip(widths, headers):
        draw.rectangle((x, y, x + width, y + 64), fill=rgb(NAVY), outline=rgb(WHITE), width=2)
        header_font = font(18, bold=True)
        tx = x + max(10, (width - text_width(draw, label, header_font)) // 2)
        draw.text((tx, y + 17), label, font=header_font, fill=rgb(WHITE))
        x += width

    rows = [
        ("W6", "Detector validation", "Use Dikablis labels only as a sanity check; inspect speed distributions, extreme jumps, threshold agreement, and smoothing only if justified.", "Validation report, parameter comparison, and a defensible primary configuration.", "Confirm F2F approximation, AR axes, and the P2 strategy."),
        ("W7", "Core event metrics", "Fixation duration/dispersion; saccade amplitude/duration/peak velocity; main-sequence diagnostic.", "Participant-by-condition core metrics and diagnostic figures.", "Detector configuration is stable and fully documented."),
        ("W8", "Scanpath metrics", "Fixation-centroid path length, step distribution, and directional bias; entropy/recurrence only if the core pipeline is stable.", "Region-free scanpath metrics and figures.", "Core events and coordinate framework are stable."),
        ("W9", "Statistical comparison", "Confirm paired/unpaired design; use participant-level, distribution-appropriate models with coverage/fragmentation quality covariates.", "First condition-comparison and quality-control models.", "Pairing and task-phase comparability are confirmed."),
        ("W10", "Robustness analysis", "Repeat detector thresholds; compare with/without P2; compare angular metrics with restricted, calibration-independent metrics.", "Threshold, leave-one-participant-out, and calibration-sensitivity report.", "Interpret only results stable under reasonable specifications."),
        ("W11", "Writing and figures", "Generate reproducible method diagrams, quality tables, and metric figures; draft Methods, Results, and Limitations.", "Dissertation figures, tables, and chapter drafts.", "Every reported value is backed by scripted output."),
        ("W12", "Final verification", "Rerun from a clean environment; cross-check dissertation values; separate behavioural evidence from hardware/signal artefacts.", "Final verification record, submission, and supervisor handover.", "End-to-end reproducibility and complete limitations."),
    ]
    y += 64
    for index, row in enumerate(rows):
        draw_plan_row(draw, y, *row, alternate=bool(index % 2))
        y += 144

    rounded_box(draw, (MARGIN, 1282, PAGE_W - MARGIN, 1390), PALE_AMBER, AMBER, radius=18, width=2)
    status_pill(draw, MARGIN + 20, 1314, "DEFERRED", "defer")
    draw.text(
        (MARGIN + 166, 1307),
        "Microsaccades (50–59 Hz is insufficient); smooth pursuit, AOI transitions, semantic scanpath similarity; fixed smoothing needs Week 6 evidence.",
        font=font(18, bold=True),
        fill=rgb(NAVY),
    )
    add_footer(draw, 4)
    return image


def save_pdf(output: Path, preview_dir: Path | None) -> None:
    pages = [page_overview(), page_applied_1_to_4(), page_applied_week5(), page_future()]
    output.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(
        output,
        "PDF",
        resolution=180.0,
        save_all=True,
        append_images=pages[1:],
        quality=92,
        subsampling=0,
    )
    if preview_dir is not None:
        preview_dir.mkdir(parents=True, exist_ok=True)
        for index, page in enumerate(pages, start=1):
            page.save(preview_dir / f"page_{index}.png", optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the English gaze-method inventory and timeline PDF.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--preview-dir", type=Path)
    args = parser.parse_args()
    save_pdf(args.output.resolve(), args.preview_dir.resolve() if args.preview_dir else None)
    print(args.output.resolve())


if __name__ == "__main__":
    main()
