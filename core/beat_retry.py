"""Reintentos de red para las lecturas públicas de BeatStars.

El detalle del error se escribe con nombres de clase y números solamente: nunca el mensaje,
la URL ni cabeceras, porque el log de GitHub Actions es público.
"""
import http.client
import sys
import time
import urllib.error

DELAYS = (1.0, 3.0, 8.0)  # segundos antes de cada reintento
_STEP = 0.25              # la espera se parte así para poder cancelar desde la app
_STATUSES = frozenset({408, 429, 500, 502, 503, 504})


def transient(exc):
    """True si repetir el pedido puede funcionar (timeout, red caída, servidor saturado)."""
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in _STATUSES
    return isinstance(exc, (OSError, http.client.HTTPException))


def describe(exc):
    """Detalle seguro: ``URLError/gaierror -3``, ``HTTPError 503``, ``TimeoutError``."""
    text = type(exc).__name__
    if isinstance(exc, urllib.error.HTTPError):
        return f"{text} {int(exc.code)}"
    cause = exc.reason if isinstance(exc, urllib.error.URLError) else exc
    if cause is not exc and isinstance(cause, BaseException):
        text += "/" + type(cause).__name__
    number = getattr(cause, "errno", None)
    return f"{text} {number}" if type(number) is int else text


def report(exc, attempt, delay=None):
    """Una línea por intento fallido; ``delay`` None significa que no se reintenta."""
    # sys.__stderr__: el worker diario silencia sys.stderr (core.beat_logs).
    stream = sys.__stderr__
    if stream is None:  # app de escritorio sin consola
        return
    after = "sin reintento" if delay is None else f"reintento en {delay:g} s"
    try:
        stream.write(f"beatstars: intento {attempt} falló ({describe(exc)}); {after}\n")
        stream.flush()
    except (OSError, ValueError):
        pass


def wait(delay, check):
    """Espera ``delay`` segundos llamando a ``check`` (levanta si se canceló)."""
    for _ in range(max(1, round(delay / _STEP))):
        time.sleep(_STEP)
        check()
