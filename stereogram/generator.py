from PIL import Image

from stereogram.depth_map import create_depth_map
from stereogram.patterns import PATTERNS

IMAGE_WIDTH = 800
IMAGE_HEIGHT = 600
STRIP_WIDTH = IMAGE_WIDTH // 8  # 100px
MAX_SHIFT = STRIP_WIDTH * 8 // 100  # 8% of strip width - minimal artifacts


def generate_stereogram(
    text: str,
    pattern_key: str,
    seed: int | None = None,
) -> Image.Image:
    """Generate a stereogram image from text using the specified pattern.

    Uses the classic SIRDS algorithm: pixels are copied from `separation` pixels
    to the left, where separation decreases with depth (closer = smaller separation).
    """
    depth_map = create_depth_map(text, IMAGE_WIDTH, IMAGE_HEIGHT)
    _, pattern_func = PATTERNS[pattern_key]

    # Generate pattern strip
    pattern = pattern_func(STRIP_WIDTH, IMAGE_HEIGHT, seed=seed)

    # Create result image
    result = Image.new("RGB", (IMAGE_WIDTH, IMAGE_HEIGHT))
    depth_pixels = depth_map.load()
    pattern_pixels = pattern.load()
    result_pixels = result.load()

    for y in range(IMAGE_HEIGHT):
        for x in range(IMAGE_WIDTH):
            if x < STRIP_WIDTH:
                # First strip: use pattern directly
                result_pixels[x, y] = pattern_pixels[x, y]
            else:
                # Get depth at this pixel
                depth = depth_pixels[x, y]
                # Calculate shift: higher depth (closer) = more shift = smaller separation
                shift = int((depth / 255) * MAX_SHIFT)
                # Look back by (STRIP_WIDTH - shift) pixels
                source_x = x - STRIP_WIDTH + shift
                result_pixels[x, y] = result_pixels[source_x, y]

    return result


def generate_all_patterns(text: str, seed: int | None = None) -> dict[str, Image.Image]:
    """Generate stereograms for all available patterns."""
    return {key: generate_stereogram(text, key, seed) for key in PATTERNS}
