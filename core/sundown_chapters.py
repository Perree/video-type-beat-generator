"""Capítulos Intro / Hook / Verse estimados por la energía de cada compás. Solo lee el audio.

El Intro termina en el compás (4, 8 o 12) donde más crece el arreglo; el Verse empieza 8 o 16
compases después, donde más cambia. El compás sale del BPM del nombre del archivo.
"""
import subprocess

from core.ffmpeg_util import resolve_tool

RATE = 22050
BANDS = ((20, 150), (150, 2000), (2000, 11025))
FLOOR = -55.0  # dB: por debajo es «sin batería»; evita que un silencio domine la cuenta


def decode(path, ffmpeg=None):
    """PCM mono en memoria; el archivo no se toca."""
    import numpy as np
    ffmpeg = ffmpeg or resolve_tool('ffmpeg')
    if not ffmpeg:
        raise RuntimeError('FFmpeg unavailable')
    raw = subprocess.run(
        [ffmpeg, '-nostdin', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(RATE),
         '-f', 'f32le', '-'],
        check=True, capture_output=True, timeout=300, stdin=subprocess.DEVNULL).stdout
    return np.frombuffer(raw, np.float32)


def bar_levels(samples, bpm):
    import numpy as np
    size = int(RATE * 240 / bpm)
    freqs = np.fft.rfftfreq(size, 1 / RATE)
    masks = [(freqs >= low) & (freqs < high) for low, high in BANDS]
    rows = []
    for start in range(0, len(samples) - size + 1, size):
        power = np.abs(np.fft.rfft(samples[start:start + size])) ** 2
        rows.append([max(FLOOR, 10 * np.log10(power[m].sum() / size ** 2 + 1e-10))
                     for m in masks])
    return np.array(rows).reshape(-1, len(BANDS))


def boundaries(levels):
    """(compás del Hook, compás del Verse), o None si el beat es demasiado corto."""
    import numpy as np
    if len(levels) < 28:
        return None

    def rise(bar):
        change = levels[bar:bar + 4].mean(axis=0) - levels[:bar].mean(axis=0)
        return np.clip(change, 0, None).sum()

    def change(bar):
        return np.abs(levels[bar:bar + 4].mean(axis=0) - levels[bar - 4:bar].mean(axis=0)).sum()

    hook = max((4, 8, 12), key=rise)        # ante un empate gana el más temprano
    verse = max((hook + 8, hook + 16), key=change)
    return hook, verse


def stamp(seconds):
    return f'{int(seconds) // 60}:{int(seconds) % 60:02d}'


def chapters(path, bpm, decoder=decode):
    """Líneas «0:00 Intro» para la descripción; lista vacía si no se pueden calcular."""
    found = boundaries(bar_levels(decoder(path), bpm))
    if not found:
        return []
    # YouTube exige capítulos de 10 s: un intro de 4 compases rápidos se anota en 0:10.
    hook, verse = (stamp(max(10, bar * 240 / bpm)) for bar in found)
    return ['0:00 Intro', f'{hook} Hook', f'{verse} Verse']
