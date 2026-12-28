"""Phase 4 only: reserved job -> temporary video/thumbnail; never uploads."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from core.beat_http import BeatError
from core.beat_schema import migrate
from core.beat_state import BeatState
from core.beat_preview import PreviewResolver
from core.beat_download import acquire_audio
from core.beat_render import MediaTools, compose
from core.beat_visual import image_focus, image_focus_x, options, image_resource, video_catalog, fetch, thumbnail_resource
from core.beat_montage import render_montage, thumbnail_frame
from core.beat_names import clean_name
from core.beat_intro import cached_intro
from core.beat_thumb_logo import apply_logo, plan as thumbnail_plan
from core.beat_thumb_badges import apply_badges
from core.beat_chat_bubble import apply_bubble, style_for
from core.beat_rotation import image_digest, previous_publication, publication_visual
from core.beat_selection import require_track
from core.beat_visual_schedule import job_options
from core.beat_sections import sections as beat_sections, wants_sections


BAD_IMAGE_CODES = {'image_rejected', 'image_decode_failed'}


def reserved_job(state, job_id, track, channel):
    if channel.get('active') is False:
        raise BeatError('channel_paused')
    require_track(channel, track)
    state = migrate(state, 'state')
    job = state['jobs'].get(job_id)
    if (not job or job['status'] not in ('planned', 'failed')
            or job['track_id'] != track.get('id') or job['channel'] != channel.get('id')):
        raise BeatError('reserved_job_required')
    return state, job


@contextmanager
def render_reserved(cloud, job_id, track, channel, genre, profile_url, dropbox,
                    *, dry_run=False, resolver=None, http=None, tools=None):
    """Consume artifacts INSIDE the context. Cleanup also on caller failure.

    Dry-run reads reservation + selected visual catalog; no downloads or writes.
    Successful rendering commits image selection under a fenced Beats lease.
    """
    require_track(channel, track)
    store = BeatState(cloud)
    owner = None
    try:
        if not dry_run:
            owner = store.acquire(ttl=3600, require_existing=True)
        state, _ = cloud.read('state')
        state, job = reserved_job(state, job_id, track, channel)
        spec = job_options(channel, job)
        if options(channel)['mode'] == 'alternate' and not dry_run and not job.get('visual_mode_snapshot'):
            def freeze_mode(document):
                store._lease(document, owner)
                _, current = reserved_job(document, job_id, track, channel)
                if current != job and current != dict(job, visual_mode_snapshot=spec['mode']):
                    raise BeatError('reservation_changed')
                document['jobs'][job_id]['visual_mode_snapshot'] = spec['mode']
            cloud.update('state', freeze_mode, guard=lambda doc: store._lease(doc, owner))
            state, _ = cloud.read('state')
            state, job = reserved_job(state, job_id, track, channel)
            spec = job_options(channel, job)
        # Video mode with a Dropbox image folder for the genre: rotate those images as thumbnails.
        folder_thumbnail = (spec['mode'] == 'video' and spec['thumbnail_source'] == 'auto'
                            and genre in channel.get('dropbox_images', {}))
        image = image_resource(channel, genre, state, job, dropbox) if spec['mode'] == 'image' or folder_thumbnail else None
        videos = video_catalog(spec, dropbox) if spec['mode'] == 'video' else []
        custom_thumbnail = thumbnail_resource(spec)
        if dry_run:
            yield {'dry_run': True, 'job_id': job_id, 'image': image['path'] if image else None,
                   'visual_mode': spec['mode'], 'video_resources': len(videos),
                   'audio_policy': 'public_hls_then_explicit_dropbox', 'uploads': False}
            return
        with TemporaryDirectory(prefix='type-beat-') as folder:
            root = Path(folder)
            audio, source_image = root / 'audio.bin', root / 'image.bin'
            frame, thumbnail, video = root / 'frame.png', root / 'thumbnail.jpg', root / 'video.mp4'
            expected, provider = acquire_audio(track, state, profile_url, audio,
                resolver or PreviewResolver(), dropbox, http)
            tools = tools or MediaTools()
            seconds = tools.verify_audio(audio, expected)
            # Beat parts -> YouTube chapters (and clip cuts); [] when unclear.
            parts = (beat_sections(audio, tools, track.get('bpm'), seconds)
                     if wants_sections(channel, spec) else [])
            montage = {}
            rejected = set()
            while image:
                fetch(image, source_image, 20 * 1024 * 1024, dropbox)
                try:
                    compose(source_image, track.get('title'), frame, thumbnail,
                            plain=spec['mode'] == 'video' or spec.get('plain_image', False),
                            fit=spec.get('image_fit', 'cover'),
                            focus_y=image_focus(spec, image['path']),
                            focus_x=image_focus_x(spec, image['path']))
                    break
                except BeatError as error:
                    if str(error) not in BAD_IMAGE_CODES:
                        raise
                    # Skip an unusable file instead of blocking the channel on it every run.
                    print('skipping unusable image (%s): %s' % (error, image['path']), file=sys.stderr)
                    rejected.add(image['path'])
                    try:
                        image = image_resource(channel, genre, state, job, dropbox, rejected)
                    except BeatError:
                        raise error from None
            if image:
                image['sha256'] = image_digest(source_image)
                prior = previous_publication(state, job)
                prior_visual = publication_visual(state, prior) if prior else None
                if prior_visual and prior_visual.get('sha256') == image['sha256']:
                    raise BeatError('repeat_image_unchanged')
                if job.get('visual_snapshot', {}).get('sha256') not in (None, image['sha256']):
                    raise BeatError('reserved_image_changed')
            if spec.get('chat_bubble') and image and spec['mode'] == 'image':
                try:
                    apply_bubble(frame, thumbnail, job.get('beat_name'),
                                 style_for(job['slot'], spec['chat_bubble']['shift']))
                except ValueError as error:
                    raise BeatError(str(error)) from None
            thumb = None
            if spec.get('thumbnail_logo') and image and not custom_thumbnail:
                # Test A/B 7 con logo / 7 sin logo; el snapshot congela la variante del job.
                thumb = dict(thumbnail_plan(spec['thumbnail_logo'], state, job), image=image['path'])
                if thumb['variant'] == 'logo':
                    logo = root / 'thumbnail-logo.bin'
                    dropbox.download(spec['thumbnail_logo']['logo'], logo, 20 * 1024 * 1024)
                    apply_logo(thumbnail, logo, spec['thumbnail_logo']['corner'])
            if spec.get('thumbnail_badges') and image and not custom_thumbnail:
                # Estilo Taigen (ey mat); el snapshot congela los badges para los reintentos.
                badges = (job.get('thumbnail_snapshot') or {}).get('badges') or spec['thumbnail_badges']
                apply_badges(thumbnail, badges)
                thumb = dict(thumb or {'image': image['path']}, badges=badges)
            if spec['mode'] == 'image':
                tools.render(audio, frame, video, seconds)
            else:
                intro = None
                if spec.get('intro'):
                    logo = root / 'intro-logo.bin'
                    dropbox.download(spec['intro']['logo'], logo, 20 * 1024 * 1024)
                    intro = {'path': cached_intro(channel['id'], logo, spec['intro']['seconds'], tools),
                             'seconds': spec['intro']['seconds']}
                montage = render_montage(audio, video, seconds, videos, spec, root, dropbox, tools, job_id,
                                         checkpoint=lambda: store.renew(owner, ttl=3600), intro=intro,
                                         title=job.get('beat_name') or (clean_name(track['title']) if track.get('title') else None),
                                         sections=parts if spec.get('section_cuts') else None)
                if not custom_thumbnail and not image:
                    thumbnail_frame(montage['first_clip'], source_image, tools)
                    compose(source_image, track.get('title'), frame, thumbnail)
            if custom_thumbnail:
                fetch(custom_thumbnail, root / 'thumbnail-source.bin', 20 * 1024 * 1024, dropbox)
                compose(root / 'thumbnail-source.bin', track.get('title'), root / 'thumbnail-frame.png', thumbnail, plain=True)

            def record(document):
                store._lease(document, owner)
                _, current = reserved_job(document, job_id, track, channel)
                committed = dict(job, visual_snapshot=dict(image)) if image else dict(job)
                if thumb:
                    committed['thumbnail_snapshot'] = dict(thumb)
                if current != job and current != committed:
                    raise BeatError('reservation_changed')
                if image:
                    document['jobs'][job_id]['visual_snapshot'] = dict(image)
                if thumb:
                    document['jobs'][job_id]['thumbnail_snapshot'] = dict(thumb)
                if image and image.get('source', 'dropbox') == 'dropbox':
                    rows = document.setdefault('image_rotation', {}).setdefault(channel['id'], {}).setdefault(genre, [])
                    if not any(row['job_id'] == job_id for row in rows):
                        rows.append({'job_id': job_id, 'path': image['path'], 'rev': image['rev']})
                        del rows[:-5000]
            cloud.update('state', record, guard=lambda doc: store._lease(doc, owner))
            yield {'dry_run': False, 'job_id': job_id, 'video': video,
                   'before_upload': lambda: store.renew(owner, ttl=3600),
                   'thumbnail': thumbnail, 'seconds': seconds, 'audio_source': provider,
                   'visual_mode': spec['mode'], 'skipped_videos': montage.get('skipped_videos', 0),
                   'thumbnail_variant': thumb.get('variant') if thumb else None,
                   'sections': parts, 'uploads': False}
    finally:
        if owner is not None:
            original_error = sys.exc_info()[1]
            try:
                store.release(owner)
            except Exception:
                if original_error is None:
                    raise
                if hasattr(original_error, 'add_note'):
                    original_error.add_note('lease_release_failed')
