# -*- coding: utf-8 -*-
"""Reglas propias de cada horario de ``kit_preview.slots``: géneros y formato.

``{"weekday": 0, "hour": 18, "minute": 0, "genres": ["guitarras"]}``. Sin ``genres`` el
horario toma cualquier kit, como siempre. La prioridad no cambia: de la cola de
``kit_week.open_week`` (primero el que hace más que no sale) el horario toma el primer kit de
sus géneros y, si no queda ninguno, el primero de la cola antes que quedar sin video.

``"format": "short"`` o ``"long"`` elige el largo del video (``kit_format``); sin la clave
sale como siempre.

Toda clave de un horario que no sea día u hora es una regla suya: se conserva al guardar
desde el panel aunque el panel no la muestre.
"""
import copy
from datetime import timedelta

from core import kit_format
from core.kit_publish import next_slot

TIME_KEYS = ('weekday', 'hour', 'minute')
GENRES = 'genres'
FORMAT = 'format'


def _norm(value):
    return str(value or '').strip().lower()


def clean_genres(value, configured=None):
    """Lista de géneros de un horario, sin repetidos.

    Con ``configured`` (``kit_preview.genres``) cada género tiene que estar en esa lista y sale
    escrito como figura ahí.

    Raises:
        ValueError: con un mensaje apto para mostrar al usuario.
    """
    if not isinstance(value, list) or not value:
        raise ValueError('"genres" tiene que ser una lista con al menos un género.')
    known = {_norm(g): str(g).strip() for g in configured} if configured else None
    out = {}
    for genre in value:
        if not _norm(genre) or not isinstance(genre, str):
            raise ValueError('"genres" solo admite nombres de género.')
        if known is not None and _norm(genre) not in known:
            raise ValueError(f'el género "{genre.strip()}" no está entre los configurados.')
        out.setdefault(_norm(genre), known[_norm(genre)] if known else genre.strip())
    return list(out.values())


def check(slots, configured=None):
    """``(slots, avisos)`` para el worker: una regla mal cargada avisa y no frena la semana.

    Una lista mal formada se quita (el horario toma cualquier kit). Un género que no está
    configurado se deja: no coincide con ningún kit, así que ese horario cae en el plan B.
    Un formato desconocido se quita (el video sale como siempre).
    """
    out, warnings = [], []
    for number, slot in enumerate(slots, 1):
        if GENRES in slot:
            try:
                clean_genres(slot[GENRES])
            except ValueError:
                slot = {k: v for k, v in slot.items() if k != GENRES}
                warnings.append(f'Horario {number}: "genres" está mal cargado en la config; '
                                'ese horario toma cualquier kit.')
            else:
                try:
                    clean_genres(slot[GENRES], configured)
                except ValueError as exc:
                    warnings.append(f'Horario {number}: {exc}')
        if FORMAT in slot:
            try:
                slot = {**slot, FORMAT: kit_format.clean(slot[FORMAT])}
            except ValueError:
                slot = {k: v for k, v in slot.items() if k != FORMAT}
                warnings.append(f'Horario {number}: "format" está mal cargado en la config; '
                                'ese horario sale con el largo de siempre.')
        out.append(slot)
    return out, warnings


def spec_for(when, slots):
    """Horario de ``slots`` del que sale la fecha ``when`` (con o sin variación); {} si ninguno."""
    before = when - timedelta(minutes=1)
    return next((slot for slot in slots if next_slot(before, [slot]) == when), {})


def pick(queue, entries, genres):
    """Qué kit de ``queue`` le toca a un horario que acepta ``genres``.

    Args:
        queue: selecciones en orden de prioridad (no vacía).
        entries: ``{dropbox_path: entrada del catálogo}``.
        genres: géneros del horario; None o vacío = cualquiera.

    Returns:
        ``(indice, de_otro_genero)``; ``de_otro_genero`` es True cuando no quedaba ningún kit
        de los géneros pedidos y le toca el primero de la cola.
    """
    if not genres:
        return 0, False
    wanted = {_norm(genre) for genre in genres}
    for index, selection in enumerate(queue):
        entry = entries.get(selection['pack']['dropbox_path']) or {}
        if _norm(entry.get('genre')) in wanted:
            return index, False
    return 0, True


def _time_key(slot):
    return tuple(slot.get(key) or 0 for key in TIME_KEYS)


def keep_rules(saved, edited):
    """Horarios editados en el panel, cada uno con las reglas que tenía guardadas.

    Se reconocen por día y hora. A una fila a la que se le cambió el horario le quedan sus
    reglas si la cantidad de horarios es la misma. Lo que trae ``edited`` manda.
    """
    saved = [slot for slot in saved or [] if isinstance(slot, dict)]
    by_time = {_time_key(slot): slot for slot in saved}
    still_used = {_time_key(slot) for slot in edited}
    out = []
    for index, slot in enumerate(edited):
        old = by_time.get(_time_key(slot))
        if old is None and len(saved) == len(edited) and _time_key(saved[index]) not in still_used:
            old = saved[index]
        rules = {k: v for k, v in (old or {}).items() if k not in TIME_KEYS}
        out.append({**copy.deepcopy(rules), **copy.deepcopy(slot)})
    return out
