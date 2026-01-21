import asyncio
import hashlib
import io
from concurrent.futures import ThreadPoolExecutor

from aiogram import Bot, Router
from aiogram.types import (
    BufferedInputFile,
    InlineQuery,
    InlineQueryResultCachedPhoto,
)

from bot.config import CACHE_CHANNEL_ID
from stereogram.generator import generate_stereogram
from stereogram.patterns import PATTERNS

router = Router()
executor = ThreadPoolExecutor(max_workers=4)


def get_query_hash(text: str) -> str:
    """Generate a short hash for cache key."""
    return hashlib.md5(text.encode()).hexdigest()[:12]


def generate_image_bytes(text: str, pattern_key: str, seed: int) -> bytes:
    """Generate stereogram and return as PNG bytes (runs in thread)."""
    img = generate_stereogram(text, pattern_key, seed=seed)
    img_bytes = io.BytesIO()
    img.save(img_bytes, format="PNG")
    return img_bytes.getvalue()


@router.inline_query()
async def handle_inline_query(query: InlineQuery, bot: Bot) -> None:
    """Handle inline queries by generating stereograms."""
    text = query.query.strip().upper()  # Auto-capitalize for better 3D readability

    if not text:
        await query.answer(
            [],
            cache_time=1,
            is_personal=True,
        )
        return

    # Use text hash as seed for consistent results
    seed = int(get_query_hash(text), 16)
    loop = asyncio.get_event_loop()

    # Generate all images in parallel (CPU-bound, use threads)
    pattern_items = list(PATTERNS.items())
    generate_tasks = [
        loop.run_in_executor(executor, generate_image_bytes, text, key, seed)
        for key, _ in pattern_items
    ]
    image_bytes_list = await asyncio.gather(*generate_tasks)

    # Upload all images in parallel
    async def upload_image(pattern_key: str, pattern_name: str, img_bytes: bytes):
        photo = await bot.send_photo(
            chat_id=CACHE_CHANNEL_ID,
            photo=BufferedInputFile(img_bytes, filename=f"stereo_{pattern_key}.png"),
        )
        return InlineQueryResultCachedPhoto(
            id=f"{get_query_hash(text)}_{pattern_key}",
            photo_file_id=photo.photo[-1].file_id,
            title=f"Stereogram - {pattern_name}",
            description=f"Hidden text: {text[:30]}{'...' if len(text) > 30 else ''}",
        )

    upload_tasks = [
        upload_image(key, name, img_bytes)
        for (key, (name, _)), img_bytes in zip(pattern_items, image_bytes_list)
    ]
    results = await asyncio.gather(*upload_tasks)

    await query.answer(list(results), cache_time=300, is_personal=False)
