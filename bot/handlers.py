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

# Cache: {text_hash: {pattern_key: file_id}}
file_id_cache: dict[str, dict[str, str]] = {}


def get_query_hash(text: str) -> str:
    """Generate a short hash for cache key."""
    return hashlib.md5(text.encode()).hexdigest()[:12]  # noqa: S324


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

    text_hash = get_query_hash(text)
    seed = int(text_hash, 16)
    pattern_items = list(PATTERNS.items())

    # Check cache
    if text_hash in file_id_cache:
        cached = file_id_cache[text_hash]
        results = [
            InlineQueryResultCachedPhoto(
                id=f"{text_hash}_{key}",
                photo_file_id=cached[key],
                title=f"Stereogram - {name}",
                description=f"Hidden text: {text[:30]}{'...' if len(text) > 30 else ''}",
            )
            for key, (name, _) in pattern_items
            if key in cached
        ]
        if results:
            await query.answer(results, cache_time=300, is_personal=False)
            return

    # Generate all images in parallel
    loop = asyncio.get_event_loop()
    generate_tasks = [
        loop.run_in_executor(executor, generate_image_bytes, text, key, seed)
        for key, _ in pattern_items
    ]
    image_bytes_list = await asyncio.gather(*generate_tasks)

    # Upload sequentially to avoid flood control
    results = []
    file_id_cache[text_hash] = {}

    for (key, (name, _)), img_bytes in zip(pattern_items, image_bytes_list):
        photo = await bot.send_photo(
            chat_id=CACHE_CHANNEL_ID,
            photo=BufferedInputFile(img_bytes, filename=f"stereo_{key}.png"),
        )
        file_id = photo.photo[-1].file_id
        file_id_cache[text_hash][key] = file_id

        results.append(
            InlineQueryResultCachedPhoto(
                id=f"{text_hash}_{key}",
                photo_file_id=file_id,
                title=f"Stereogram - {name}",
                description=f"Hidden text: {text[:30]}{'...' if len(text) > 30 else ''}",
            ),
        )

    await query.answer(results, cache_time=300, is_personal=False)
