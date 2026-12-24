"""Cuadro de Dark Trap: foto cuadrada sobre negro, sello Parental Advisory, sin texto.

Devuelve un PNG de 1920x1080 que ``alabama_render.render`` usa tal cual (el audio se copia).
"""
from pathlib import Path

from core import alabama_render
from core.beat_thumb_badges import advisory_label

WIDTH, HEIGHT = 1920, 1080
LEFT = (WIDTH - HEIGHT) // 2


def compose(image, output, centering=(0.5, 0.4)):
    from PIL import Image, ImageOps
    with Image.open(image) as original:
        if original.width * original.height > 40_000_000:
            raise ValueError('background too large')
        picture = ImageOps.fit(ImageOps.exif_transpose(original).convert('RGB'), (HEIGHT, HEIGHT),
                               method=Image.Resampling.LANCZOS, centering=centering)
    frame = Image.new('RGB', (WIDTH, HEIGHT), 'black')
    frame.paste(picture, (LEFT, 0))
    badge = advisory_label(200)
    frame.paste(badge, (LEFT + 40, HEIGHT - badge.height - 40))
    frame.save(output)
    return output


def render(beat, image, output, thumb, **kwargs):
    """MP4 (audio copiado tal cual) y miniatura del mismo cuadro."""
    output = Path(output)
    frame = compose(image, output.with_name('frame.png'))
    alabama_render.render(beat, frame, output, **kwargs)
    alabama_render.thumbnail(frame, thumb)
    return output
