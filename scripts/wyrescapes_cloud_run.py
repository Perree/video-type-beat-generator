"""WyreScapes en la nube: render y subida del día y de los siguientes (GitHub Actions).

Uso:
    python scripts/wyrescapes_cloud_run.py [--date AAAA-MM-DD] [--ahead N]
                                           [--dry-run | --private-pilot]

--dry-run        baja, renderiza y arma la metadata; no sube ni escribe estados.
--private-pilot  sube privado y sin fecha de publicación; no registra el día.
--date           día a publicar (pruebas); por defecto hoy en Argentina.
--ahead          además deja subidos los N días siguientes (0 a 3; el piloto hace uno solo).

Secretos (salen del entorno apenas se leen): ``WYRESCAPES_YT_TOKEN_JSON`` (no hace falta en
dry-run), ``BEAT_DROPBOX_APP_KEY``/``BEAT_DROPBOX_REFRESH_TOKEN`` (en una PC sin ellos, el
llavero de la app) y, opcionales, ``KIT_TELEGRAM_TOKEN``/``KIT_TELEGRAM_CHAT_ID``.
Termina en 0 si cada día quedó subido (ahora o antes); 1 si algo falló (ahí se corta).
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
from core import kit_notify, youtube
from core import wyrescapes_buffer as buffer
from core import wyrescapes_cloud_run as runner
from core import wyrescapes_daily as wd
from core import wyrescapes_upload as wu
from core.beat_cloud import decode_document
from scripts.wyrescapes_bank import _safe_console, dropbox_client

ENV_YT_TOKEN = 'WYRESCAPES_YT_TOKEN_JSON'
DROPBOX_VARS = ('BEAT_DROPBOX_APP_KEY', 'BEAT_DROPBOX_REFRESH_TOKEN')
TELEGRAM_VARS = (kit_notify.ENV_TOKEN, kit_notify.ENV_CHAT)
SECRET_VARS = (ENV_YT_TOKEN,) + DROPBOX_VARS + TELEGRAM_VARS


def take_secrets(env):
    """Saca los secretos del entorno (ffmpeg no los hereda) y los devuelve."""
    return {name: env.pop(name) for name in SECRET_VARS if name in env}


def write_token(text, folder):
    """``<folder>/wyrescapes.json`` (0600) a partir del secreto."""
    try:
        payload = decode_document(text)
    except (TypeError, ValueError):
        payload = None  # sin el detalle: podría citar parte del token
    if not isinstance(payload, dict):
        raise runner.RunError(f'falta {ENV_YT_TOKEN} o no es un JSON de token')
    path = youtube._token_path(wu.TOKEN_NAME, folder)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w',
                   encoding='utf-8') as fh:
        json.dump(payload, fh)
    os.chmod(path, 0o600)


STATUS_VAR = 'WYRESCAPES_BANK_STATUS'  # archivo JSON que lee scripts/wyrescapes_bank_alert.py


def status_writer(path):
    """``fn(titulos_restantes, mes)`` que deja el conteo en ``path`` (sin datos del canal)."""
    def write(left, month):
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump({'titles_left': left, 'month': month}, fh)
    return write


def telegram(secrets, send):
    """``fn(texto)``, o None si Telegram no está configurado."""
    if not all((secrets.get(name) or '').strip() for name in TELEGRAM_VARS):
        return None
    return lambda text: send(text, env=secrets)


def show(result):
    """Imprime cómo quedó un día."""
    if result['status'] == 'already':
        print(f'El {result["day"]} ya está subido, no se hace nada: {result.get("url")}')
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.stdout.flush()  # en Actions se ve apenas termina cada día


def main(argv=None, env=None, client_factory=dropbox_client, send=kit_notify.send, **options):
    _safe_console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--date', type=date.fromisoformat, help='Día (AAAA-MM-DD)')
    parser.add_argument('--ahead', type=int, default=0, choices=range(buffer.MAX_AHEAD + 1),
                        help='Días siguientes a dejar subidos')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--dry-run', action='store_true', help='No sube ni escribe estados')
    mode.add_argument('--private-pilot', action='store_true',
                      help='Sube privado sin programar; no registra el día')
    args = parser.parse_args(argv)

    source = os.environ if env is None else env
    status_path = (source.get(STATUS_VAR) or '').strip()
    bank_report = status_writer(status_path) if status_path and not args.dry_run else None
    secrets = take_secrets(source)
    notify = None if args.dry_run else telegram(secrets, send)
    if notify is None and not args.dry_run:
        print('Telegram sin configurar: no habrá avisos.')
    logging.disable(logging.CRITICAL)  # las librerías pueden loguear URLs con datos
    try:
        with TemporaryDirectory(prefix='wyrescapes-oauth-') as folder:
            os.chmod(folder, 0o700)
            if not args.dry_run:
                write_token(secrets.pop(ENV_YT_TOKEN, ''), folder)
            dbx = client_factory(env=secrets)
            buffer.run_ahead(dbx, args.date, args.ahead, dry_run=args.dry_run,
                             private_pilot=args.private_pilot, tokens_dir=folder,
                             notify=notify, bank_report=bank_report, on_result=show, **options)
    except Exception as exc:
        # En Actions solo el tipo del error: el mensaje de una librería puede traer datos.
        own = isinstance(exc, (runner.RunError, wd.DailyError))
        detail = str(exc) if own or os.environ.get('GITHUB_ACTIONS') != 'true' else ''
        print(f'Error en «{getattr(exc, "step", "preparación")}»: {runner.error_kind(exc)} '
              f'{detail}'.rstrip())
        text = runner.failure_text(exc, args.private_pilot)
        failed_day = getattr(exc, 'day', None)
        if args.ahead and failed_day:
            print(f'Se cortó en el {failed_day}: no se siguió con los días posteriores.')
            text += f' Día: {failed_day}.'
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
