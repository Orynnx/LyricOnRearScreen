from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "manifest.xml"
OUTPUT_DIR = ROOT / "rendered"
WIDTH = 904
HEIGHT = 572
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")
BREAK_CHARACTERS = "，, "


@dataclass(frozen=True)
class Scenario:
    slug: str
    label: str
    title: str
    artist: str


@dataclass(frozen=True)
class LayoutResult:
    text: str
    lines: tuple[str, ...]
    size: int
    line_count: int
    ellipsized: bool
    balanced: bool


SCENARIOS = (
    Scenario("ordinary", "普通曲名 · 单行", "Men On The Moon", "Chelsea Cutler"),
    Scenario("single_boundary", "临界单行 · 实测降字号", "Men On The Moon!", "Chelsea Cutler"),
    Scenario("chinese_two", "中文 · 两行自然换行", "看天色清朗尚有时间对饮且共醉", "柳叶笺 - 朱彦安/张诗莉"),
    Scenario("english_two", "英文 · 两行自然换行", "Everything I Wanted — Billie Eilish", "Billie Eilish"),
    Scenario("mixed_comma", "中英逗号与空格 · 两行平衡", "作曲: Spencer Combs, Palmer", "Love You Well - Secret Nation"),
    Scenario("chinese_three", "中文长文本 · 三行", "故事的小黄花从出生那年就飘着童年的荡秋千随记忆一直晃到现在", "晴天 - 周杰伦"),
    Scenario("extra_long", "超长文本 · 三行二分省略", "【本作品声明，著作权权利保留。未经著作权人书面许可，不得以任何方式复制传播或公开展示本作品的全部或部分内容】", "从未见过的海（影视原声）- 告五人"),
    Scenario("long_artist", "超长作者 · 单行时自适应", "晚安", "An exceptionally long artist credit / Featuring Another Artist / Live Orchestra"),
)


def named_nodes(root: ET.Element) -> dict[str, ET.Element]:
    return {node.attrib["name"]: node for node in root.iter() if "name" in node.attrib}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REGULAR), max(8, size))


def text_width(draw: ImageDraw.ImageDraw, value: str, text_font: ImageFont.FreeTypeFont) -> float:
    return draw.textlength(value, font=text_font)


def maximum_fitting_prefix(
    draw: ImageDraw.ImageDraw,
    value: str,
    text_font: ImageFont.FreeTypeFont,
    max_width: int,
) -> int:
    low = 0
    high = len(value)
    while low < high:
        middle = (low + high + 1) // 2
        if text_width(draw, value[:middle], text_font) <= max_width:
            low = middle
        else:
            high = middle - 1
    return max(1, low)


