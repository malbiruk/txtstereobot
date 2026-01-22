import asyncio
import hashlib
import io
import logging
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

from aiogram import Bot, Router
from aiogram.filters import Command
from aiogram.types import (
    BufferedInputFile,
    InlineQuery,
    InlineQueryResultCachedPhoto,
    Message,
)

from bot.config import CACHE_CHANNEL_ID
from stereogram.generator import generate_stereogram
from stereogram.patterns import PATTERNS

logger = logging.getLogger(__name__)

router = Router()
executor = ThreadPoolExecutor(max_workers=4)

file_id_cache: OrderedDict[str, dict[str, str]] = OrderedDict()
FILE_ID_CACHE_MAX_SIZE = 1000

pending_queries: dict[int, str] = {}
DEBOUNCE_DELAY = 0.5


def normalize_text(text: str) -> str:
    return text.strip().upper().replace(".", "\n").strip()


def get_cache_key(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()[:12]  # noqa: S324


def generate_image_bytes(text: str, pattern_key: str, seed: int) -> bytes:
    img = generate_stereogram(text, pattern_key, seed=seed)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


START_MESSAGE = """
Magic Eye Stereogram Generator

Type @txtstereobot followed by your text in any chat.

Tips:
- Use dots for new lines: hello. world
- Short lines work better than long ones (1-6 lines ideal)
- Emojis supported
- Auto-capitalized

Example: @txtstereobot LOOK. INTO. MY. EYES
""".strip()


@router.message(Command("start"))
async def handle_start(message: Message) -> None:
    await message.answer(START_MESSAGE)


@router.inline_query()
async def handle_inline_query(query: InlineQuery, bot: Bot) -> None:
    text = normalize_text(query.query)
    user_id = query.from_user.id
    query_id = query.id

    if not text:
        await query.answer([], cache_time=1, is_personal=True)
        return

    cache_key = get_cache_key(text)
    seed = int(cache_key, 16)
    pattern_items = list(PATTERNS.items())

    if cache_key in file_id_cache:
        file_id_cache.move_to_end(cache_key)
        cached = file_id_cache[cache_key]
        results = [
            InlineQueryResultCachedPhoto(
                id=f"{cache_key}_{key}",
                photo_file_id=cached[key],
                title=f"Stereogram - {name}",
                description=f"Hidden: {text[:30]}{'...' if len(text) > 30 else ''}",
            )
            for key, (name, _) in pattern_items
            if key in cached
        ]
        if results:
            await query.answer(results, cache_time=300, is_personal=False)
            return

    pending_queries[user_id] = query_id
    await asyncio.sleep(DEBOUNCE_DELAY)

    if pending_queries.get(user_id) != query_id:
        return

    t0 = time.perf_counter()
    loop = asyncio.get_event_loop()
    tasks = [
        loop.run_in_executor(executor, generate_image_bytes, text, key, seed)
        for key, _ in pattern_items
    ]
    image_bytes_list = await asyncio.gather(*tasks)
    logger.info(f"Generation: {(time.perf_counter() - t0) * 1000:.0f}ms")

    if pending_queries.get(user_id) != query_id:
        logger.info("Aborting stale query after generation")
        return

    while len(file_id_cache) >= FILE_ID_CACHE_MAX_SIZE:
        file_id_cache.popitem(last=False)

    async def upload(key: str, name: str, data: bytes) -> tuple[str, str, str]:
        photo = await bot.send_photo(
            chat_id=CACHE_CHANNEL_ID,
            photo=BufferedInputFile(data, filename=f"stereo_{key}.png"),
        )
        return key, name, photo.photo[-1].file_id

    t1 = time.perf_counter()
    upload_results = await asyncio.gather(
        *[
            upload(key, name, data)
            for (key, (name, _)), data in zip(pattern_items, image_bytes_list)
        ],
    )
    logger.info(f"Upload: {(time.perf_counter() - t1) * 1000:.0f}ms")

    file_id_cache[cache_key] = {}
    results = []
    for key, name, file_id in upload_results:
        file_id_cache[cache_key][key] = file_id
        results.append(
            InlineQueryResultCachedPhoto(
                id=f"{cache_key}_{key}",
                photo_file_id=file_id,
                title=f"Stereogram - {name}",
                description=f"Hidden: {text[:30]}{'...' if len(text) > 30 else ''}",
            ),
        )

    if pending_queries.get(user_id) == query_id:
        pending_queries.pop(user_id, None)

    await query.answer(results, cache_time=300, is_personal=False)
