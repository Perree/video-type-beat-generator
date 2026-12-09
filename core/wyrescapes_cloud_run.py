# -*- coding: utf-8 -*-
"""WyreScapes en la nube: la corrida diaria (Linux, sin nada del escritorio).

Estados de Dropbox → si el día ya se subió, termina → título del banco → descarga → orden e
imagen → render → subida programada a las 12:00 AR → guarda los estados solo si subió.
Todo lo local vive en carpetas temporales; las credenciales las arma el CLI
(``scripts/wyrescapes_cloud_run.py``).
"""
import json
import os
import tempfile
import time
from datetime import datetime, timezone

from core import image_rotation, image_stock, kit_notify, mixtape, youtube
from core import wyrescapes_bank as bank_mod
from core import wyrescapes_bank_alert as alert
from core import wyrescapes_cloud as cloud
from core import wyrescapes_cloud_save as save
from core import wyrescapes_daily as wd
from core import wyrescapes_upload as wu
from core.ffmpeg_util import get_media_duration
from core.mixtape_render import render, track_durations

LOW_TITLES = alert.LOW_TITLES  # avisar cuando en el banco quedan estos o menos
RELOAD_HINT = ('Cargar el banco del mes que sigue (chat «banco de títulos WyreScapes de <mes>» → '
               'scripts/wyrescapes_bank.py upload).')


class RunError(RuntimeError):
    """Mensajes propios, sin datos privados: se pueden mostrar en el log."""


class NoTitlesError(RunError):
    pass


def argentina_today(now):
    return now.astimezone(wu.ARGENTINA).date()


def _utc_now():
    return datetime.now(timezone.utc)


def _private_only(uploader):
    """Piloto: el mismo uploader, privado y sin fecha de publicación."""
    def upload(*args, **kwargs):
        kwargs.update(privacy='private', publish_at=None)
        return uploader(*args, **kwargs)
    return upload


def _safe_notify(notify, text, log):
    if notify is None:
        return
    try:
        notify(text)
    except Exception as exc:  # un aviso que falla no cambia el resultado de la corrida
        log(f'Aviso: no se pudo mandar el Telegram ({type(exc).__name__}).')


def _report_bank(bank_report, left, month, log):
    """Deja ``left`` y ``month`` para el aviso del issue; si falla, no cambia la corrida."""
    if bank_report is None:
        return
    try:
        bank_report(left, month)
    except Exception as exc:
        log(f'Aviso: no se pudo guardar el estado del banco ({type(exc).__name__}).')


def error_kind(error):
    """Tipo (y código HTTP si lo hay) del error, sin su mensaje."""
    link = error
    while link is not None:
        if isinstance(getattr(getattr(link.__cause__, 'resp', None), 'status', None), int):
            return kit_notify.error_kind(link)
        link = link.__cause__
    return type(error).__name__


def failure_text(error, private_pilot=False):
    """Texto del aviso por Telegram cuando la corrida falla."""
    prefix = 'WyreScapes (piloto privado)' if private_pilot else 'WyreScapes'
    if isinstance(error, save.StateSaveError):
        text = (f'{prefix}: el video SÍ se subió ({error.url}) pero no se guardó '
                f'{", ".join(error.failed)} en Dropbox.')
        if 'published.json' in error.failed:
            text += (' Desactivar el workflow o anotarlo a mano: otra corrida puede '
                     'subirlo de nuevo.')
        return text
    if isinstance(error, NoTitlesError):
        return f'{prefix}: no se subió el video, {error} {RELOAD_HINT}'
    step = getattr(error, 'step', 'preparación')
    text = f'{prefix}: falló el paso «{step}» ({error_kind(error)}). Revisar el log de Actions.'
    if step == 'subida':
        text += ' Mirar YouTube Studio: si el video llegó a subirse, no volver a correr.'
    return text


