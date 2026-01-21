import random

from PIL import Image


def random_dots(width: int, height: int, seed: int | None = None) -> Image.Image:
    """Classic random colored dots pattern."""
    if seed is not None:
        random.seed(seed)
    img = Image.new("RGB", (width, height))
    pixels = img.load()
    for y in range(height):
        for x in range(width):
            pixels[x, y] = (
                random.randint(0, 255),
                random.randint(0, 255),
                random.randint(0, 255),
            )
    return img


def random_grayscale(width: int, height: int, seed: int | None = None) -> Image.Image:
    """Grayscale noise pattern."""
    if seed is not None:
        random.seed(seed)
    img = Image.new("RGB", (width, height))
    pixels = img.load()
    for y in range(height):
        for x in range(width):
            v = random.randint(0, 255)
            pixels[x, y] = (v, v, v)
    return img


def colorful(width: int, height: int, seed: int | None = None) -> Image.Image:
    """Vibrant saturated colors pattern."""
    if seed is not None:
        random.seed(seed)
    img = Image.new("RGB", (width, height))
    pixels = img.load()
    for y in range(height):
        for x in range(width):
            # Pick one channel to be low, others high for saturation
            channels = [random.randint(180, 255), random.randint(180, 255), random.randint(0, 75)]
            random.shuffle(channels)
            pixels[x, y] = tuple(channels)
    return img


def subtle(width: int, height: int, seed: int | None = None) -> Image.Image:
    """Muted tones for easier viewing."""
    if seed is not None:
        random.seed(seed)
    img = Image.new("RGB", (width, height))
    pixels = img.load()
    for y in range(height):
        for x in range(width):
            base = random.randint(100, 180)
            pixels[x, y] = (
                base + random.randint(-20, 20),
                base + random.randint(-20, 20),
                base + random.randint(-20, 20),
            )
    return img


PATTERNS = {
    "colorful": ("Colorful", colorful),
    "dots": ("Random Dots", random_dots),
    "subtle": ("Subtle", subtle),
    "grayscale": ("Grayscale", random_grayscale),
}
