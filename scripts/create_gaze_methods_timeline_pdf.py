from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


PAGE_W = 2104
PAGE_H = 1488
MARGIN = 92

NAVY = "#102A43"
BLUE = "#276FBF"
TEAL = "#2A9D8F"
AMBER = "#E9C46A"
CORAL = "#E76F51"
INK = "#172B4D"
MUTED = "#5D6B7A"
LINE = "#D8E2EC"
PALE_BLUE = "#EAF3FB"
PALE_TEAL = "#EAF7F4"
PALE_AMBER = "#FFF6DD"
PALE_CORAL = "#FDEDEA"
PAPER = "#F7F9FC"
WHITE = "#FFFFFF"

FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REGULAR
    return ImageFont.truetype(str(path), size=size, index=0)


def rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> int:
    if not text:
        return 0
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0]


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    word = ""
    for char in text:
        is_ascii_word = char.isascii() and (char.isalnum() or char in "-_/+.°×%='`():")
        if is_ascii_word:
            word += char
        else:
            if word:
                tokens.append(word)
                word = ""
            tokens.append(char)
    if word:
        tokens.append(word)
    return tokens


def wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if paragraph == "":
            lines.append("")
            continue
        current = ""
        for token in tokenize(paragraph):
            trial = current + token
            if current and text_width(draw, trial, font) > max_width:
                if token in "，。；：！？、）》】”’":
                    current += token
                else:
                    lines.append(current.rstrip())
                    current = token.lstrip()
            else:
                current = trial
        if current:
            lines.append(current.rstrip())
    return lines


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: str,
    max_width: int,
    line_gap: int = 8,
    max_lines: int | None = None,
) -> int:
    lines = wrap_text(draw, text, font, max_width)
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        ellipsis = "…"
        while lines[-1] and text_width(draw, lines[-1] + ellipsis, font) > max_width:
            lines[-1] = lines[-1][:-1]
        lines[-1] += ellipsis
    x, y = xy
    ascent, descent = font.getmetrics()
    line_height = ascent + descent + line_gap
    for line in lines:
        draw.text((x, y), line, font=font, fill=rgb(fill))
        y += line_height
    return y


def rounded_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: str,
    outline: str = LINE,
    radius: int = 22,
    width: int = 2,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=rgb(fill), outline=rgb(outline), width=width)


def status_pill(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, kind: str) -> int:
    styles = {
        "done": (TEAL, WHITE),
        "prototype": (AMBER, NAVY),
        "plan": (BLUE, WHITE),
        "defer": (MUTED, WHITE),
        "warning": (CORAL, WHITE),
    }
    fill, color = styles[kind]
    font = get_font(22, bold=True)
    w = text_width(draw, text, font) + 34
    draw.rounded_rectangle((x, y, x + w, y + 38), radius=19, fill=rgb(fill))
    draw.text((x + 17, y + 4), text, font=font, fill=rgb(color))
    return w


def add_header(draw: ImageDraw.ImageDraw, title: str, subtitle: str) -> None:
    draw.rectangle((0, 0, PAGE_W, 18), fill=rgb(TEAL))
    draw.text((MARGIN, 52), title, font=get_font(42, bold=True), fill=rgb(NAVY))
    draw.text((MARGIN, 112), subtitle, font=get_font(23), fill=rgb(MUTED))
    draw.line((MARGIN, 158, PAGE_W - MARGIN, 158), fill=rgb(LINE), width=2)


def add_footer(draw: ImageDraw.ImageDraw, page_no: int) -> None:
    draw.line((MARGIN, PAGE_H - 62, PAGE_W - MARGIN, PAGE_H - 62), fill=rgb(LINE), width=2)
    draw.text(
        (MARGIN, PAGE_H - 48),
        "AR vs F2F region-free 凝视分析 | 进度截止 2026-07-28",
        font=get_font(18),
        fill=rgb(MUTED),
    )
    page_text = f"{page_no} / 4"
    font = get_font(18, bold=True)
    draw.text(
        (PAGE_W - MARGIN - text_width(draw, page_text, font), PAGE_H - 48),
        page_text,
        font=font,
        fill=rgb(MUTED),
    )


