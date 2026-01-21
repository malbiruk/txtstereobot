# Telegram Stereogram Bot Plan

## Overview
Create an inline Telegram bot (`@stereo`) that generates autostereogram (Magic Eye) images with hidden 3D text from user input.

## Usage Pattern
```
@stereo hello world. this is cool
```
- Dots (`.`) become newlines in the hidden text
- User sees inline results with different pattern options
- Tap to send the stereogram to chat

## Architecture

```
text-to-stereo-tg-bot/
├── main.py              # Entry point, bot initialization
├── bot/
│   ├── __init__.py
│   ├── handlers.py      # Inline query handler
│   └── config.py        # Bot configuration (token from env)
├── stereogram/
│   ├── __init__.py
│   ├── generator.py     # Core stereogram algorithm
│   ├── depth_map.py     # Text-to-depth-map rendering
│   └── patterns.py      # Background pattern definitions
├── pyproject.toml
└── .env.example
```

## Key Components

### 1. Depth Map Generator (`stereogram/depth_map.py`)
- Render text as white-on-black image (white = foreground/closest)
- Use Pillow with Helvetica/DejaVu Sans font
- Replace `.` with newlines in input text
- Center text, optimize font size for image dimensions
- Output: grayscale PIL Image

### 2. Stereogram Generator (`stereogram/generator.py`)
- Implement SIRDS (Single Image Random Dot Stereogram) algorithm
- Input: depth map + pattern choice
- Pattern strip width = image_width / 8 (configurable)
- Algorithm: for each row, shift pattern pixels based on depth values
- Stronger depth values = more visible 3D effect

### 3. Pattern System (`stereogram/patterns.py`)
- 4-6 predefined patterns:
  - `random_dots` - classic random colored dots
  - `random_grayscale` - grayscale noise
  - `colorful` - vibrant random colors
  - `subtle` - muted tones for easier viewing
- Each pattern is a function returning a PIL Image strip

### 4. Bot Handler (`bot/handlers.py`)
- Use aiogram 3.x with Router
- Handle inline queries: `@router.inline_query()`
- Parse query text, replace dots with newlines
- Generate stereograms with different patterns
- **Image serving strategy**: Upload to private channel first, use `InlineQueryResultCachedPhoto` with file_id
- Return multiple results (one per pattern)

### 5. Configuration (`bot/config.py`)
- `BOT_TOKEN` from environment variable
- `CACHE_CHANNEL_ID` - private channel for image uploads
- Image dimensions (e.g., 800x600)
- Font settings

## Implementation Steps

1. **Set up dependencies** in pyproject.toml:
   - `aiogram>=3.0`
   - `pillow`
   - `python-dotenv`

2. **Implement depth map generator**:
   - Create function to render text as depth map
   - Handle multiline text (from dot replacement)
   - Auto-size font to fit image

3. **Implement stereogram algorithm**:
   - Create pattern strip generators
   - Implement core SIRDS algorithm with depth-based pixel shifting

4. **Implement bot**:
   - Set up aiogram with inline query handler
   - Create private channel for image caching
   - Generate images on query, upload, return cached results

5. **Test and tune**:
   - Adjust pattern size for readable 3D effect
   - Tune depth map contrast
   - Test inline query flow

## Stereogram Algorithm (SIRDS)

```python
def generate_stereogram(depth_map, pattern, strip_width):
    width, height = depth_map.size
    result = Image.new('RGB', (width, height))

    for y in range(height):
        # Tile pattern across row
        row_pixels = tile_pattern_row(pattern, width, y)

        for x in range(width):
            depth = depth_map.getpixel((x, y))
            shift = int((depth / 255) * max_shift)

            # Look back strip_width pixels, apply shift
            source_x = (x - strip_width + shift) % width
            result.putpixel((x, y), row_pixels[source_x])

    return result
```

## Inline Query Flow

1. User types: `@stereo hello. world`
2. Bot receives InlineQuery with text "hello. world"
3. Bot parses text → "hello\nworld"
4. Bot generates depth map from text
5. Bot generates 4 stereograms (different patterns)
6. Bot uploads each to private channel, gets file_ids
7. Bot returns `[InlineQueryResultCachedPhoto(...)]` for each
8. User sees pattern options, taps one to send

## Dependencies

```toml
[project]
dependencies = [
    "aiogram>=3.0",
    "pillow>=10.0",
    "python-dotenv>=1.0",
]
```

## Environment Variables

```
BOT_TOKEN=your_telegram_bot_token
CACHE_CHANNEL_ID=-100xxxxxxxxxx
```

## Initial Setup (User Must Do)

1. **Create bot with @BotFather**:
   - Send `/newbot` to @BotFather
   - Choose name and username (e.g., `@your_stereo_bot`)
   - Save the token

2. **Enable inline mode**:
   - Send `/setinline` to @BotFather
   - Select your bot
   - Set placeholder text (e.g., "Type text for stereogram...")

3. **Create private channel for image caching**:
   - Create a new channel (can be private)
   - Add your bot as administrator with "Post messages" permission
   - Get channel ID (forward a message from channel to @userinfobot or similar)

4. **Create `.env` file** with your values

## Verification Plan

1. Create bot via @BotFather, enable inline mode (`/setinline`)
2. Create private channel, add bot as admin
3. Run bot locally
4. Test in any Telegram chat: `@yourbot test. text`
5. Verify stereogram displays and 3D text is visible when cross-viewing
