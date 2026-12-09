# -*- coding: utf-8 -*-
"""ambrnoir: reglas del canal (videos cortos, cada 2 días, títulos, metadata, canal correcto).

El canal no se verifica por teléfono, así que cada video dura menos de 15 minutos. La música es la
misma carpeta de WyreScapes; entran 3 o 4 temas por video, priorizando los menos usados.
Config en el repo: ``config/ambrnoir.json`` (id del canal) y ``config/ambrnoir_titles.json``.
"""
import json
from datetime import date
from pathlib import Path

from core import mixtape, youtube
from core import wyrescapes_upload as wu

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / 'config' / 'ambrnoir.json'
TITLES_PATH = ROOT / 'config' / 'ambrnoir_titles.json'
TOKEN_NAME = 'ambrnoir'

MAX_SECONDS = 885  # tope del video final
PLAN_SECONDS = 880  # margen: a 1 fps el contenedor puede redondear un poco hacia arriba
EVERY_DAYS = 2
LOW_TITLES = 5

TAGS = ['deep focus music', 'ambient playlist', 'music for studying', 'late night work',
        'flow state', 'work music', 'dark ambient', 'motivation playlist',
        'entrepreneur playlist', 'build in silence', 'coding music', 'slowed reverb ambient']
CALL = "put this on, set one goal, and don't get up until it's done."
AI_NOTE = 'visuals created with AI. all music is original, made without AI.'
HASHTAGS = '#deepfocus #ambient #flowstate'


class AmbrnoirError(RuntimeError):
    """Mensajes propios, sin datos privados: se pueden mostrar en el log."""


def load_channel_id(path=CONFIG_PATH):
    """Id del canal conectado, o ``''`` si todavía no se conectó."""
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        return ''
    return str(data.get('channel_id') or '').strip()


def load_titles(path=TITLES_PATH):
    """``[{'title', 'line'}]`` en orden de publicación, validados."""
    items = json.loads(Path(path).read_text(encoding='utf-8'))
    seen = set()
    for item in items:
        title, line = item.get('title', ''), item.get('line', '')
        if not title or not line or len(title) > 100 or set('<>') & set(title + line):
            raise AmbrnoirError(f'título inválido: {title!r}')
        if title != title.lower() or line != line.lower() or not title.endswith('.'):
            raise AmbrnoirError(f'formato de título inválido: {title!r}')
        if title in seen:
            raise AmbrnoirError(f'título repetido: {title!r}')
        seen.add(title)
    return items


def unused_titles(titles, published):
    used = {str(e.get('title') or '').lower() for e in published}
    return [t for t in titles if t['title'] not in used]


def next_title(titles, published):
    """Título que toca: el primero sin usar; si se acabaron, el que salió hace más tiempo.

    La rueda no se frena: repetir un título es válido en YouTube. Sin cola devuelve
    ``left == 0`` para que el aviso de «quedan pocos títulos» siga saltando.
    """
    pending = unused_titles(titles, published)
    if pending:
        return pending[0], len(pending)
    last = {}
    for index, item in enumerate(published):
        last[str(item.get('title') or '').lower()] = (str(item.get('day') or ''), index)
    return min(titles, key=lambda t: last.get(t['title'], ('', -1))), 0


def build_metadata(entry):
    description = '\n\n'.join((entry['line'], CALL, AI_NOTE, HASHTAGS))  # sin link por ahora
    return {'title': entry['title'], 'description': description, 'tags': list(TAGS)}


# --- calendario ------------------------------------------------------------

def start_day(published):
    """Día del primer video subido; None si todavía no hay ninguno."""
    days = [date.fromisoformat(e['day']) for e in published if e.get('day')]
    return min(days) if days else None


def is_publish_day(day, published):
    """Cada ``EVERY_DAYS`` días contando desde el primero (sin videos, hoy es el primero)."""
    start = start_day(published)
    return start is None or (day - start).days % EVERY_DAYS == 0


def published_entry(day, published):
    return next((e for e in published
                 if e.get('day') == day.isoformat() and e.get('youtube_id')), None)


# --- música ----------------------------------------------------------------

def plan_tracks(durations, state, rng=None):
    """Orden de temas que entra en ``PLAN_SECONDS``."""
    fitting = {n: s for n, s in durations.items() if s <= PLAN_SECONDS}
    order = mixtape.plan_mixtape(list(fitting), fitting, state, rng=rng,
                                 max_seconds=PLAN_SECONDS)
    if not order:
        raise AmbrnoirError('no hay temas utilizables')
    return order


# --- subida ----------------------------------------------------------------

def token_channel_id(tokens_dir=None):
    creds = youtube._load_credentials(TOKEN_NAME, tokens_dir)
    items = youtube._service(creds).channels().list(part='id', mine=True).execute().get(
        'items') or []
    return items[0].get('id', '') if items else ''


def upload(video, meta, thumbnail, slot, channel_id, tokens_dir=None, uploader=youtube.upload,
           channel_check=token_channel_id, private=False):
    """Sube privado y programado para ``slot``; con ``private`` queda privado sin fecha.

    Antes verifica que el token sea del canal de ambrnoir: nunca se sube a otro.
    """
    if not channel_id:
        raise AmbrnoirError('falta el id del canal en config/ambrnoir.json')
    found = channel_check(tokens_dir)
    if found != channel_id:
        raise AmbrnoirError(f'el token es del canal {found or "?"}, no de ambrnoir. No se subió.')
    return uploader(TOKEN_NAME, video, meta['title'], meta['description'], tags=meta['tags'],
                    thumbnail=thumbnail, privacy='private',
                    publish_at=None if private else wu.publish_at_utc(slot),
                    tokens_dir=tokens_dir, synthetic_media=True)
