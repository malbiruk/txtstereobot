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
    text: str, max_width: int, max_height: int, margin: int = 10
) -> int:
    """Find the largest font size that fits text within bounds."""
    available_width = max_width - 2 * margin
    available_height = max_height - 2 * margin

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
        total_height = line_height * len(lines)
        max_line_width = max(font.getbbox(line)[2] - font.getbbox(line)[0] for line in lines)

        if max_line_width <= available_width and total_height <= available_height:
            best_size = mid
            low = mid + 1
        else:
            high = mid - 1

    return best_size


def create_depth_map(text: str, width: int, height: int) -> Image.Image:
    """Render text as a depth map (white text on black background)."""
    # Replace dots with newlines as per spec
    text = text.replace(".", "\n").strip()

    img = Image.new("L", (width, height), 0)  # Black background
    draw = ImageDraw.Draw(img)

    font_size = fit_text_size(text, width, height)
    font = find_font(font_size)

    # Moderate stroke - balance between edge definition and shape visibility
    stroke_width = max(1, font_size // 40)

    # Calculate full text bounding box for proper centering
    lines = text.split("\n")
    line_bboxes = [draw.textbbox((0, 0), line, font=font, stroke_width=stroke_width) for line in lines]
    line_heights = [bb[3] - bb[1] for bb in line_bboxes]
    line_height = max(line_heights) if line_heights else 0
    total_height = line_height * len(lines)

    # Get top offset from font (space above glyphs)
    top_offset = line_bboxes[0][1] if line_bboxes else 0

    # Center vertically, accounting for top offset
    y = (height - total_height) // 2 - top_offset

    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font, stroke_width=stroke_width)
        line_width = bbox[2] - bbox[0]
        x = (width - line_width) // 2 - bbox[0]  # Account for left offset
        draw.text((x, y), line, fill=255, font=font, stroke_width=stroke_width, stroke_fill=255)
        y += line_height

    return img
