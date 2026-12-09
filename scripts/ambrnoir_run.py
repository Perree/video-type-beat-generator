"""ambrnoir: render y subida del día y de los siguientes (GitHub Actions).

Uso:
    python scripts/ambrnoir_run.py [--date AAAA-MM-DD] [--ahead N]
                                   [--dry-run [--keep CARPETA] | --private-pilot]

--dry-run        renderiza y arma la metadata; no sube ni escribe estados (un solo día).
--keep           con --dry-run, copia el video y la miniatura a esa carpeta.
--private-pilot  sube privado y sin fecha; no registra el día.
--ahead          además deja subidos los días siguientes que toquen (0 a 3).

Secretos: ``AMBRNOIR_YT_TOKEN_JSON`` (no hace falta en dry-run), ``BEAT_DROPBOX_APP_KEY`` /
``BEAT_DROPBOX_REFRESH_TOKEN`` (en la PC, el llavero) y, opcionales, ``KIT_TELEGRAM_*``.
Mientras el canal no esté conectado (config/ambrnoir.json sin id) solo corre el dry-run.
"""
import argparse
import json
import logging
import os
import sys
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import ambrnoir, kit_notify, youtube
from core import ambrnoir_run as runner
from core import wyrescapes_cloud_run as wrun
from core import wyrescapes_cloud_save as wsave
from core import wyrescapes_daily as wd
from core.beat_cloud import decode_document
from scripts.wyrescapes_bank import _safe_console, dropbox_client

ENV_YT_TOKEN = 'AMBRNOIR_YT_TOKEN_JSON'
TELEGRAM_VARS = (kit_notify.ENV_TOKEN, kit_notify.ENV_CHAT)
SECRET_VARS = (ENV_YT_TOKEN, 'BEAT_DROPBOX_APP_KEY', 'BEAT_DROPBOX_REFRESH_TOKEN') + TELEGRAM_VARS


def write_token(text, folder):
    """``<folder>/ambrnoir.json`` (0600) a partir del secreto."""
    try:
        payload = decode_document(text)
    except (TypeError, ValueError):
        payload = None  # sin el detalle: podría citar parte del token
    if not isinstance(payload, dict):
        raise ambrnoir.AmbrnoirError(f'falta {ENV_YT_TOKEN} o no es un JSON de token')
    path = youtube._token_path(ambrnoir.TOKEN_NAME, folder)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w',
                   encoding='utf-8') as fh:
        json.dump(payload, fh)


def failure_text(error):
    if isinstance(error, wsave.StateSaveError):
        text = (f'ambrnoir: el video SÍ se subió ({error.url}) pero no se guardó '
                f'{", ".join(error.failed)} en Dropbox.')
        if 'published.json' in error.failed:
            text += ' Desactivar el workflow: otra corrida puede subirlo de nuevo.'
        return text
    step = getattr(error, 'step', 'preparación')
    text = f'ambrnoir: falló el paso «{step}» ({wrun.error_kind(error)}). Revisar Actions.'
    if step == 'subida':
        text += ' Mirar YouTube Studio: si el video llegó a subirse, no volver a correr.'
    return text


def show(result):
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.stdout.flush()


def main(argv=None, env=None, client_factory=dropbox_client, send=kit_notify.send,
         channel_id=None, **options):
    _safe_console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--date', type=date.fromisoformat)
    parser.add_argument('--ahead', type=int, default=0, choices=range(runner.MAX_AHEAD + 1))
    parser.add_argument('--keep', help='Carpeta donde dejar el video del dry-run')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--private-pilot', action='store_true')
    args = parser.parse_args(argv)

    source = os.environ if env is None else env
    # Los secretos salen del entorno apenas se leen (ffmpeg no los hereda).
    secrets = {name: source.pop(name) for name in SECRET_VARS if name in source}
    channel_id = ambrnoir.load_channel_id() if channel_id is None else channel_id
    if not channel_id and not args.dry_run:
        print('ambrnoir todavía no está conectado a YouTube: no se hace nada.')
        return 0
    notify = None
    if not args.dry_run and all((secrets.get(n) or '').strip() for n in TELEGRAM_VARS):
        notify = lambda text: send(text, env=secrets)

    logging.disable(logging.CRITICAL)  # las librerías pueden loguear URLs con datos
    try:
        with TemporaryDirectory(prefix='ambrnoir-oauth-') as folder:
            os.chmod(folder, 0o700)
            if not args.dry_run:
                write_token(secrets.get(ENV_YT_TOKEN, ''), folder)
            runner.run_ahead(client_factory(env=secrets), args.date, args.ahead,
                             dry_run=args.dry_run, private_pilot=args.private_pilot,
                             channel_id=channel_id, tokens_dir=folder, keep_dir=args.keep,
                             on_result=show, notify=notify, **options)
    except Exception as exc:
        # En Actions solo el tipo del error: el mensaje de una librería puede traer datos.
        own = isinstance(exc, (ambrnoir.AmbrnoirError, wd.DailyError))
        detail = str(exc) if own or os.environ.get('GITHUB_ACTIONS') != 'true' else ''
        print(f'Error en «{getattr(exc, "step", "preparación")}»: {wrun.error_kind(exc)} '
              f'{detail}'.rstrip())
        text = failure_text(exc)
        if not args.dry_run:
            print(text)
        if notify is not None:
            try:
                notify(text)
            except Exception as failed:
                print(f'Aviso: no se pudo mandar el Telegram ({type(failed).__name__}).')
        return 1
    finally:
        logging.disable(logging.NOTSET)
    return 0


if __name__ == '__main__':
    sys.exit(main())
