import numpy as np
from numpy.random import PCG64, Generator
from PIL import Image


def _make_rng(seed: int | None) -> Generator:
    return np.random.default_rng(PCG64(seed))


def random_dots(width: int, height: int, seed: int | None = None) -> Image.Image:
    """Classic random colored dots pattern."""
    rng = _make_rng(seed)
    pixels = rng.integers(0, 256, (height, width, 3), dtype=np.uint8)
    return Image.fromarray(pixels)


def random_grayscale(width: int, height: int, seed: int | None = None) -> Image.Image:
    """Grayscale noise pattern."""
    rng = _make_rng(seed)
    gray = rng.integers(0, 256, (height, width), dtype=np.uint8)
    pixels = np.stack([gray, gray, gray], axis=-1)
    return Image.fromarray(pixels)


def colorful(width: int, height: int, seed: int | None = None) -> Image.Image:
    """Vibrant saturated colors pattern."""
    rng = _make_rng(seed)
    pixels = np.zeros((height, width, 3), dtype=np.uint8)

    high1 = rng.integers(180, 256, (height, width), dtype=np.uint8)
    high2 = rng.integers(180, 256, (height, width), dtype=np.uint8)
    low = rng.integers(0, 76, (height, width), dtype=np.uint8)

    # Randomly assign which channel gets the low value
    channel_choice = rng.integers(0, 3, (height, width))

    for c in range(3):
        is_low = channel_choice == c
        is_high1 = channel_choice == (c + 1) % 3
        pixels[:, :, c] = np.where(is_low, low, np.where(is_high1, high1, high2))

    return Image.fromarray(pixels)


def subtle(width: int, height: int, seed: int | None = None) -> Image.Image:
    """Muted tones for easier viewing."""
    rng = _make_rng(seed)
    base = rng.integers(100, 181, (height, width), dtype=np.int16)

    pixels = np.zeros((height, width, 3), dtype=np.uint8)
    for c in range(3):
        offset = rng.integers(-20, 21, (height, width), dtype=np.int16)
        pixels[:, :, c] = np.clip(base + offset, 0, 255).astype(np.uint8)

    return Image.fromarray(pixels)


PATTERNS = {
    "grayscale": ("Grayscale", random_grayscale),
    "dots": ("Random Dots", random_dots),
    "colorful": ("Colorful", colorful),
    "subtle": ("Subtle", subtle),
}