def new_page() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (PAGE_W, PAGE_H), rgb(PAPER))
    return image, ImageDraw.Draw(image)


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
    draw.text((x1 + 32, y1 + 19), week, font=get_font(20, bold=True), fill=rgb(accent))
    pill_w = status_pill(draw, x2 - 168, y1 + 13, status, kind)
    if pill_w > 150:
        # Keep long status labels aligned to the right edge.
        status_pill(draw, x2 - pill_w - 18, y1 + 13, status, kind)
        draw.rectangle((x2 - 168, y1 + 13, x2, y1 + 55), fill=rgb(WHITE))
        status_pill(draw, x2 - pill_w - 18, y1 + 13, status, kind)
    draw.text((x1 + 32, y1 + 58), title, font=get_font(27, bold=True), fill=rgb(NAVY))
    draw_wrapped(
        draw,
        (x1 + 32, y1 + 104),
        body,
        get_font(20),
        INK,
        x2 - x1 - 62,
        line_gap=7,
        max_lines=4,
    )


def page_overview() -> Image.Image:
    image, draw = new_page()
    draw.rectangle((0, 0, PAGE_W, 238), fill=rgb(NAVY))
    draw.rectangle((0, 0, 24, 238), fill=rgb(TEAL))
    draw.text((MARGIN, 54), "凝视分析方法清单与时间表", font=get_font(54, bold=True), fill=rgb(WHITE))
    draw.text(
        (MARGIN, 132),
        "AR 与 Face-to-Face 条件的 region-free gaze analysis｜截至 2026-07-28",
        font=get_font(26),
        fill=rgb("#D6E4F0"),
    )

    rounded_box(draw, (MARGIN, 282, PAGE_W - MARGIN, 414), PALE_TEAL, TEAL, radius=24, width=2)
    status_pill(draw, MARGIN + 28, 309, "当前进度", "done")
    draw.text((MARGIN + 188, 302), "第 1–5 周已完成；当前位于 detector 验证之前", font=get_font(31, bold=True), fill=rgb(NAVY))
    draw.text(
        (MARGIN + 28, 357),
        "第 5 周的 I-VT / I-DT 结果是方法诊断；尚未进行正式 AR–F2F 行为差异统计。",
        font=get_font(22),
        fill=rgb(MUTED),
    )

    draw.text((MARGIN, 462), "12 周时间表", font=get_font(34, bold=True), fill=rgb(NAVY))

    labels = [
        ("W1", "数据审计"),
        ("W2", "方法筛选"),
        ("W3", "管线设计"),
        ("W4", "清洗对齐"),
        ("W5", "事件原型"),
        ("W6", "验证参数"),
        ("W7", "核心指标"),
        ("W8", "Scanpath"),
        ("W9", "统计比较"),
        ("W10", "稳健性"),
        ("W11", "写作图表"),
        ("W12", "最终验证"),
    ]
    gap = 12
    total_w = PAGE_W - 2 * MARGIN
    cell_w = (total_w - gap * 11) // 12
    y1, y2 = 530, 686
    for i, (week, label) in enumerate(labels):
        x1 = MARGIN + i * (cell_w + gap)
        x2 = x1 + cell_w
        done = i < 5
        fill = TEAL if done else WHITE
        outline = TEAL if done else BLUE
        rounded_box(draw, (x1, y1, x2, y2), fill, outline, radius=18, width=3)
        draw.text((x1 + 17, y1 + 20), week, font=get_font(24, bold=True), fill=rgb(WHITE if done else BLUE))
        draw_wrapped(
            draw,
            (x1 + 15, y1 + 66),
            label,
            get_font(22, bold=True),
            WHITE if done else NAVY,
            cell_w - 28,
            line_gap=5,
            max_lines=2,
        )
    marker_x = MARGIN + 5 * (cell_w + gap) - gap // 2
    draw.line((marker_x, 502, marker_x, 716), fill=rgb(CORAL), width=5)
    draw.polygon([(marker_x - 12, 501), (marker_x + 12, 501), (marker_x, 519)], fill=rgb(CORAL))
    draw.text((marker_x - 58, 727), "当前边界", font=get_font(20, bold=True), fill=rgb(CORAL))

    phases = [
        ("W1–3｜研究基础", "审计数据、筛选方法、统一 schema；不提前做清洗。", PALE_BLUE, BLUE),
        ("W4｜共同时间基线", "50 Hz 最近邻对齐、无插值、质量审计与可复现输出。", PALE_TEAL, TEAL),
        ("W5｜共同角度与事件原型", "角度映射、gap 分段、I-VT/I-DT 与阈值敏感性。", PALE_AMBER, AMBER),
        ("W6–12｜验证到提交", "先冻结 detector，再做指标、统计、稳健性、写作与复现。", WHITE, BLUE),
    ]
    box_gap = 22
    box_w = (PAGE_W - 2 * MARGIN - 3 * box_gap) // 4
    y_top, y_bottom = 810, 1164
    for i, (title, body, fill, accent) in enumerate(phases):
        x1 = MARGIN + i * (box_w + box_gap)
        x2 = x1 + box_w
        rounded_box(draw, (x1, y_top, x2, y_bottom), fill, accent, radius=22, width=2)
        draw.rectangle((x1, y_top, x2, y_top + 12), fill=rgb(accent))
        draw_wrapped(draw, (x1 + 24, y_top + 35), title, get_font(26, bold=True), NAVY, box_w - 48, line_gap=7, max_lines=2)
        draw_wrapped(draw, (x1 + 24, y_top + 121), body, get_font(22), INK, box_w - 48, line_gap=10, max_lines=5)

    rounded_box(draw, (MARGIN, 1200, PAGE_W - MARGIN, 1375), PALE_CORAL, CORAL, radius=22, width=2)
    status_pill(draw, MARGIN + 25, 1224, "解释边界", "warning")
    draw_wrapped(
        draw,
        (MARGIN + 177, 1219),
        "F2F 角度是基于设备规格的近似；AR 坐标轴仍待确认。任何行为结论必须等到第 6 周验证、质量协变量与第 10 周稳健性分析之后。",
        get_font(23, bold=True),
        NAVY,
        PAGE_W - 2 * MARGIN - 206,
        line_gap=7,
        max_lines=3,
    )
    add_footer(draw, 1)
    return image


