import numpy as np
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

    Optimized with numpy for ~10-50x speedup over pure Python loops.
    """
    depth_map = create_depth_map(text, IMAGE_WIDTH, IMAGE_HEIGHT)
    _, pattern_func = PATTERNS[pattern_key]
    pattern = pattern_func(STRIP_WIDTH, IMAGE_HEIGHT, seed=seed)

    # Convert to numpy arrays
    depth = np.array(depth_map, dtype=np.float32)  # (HEIGHT, WIDTH)
    pattern_arr = np.array(pattern, dtype=np.uint8)  # (HEIGHT, STRIP_WIDTH, 3)

    # Initialize result array
    result = np.zeros((IMAGE_HEIGHT, IMAGE_WIDTH, 3), dtype=np.uint8)
    result[:, :STRIP_WIDTH] = pattern_arr

    # Precompute row indices for fancy indexing
    rows = np.arange(IMAGE_HEIGHT)

    # Process column by column (each depends on previous strip)
    # Vectorized per-column: all 600 rows processed at once
    for x in range(STRIP_WIDTH, IMAGE_WIDTH):
        shifts = (depth[:, x] * (MAX_SHIFT / 255)).astype(np.int32)
        source_x = x - STRIP_WIDTH + shifts
        result[:, x] = result[rows, source_x]

    return Image.fromarray(result)


def generate_all_patterns(text: str, seed: int | None = None) -> dict[str, Image.Image]:
    """Generate stereograms for all available patterns."""
    return {key: generate_stereogram(text, key, seed) for key in PATTERNS}
