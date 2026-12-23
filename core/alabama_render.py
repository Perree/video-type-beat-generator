"""Video de imagen fija: foto vertical centrada sobre negro, sin texto. El audio se copia tal cual."""
import math
import subprocess
from pathlib import Path

from core.ffmpeg_util import resolve_tool, get_media_duration

WIDTH, HEIGHT = 1920, 1080


def make_still(image, still):
    """La foto entera a lo alto del cuadro (sin recortar), centrada sobre negro."""
    from PIL import Image, ImageOps
    with Image.open(image) as original:
        if original.width * original.height > 40_000_000:
            raise ValueError('background too large')
        picture = ImageOps.contain(ImageOps.exif_transpose(original).convert('RGB'),
                                   (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS)
    frame = Image.new('RGB', (WIDTH, HEIGHT), 'black')
    frame.paste(picture, ((WIDTH - picture.width) // 2, (HEIGHT - picture.height) // 2))
    frame.save(still)
    return still


def thumbnail(still, output):
    from PIL import Image
    with Image.open(still) as frame:
        frame.resize((1280, 720), Image.Resampling.LANCZOS).convert('RGB').save(output, quality=90)
    return output


def command(ffmpeg, still, beat, seconds, output):
    """``-c:a copy``: el MP3 entra al MP4 sin recodificar, recortar ni cambiar el volumen."""
    if not math.isfinite(seconds) or not 1 <= seconds <= 900:
        raise ValueError('invalid audio duration')
    return [ffmpeg, '-nostdin', '-v', 'error', '-y', '-loop', '1', '-framerate', '10',
            '-i', str(still), '-i', str(beat), '-map', '0:v', '-map', '1:a',
            '-c:v', 'libx264', '-preset', 'veryfast', '-tune', 'stillimage', '-crf', '20',
            '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-t', f'{seconds:.3f}',
            '-movflags', '+faststart', str(output)]


def render(beat, image, output, *, probe=get_media_duration, ffmpeg=None):
    output = Path(output)
    ffmpeg = ffmpeg or resolve_tool('ffmpeg')
    if not ffmpeg:
        raise RuntimeError('FFmpeg unavailable')
    seconds = probe(str(beat))
    if seconds is None:
        raise ValueError('unreadable beat')
    still = make_still(image, output.with_name('still.png'))
    subprocess.run(command(ffmpeg, still, beat, seconds, output), check=True, timeout=1800,
                   stdin=subprocess.DEVNULL, capture_output=True)
    if not output.is_file() or not output.stat().st_size:
        raise RuntimeError('empty render')
    return output