def page_applied_1_to_4() -> Image.Image:
    image, draw = new_page()
    add_header(draw, "已应用的方法｜第 1–4 周", "从数据理解到共同时间基线；第 4 周才正式进入清洗与对齐")
    cards = [
        ("第1周", "数据与 schema 审计", "盘点 P2–P5 的 AR JSON、F2F TSV/视频；检查时间、凝视、有效性、瞳孔和设备事件字段。", "已应用", "done", BLUE),
        ("第1周", "描述性信号质量检查", "估计采样间隔、字段可用性和有效数据比例；只建立质量基线，不进行清洗。", "已应用", "done", BLUE),
        ("第2周", "文献驱动的方法筛选", "选择 I-VT / I-DT 为首批候选；将 fixation、saccade、main sequence、scanpath 指标分层。", "设计已用", "done", BLUE),
        ("第3周", "Canonical schema + provenance", "统一 participant、condition、time、validity、raw/angular gaze、pupil 与处理来源字段。", "设计已用", "done", BLUE),
        ("第4周", "有效性掩码与审计标记", "AR 要求状态有效且方向有限非零；F2F 要求 X/Y 有限，(0,0) 可配置为无效；保留 cleaning_flags。", "已应用", "done", TEAL),
        ("第4周", "相对时间轴重建", "AR 用 frameNumber / nominal rate；F2F 用相对 UTC 毫秒，rec_time 作为 fallback。", "已应用", "done", TEAL),
        ("第4周", "50 Hz 最近邻对齐", "20 ms 网格；10 ms 容差内匹配最近有效源样本；等距取更早样本；不插值、不平滑。", "已应用", "done", TEAL),
        ("第4周", "可比质量指标与复现", "使用共同 50 Hz 有效覆盖率比较条件；保留无效网格点、原始数据只读，v2 输出独立验证。", "已应用", "done", TEAL),
    ]
    col_gap = 28
    card_w = (PAGE_W - 2 * MARGIN - col_gap) // 2
    row_gap = 24
    top = 194
    card_h = 284
    for idx, card in enumerate(cards):
        col = idx % 2
        row = idx // 2
        x1 = MARGIN + col * (card_w + col_gap)
        y1 = top + row * (card_h + row_gap)
        draw_method_card(draw, (x1, y1, x1 + card_w, y1 + card_h), *card)

    add_footer(draw, 2)
    return image


