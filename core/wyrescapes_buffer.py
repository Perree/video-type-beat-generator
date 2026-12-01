# -*- coding: utf-8 -*-
"""WyreScapes en la nube: búfer de videos ya subidos y programados para los próximos días.

GitHub demora o saltea los crons; subiendo por adelantado, una corrida perdida no deja un día
sin video. Cada día es una corrida normal de ``wyrescapes_cloud_run.run`` (se saltea si ya está
publicado; los estados se escriben solo después de subir), en orden y de a uno.
"""
from datetime import datetime, timedelta, timezone

from core import wyrescapes_cloud_run as runner

MAX_AHEAD = 3  # cuota de YouTube: ~1600 unidades por subida sobre 10.000 diarias


def _utc_now():
    return datetime.now(timezone.utc)


def run_ahead(dbx, day=None, ahead=0, *, private_pilot=False, clock=_utc_now, on_result=None,
              **options):
    """Corre ``day`` y los ``ahead`` días siguientes. Devuelve los resultados en orden.

    Args:
        day: primer día; None = hoy en Argentina (y, como siempre, se anotan los días perdidos).
        ahead: días extra; el piloto privado hace un solo día.
        on_result: ``fn(resultado)`` apenas termina cada día.
        options: el resto de los argumentos de ``runner.run``.

    Se corta en el primer día que falla (los anteriores quedan guardados): la excepción sale
    con ``day`` (``AAAA-MM-DD``) además de ``step``.
    """
    first = day or runner.argentina_today(clock())
    results = []
    for offset in range(1 if private_pilot else ahead + 1):
        current = first + timedelta(days=offset)
        # Hoy sin fecha explícita va con None: es lo que hace anotar los días perdidos.
        target = None if offset == 0 and day is None else current
        try:
            result = runner.run(dbx, target, private_pilot=private_pilot, clock=clock, **options)
        except Exception as exc:
            exc.day = current.isoformat()
            raise
        results.append(result)
        if on_result is not None:
            on_result(result)
    return results
