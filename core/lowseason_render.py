"""Video de lowseason: el loop con el nombre del beat al centro. El audio se copia tal cual."""
import subprocess
from pathlib import Path

from core import alabama_render
from core.ffmpeg_util import resolve_tool, get_media_duration

FONTS = ('C:/Windows/Fonts/timesbd.ttf',
         '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf',
         '/usr/share/fonts/truetype/liberation2/LiberationSerif-Bold.ttf')
MAX_WIDTH, SIZE, TRACKING = 1300, 86, 0.22


def name_layer(text, output):
    """PNG transparente de 1920x1080: serif blanca, mayúsculas espaciadas."""
    from PIL import Image, ImageDraw, ImageFont
    font_path = next((f for f in FONTS if Path(f).is_file()), None)
    if not font_path:
        raise RuntimeError('serif font not found')
    text, size = text.upper(), SIZE
    while True:
        font = ImageFont.truetype(font_path, size)
        widths = [font.getlength(c) for c in text]
        total = sum(widths) + size * TRACKING * (len(text) - 1)
        if total <= MAX_WIDTH or size <= 40:
            break
        size -= 2
    layer = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0))
    draw, x = ImageDraw.Draw(layer), (1920 - total) / 2
    for char, width in zip(text, widths):
        draw.text((x, 540), char, font=font, fill=(255, 255, 255, 245), anchor='lm')
        x += width + size * TRACKING
    layer.save(output)
    return output


def commands(ffmpeg, loop, layer, beat, seconds, titled, output):
    """El nombre se graba una vez en el loop; después se repite sin recodificar."""
    burn = [ffmpeg, '-nostdin', '-v', 'error', '-y', '-i', str(loop), '-i', str(layer),
            '-filter_complex', '[0:v][1:v]overlay,format=yuv420p[v]', '-map', '[v]', '-an',
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', str(titled)]
    mux = [ffmpeg, '-nostdin', '-v', 'error', '-y', '-stream_loop', '-1', '-i', str(titled),
           '-i', str(beat), '-map', '0:v', '-map', '1:a', '-c', 'copy', '-t', f'{seconds:.3f}',
           '-movflags', '+faststart', str(output)]
    return burn, mux


def render(beat, loop, output, thumb, name, *, probe=get_media_duration, ffmpeg=None):
    output = Path(output)
    ffmpeg = ffmpeg or resolve_tool('ffmpeg')
    if not ffmpeg:
        raise RuntimeError('FFmpeg unavailable')
    seconds = probe(str(beat))
    if seconds is None or not 1 <= seconds <= 900:
        raise ValueError('invalid audio duration')
    layer = name_layer(name, output.with_name('name.png'))
    titled, frame = output.with_name('titled.mp4'), output.with_name('frame.png')
    steps = commands(ffmpeg, loop, layer, beat, seconds, titled, output)
    grab = [ffmpeg, '-nostdin', '-v', 'error', '-y', '-ss', '1', '-i', str(titled),
            '-frames:v', '1', str(frame)]
    for command in (steps[0], grab, steps[1]):
        subprocess.run(command, check=True, timeout=1800, stdin=subprocess.DEVNULL,
                       capture_output=True)
    if not output.is_file() or not output.stat().st_size:
        raise RuntimeError('empty render')
    alabama_render.thumbnail(frame, thumb)
    return output
