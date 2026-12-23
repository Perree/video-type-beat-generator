"""Isolated daily pipeline using Dropbox only; live mode requires explicit release gates."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import tempfile

from core import kit_cloud, youtube
from core.beat_assets import DropboxAssets
from core import melodic_saint as ms, melodic_saint_payhip as payhip, melodic_saint_thumb as thumbs
from core import melodic_saint_names as names
from core.melodic_saint_render import render

ARGENTINA = timezone(timedelta(hours=-3))


def scheduled_day(profile, day):
    """Calendar cadence, anchored independently of month boundaries and runner delays."""
    interval = profile.get('publish_every_days', 1)
    anchor = date.fromisoformat(profile.get('schedule_anchor', '1970-01-01'))
    if type(interval) is not int or not 1 <= interval <= 365:
        raise ValueError('invalid publication interval')
    offset = (day-anchor).days
    return offset >= 0 and offset % interval == 0


def next_scheduled_day(profile, now):
    now = now.astimezone(ARGENTINA)
    slot = now.replace(hour=profile['publish_hour_ar'], minute=0, second=0, microsecond=0)
    start = now.date() if slot > now+timedelta(minutes=30) else now.date()+timedelta(days=1)
    anchor = date.fromisoformat(profile.get('schedule_anchor','1970-01-01'))
    start = max(start,anchor)
    for offset in range(365):
        candidate = start+timedelta(days=offset)
        if scheduled_day(profile,candidate): return candidate
    raise ValueError('no publication slot')


def check_channel(expected, tokens_dir):
    if not expected or not expected.startswith('UC'):
        raise RuntimeError('Melodic Saint channel ID is not configured')
    creds = youtube._load_credentials(ms.TOKEN_NAME, tokens_dir)
    items = youtube._service(creds).channels().list(part='id,snippet', mine=True).execute().get('items', [])
    if len(items) != 1 or items[0].get('id') != expected or items[0].get('snippet', {}).get('title', '').strip().casefold() != 'melodic saint':
        raise RuntimeError('OAuth channel does not match Melodic Saint')


def validate_state(state):
    if not isinstance(state, dict) or state.get('version') != 1 or not isinstance(state.get('published'), list) or 'pending' not in state:
        raise ValueError('invalid Melodic Saint state')
    days = set()
    for row in state['published']:
        if not isinstance(row, dict) or any(not row.get(k) for k in ('day','beat_id','background_id','phrase_id','sound_id','youtube_id')) or row['day'] in days:
            raise ValueError('invalid publication history')
        days.add(row['day'])
    if state['pending'] is not None and not isinstance(state['pending'], dict): raise ValueError('invalid pending upload')
    return state


def run(dbx, profile, day=None, *, mode='dry-run', output=None, tokens_dir=None,
        expected_channel=None, renderer=render, uploader=youtube.upload, verifier=check_channel,
        clock=lambda: datetime.now(timezone.utc), assets_factory=DropboxAssets):
    if mode not in ('dry-run', 'private-pilot', 'live'): raise ValueError('unknown mode')
    now = clock().astimezone(ARGENTINA)
    day = day or next_scheduled_day(profile,now)
    if not isinstance(day, date): raise ValueError('invalid date')
    slot = datetime.combine(day, datetime.min.time(), tzinfo=ARGENTINA).replace(hour=profile['publish_hour_ar'])
    if mode == 'live':
        if not all(profile.get(k) is True for k in ('public_enabled','commercial_rights_confirmed','metadata_approved')):
            raise RuntimeError('public release disabled: rights and metadata must be approved')
        if slot <= now + timedelta(minutes=30): raise ValueError('publication too soon or in the past')
        if not scheduled_day(profile,day): raise ValueError('date outside Melodic Saint publication cadence')
    if mode != 'dry-run': verifier(expected_channel,tokens_dir)
    data, rev = kit_cloud.read_json_rev(ms.STATE_PATH, dbx=dbx)
    state = ms.empty_state() if data is None and rev is None else validate_state(data)
    old = next((r for r in state['published'] if r['day'] == day.isoformat()), None)
    if old and mode == 'live':
        if old.get('thumbnail_ok') is False:  # el video ya está: solo reintentar la miniatura
            with tempfile.TemporaryDirectory(prefix='melodic-saint-') as tmp:
                images = ms.list_catalog(dbx, profile['backgrounds_path'])
                if thumbs.repair(old, images, assets_factory(dbx), tmp, tokens_dir):
                    old['thumbnail_ok'] = True
                    kit_cloud.write_json(ms.STATE_PATH, state, rev=rev, dbx=dbx)
        return {'status':'already',**old}
    if state['pending'] and mode == 'live':
        raise RuntimeError('uncertain earlier upload: inspect YouTube Studio and reconcile state first')
    beats = ms.list_catalog(dbx, profile['beats_path'], beats=True)
    beat_names = [b['name'] for b in beats]  # todos, aunque alguno no sea vendible
    beats = payhip.with_links(beats, dbx, required=mode == 'live',
                             path=profile.get('payhip_links_path', ms.PAYHIP_LINKS_PATH))
    if mode == 'live' and not beats:
        raise RuntimeError('no beats with a verified Payhip purchase link and commercial rights')
    images = ms.list_catalog(dbx, profile['backgrounds_path'])
    job = ms.plan(beats,images,state['published'],day.isoformat())
    purchase_url = job['beat']['payhip_url']
    title_name = names.pick(job['beat'],state['published'],beat_names)
    meta = ms.metadata(job['beat'],profile,purchase_url,day.isoformat(),title_name)
    rec = ms.record(job)
    if title_name: rec['title_name'] = title_name
    result = dict(rec, title=meta['title'], description=meta['description'], background=job['background']['name_file'],
                  phrase=job['phrase']['text'], sound=job['sound']['name'], beats_available=len(beats), names_left=len(names.unused(state['published']+[rec],beat_names)), backgrounds_available=len(images),purchase_url=purchase_url)
    with tempfile.TemporaryDirectory(prefix='melodic-saint-') as tmp:
        root = Path(tmp); beat=root/'beat.mp3'; image=root/'background.jpg'; video=root/'video.mp4'
        assets = assets_factory(dbx)
        assets.download(job['beat']['path'],beat,80*1024**2,rev=job['beat']['rev'])
        assets.download(job['background']['path'],image,20*1024**2,rev=job['background']['rev'])
        renderer(beat,image,job['phrase']['text'],job['sound']['id'],video)
        thumb = None
        if (root/'still.png').is_file():
            thumb = thumbs.save(root/'still.png', root/'thumbnail.jpg')
        if output:
            import shutil
            output = Path(output); output.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(video,output)
        if mode == 'dry-run': return dict(result,status='dry-run',video_bytes=video.stat().st_size)
        if mode == 'live':
            # CAS reservation before external upload: cannot automatically retry an uncertain insert.
            state = dict(state,pending=rec)
            reservation_rev = kit_cloud.write_json(ms.STATE_PATH,state,rev=rev if rev is not None else kit_cloud.NEW,dbx=dbx)
            if not reservation_rev: raise RuntimeError('reservation revision missing')
        # Pilot stays private, never scheduled or recorded in the rotation.
        uploaded = uploader(ms.TOKEN_NAME,str(video),meta['title'],meta['description'],tags=meta['tags'],
                            thumbnail=str(thumb) if thumb else None,
                            privacy='private',publish_at=slot.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if mode == 'live' else None,
                            tokens_dir=tokens_dir,synthetic_media=True)
        if not uploaded.get('youtube_id'): raise RuntimeError('upload did not return an ID')
        if mode == 'live':
            entry = dict(rec,youtube_id=uploaded['youtube_id'],url=uploaded['url'],publish_at=slot.isoformat(),
                         thumbnail_ok=not uploaded.get('thumbnail_error'))
            kit_cloud.write_json(ms.STATE_PATH,dict(state,published=state['published']+[entry],pending=None),rev=reservation_rev,dbx=dbx)
    return dict(result,status='pilot' if mode=='private-pilot' else 'uploaded',url=uploaded['url'],
                thumbnail_ok=not uploaded.get('thumbnail_error'))
