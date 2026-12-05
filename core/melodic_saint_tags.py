"""Etiquetas y hashtags de Melodic Saint: unas fijas y el resto rota según el día."""
from datetime import date

FIXED = ('juice wrld type beat', 'guitar type beat', 'melodic saint')
POOL = ('free juice wrld type beat', 'juice wrld guitar type beat', 'juice wrld melodic type beat',
        'love melodic trap beat', 'sad guitar type beat', 'emotional guitar type beat',
        'chill rap type beat', 'melodic trap type beat', 'sad type beat', 'nostalgic type beat',
        'melodic type beat', 'love trap type beat', 'emotional trap beat', 'free guitar type beat',
        'acoustic guitar type beat', 'sad melodic type beat', 'heartbreak type beat',
        'emo rap type beat', 'emo trap type beat', 'late night type beat', 'free melodic type beat',
        'sad trap beat', 'guitar trap instrumental')
FIXED_HASHTAG = '#juicewrldtypebeat'
HASHTAGS = ('#melodictypebeat', '#guitartypebeat', '#sadtypebeat', '#emotrap',
            '#chillrapbeat', '#melodictrap', '#freetypebeat')
PER_VIDEO = 10
# Única palabra del título que cambia. Ninguna es más larga que «Love»: no recorta el título.
MOODS = ('Love', 'Sad', 'Lost', 'Pain', 'Dark', 'Emo')


def _window(pool, size, turn):
    """Ventana deslizante. Con tamaño y banco coprimos, cada día sale una combinación distinta."""
    return [pool[(turn * size + i) % len(pool)] for i in range(size)]


def mood(day=None, anchor='1970-01-01'):
    turn = (date.fromisoformat(day) - date.fromisoformat(anchor)).days if day else 0
    return MOODS[turn % len(MOODS)]


def pick(day=None, anchor='1970-01-01'):
    """(etiquetas, hashtags) del día; el mismo día siempre da lo mismo."""
    turn = (date.fromisoformat(day) - date.fromisoformat(anchor)).days if day else 0
    return (list(FIXED) + _window(POOL, PER_VIDEO, turn),
            [FIXED_HASHTAG] + _window(HASHTAGS, 2, turn))
