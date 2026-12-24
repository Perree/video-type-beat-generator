# -*- coding: utf-8 -*-
"""WyreScapes: elige qué tracks entran en la mixtape del día y en qué orden.

Reglas (decisión del usuario):
- La carpeta de tracks se lee en cada corrida (``.wav``/``.mp3``; ``.asd`` y el resto se
  ignoran), así los tracks nuevos entran solos.
- Cada track aparece UNA sola vez por video. Nunca se repite para alargar.
- Orden al azar y distinto del orden del video anterior.
- Las versiones ``*_slowed`` van en un segundo bloque, después de todos los originales,
  y nunca pegadas a su original.
- Entran como mucho ``max_songs`` temas (original y ``_slowed`` juntos). Si hay más, se
  turnan: los que quedaron fuera del video anterior entran seguro en el siguiente.
- Duración = suma de los tracks. ``max_seconds`` (~2 h) es solo un tope: si la música
  lo supera, entra un subconjunto priorizando los tracks menos usados.

El estado (orden anterior y conteo de usos por track) vive en un JSON local, por nombre
de archivo. Este módulo no llama a ffmpeg: las duraciones llegan como dict.
"""
import json
import os
import random

AUDIO_EXTS = ('.wav', '.mp3')
SLOWED_SUFFIX = '_slowed'
DEFAULT_MAX_SECONDS = 2 * 60 * 60
DEFAULT_MAX_SONGS = 8
DEFAULT_STATE_PATH = os.path.join('config', 'wyrescapes_state.json')
_SHUFFLE_TRIES = 50


def scan_tracks(folder):
    """Rutas de los tracks de ``folder`` (orden alfabético). Ignora ``.asd`` y otros."""
    if not os.path.isdir(folder):
        return []
    names = sorted(n for n in os.listdir(folder)
                   if n.lower().endswith(AUDIO_EXTS) and os.path.isfile(os.path.join(folder, n)))
    return [os.path.join(folder, n) for n in names]


def empty_state():
    return {'last_order': [], 'counts': {}, 'videos': 0}


def load_state(path=DEFAULT_STATE_PATH):
    """Estado guardado, o uno vacío si no existe o está roto."""
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return empty_state()
    state = empty_state()
    if isinstance(data, dict):
        if isinstance(data.get('last_order'), list):
            state['last_order'] = [str(x) for x in data['last_order']]
        if isinstance(data.get('counts'), dict):
            state['counts'] = {str(k): int(v) for k, v in data['counts'].items()
                               if isinstance(v, (int, float))}
        state['videos'] = int(data.get('videos') or 0)
    return state


def save_state(state, path=DEFAULT_STATE_PATH):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _select(names, durations, counts, rng, max_seconds):
    """Todos si entran en el tope; si no, los menos usados (empate al azar) que quepan."""
    total = sum(durations[n] for n in names)
    if total <= max_seconds:
        return list(names)
    ranked = sorted(names, key=lambda n: (counts.get(n, 0), rng.random()))
    chosen, used = [], 0.0
    for name in ranked:
        if used + durations[name] <= max_seconds:
            chosen.append(name)
            used += durations[name]
    return chosen or ranked[:1]  # un track más largo que el tope igual sale solo


def _rotate_songs(names, previous, rng, max_songs):
    """Hasta ``max_songs`` temas: primero los que no sonaron en el video anterior."""
    songs = sorted({_song(n) for n in names})
    if not max_songs or len(songs) <= max_songs:
        return list(names)
    last = {_song(n) for n in previous}
    keep = set(sorted(songs, key=lambda s: (s in last, rng.random()))[:max_songs])
    return [n for n in names if _song(n) in keep]


def _shuffle_unlike(names, previous, rng):
    """Orden al azar distinto de ``previous`` (si hay más de un track)."""
    order = list(names)
    for _ in range(_SHUFFLE_TRIES):
        rng.shuffle(order)
        if order != previous:
            return order
    if len(order) > 1:
        order[0], order[1] = order[1], order[0]
    return order


def is_slowed(name):
    return os.path.splitext(name)[0].lower().endswith(SLOWED_SUFFIX)


def _song(name):
    """Nombre del tema sin extensión ni ``_slowed``: une cada versión con su original."""
    stem = os.path.splitext(name)[0].lower()
    return stem[:-len(SLOWED_SUFFIX)] if is_slowed(name) else stem


def _order_blocks(names, previous, rng):
    """Originales y después slowed, cada bloque al azar y distinto del video anterior."""
    first, second = (
        _shuffle_unlike([n for n in names if is_slowed(n) == slowed],
                        [n for n in previous if is_slowed(n) == slowed], rng)
        for slowed in (False, True))
    if first and len(second) > 1 and _song(first[-1]) == _song(second[0]):
        second.append(second.pop(0))
    return first + second


def plan_mixtape(names, durations, state=None, rng=None, max_seconds=DEFAULT_MAX_SECONDS,
                 max_songs=DEFAULT_MAX_SONGS):
    """Orden de tracks (nombres de archivo) para el próximo video.

    Args:
        names: nombres de archivo disponibles.
        durations: ``{nombre: segundos}``; los que falten o valgan <= 0 se descartan.
        state: estado de ``load_state`` (orden anterior y conteos).
        rng: ``random.Random`` (tests); por defecto uno nuevo.
        max_seconds: tope de duración del video.
        max_songs: temas por video (``None`` = sin tope).

    Returns:
        Lista sin repetidos, distinta del orden anterior cuando hay más de un track.
    """
    state = state or empty_state()
    rng = rng or random.Random()
    valid = sorted({n for n in names if (durations.get(n) or 0) > 0})
    if not valid:
        return []
    previous = list(state.get('last_order') or [])
    valid = _rotate_songs(valid, previous, rng, max_songs)
    chosen = _select(valid, durations, state.get('counts') or {}, rng, max_seconds)
    return _order_blocks(chosen, previous, rng)


def record_use(state, order):
    """Anota el video hecho: orden anterior y +1 a cada track usado. Devuelve el estado."""
    counts = dict(state.get('counts') or {})
    for name in order:
        counts[name] = counts.get(name, 0) + 1
    return {'last_order': list(order), 'counts': counts,
            'videos': int(state.get('videos') or 0) + 1}
