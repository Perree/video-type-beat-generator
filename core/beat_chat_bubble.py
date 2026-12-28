"""Chat bubbles baked into the frame, visible from second 0 (audio is never touched).

``visual.chat_bubble = {shift}``. Three styles rotate, one per video, by publication date:
A a sent blue message (line 1), B a phone notification (line 1), C two bubbles (lines 1 and 2).
The lines come from the name bank, so they always match the title.
"""
from datetime import date
from functools import lru_cache
from pathlib import Path

from core.beat_blackwire_names import JUICE

STYLES = ('A', 'B', 'C')
FONT = Path(__file__).resolve().parent.parent / 'assets' / 'fonts' / 'Poppins-Medium.ttf'
SIZE = (1920, 1080)
BLUE, GRAY, WHITE = (10, 132, 255, 255), (58, 58, 62, 245), (255, 255, 255, 255)
# fixed_bars shows the photo between x 344 and 1576: everything stays inside it.
MARGIN, PAD_X, PAD_Y, MAX_TEXT = 390, 48, 28, 980
NOTIFICATION = 1150


def bubble_options(raw):
    if type(raw) is not dict or set(raw) - {'shift'}:
        raise ValueError('invalid_chat_bubble')
    shift = raw.get('shift', 0)
    if type(shift) is not int or not 0 <= shift < len(STYLES):
        raise ValueError('invalid_chat_bubble')
    return {'shift': shift}


def style_for(slot, shift=0):
    """Style of the video published on ``slot`` (ISO date or datetime). Stable on retries."""
    return STYLES[(date.fromisoformat(slot[:10]).toordinal() + shift) % len(STYLES)]


@lru_cache(maxsize=1)
def lines():
    """``{name: (line 1, line 2)}`` from the bank."""
    result = {}
    for row in Path(JUICE['path']).read_text(encoding='utf-8-sig').splitlines():
        parts = [value.strip() for value in row.split('|')]
        if len(parts) == 3 and all(parts):
            result[parts[0]] = (parts[1], parts[2])
    return result


def _font(size):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONT), size)


def _wrap(draw, text, font, width):
    rows, row = [], ''
    for word in text.split():
        trial = (row + ' ' + word).strip()
        if row and draw.textlength(trial, font=font) > width:
            rows.append(row)
            row = word
        else:
            row = trial
    return rows + [row]


def _bubble(draw, text, font, bottom, sent):
    """One bubble ending at ``bottom``; returns its top. Sent goes right in blue."""
    rows = _wrap(draw, text, font, MAX_TEXT)
    step = font.size + 14
    width = max(draw.textlength(row, font=font) for row in rows) + 2 * PAD_X
    height = step * len(rows) + 2 * PAD_Y
    left = SIZE[0] - MARGIN - width if sent else MARGIN
    top, fill = bottom - height, BLUE if sent else GRAY
    draw.rounded_rectangle((left, top, left + width, bottom), radius=min(58, height // 2), fill=fill)
    edge, side = (left + width, -1) if sent else (left, 1)
    draw.polygon([(edge + side * 46, bottom - 8), (edge - side * 18, bottom + 6),
                  (edge + side * 6, bottom - 48)], fill=fill)
    for i, row in enumerate(rows):
        draw.text((left + PAD_X, top + PAD_Y + i * step), row, font=font, fill=WHITE)
    return top


def _sent(draw, text):
    small = _font(34)
    label = 'Delivered'
    draw.text((SIZE[0] - MARGIN - draw.textlength(label, font=small), 988), label, font=small,
              fill=WHITE, stroke_width=3, stroke_fill=(0, 0, 0, 200))
    _bubble(draw, text, _font(64), 966, True)


def _notification(draw, text):
    font, small = _font(52), _font(36)
    width = NOTIFICATION
    rows = _wrap(draw, text, font, width - 250)
    left, top = (SIZE[0] - width) // 2, 48
    height = 128 + len(rows) * 66
    draw.rounded_rectangle((left, top, left + width, top + height), radius=48,
                           fill=(30, 30, 34, 232))
    # Messages icon: a green square with a speech balloon.
    x, y = left + 36, top + (height - 120) // 2
    draw.rounded_rectangle((x, y, x + 120, y + 120), radius=28, fill=(52, 199, 89, 255))
    draw.ellipse((x + 22, y + 26, x + 98, y + 88), fill=WHITE)
    draw.polygon([(x + 34, y + 72), (x + 28, y + 100), (x + 58, y + 84)], fill=WHITE)
    draw.text((left + 190, top + 30), 'MESSAGES', font=small, fill=(190, 190, 196, 255))
    draw.text((left + width - 40 - draw.textlength('now', font=small), top + 30), 'now',
              font=small, fill=(190, 190, 196, 255))
    for i, row in enumerate(rows):
        draw.text((left + 190, top + 84 + i * 66), row, font=font, fill=WHITE)


def _conversation(draw, first, second):
    font = _font(56)
    reply_top = _bubble(draw, second, font, 1006, True)
    _bubble(draw, first, font, reply_top - 28, False)


def draw_bubble(picture, style, first, second):
    """Returns ``picture`` (any 16:9 RGB image) with the bubbles of ``style``."""
    from PIL import Image, ImageDraw
    if style not in STYLES:
        raise ValueError('invalid_chat_bubble')
    layer = Image.new('RGBA', SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    if style == 'A':
        _sent(draw, first)
    elif style == 'B':
        _notification(draw, first)
    else:
        _conversation(draw, first, second)
    if picture.size != SIZE:
        layer = layer.resize(picture.size, Image.LANCZOS)
    return Image.alpha_composite(picture.convert('RGBA'), layer).convert('RGB')


def apply_bubble(frame, thumbnail, name, style):
    """Draws the bubbles on the rendered frame (PNG) and rebuilds the 1280x720 thumbnail."""
    from PIL import Image
    if name not in lines():
        raise ValueError('chat_bubble_name_missing')
    with Image.open(frame) as source:
        picture = draw_bubble(source.convert('RGB'), style, *lines()[name])
    picture.save(frame, 'PNG')
    picture.resize((1280, 720), Image.LANCZOS).save(thumbnail, 'JPEG', quality=90)
