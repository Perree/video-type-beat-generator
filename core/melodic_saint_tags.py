"""Rotación por día de Melodic Saint: descriptores del título, etiquetas y hashtags."""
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
# Descriptores del título. Máximo 22 y 14 caracteres: así entran los dos con nombres de hasta 19.
# 11 y 7 son coprimos: 77 combinaciones antes de repetir.
TITLE_FIRST = ('Love Melodic Trap Beat', 'Sad Melodic Trap Beat', 'Emotional Trap Beat',
               'Heartbreak Trap Beat', 'Sad Guitar Trap Beat', 'Nostalgic Trap Beat',
               'Late Night Trap Beat', 'Lonely Melodic Beat', 'Emo Melodic Trap Beat',
               'Acoustic Trap Beat', 'Broken Heart Trap Beat')
TITLE_SECOND = ('Chill Rap Beat', 'Soft Rap Beat', 'Deep Rap Beat', 'Slow Rap Beat',
                'Pain Rap Beat', 'Moody Rap Beat', 'Calm Rap Beat')


def _window(pool, size, turn):
    """Ventana deslizante. Con tamaño y banco coprimos, cada día sale una combinación distinta."""
    return [pool[(turn * size + i) % len(pool)] for i in range(size)]


def _turn(day, anchor):
    return (date.fromisoformat(day) - date.fromisoformat(anchor)).days if day else 0


def title_suffixes(day=None, anchor='1970-01-01'):
    """Finales posibles del título del día, del más largo al vacío."""
    turn = _turn(day, anchor)
    first, second = TITLE_FIRST[turn % len(TITLE_FIRST)], TITLE_SECOND[turn % len(TITLE_SECOND)]
    return (f' | {first} | {second}', f' | {first}', f' | {second}', '')


def pick(day=None, anchor='1970-01-01'):
    """(etiquetas, hashtags) del día; el mismo día siempre da lo mismo."""
    turn = _turn(day, anchor)
    return (list(FIXED) + _window(POOL, PER_VIDEO, turn),
            [FIXED_HASHTAG] + _window(HASHTAGS, 2, turn))
