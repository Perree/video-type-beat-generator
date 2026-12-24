"""Corrida de un canal de beats: dry-run, piloto privado o programado, con estado CAS en Dropbox.

``channel`` describe el canal; por defecto es Alabama (Dark Trap: ``core.darktrap_run``).
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable
import shutil
import tempfile

from core import kit_cloud, youtube
from core import alabama as al, melodic_saint as ms
from core.alabama_render import render, thumbnail
from core.beat_assets import DropboxAssets
from core.melodic_saint_run import ARGENTINA, next_scheduled_day, scheduled_day

GATES = ('public_enabled', 'commercial_rights_confirmed', 'metadata_approved')
LOW_IMAGES, LOW_NEW_BEATS = 50, 5
ROW_KEYS = ('day', 'beat_id', 'background_id', 'title_name', 'youtube_id')


@dataclass(frozen=True)
class Channel:
    """Lo que cambia de un canal a otro; el resto de la corrida es igual."""
    name: str
    token: str
    handle: str
    state_path: str
    catalog: Callable    # (dbx, profile) -> beats con link
    plan: Callable       # (profile, beats, fondos, historial, día) -> job
    record: Callable
    metadata: Callable
    renderer: Callable
    compose: Callable    # (renderer, beat, fondo, video, miniatura, job) -> miniatura o None
    limit: Callable = lambda profile: None    # corte de publicaciones (None = sin corte)
    row_keys: tuple = ROW_KEYS
    analyze: Callable = None    # (job, beat.mp3) -> job con lo que sale de leer el audio
    ready: Callable = lambda profile: None    # requisito propio para publicar en vivo
    assets: Callable = lambda dbx, profile: ms.list_catalog(dbx, profile['backgrounds_path'])
    asset_limit: int = 20 * 1024 ** 2
    low_images: int = LOW_IMAGES


def _catalog(dbx, profile):
    return al.with_links(al.list_beats(dbx, profile['beats_path']), profile['products'])


def _plan(profile, beats, images, history, day):
    return al.plan(beats, images, history, day)


def _compose(renderer, beat, image, video, thumb, job):
    renderer(beat, image, video)
    still = video.with_name('still.png')
    return thumbnail(still, thumb) if still.is_file() else None


ALABAMA = Channel(
    name='Alabama', token=al.TOKEN_NAME, handle=al.HANDLE, state_path=al.STATE_PATH,
    catalog=_catalog, plan=_plan, record=al.record, metadata=al.metadata,
    renderer=render, compose=_compose)


def check_channel(expected, tokens_dir, channel=ALABAMA):
    if not expected or not expected.startswith('UC'):
        raise RuntimeError(f'{channel.name} channel ID is not configured')
    creds = youtube._load_credentials(channel.token, tokens_dir)
    items = youtube._service(creds).channels().list(
        part='id,snippet', mine=True).execute().get('items', [])
    if (len(items) != 1 or items[0].get('id') != expected
            or items[0].get('snippet', {}).get('customUrl', '').casefold() != channel.handle):
        raise RuntimeError(f'OAuth channel does not match {channel.name}')


def validate_state(state, channel=ALABAMA):
    if (not isinstance(state, dict) or state.get('version') != 1
            or not isinstance(state.get('published'), list) or 'pending' not in state):
        raise ValueError(f'invalid {channel.name} state')
    days = set()
    for row in state['published']:
        if (not isinstance(row, dict) or any(not row.get(k) for k in channel.row_keys)
                or row['day'] in days):
            raise ValueError('invalid publication history')
        days.add(row['day'])
    return state


def load(dbx, profile, channel=ALABAMA):
    """(estado, rev, beats con link, fondos)."""
    data, rev = kit_cloud.read_json_rev(channel.state_path, dbx=dbx)
    state = ({'version': 1, 'published': [], 'pending': None}
             if data is None and rev is None else validate_state(data, channel))
    beats = channel.catalog(dbx, profile)
    if not beats:
        raise RuntimeError(f'no {channel.name} beats with a Payhip link')
    return state, rev, beats, channel.assets(dbx, profile)


def _done(channel, profile, history):
    limit = channel.limit(profile)
    return limit is not None and len(history) >= limit


def preview(dbx, profile, count, now, channel=ALABAMA):
    """Próximas ``count`` publicaciones simuladas, sin descargar, renderizar ni escribir."""
    state, _, beats, images = load(dbx, profile, channel)
    history = list(state['published'])
    day = next_scheduled_day(profile, now)
    rows = []
    while len(rows) < count and not _done(channel, profile, history):
        if scheduled_day(profile, day) and all(r['day'] != day.isoformat() for r in history):
            job = channel.plan(profile, beats, images, history, day.isoformat())
            history.append(channel.record(job))
            rows.append({'day': day.isoformat(), 'title': channel.metadata(job)['title'],
                         'beat': job['beat']['name'], 'url': job['beat']['url'],
                         'background': job['background']['name_file']})
        day += timedelta(days=1)
    return rows


def alerts(history, beats, images, channel=ALABAMA, profile=None):
    """Avisos de poco material (la rueda igual sigue)."""
    used = {r['beat_id'] for r in history}
    new = sum(1 for b in beats if b['id'] not in used)
    found = []
    # Solo en la subida que estrenó un beat, para no repetir el aviso en cada vuelta.
    first_time = history and all(r['beat_id'] != history[-1]['beat_id'] for r in history[:-1])
    if first_time and new in (LOW_NEW_BEATS, 0):
        found.append(f'{channel.name}: quedan {new} beats sin estrenar; después se repiten.')
    if len(images) < channel.low_images:
        found.append(f'{channel.name}: quedan {len(images)} fondos (menos de {channel.low_images}).')
    if profile is not None and _done(channel, profile, history):
        found.append(f'{channel.name}: {len(history)} publicaciones hechas; no sube más.')
    return found


def run(dbx, profile, day=None, *, mode='dry-run', output=None, tokens_dir=None,
        expected_channel=None, renderer=None, uploader=youtube.upload, verifier=None,
        clock=lambda: datetime.now(timezone.utc), assets_factory=DropboxAssets, notify=None,
        channel=ALABAMA):
    if mode not in ('dry-run', 'private-pilot', 'live'):
        raise ValueError('unknown mode')
    now = clock().astimezone(ARGENTINA)
    day = day or next_scheduled_day(profile, now)
    if not isinstance(day, date):
        raise ValueError('invalid date')
    slot = datetime.combine(day, datetime.min.time(), tzinfo=ARGENTINA).replace(
        hour=profile['publish_hour_ar'])
    if mode == 'live':
        if not all(profile.get(k) is True for k in GATES):
            raise RuntimeError('public release disabled: approval is missing')
        if slot <= now + timedelta(minutes=30):
            raise ValueError('publication too soon or in the past')
        if not scheduled_day(profile, day):
            raise ValueError(f'date outside {channel.name} publication cadence')
        channel.ready(profile)
    if mode != 'dry-run':
        if verifier:
            verifier(expected_channel, tokens_dir)
        else:
            check_channel(expected_channel, tokens_dir, channel)
    state, rev, beats, images = load(dbx, profile, channel)
    old = next((r for r in state['published'] if r['day'] == day.isoformat()), None)
    if old and mode == 'live':
        return {'status': 'already', **old}
    if state['pending'] and mode == 'live':
        raise RuntimeError('uncertain earlier upload: inspect YouTube Studio and reconcile state first')
    job = channel.plan(profile, beats, images, state['published'], day.isoformat())
    meta, rec = channel.metadata(job), channel.record(job)
    result = dict(rec, title=meta['title'], description=meta['description'],
                  background=job['background']['name_file'], beats_available=len(beats),
                  backgrounds_available=len(images))
    with tempfile.TemporaryDirectory(prefix=f'{channel.token}-') as tmp:
        root = Path(tmp)
        beat, image, video = root / 'beat.mp3', root / 'background.jpg', root / 'video.mp4'
        assets = assets_factory(dbx)
        assets.download(job['beat']['path'], beat, 80 * 1024 ** 2, rev=job['beat']['rev'])
        assets.download(job['background']['path'], image, channel.asset_limit,
                        rev=job['background']['rev'])
        if channel.analyze:
            job = channel.analyze(job, beat)
            meta = channel.metadata(job)
            result['description'] = meta['description']
        thumb = channel.compose(renderer or channel.renderer, beat, image, video,
                                root / 'thumbnail.jpg', job)
        if output:
            output = Path(output)
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(video, output)
        if mode == 'dry-run':
            return dict(result, status='dry-run', video_bytes=video.stat().st_size)
        if mode == 'live':
            # Reserva CAS antes de subir: una subida dudosa nunca se reintenta sola.
            state = dict(state, pending=rec)
            reserved = kit_cloud.write_json(channel.state_path, state,
                                            rev=rev if rev is not None else kit_cloud.NEW, dbx=dbx)
            if not reserved:
                raise RuntimeError('reservation revision missing')
        uploaded = uploader(
            channel.token, str(video), meta['title'], meta['description'], tags=meta['tags'],
            thumbnail=str(thumb) if thumb else None, privacy='private',
            publish_at=(slot.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
                        if mode == 'live' else None),
            tokens_dir=tokens_dir, synthetic_media=True)
        if not uploaded.get('youtube_id'):
            raise RuntimeError('upload did not return an ID')
        if mode == 'live':
            entry = dict(rec, youtube_id=uploaded['youtube_id'], url=uploaded['url'],
                         publish_at=slot.isoformat(),
                         thumbnail_ok=not uploaded.get('thumbnail_error'))
            history = state['published'] + [entry]
            kit_cloud.write_json(channel.state_path, dict(state, published=history, pending=None),
                                 rev=reserved, dbx=dbx)
            for text in alerts(history, beats, images, channel, profile):
                try:
                    if notify:
                        notify(text)
                except Exception:
                    print(f'{channel.name}: no se pudo mandar el aviso', flush=True)
    return dict(result, status='pilot' if mode == 'private-pilot' else 'uploaded',
                url=uploaded['url'], thumbnail_ok=not uploaded.get('thumbnail_error'))