def natural_wrap(
    draw: ImageDraw.ImageDraw,
    value: str,
    text_font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    """Approximate Android/MAML wrapping without inserting layout-time newlines."""
    lines: list[str] = []
    paragraphs = value.split("\n")
    for paragraph in paragraphs:
        remaining = paragraph.strip()
        if not remaining:
            lines.append("")
            continue
        while remaining:
            if text_width(draw, remaining, text_font) <= max_width:
                lines.append(remaining)
                break

            end = maximum_fitting_prefix(draw, remaining, text_font, max_width)
            prefix = remaining[:end]
            break_at = max(prefix.rfind(character) for character in BREAK_CHARACTERS)
            if break_at > 0:
                candidate_end = break_at + 1
                candidate_width = text_width(draw, remaining[:candidate_end], text_font)
                if candidate_width >= max_width * 0.55:
                    end = candidate_end

            line = remaining[:end].rstrip()
            lines.append(line or remaining[:end])
            remaining = remaining[end:].lstrip()
    return lines


def balanced_two_line_text(
    draw: ImageDraw.ImageDraw,
    value: str,
    text_font: ImageFont.FreeTypeFont,
    max_width: int,
) -> tuple[str, bool]:
    target = len(value) // 2
    prefix = value[: target + 1]
    break_at = max(prefix.rfind(character) for character in BREAK_CHARACTERS)
    if break_at <= 0:
        return value, False

    left = value[: break_at + 1].rstrip()
    right = value[break_at + 1 :].lstrip()
    left_width = text_width(draw, left, text_font)
    right_width = text_width(draw, right, text_font)
    if (
        left
        and right
        and left_width <= max_width * 0.98
        and right_width <= max_width * 0.98
        and left_width >= max_width * 0.55
        and right_width >= max_width * 0.55
    ):
        return f"{left}\n{right}", True
    return value, False


def fits_lines(
    draw: ImageDraw.ImageDraw,
    value: str,
    logical_size: int,
    max_width: int,
    maximum_lines: int,
    sr: float,
) -> bool:
    candidate_font = font(round(logical_size * sr), bold=True)
    return len(natural_wrap(draw, value, candidate_font, max_width)) <= maximum_lines


def ellipsized_prefix(
    draw: ImageDraw.ImageDraw,
    value: str,
    max_width: int,
    sr: float,
) -> str:
    low = 0
    high = len(value)
    iterations = 0
    while low < high and iterations < 12:
        middle = (low + high + 1) // 2
        candidate = value[:middle] + "…"
        if fits_lines(draw, candidate, 13, max_width, 3, sr):
            low = middle
        else:
            high = middle - 1
        iterations += 1
    return value[:low] + "…"


def measured_layout(
    draw: ImageDraw.ImageDraw,
    value: str,
    max_width: int,
    sr: float,
) -> LayoutResult:
    for size in (20, 19, 18, 17):
        if fits_lines(draw, value, size, max_width, 1, sr):
            text_font = font(round(size * sr), bold=True)
            lines = tuple(natural_wrap(draw, value, text_font, max_width))
            return LayoutResult(value, lines, size, 1, False, False)

    for size in (20, 19, 18, 17, 16):
        if fits_lines(draw, value, size, max_width, 2, sr):
            text_font = font(round(size * sr), bold=True)
            prepared, balanced = balanced_two_line_text(draw, value, text_font, max_width)
            lines = tuple(natural_wrap(draw, prepared, text_font, max_width))
            return LayoutResult(prepared, lines, size, 2, False, balanced)

    for size in (16, 15, 14, 13):
        if fits_lines(draw, value, size, max_width, 3, sr):
            text_font = font(round(size * sr), bold=True)
            lines = tuple(natural_wrap(draw, value, text_font, max_width))
            return LayoutResult(value, lines, size, 3, False, False)

    prepared = ellipsized_prefix(draw, value, max_width, sr)
    text_font = font(round(13 * sr), bold=True)
    lines = tuple(natural_wrap(draw, prepared, text_font, max_width)[:3])
    return LayoutResult(prepared, lines, 13, 3, True, False)


def fitted_font(
    draw: ImageDraw.ImageDraw,
    value: str,
    max_size: int,
    min_size: int,
    max_width: int,
) -> ImageFont.FreeTypeFont:
    for size in range(max_size, min_size - 1, -1):
        candidate = font(size)
        if text_width(draw, value, candidate) <= max_width * 0.96:
            return candidate
    return font(min_size)


def draw_gradient_background() -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), "#202833")
    glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    painter = ImageDraw.Draw(glow)
    painter.ellipse((230, -170, 850, 450), fill=(68, 107, 156, 210))
    painter.ellipse((520, 120, 1110, 720), fill=(97, 66, 125, 155))
    painter.ellipse((180, 280, 720, 820), fill=(40, 120, 125, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(105))
    return Image.alpha_composite(image.convert("RGBA"), glow)


def draw_album(image: Image.Image, x: int, y: int, size: int, alpha: int = 255) -> None:
    icon = Image.open(ROOT / "assets" / "icon_default.png").convert("RGBA")
    icon = icon.resize((size, size), Image.Resampling.LANCZOS)
    if alpha != 255:
        icon.putalpha(icon.getchannel("A").point(lambda value: value * alpha // 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size, size), radius=int(size * 0.19), fill=alpha)
    image.paste(icon, (x, y), mask)


def draw_controls(draw: ImageDraw.ImageDraw, x: int, y: int, sr: float) -> None:
    size = int(48 * sr)
    centers = (x + size // 2, x + int(72.5 * sr) + size // 2, x + int(147 * sr) + size // 2)
    cy = y + size // 2
    for cx in centers:
        draw.ellipse((cx - size // 2, cy - size // 2, cx + size // 2, cy + size // 2), fill=(255, 255, 255, 28))

    stroke = max(5, int(2.2 * sr))
    left, middle, right = centers
    draw.polygon(((left + 16, cy - 25), (left - 19, cy), (left + 16, cy + 25)), fill="white")
    draw.polygon(((middle - 15, cy - 29), (middle + 27, cy), (middle - 15, cy + 29)), fill="white")
    draw.polygon(((right - 16, cy - 25), (right + 19, cy), (right - 16, cy + 25)), fill="white")
    draw.line((left - 25, cy - 29, left - 25, cy + 29), fill="white", width=stroke)
    draw.line((right + 25, cy - 29, right + 25, cy + 29), fill="white", width=stroke)


def render(root: ET.Element, scenario: Scenario, aod: bool = False) -> tuple[Image.Image, LayoutResult]:
    if root.tag != "Widget" or root.attrib.get("version") != "2":
        raise ValueError("manifest.xml 必须是 Widget v2")

    image = draw_gradient_background()
    draw = ImageDraw.Draw(image)
    sr = WIDTH / 334
    scale_x = sr
    scale_y = 440 / 150
    scale = WIDTH / 336
    safe_left = WIDTH * ((904 - 625) / 904) + 8 * scale - 10 * scale
    part_x = int(safe_left + 20 * scale_x)
    part_y = int((53 if aod else 22) * scale_y)
    album_size = int((58 if aod else 66) * sr)
    album_margin = int((67.5 if aod else 10) * sr)
    album_x = part_x + album_margin
    album_y = part_y
    info_width = int(173 * scale_x)
    normal_info_x = part_x + int(10 * sr)
    button_y = int(162 * scale_y)

    layout = measured_layout(draw, scenario.title, info_width, sr)
    title_size = round(layout.size * sr)
    title_font = font(title_size, bold=True)
    line_box = title_font.getbbox("国Ag")
    glyph_height = line_box[3] - line_box[1]
    line_step = max(1, round(glyph_height * 0.92))
    title_height = glyph_height + line_step * (layout.line_count - 1) + round(2 * scale_y)

    title_box_y = int(3 * scale_y) if layout.line_count == 1 else -int(8 * scale_y)
    if aod:
        cover_gap = max(
            int((17 if layout.line_count == 1 else 8) * scale_y),
            int((0.30 if layout.line_count == 1 else 0.14) * album_size),
        )
    elif layout.line_count == 1:
        cover_gap = max(int(18 * scale_y), int(0.28 * album_size))
    elif layout.line_count == 2:
        cover_gap = max(int(10 * scale_y), int(0.16 * album_size))
    else:
        cover_gap = max(int(8 * scale_y), int(0.14 * album_size))

    title_y = part_y + album_size + cover_gap
    max_line_width = max((text_width(draw, line, title_font) for line in layout.lines), default=0)
    info_x = normal_info_x + (int((info_width - max_line_width) / 2) if aod and max_line_width < info_width else 0)

    draw_album(image, album_x, album_y, album_size, alpha=120 if aod else 255)
    for index, line in enumerate(layout.lines[:3]):
        draw.text((info_x, title_y + index * line_step), line, font=title_font, fill="white")

    if layout.line_count == 1:
        artist_font = fitted_font(draw, scenario.artist, round(14 * sr), 8, info_width)
        artist_box = draw.textbbox((0, 0), scenario.artist, font=artist_font)
        edge_gap = max(int(7 * scale_y), int(0.28 * title_size))
        artist_y = title_y + title_height + edge_gap
        artist_width = text_width(draw, scenario.artist, artist_font)
        artist_x = normal_info_x
        if aod and artist_width < info_width:
            artist_x += int((info_width - artist_width) / 2)
        draw.text(
            (artist_x, artist_y - (artist_box[3] - artist_box[1]) // 2),
            scenario.artist,
            font=artist_font,
            fill=(255, 255, 255, 128),
        )

    if not aod:
        draw_controls(draw, part_x, button_y, sr)

    return image.convert("RGB"), layout


def contact_sheet(rendered: list[tuple[str, Image.Image]]) -> Image.Image:
    margin = 24
    label_height = 54
    columns = 2
    rows = (len(rendered) + columns - 1) // columns
    sheet = Image.new(
        "RGB",
        (columns * WIDTH + (columns + 1) * margin, rows * (HEIGHT + label_height) + (rows + 1) * margin),
        "#111318",
    )
    draw = ImageDraw.Draw(sheet)
    label_font = font(25, bold=True)
    for index, (label, preview) in enumerate(rendered):
        column = index % columns
        row = index // columns
        x = margin + column * (WIDTH + margin)
        y = margin + row * (HEIGHT + label_height + margin)
        draw.text((x, y), label, font=label_font, fill="#F1F4F8")
        sheet.paste(preview, (x, y + label_height))
    return sheet


def main() -> None:
    tree = ET.parse(MANIFEST)
    root = tree.getroot()
    nodes = named_nodes(root)
    required = {
        "album_name_text",
        "album_artist_text",
        "probe_title_20",
        "probe_title_13",
        "probe_prefix",
    }
    missing = sorted(required - nodes.keys())
    if missing:
        raise ValueError(f"manifest.xml 缺少预览节点：{', '.join(missing)}")

    OUTPUT_DIR.mkdir(exist_ok=True)
    normal_previews: list[tuple[str, Image.Image]] = []
    aod_previews: list[tuple[str, Image.Image]] = []
    for scenario in SCENARIOS:
        preview, layout = render(root, scenario)
        preview.save(OUTPUT_DIR / f"{scenario.slug}_904x572.png")
        flags = " · 二分省略" if layout.ellipsized else " · 平衡断行" if layout.balanced else ""
        normal_previews.append(
            (f"{scenario.label}  [{layout.size}号/{layout.line_count}行]{flags}", preview)
        )

        aod_preview, aod_layout = render(root, scenario, aod=True)
        aod_preview.save(OUTPUT_DIR / f"{scenario.slug}_aod_904x572.png")
        aod_previews.append(
            (f"AOD · {scenario.label}  [{aod_layout.size}号/{aod_layout.line_count}行]", aod_preview)
        )

    normal_sheet = contact_sheet(normal_previews)
    normal_sheet.save(OUTPUT_DIR / "lyrics_music_contact_sheet.png")
    aod_sheet = contact_sheet(aod_previews)
    aod_sheet.save(OUTPUT_DIR / "lyrics_music_aod_contact_sheet.png")
    print(OUTPUT_DIR / "lyrics_music_contact_sheet.png")
    print(OUTPUT_DIR / "lyrics_music_aod_contact_sheet.png")


if __name__ == "__main__":
    main()
