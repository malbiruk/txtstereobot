import re

from PIL import Image, ImageDraw, ImageFont

# Regex to match emoji characters
EMOJI_PATTERN = re.compile(
    "["
    "\U0001f600-\U0001f64f"  # emoticons
    "\U0001f300-\U0001f5ff"  # symbols & pictographs
    "\U0001f680-\U0001f6ff"  # transport & map symbols
    "\U0001f1e0-\U0001f1ff"  # flags
    "\U00002702-\U000027b0"  # dingbats
    "\U0001f900-\U0001f9ff"  # supplemental symbols
    "\U0001fa00-\U0001fa6f"  # chess symbols
    "\U0001fa70-\U0001faff"  # symbols extended
    "\U00002600-\U000026ff"  # misc symbols
    "]+",
    flags=re.UNICODE,
)

# Font paths
TEXT_FONTS = [
    "/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf",
    "/usr/share/fonts/google-noto-vf/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

EMOJI_FONTS = [
    "/usr/share/fonts/google-noto-emoji-fonts/NotoEmoji-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoEmoji-Regular.ttf",
]


def find_font(size: int, *, emoji: bool = False) -> ImageFont.FreeTypeFont:
    """Try to load a suitable font, falling back to default."""
    font_names = EMOJI_FONTS if emoji else TEXT_FONTS
    for name in font_names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def fit_text_size(
    text: str,
    max_width: int,
    max_height: int,
    margin_left: int = 110,
    margin_right: int = 20,
    margin_y: int = 20,
    line_spacing: float = 1.3,
) -> int:
    """Find the largest font size that fits text within bounds.

    margin_left: left margin (default 110 to avoid first strip in stereogram)
    margin_right: right margin (20 for emoji space)
    margin_y: vertical margin
    line_spacing: multiplier for space between lines
    """
    available_width = max_width - margin_left - margin_right
    available_height = max_height - 2 * margin_y

    # Binary search for optimal font size
    low, high = 10, 200
    best_size = low

    while low <= high:
        mid = (low + high) // 2
        text_font = find_font(mid, emoji=False)
        emoji_font = find_font(mid, emoji=True)

        # For multiline, measure each line considering both fonts
        lines = text.split("\n")
        max_line_width = 0
        max_line_height = 0

        for line in lines:
            line_width = 0
            line_height = 0
            for segment, is_emoji in split_text_and_emoji(line):
                font = emoji_font if is_emoji else text_font
                bbox = font.getbbox(segment)
                line_width += bbox[2] - bbox[0]
                line_height = max(line_height, bbox[3] - bbox[1])
            max_line_width = max(max_line_width, line_width)
            max_line_height = max(max_line_height, line_height)

        total_height = int(max_line_height * line_spacing) * len(lines)

        if max_line_width <= available_width and total_height <= available_height:
            best_size = mid
            low = mid + 1
        else:
            high = mid - 1

    return best_size


def split_text_and_emoji(text: str) -> list[tuple[str, bool]]:
    """Split text into segments of (content, is_emoji)."""
    segments = []
    last_end = 0
    for match in EMOJI_PATTERN.finditer(text):
        if match.start() > last_end:
            segments.append((text[last_end : match.start()], False))
        segments.append((match.group(), True))
        last_end = match.end()
    if last_end < len(text):
        segments.append((text[last_end:], False))
    return segments if segments else [(text, False)]


def calc_line_width(line: str, text_font, emoji_font, stroke_width: int, draw) -> int:
    """Calculate line width considering both text and emoji fonts."""
    total_width = 0
    for segment, is_emoji in split_text_and_emoji(line):
        font = emoji_font if is_emoji else text_font
        sw = 0 if is_emoji else stroke_width
        bbox = draw.textbbox((0, 0), segment, font=font, stroke_width=sw)
        total_width += bbox[2] - bbox[0]
    return total_width


def create_depth_map(text: str, width: int, height: int, line_spacing: float = 1.3) -> Image.Image:
    """Render text as a depth map (white text on black background)."""
    # Replace dots with newlines as per spec
    text = text.replace(".", "\n").strip()

    img = Image.new("L", (width, height), 0)  # Black background
    draw = ImageDraw.Draw(img)

    font_size = fit_text_size(text, width, height, line_spacing=line_spacing)
    text_font = find_font(font_size, emoji=False)
    emoji_font = find_font(font_size, emoji=True)

    # Stroke for bolder text - helps with 3D visibility
    stroke_width = max(2, font_size // 30)

    # Calculate full text bounding box for proper centering
    lines = text.split("\n")
    line_heights = []
    min_top_offset = float("inf")
    for line in lines:
        # Get max height from both fonts for this line
        h = 0
        for segment, is_emoji in split_text_and_emoji(line):
            font = emoji_font if is_emoji else text_font
            sw = 0 if is_emoji else stroke_width
            bbox = draw.textbbox((0, 0), segment, font=font, stroke_width=sw)
            h = max(h, bbox[3] - bbox[1])
            min_top_offset = min(min_top_offset, bbox[1])
        line_heights.append(h)

    base_line_height = max(line_heights) if line_heights else 0
    line_step = int(base_line_height * line_spacing)
    total_height = line_step * (len(lines) - 1) + base_line_height
    min_top_offset = min_top_offset if min_top_offset != float("inf") else 0

    # Center vertically (subtract top offset since bbox[1] is positive when glyph starts below anchor)
    y = (height - total_height) // 2 - min_top_offset

    # Center text in safe area (offset from left to avoid first strip)
    safe_area_left = 110
    safe_area_right = 20  # Increased right margin for emoji
    safe_area_width = width - safe_area_left - safe_area_right

    for line in lines:
        # Calculate line width considering both fonts
        line_width = calc_line_width(line, text_font, emoji_font, stroke_width, draw)
        x = safe_area_left + (safe_area_width - line_width) // 2

        # Render each segment with appropriate font
        for segment, is_emoji in split_text_and_emoji(line):
            font = emoji_font if is_emoji else text_font
            sw = 0 if is_emoji else stroke_width  # No stroke for emoji
            draw.text((x, y), segment, fill=255, font=font, stroke_width=sw, stroke_fill=255)
            # Advance x position
            seg_bbox = draw.textbbox((0, 0), segment, font=font, stroke_width=sw)
            x += seg_bbox[2] - seg_bbox[0]

        y += line_step

    return img