def page_applied_week5() -> Image.Image:
    image, draw = new_page()
    add_header(draw, "已应用的方法｜第 5 周", "共同角度参考框架、gap 分段与事件 detector 原型；参数尚未冻结")
    cards = [
        ("第5周", "共同角度表示", "AR：gazeForward → azimuth/elevation（+z forward、+y up 待确认）。F2F：1920×1080、116°×60° pinhole 近似。", "待确认", "prototype", AMBER),
        ("第5周", "F2F 画面边界检查", "角度分析前排除 1920×1080 画面外坐标；不修改第 4 周 v2 基线。", "已应用", "done", TEAL),
        ("第5周", "Gap 分段", "50 Hz 网格出现无效点即开始新段；最大连续 gap 30 ms；短于 100 ms 的片段保留但不进入 fixation 窗口。", "已应用", "done", TEAL),
        ("第5周", "球面角距离与角速度", "两种条件共享 great-circle angular distance 计算，再除以相邻样本时间间隔。", "已应用", "done", TEAL),
        ("第5周", "I-VT 速度阈值法", "30 / 60 / 90°/s；60°/s 仅为诊断中心值；最短 fixation 100 ms、saccade 20 ms。", "原型", "prototype", AMBER),
        ("第5周", "I-DT 离散度阈值法", "1.0 / 1.5 / 2.0°；1.5°仅为诊断中心值；最短 fixation 100 ms；只输出 fixation。", "原型", "prototype", AMBER),
        ("第5周", "阈值敏感性分析", "6 组候选参数 × 8 段记录，共 48 条 recording-by-parameter 摘要；量化 detector 的参数依赖。", "已应用", "done", BLUE),
        ("当前", "行为解释暂不启用", "P2 高度碎片化，P2/P5 角度覆盖下降，部分速度存在极端跳点；当前事件数只用于方法诊断。", "不可下结论", "warning", CORAL),
    ]
    col_gap = 28
    card_w = (PAGE_W - 2 * MARGIN - col_gap) // 2
    row_gap = 24
    top = 194
    card_h = 284
    for idx, card in enumerate(cards):
        col = idx % 2
        row = idx // 2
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
    x0 = MARGIN
    widths = [132, 254, 690, 425, 421]
    height = 144
    fill = WHITE if not alternate else "#F1F5F9"
    x = x0
    for width in widths:
        draw.rectangle((x, y, x + width, y + height), fill=rgb(fill), outline=rgb(LINE), width=2)
        x += width
    week_font = get_font(25, bold=True)
    draw.text((x0 + 28, y + 49), week, font=week_font, fill=rgb(BLUE))
    x = x0 + widths[0]
    draw_wrapped(draw, (x + 18, y + 19), title, get_font(22, bold=True), NAVY, widths[1] - 36, line_gap=7, max_lines=3)
    x += widths[1]
    draw_wrapped(draw, (x + 18, y + 14), methods, get_font(19), INK, widths[2] - 36, line_gap=6, max_lines=4)
    x += widths[2]
    draw_wrapped(draw, (x + 18, y + 14), output, get_font(19), INK, widths[3] - 36, line_gap=6, max_lines=4)
    x += widths[3]
    draw_wrapped(draw, (x + 18, y + 14), gate, get_font(19), MUTED, widths[4] - 36, line_gap=6, max_lines=4)


