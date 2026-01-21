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

## Implementation Plan

See [PLAN.md](./PLAN.md) for the full implementation plan including architecture, algorithm details, and setup instructions.
