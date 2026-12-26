"""matwyrebeats v2: el canal enfocado en cuatro artistas, sin beats de trap.

Versión aparte de matwyre_v1 para que lo ya publicado o programado siga validando.
"""
from itertools import combinations
from core.beat_matwyre import context

MODE = 'matwyre_v2'
SELECTION = 'matwyre:v2'
ARTISTS = ('Khea', '3AM', 'Seven Kayne', 'Milo J')


def matches(track):
    try:
        return context(track)['family'] != 'trap'
    except ValueError:
        return False


def keywords(title, base):
    """Las etiquetas nombran la misma dupla que el título."""
    pair = title_pair(title)
    if not pair:
        return base
    a, b = (name.lower() for name in pair)
    return [f'{a} type beat', f'{b} type beat', base[2], f'{a} x {b} type beat'] + base[4:]


def title_pair(title):
    for a in ARTISTS:
        for b in ARTISTS:
            if a != b and f'{a} x {b} ' in title:
                return [a, b]
    return []


def pairs(info, seed, variants):
    """Duplas de dos artistas del nicho; los que vienen en las etiquetas van primero."""
    known = [name for name in info['artists'] if name in ARTISTS]
    others = [name for name in ARTISTS if name not in known]
    if len(known) >= 2:
        return [known[:2], known[1::-1]]
    if known:
        shift = seed % len(others)
        a, b, c = others[shift:] + others[:shift]
        return [[known[0], a], [b, known[0]], [known[0], c]]
    every = [list(pair) for pair in combinations(ARTISTS, 2)]
    shift = seed % len(every)
    return (every[shift:] + every[:shift])[:variants]
