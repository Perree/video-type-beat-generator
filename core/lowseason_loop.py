"""Loop sin texto de lowseason: tomas de videoclips, cuadro 1440x1080 sobre negro. Se arma una vez.

Las tomas de cada loop están en ``config/lowseason_loops.json`` como (clip, desde, hasta).
"""
import re
import subprocess
from pathlib import Path

from core.ffmpeg_util import resolve_tool


def detect_crop(ffmpeg, clip):
    """Recorta las franjas que ya traiga el videoclip."""
    run = subprocess.run(
        [ffmpeg, '-nostdin', '-ss', '40', '-t', '40', '-i', str(clip), '-vf', 'cropdetect=24:2:0',
         '-f', 'null', '-'], capture_output=True, text=True, errors='replace', timeout=600)
    found = re.findall(r'crop=(\S+)', run.stderr)
    if not found:
        raise RuntimeError(f'cannot detect the frame of {Path(clip).name}')
    return max(set(found), key=found.count)


def graph(shots, crops, sources):
    parts = []
    for i, (clip, start, end) in enumerate(shots):
        parts.append(
            f'[{sources.index(clip)}:v]trim={start:.3f}:{end:.3f},setpts=PTS-STARTPTS,'
            f'crop={crops[clip]},scale=1440:1080:force_original_aspect_ratio=increase,'
            f'crop=1440:1080,setsar=1,fps=24[s{i}]')
    labels = ''.join(f'[s{i}]' for i in range(len(shots)))
    return ';'.join(parts) + f';{labels}concat=n={len(shots)}:v=1,pad=1920:1080:240:0:black[v]'


def build(shots, clips_dir, output, ffmpeg=None):
    ffmpeg = ffmpeg or resolve_tool('ffmpeg')
    sources = list(dict.fromkeys(clip for clip, _, _ in shots))
    files = {c: Path(clips_dir) / f'{c}.mp4' for c in sources}
    crops = {c: detect_crop(ffmpeg, f) for c, f in files.items()}
    inputs = [arg for c in sources for arg in ('-i', str(files[c]))]
    subprocess.run(
        [ffmpeg, '-nostdin', '-v', 'error', '-y', *inputs, '-filter_complex',
         graph(shots, crops, sources), '-map', '[v]', '-an', '-c:v', 'libx264', '-preset', 'fast',
         '-crf', '20', '-pix_fmt', 'yuv420p', str(output)],
        check=True, timeout=1800, stdin=subprocess.DEVNULL, capture_output=True)
    return Path(output)
