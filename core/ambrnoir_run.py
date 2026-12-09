# -*- coding: utf-8 -*-
"""ambrnoir en la nube: la corrida de un día y el búfer de los siguientes.

Estados de Dropbox → ¿toca video ese día y falta? → título → descarga → temas e imagen → render →
verificación de duración → subida programada a las 12:00 AR → estados (solo si subió).
El búfer (hoy + 3 días) cubre los crons que GitHub demora o saltea: como mucho 2 subidas.
"""
import os
import shutil
import tempfile
import time
from datetime import datetime, timedelta, timezone

from core import ambrnoir, image_rotation, image_stock
from core import ambrnoir_cloud as cloud
from core import wyrescapes_daily as wd
from core import wyrescapes_upload as wu
from core.ffmpeg_util import get_media_duration
from core.mixtape_render import render, track_durations

MAX_AHEAD = 3


def _utc_now():
    return datetime.now(timezone.utc)


def argentina_today(now):
    return now.astimezone(wu.ARGENTINA).date()


def run(dbx, day=None, *, dry_run=False, private_pilot=False, channel_id=None, tokens_dir=None,
        titles=None, keep_dir=None, clock=_utc_now, renderer=render, probe=get_media_duration,
        can_open=image_rotation.ffmpeg_can_open, thumb_maker=wu.make_thumbnail,
        upload_options=None, rng=None, log=print, sleep=time.sleep, notify=None):
    """Una corrida. ``status``: skip, already, dry-run, pilot o uploaded.

    Ante un fallo levanta la excepción con ``step`` puesto. Los estados remotos solo se
    escriben después de una subida real que salió bien.
    """
    step = 'estados'
    try:
        if dry_run and private_pilot:
            raise ambrnoir.AmbrnoirError('dry-run y private-pilot no van juntos')
        day = day or argentina_today(clock())
        states = {name: cloud.read_state(name, dbx)[0] for name in cloud.STATES}
        published = states['published']
        previous = ambrnoir.published_entry(day, published)
        if previous:
            return _already(day, previous)
        if not ambrnoir.is_publish_day(day, published):
            return {'status': 'skip', 'day': day.isoformat()}
        wd.slot_for(day, clock())  # un día pasado falla antes de gastar tiempo

        step = 'título'
        all_titles = titles or ambrnoir.load_titles()
        if not all_titles:
            raise ambrnoir.AmbrnoirError('no hay títulos en config/ambrnoir_titles.json')
        entry, titles_left = ambrnoir.next_title(all_titles, published)
        meta = ambrnoir.build_metadata(entry)

        with tempfile.TemporaryDirectory(prefix='ambrnoir_run_') as work:
            step = 'descarga'
            log('Bajando temas e imágenes…')
            with cloud.downloaded_media(dbx) as (tracks, images):
                step = 'temas e imagen'
                durations = track_durations(tracks, probe)
                order = ambrnoir.plan_tracks(durations, states['state'], rng=rng)
                image, image_new, warnings = image_rotation.pick_image(
                    images, {**image_rotation.empty_state(), **states['images']}, rng=rng,
                    can_open=can_open)
                for warning in warnings:
                    log(f'Aviso: {warning}')
                if not image:
                    raise ambrnoir.AmbrnoirError('no hay imágenes utilizables')
                few = image_stock.low_text('ambrnoir', len(images))
                if few:
                    log(f'Aviso: {few}')
                    if notify is not None:
                        try:
                            notify(few)
                        except Exception as exc:
                            log(f'Aviso: no se pudo mandar el Telegram ({type(exc).__name__}).')
                seconds = sum(durations[n] for n in order)

                step = 'render'
                log(f'Renderizando {len(order)} temas ({seconds / 60:.1f} min)…')
                video = os.path.join(work, f'ambrnoir_{day:%Y%m%d}.mp4')
                by_name = {os.path.basename(p): p for p in tracks}
                renderer([by_name[n] for n in order], image, video, seconds)
                final = probe(video)
                if not final or final > ambrnoir.MAX_SECONDS:
                    raise ambrnoir.AmbrnoirError(
                        f'el video dura {final} s (tope {ambrnoir.MAX_SECONDS}). No se subió.')
                thumbnail = thumb_maker(image, os.path.join(work, 'miniatura.jpg'))

                result = {'day': day.isoformat(), 'title': meta['title'], 'tracks': order,
                          'video_seconds': round(final, 3), 'image': os.path.basename(image),
                          'titles_left': titles_left}
                if dry_run:
                    if keep_dir:
                        os.makedirs(keep_dir, exist_ok=True)
                        shutil.copy2(video, keep_dir)
                        shutil.copy2(thumbnail, keep_dir)
                    return dict(result, status='dry-run', metadata=meta,
                                slot=wd.slot_for(day, clock()).isoformat())

                step = 'subida'
                # Otra corrida pudo subir el día mientras se renderizaba.
                previous = ambrnoir.published_entry(day, cloud.read_state('published', dbx)[0])
                if previous:
                    return _already(day, previous)
                slot = wd.slot_for(day, clock())
                uploaded = ambrnoir.upload(
                    video, meta, thumbnail, slot,
                    ambrnoir.load_channel_id() if channel_id is None else channel_id,
                    tokens_dir=tokens_dir, private=private_pilot, **(upload_options or {}))
                if uploaded.get('thumbnail_error'):
                    log(f'Aviso: {uploaded["thumbnail_error"]}')

                if private_pilot:
                    return dict(result, status='pilot', url=uploaded['url'], publish_at=None)
                step = 'guardado de estados'
                entry = {'day': day.isoformat(), 'video': os.path.basename(video),
                         'title': meta['title'], 'youtube_id': uploaded['youtube_id'],
                         'url': uploaded['url'], 'publish_at': slot.isoformat(),
                         'image': os.path.basename(image), 'tracks': order}
                cloud.save_upload(dbx, entry, states['state'], order, states['images'],
                                  image_new, sleep=sleep)

        left = max(titles_left - 1, 0)
        if left <= ambrnoir.LOW_TITLES:
            log(f'Aviso: quedan {left} título(s) en config/ambrnoir_titles.json.')
        return dict(result, status='uploaded', url=entry['url'], publish_at=entry['publish_at'],
                    titles_left=left)
    except Exception as exc:
        exc.step = step
        raise


def _already(day, entry):
    return {'status': 'already', 'day': day.isoformat(), 'title': entry.get('title'),
            'url': entry.get('url'), 'publish_at': entry.get('publish_at')}


def run_ahead(dbx, day=None, ahead=0, *, dry_run=False, private_pilot=False, clock=_utc_now,
              on_result=None, **options):
    """Corre ``day`` y los ``ahead`` siguientes, en orden. Se corta en el primer fallo.

    El piloto privado y el dry-run no escriben estados, así que hacen un solo día.
    """
    first = day or argentina_today(clock())
    results = []
    for offset in range(1 if private_pilot or dry_run else ahead + 1):
        current = first + timedelta(days=offset)
        try:
            result = run(dbx, current, dry_run=dry_run, private_pilot=private_pilot,
                         clock=clock, **options)
        except Exception as exc:
            exc.day = current.isoformat()
            raise
        results.append(result)
        if on_result is not None:
            on_result(result)
    return results
