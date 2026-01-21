from PIL import Image, ImageDraw, ImageFont


def find_font(size: int) -> ImageFont.FreeTypeFont:
    """Try to load a suitable font, falling back to default."""
    font_names = [
        "DejaVuSans-Bold.ttf",
        "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "Arial Bold.ttf",
        "Arial.ttf",
    ]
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
    margin_right: int = 10,
    margin_y: int = 20,
    line_spacing: float = 1.3,
) -> int:
    """Find the largest font size that fits text within bounds.

    margin_left: left margin (default 110 to avoid first strip in stereogram)
    margin_right: right margin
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
        font = find_font(mid)
        bbox = font.getbbox(text)

        # For multiline, measure each line
        lines = text.split("\n")
        line_height = bbox[3] - bbox[1]
        total_height = int(line_height * line_spacing) * len(lines)
        max_line_width = max(font.getbbox(line)[2] - font.getbbox(line)[0] for line in lines)

        if max_line_width <= available_width and total_height <= available_height:
            best_size = mid
            low = mid + 1
        else:
            high = mid - 1

    return best_size


def create_depth_map(text: str, width: int, height: int, line_spacing: float = 1.3) -> Image.Image:
    """Render text as a depth map (white text on black background)."""
    # Replace dots with newlines as per spec
    text = text.replace(".", "\n").strip()

    img = Image.new("L", (width, height), 0)  # Black background
    draw = ImageDraw.Draw(img)

    font_size = fit_text_size(text, width, height, line_spacing=line_spacing)
    font = find_font(font_size)

    # Stroke for bolder text - helps with 3D visibility
    stroke_width = max(2, font_size // 30)

    # Calculate full text bounding box for proper centering
    lines = text.split("\n")
    line_bboxes = [
        draw.textbbox((0, 0), line, font=font, stroke_width=stroke_width) for line in lines
    ]
    line_heights = [bb[3] - bb[1] for bb in line_bboxes]
    base_line_height = max(line_heights) if line_heights else 0
    line_step = int(base_line_height * line_spacing)
    total_height = line_step * (len(lines) - 1) + base_line_height

    # Get top offset from font (space above glyphs)
    top_offset = line_bboxes[0][1] if line_bboxes else 0

    # Center vertically, accounting for top offset
    y = (height - total_height) // 2 - top_offset

    # Center text in safe area (offset from left to avoid first strip)
    safe_area_left = 110
    safe_area_width = width - safe_area_left - 10

    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font, stroke_width=stroke_width)
        line_width = bbox[2] - bbox[0]
        x = safe_area_left + (safe_area_width - line_width) // 2 - bbox[0]
        draw.text((x, y), line, fill=255, font=font, stroke_width=stroke_width, stroke_fill=255)
        y += line_step

    return img
