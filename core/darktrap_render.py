"""Cuadro de Dark Trap: foto cuadrada sobre negro, sello Parental Advisory y etiqueta opcional.

Devuelve un PNG de 1920x1080 que ``alabama_render.render`` usa tal cual (el audio se copia).
"""
from pathlib import Path

from core import alabama_render
from core.beat_thumb_badges import advisory_label
from core.beat_title_overlay import FONT_DIR

WIDTH, HEIGHT = 1920, 1080
LEFT = (WIDTH - HEIGHT) // 2


def compose(image, output, label=None, centering=(0.5, 0.4)):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    with Image.open(image) as original:
        if original.width * original.height > 40_000_000:
            raise ValueError('background too large')
        picture = ImageOps.fit(ImageOps.exif_transpose(original).convert('RGB'), (HEIGHT, HEIGHT),
                               method=Image.Resampling.LANCZOS, centering=centering)
    frame = Image.new('RGB', (WIDTH, HEIGHT), 'black')
    frame.paste(picture, (LEFT, 0))
    badge = advisory_label(200)
    frame.paste(badge, (LEFT + 40, HEIGHT - badge.height - 40))
    if label:
        draw = ImageDraw.Draw(frame)
        font = ImageFont.truetype(str(FONT_DIR / 'Poppins-Medium.ttf'), 34)
        draw.text((LEFT + HEIGHT - 40, HEIGHT - 40), label, font=font, anchor='rd',
                  fill=(225, 225, 225), stroke_width=2, stroke_fill=(0, 0, 0))
    frame.save(output)
    return output


def render(beat, image, output, thumb, label, **kwargs):
    """MP4 con la etiqueta (audio copiado tal cual) y miniatura del mismo cuadro sin ella."""
    output = Path(output)
    frame = compose(image, output.with_name('frame.png'), label)
    alabama_render.render(beat, frame, output, **kwargs)
    clean = compose(image, output.with_name('clean.png'))
    alabama_render.thumbnail(clean, thumb)
    return output
