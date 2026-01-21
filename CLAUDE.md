# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Telegram inline bot that generates autostereogram (Magic Eye) images with hidden 3D text. Users type `@botname hello. world` and receive stereogram images where dots (`.`) become newlines in the hidden text.

## Commands

```bash
# Install dependencies (uses uv)
uv sync

# Run the bot
uv run python main.py
```

## Environment Variables

- `BOT_TOKEN` - Telegram bot token from @BotFather
- `CACHE_CHANNEL_ID` - Private channel ID for image caching (bot must be admin)

## Architecture

```
main.py              → Entry point, initializes bot
bot/
  config.py          → BOT_TOKEN, CACHE_CHANNEL_ID from env
  handlers.py        → Inline query handler, parallel generation, caching
stereogram/
  depth_map.py       → Text→depth map (emoji/font handling, centering)
  generator.py       → SIRDS algorithm (pattern strip → stereogram)
  patterns.py        → Background pattern generators (dots, colorful, etc.)
```

## Key Implementation Details

- **Dots as newlines**: Input text like `hello.world` becomes two-line `HELLO\nWORLD`
- **Auto-uppercase**: Text is uppercased for better 3D visibility
- **Safe area**: Left margin of 110px avoids the first pattern strip (cannot encode depth there)
- **Emoji support**: Separate fonts for text (NotoSans) and emoji (NotoEmoji), rendered segment by segment

## Testing

```bash
# Generate a test depth map
uv run python -c "
from stereogram.depth_map import create_depth_map
img = create_depth_map('TEST.MESSAGE', 800, 600)
img.save('test_depth.png')
"

# Generate a full stereogram
uv run python -c "
from stereogram.generator import generate_stereogram
img = generate_stereogram('HELLO.WORLD', 'dots')
img.save('test_stereo.png')
"
```

## Implementation Plan

See [PLAN.md](./PLAN.md) for the full implementation plan including architecture, algorithm details, and setup instructions.