def page_future() -> Image.Image:
    image, draw = new_page()
    add_header(draw, "未来计划方法与时间表｜第 6–12 周", "计划尚未执行；具体统计检验会在配对关系、任务阶段和 detector 参数确认后再冻结")

    widths = [132, 254, 690, 425, 421]
    headers = ["周次", "阶段", "计划应用的方法", "预期产出", "进入下一阶段前的条件"]
    x = MARGIN
    y = 190
    for width, label in zip(widths, headers):
        draw.rectangle((x, y, x + width, y + 64), fill=rgb(NAVY), outline=rgb(WHITE), width=2)
        font = get_font(20, bold=True)
        tx = x + max(12, (width - text_width(draw, label, font)) // 2)
        draw.text((tx, y + 16), label, font=font, fill=rgb(WHITE))
        x += width

    rows = [
        ("W6", "Detector 验证", "Dikablis 自带事件字段只作 sanity check；检查角速度分布、极端跳点与阈值一致性；有证据时才选择透明平滑规则。", "验证报告、候选参数对比、可辩护的主配置。", "确认 F2F 近似角度、AR 轴约定和 P2 处理策略。"),
        ("W7", "核心事件指标", "Fixation duration/dispersion；saccade amplitude/duration/peak velocity；main-sequence 诊断。", "参与者×条件核心指标表与诊断图。", "Detector 配置稳定且参数记录完整。"),
        ("W8", "Scanpath 指标", "Fixation-centroid scanpath length、step distribution、directional bias；核心管线稳定时再加 entropy/recurrence。", "Region-free scanpath 指标表与图。", "核心事件与坐标框架稳定。"),
        ("W9", "统计比较", "先确认 paired/unpaired 设计；做参与者层面、分布适配的模型；纳入 coverage/fragmentation 等质量协变量。", "首版条件比较与质量控制模型。", "配对关系与任务阶段可比性获确认。"),
        ("W10", "稳健性分析", "重复 detector 阈值；比较包含/排除 P2；比较角度指标与不依赖角度标定的受限指标。", "阈值、留一参与者和标定依赖敏感性报告。", "只有方向在合理设定下稳定时才解释。"),
        ("W11", "写作与图表", "生成可复现的方法图、质量表和指标图；撰写 Methods、Results、Limitations。", "论文图表与章节草稿。", "所有报告值由脚本输出支撑。"),
        ("W12", "最终验证", "从干净环境重跑；逐项核对论文数值；区分行为证据与硬件/信号伪影。", "最终验证记录、提交和导师交接包。", "全流程可复现，限制说明完整。"),
    ]
    y += 64
    for idx, row in enumerate(rows):
        draw_plan_row(draw, y, *row, alternate=bool(idx % 2))
        y += 144

    rounded_box(draw, (MARGIN, 1282, PAGE_W - MARGIN, 1390), PALE_AMBER, AMBER, radius=18, width=2)
    status_pill(draw, MARGIN + 20, 1314, "暂缓", "defer")
    draw.text(
        (MARGIN + 122, 1307),
        "Microsaccade（50–59 Hz 不足）；smooth pursuit、AOI transition、语义 scanpath similarity；固定平滑方案需先有第 6 周证据。",
        font=get_font(20, bold=True),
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
    parser = argparse.ArgumentParser(description="Create the Chinese gaze-method inventory and timeline PDF.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--preview-dir", type=Path)
    args = parser.parse_args()
    save_pdf(args.output.resolve(), args.preview_dir.resolve() if args.preview_dir else None)
    print(args.output.resolve())


if __name__ == "__main__":
    main()
