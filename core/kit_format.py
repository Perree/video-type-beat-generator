# -*- coding: utf-8 -*-
"""Formato corto o largo de un video de loop kit, por horario.

``{"weekday": 2, "hour": 18, "minute": 0, "format": "long"}``. Sin ``format`` el video sale
como siempre (``kit_preview.loops_per_video``).

Corto: 4 loops. Largo: de 6 a 8 loops, sumando hasta llegar a 2 minutos. Un loop nunca se
repite dentro de un video; contra los videos anteriores del kit van primero los sin usar. Un
kit sin 6 loops utilizables sale corto, con aviso.
"""
from core import kit_audio

SHORT, LONG = 'short', 'long'
FORMATS = (SHORT, LONG)
SHORT_LOOPS = 4
LONG_MIN_LOOPS = 6
LONG_MAX_LOOPS = 8
LONG_GOAL_S = 120.0


def clean(value):
    """``"short"`` o ``"long"``.

    Raises:
        ValueError: con un mensaje apto para mostrar al usuario.
    """
    text = value.strip().lower() if isinstance(value, str) else ''
    if text not in FORMATS:
        raise ValueError('"format" tiene que ser "short" o "long".')
    return text


def plan_audio(pack, used_before, rng, video_format, **kw):
    """Plan de audio de un video con formato.

    Los argumentos con nombre (``trim``, ``local_fn``, ``end_fn``) son los de
    ``kit_audio.plan_audio``, que también define lo que se devuelve; se suma ``format``, el
    que salió de verdad (``"short"`` cuando a un largo no le alcanzan los loops).
    """
    if clean(video_format) == SHORT:
        plan = kit_audio.plan_audio(pack, used_before, rng, loops_per_video=SHORT_LOOPS, **kw)
        return {**plan, 'format': SHORT}
    plan = kit_audio.plan_audio(
        pack, used_before, rng, loops_per_video=LONG_MIN_LOOPS, max_loops=LONG_MAX_LOOPS,
        goal_s=LONG_GOAL_S, fallback_loops=SHORT_LOOPS, **kw)
    if not plan['ok']:
        return {**plan, 'format': SHORT}
    count = len(plan['segments'])
    if count < LONG_MIN_LOOPS:
        text = (f"Un video salió en formato corto: al kit no le alcanzan los loops para uno "
                f"largo (hacen falta {LONG_MIN_LOOPS}).")
        return {**plan, 'format': SHORT, 'warnings': plan['warnings'] + [text]}
    if plan['duration'] < LONG_GOAL_S:
        text = (f"Un video largo quedó en {plan['duration']:.0f}s con {count} loops: no llega "
                f"a {LONG_GOAL_S:.0f}s.")
        return {**plan, 'format': LONG, 'warnings': plan['warnings'] + [text]}
    return {**plan, 'format': LONG}