def run(dbx, day=None, *, dry_run=False, private_pilot=False, tokens_dir=None, notify=None,
        bank_report=None, clock=_utc_now, renderer=render, probe=get_media_duration,
        can_open=image_rotation.ffmpeg_can_open, upload_options=None, rng=None, log=print,
        sleep=time.sleep):
    """Una corrida. Devuelve un dict con ``status``: already, dry-run, pilot o uploaded.

    Args:
        dbx: cliente de Dropbox.
        day: día a publicar; None = hoy en Argentina (y se anotan los días perdidos).
        tokens_dir: carpeta temporal con ``wyrescapes.json`` (no hace falta en dry-run).
        notify: ``fn(texto)`` o None; solo se usa para el aviso de pocos títulos.
        bank_report: ``fn(titulos_restantes, mes)`` o None; lo llama con el conteo real
            (también con 0 antes de fallar) para el aviso por issue de GitHub.
        upload_options: argumentos extra para ``wu.upload_scheduled`` (tests).

    Ante un fallo levanta la excepción con ``step`` puesto. Los estados remotos solo se
    escriben después de una subida real que salió bien.
    """
    if dry_run and private_pilot:
        raise RunError('dry-run y private-pilot no van juntos')
    step = 'estados'
    try:
        explicit = day is not None
        day = day or argentina_today(clock())
        states = {name: cloud.read_state(name, dbx)[0] for name in cloud.STATES}
        published = states['published']
        previous = wd.published_entry(day, published)
        if previous:
            return _already(day, previous)
        wd.slot_for(day, clock())  # un día pasado falla antes de gastar tiempo

        step = 'banco de títulos'
        month = f'{day:%Y-%m}'
        bank = cloud.read_bank(month, dbx, published)
        if bank.get('month') != month:
            log(f'Aviso: falta el banco de {month}; se usa el de {bank.get("month")}.')
        entry = bank_mod.next_entry(bank, published)
        recycled = False
        if entry is None:
            # Aviso de «sin títulos» igual, pero el canal sigue: repite el más viejo.
            _report_bank(bank_report, 0, bank.get('month'), log)
            entry = bank_mod.recycled_entry(bank, published)
            if entry is None:
                raise NoTitlesError(f'no quedan títulos en el banco de {bank.get("month")}.')
            recycled = True
            log(f'Aviso: banco de {bank.get("month")} agotado; se repite «{entry["title"]}».')
        meta = wd.validate_metadata(bank_mod.build_metadata(entry), [] if recycled else published)

        with tempfile.TemporaryDirectory(prefix='wyrescapes_run_') as work:
            # El registro local es una copia: ahí anotan los días perdidos y la subida.
            log_path = os.path.join(work, 'published.json')
            with open(log_path, 'w', encoding='utf-8') as fh:
                json.dump(published, fh, ensure_ascii=False)
            if not explicit:
                for missed in wd.record_missed_days(day, log_path):
                    log(f'Aviso: el {missed.isoformat()} no tuvo video; no se recupera.')

            step = 'descarga'
            log('Bajando tracks e imágenes…')
            with cloud.downloaded_media(dbx) as (_, tracks, images):
                step = 'orden e imagen'
                durations = track_durations(tracks, probe)
                tracks_base = states['state']
                order = mixtape.plan_mixtape(
                    list(durations), durations,
                    {**mixtape.empty_state(), **tracks_base}, rng=rng)
                if not order:
                    raise RunError('no hay tracks legibles')
                image_base = states['images']
                image, image_new, warnings = image_rotation.pick_image(
                    images, {**image_rotation.empty_state(), **image_base}, rng=rng,
                    can_open=can_open)
                for warning in warnings:
                    log(f'Aviso: {warning}')
                if not image:
                    raise RunError('no hay imágenes utilizables')
                few = image_stock.low_text('WyreScapes', len(images))
                if few:
                    log(f'Aviso: {few}')
                    _safe_notify(notify, few, log)
                seconds = sum(durations[n] for n in order)

                step = 'render'
                log(f'Renderizando {len(order)} tracks ({seconds / 60:.1f} min)…')
                video = os.path.join(work, os.path.basename(wd.video_path(day)))
                by_name = {os.path.basename(p): p for p in tracks}
                renderer([by_name[n] for n in order], image, video, seconds)

                result = {'day': day.isoformat(), 'title': meta['title'], 'tracks': order,
                          'seconds': round(seconds, 3), 'image': os.path.basename(image),
                          'bank': bank.get('month')}
                if dry_run:
                    slot = wd.slot_for(day, clock())
                    left = bank_mod.remaining(bank, published)
                    return dict(result, status='dry-run', slot=slot.isoformat(),
                                publish_at=wu.publish_at_utc(slot), metadata=meta,
                                video_bytes=os.path.getsize(video),
                                video_seconds=probe(video), titles_left=left)

                step = 'subida'
                # Otra corrida pudo subir el día mientras se renderizaba.
                previous = wd.published_entry(day, cloud.read_state('published', dbx)[0])
                if previous:
                    return _already(day, previous)
                options = dict(upload_options or {})
                if private_pilot:
                    options['uploader'] = _private_only(options.get('uploader', youtube.upload))
                slot = wd.slot_for(day, clock())
                uploaded = wu.upload_scheduled(video, meta, image, slot, tokens_dir=tokens_dir,
                                               log_path=log_path, **options)
                if uploaded.get('thumbnail_error'):
                    log(f'Aviso: {uploaded["thumbnail_error"]}')

                new_entries = wu.load_log(log_path)[len(published):]
                if private_pilot:
                    status, counted = 'pilot', published
                    publish_at = None
                else:
                    step = 'guardado de estados'
                    save.save_upload(dbx, new_entries, tracks_base, order, image_base,
                                     image_new, os.path.basename(image), sleep=sleep)
                    status, counted = 'uploaded', published + new_entries
                    publish_at = uploaded['publish_at']

        left = bank_mod.remaining(bank, counted)
        _report_bank(bank_report, left, bank.get('month'), log)
        if left <= LOW_TITLES:
            text = (f'WyreScapes: quedan {left} título(s) en el banco de {bank.get("month")}. '
                    f'{RELOAD_HINT}')
            log(f'Aviso: {text}')
            _safe_notify(notify, text, log)
        return dict(result, status=status, url=uploaded['url'], publish_at=publish_at,
                    titles_left=left)
    except Exception as exc:
        exc.step = step
        raise


def _already(day, entry):
    return {'status': 'already', 'day': day.isoformat(), 'title': entry.get('title'),
            'url': entry.get('url'), 'publish_at': entry.get('publish_at')}
