import hashlib
import io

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


def get_query_hash(text: str) -> str:
    """Generate a short hash for cache key."""
    return hashlib.md5(text.encode()).hexdigest()[:12]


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

    results = []
    for pattern_key, (pattern_name, _) in PATTERNS.items():
        # Generate stereogram
        img = generate_stereogram(text, pattern_key, seed=seed)

        # Convert to bytes
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        # Upload to cache channel
        photo = await bot.send_photo(
            chat_id=CACHE_CHANNEL_ID,
            photo=BufferedInputFile(img_bytes.read(), filename=f"stereo_{pattern_key}.png"),
        )

        # Get file_id from uploaded photo
        file_id = photo.photo[-1].file_id

        results.append(
            InlineQueryResultCachedPhoto(
                id=f"{get_query_hash(text)}_{pattern_key}",
                photo_file_id=file_id,
                title=f"Stereogram - {pattern_name}",
                description=f"Hidden text: {text[:30]}{'...' if len(text) > 30 else ''}",
            )
        )

    await query.answer(results, cache_time=300, is_personal=False)
