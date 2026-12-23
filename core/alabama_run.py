"""Corrida del canal Alabama: dry-run, piloto privado o programado, con estado CAS en Dropbox."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import shutil
import tempfile

from core import kit_cloud, youtube
from core import alabama as al, melodic_saint as ms
from core.alabama_render import render, thumbnail
from core.beat_assets import DropboxAssets
from core.melodic_saint_run import ARGENTINA, next_scheduled_day, scheduled_day

GATES = ('public_enabled', 'commercial_rights_confirmed', 'metadata_approved')
LOW_IMAGES, LOW_NEW_BEATS = 50, 5


def check_channel(expected, tokens_dir):
    if not expected or not expected.startswith('UC'):
        raise RuntimeError('Alabama channel ID is not configured')
    creds = youtube._load_credentials(al.TOKEN_NAME, tokens_dir)
    items = youtube._service(creds).channels().list(
        part='id,snippet', mine=True).execute().get('items', [])
    if (len(items) != 1 or items[0].get('id') != expected
            or items[0].get('snippet', {}).get('customUrl', '').casefold() != al.HANDLE):
        raise RuntimeError('OAuth channel does not match Alabama')


def validate_state(state):
    if (not isinstance(state, dict) or state.get('version') != 1
            or not isinstance(state.get('published'), list) or 'pending' not in state):
        raise ValueError('invalid Alabama state')
    days = set()
    for row in state['published']:
        keys = ('day', 'beat_id', 'background_id', 'title_name', 'youtube_id')
        if not isinstance(row, dict) or any(not row.get(k) for k in keys) or row['day'] in days:
            raise ValueError('invalid publication history')
        days.add(row['day'])
    return state


def load(dbx, profile):
    """(estado, rev, beats con link, fondos)."""
    data, rev = kit_cloud.read_json_rev(al.STATE_PATH, dbx=dbx)
    state = ({'version': 1, 'published': [], 'pending': None}
             if data is None and rev is None else validate_state(data))
    beats = al.with_links(al.list_beats(dbx, profile['beats_path']), profile['products'])
    if not beats:
        raise RuntimeError('no Alabama beats with a Payhip link')
    return state, rev, beats, ms.list_catalog(dbx, profile['backgrounds_path'])


def preview(dbx, profile, count, now):
    """Próximas ``count`` publicaciones simuladas, sin descargar, renderizar ni escribir."""
    state, _, beats, images = load(dbx, profile)
    history = list(state['published'])
    day = next_scheduled_day(profile, now)
    rows = []
    while len(rows) < count:
        if scheduled_day(profile, day) and all(r['day'] != day.isoformat() for r in history):
            job = al.plan(beats, images, history, day.isoformat())
            history.append(al.record(job))
            rows.append({'day': day.isoformat(), 'title': al.metadata(job)['title'],
                         'beat': job['beat']['name'], 'url': job['beat']['url'],
                         'background': job['background']['name_file']})
        day += timedelta(days=1)
    return rows


def alerts(history, beats, images):
    """Avisos de poco material (la rueda igual sigue)."""
    used = {r['beat_id'] for r in history}
    new = sum(1 for b in beats if b['id'] not in used)
    found = []
    # Solo en la subida que estrenó un beat, para no repetir el aviso en cada vuelta.
    first_time = history and all(r['beat_id'] != history[-1]['beat_id'] for r in history[:-1])
    if first_time and new in (LOW_NEW_BEATS, 0):
        found.append(f'Alabama: quedan {new} beats sin estrenar; después se repiten.')
    if len(images) < LOW_IMAGES:
        found.append(f'Alabama: quedan {len(images)} fondos (menos de {LOW_IMAGES}).')
    return found


def run(dbx, profile, day=None, *, mode='dry-run', output=None, tokens_dir=None,
        expected_channel=None, renderer=render, uploader=youtube.upload, verifier=check_channel,
        clock=lambda: datetime.now(timezone.utc), assets_factory=DropboxAssets, notify=None):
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
            raise ValueError('date outside Alabama publication cadence')
    if mode != 'dry-run':
        verifier(expected_channel, tokens_dir)
    state, rev, beats, images = load(dbx, profile)
    old = next((r for r in state['published'] if r['day'] == day.isoformat()), None)
    if old and mode == 'live':
        return {'status': 'already', **old}
    if state['pending'] and mode == 'live':
        raise RuntimeError('uncertain earlier upload: inspect YouTube Studio and reconcile state first')
    job = al.plan(beats, images, state['published'], day.isoformat())
    meta, rec = al.metadata(job), al.record(job)
    result = dict(rec, title=meta['title'], description=meta['description'],
                  background=job['background']['name_file'], beats_available=len(beats),
                  backgrounds_available=len(images))
    with tempfile.TemporaryDirectory(prefix='alabama-') as tmp:
        root = Path(tmp)
        beat, image, video = root / 'beat.mp3', root / 'background.jpg', root / 'video.mp4'
        assets = assets_factory(dbx)
        assets.download(job['beat']['path'], beat, 80 * 1024 ** 2, rev=job['beat']['rev'])
        assets.download(job['background']['path'], image, 20 * 1024 ** 2,
                        rev=job['background']['rev'])
        renderer(beat, image, video)
        thumb = thumbnail(root / 'still.png', root / 'thumbnail.jpg') \
            if (root / 'still.png').is_file() else None
        if output:
            output = Path(output)
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(video, output)
        if mode == 'dry-run':
            return dict(result, status='dry-run', video_bytes=video.stat().st_size)
        if mode == 'live':
            # Reserva CAS antes de subir: una subida dudosa nunca se reintenta sola.
            state = dict(state, pending=rec)
            reserved = kit_cloud.write_json(al.STATE_PATH, state,
                                            rev=rev if rev is not None else kit_cloud.NEW, dbx=dbx)
            if not reserved:
                raise RuntimeError('reservation revision missing')
        uploaded = uploader(
            al.TOKEN_NAME, str(video), meta['title'], meta['description'], tags=meta['tags'],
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
            kit_cloud.write_json(al.STATE_PATH, dict(state, published=history, pending=None),
                                 rev=reserved, dbx=dbx)
            for text in alerts(history, beats, images):
                try:
                    if notify:
                        notify(text)
                except Exception:
                    print('Alabama: no se pudo mandar el aviso', flush=True)
    return dict(result, status='pilot' if mode == 'private-pilot' else 'uploaded',
                url=uploaded['url'], thumbnail_ok=not uploaded.get('thumbnail_error'))
