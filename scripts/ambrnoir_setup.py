"""ambrnoir: puesta en marcha desde la PC.

    python scripts/ambrnoir_setup.py seed <carpeta de imágenes>
        Sube las imágenes a Dropbox y crea los estados que falten (no pisa los que existan).
    python scripts/ambrnoir_setup.py connect [--link] [--expect NOMBRE]
        Abre el navegador para autorizar el canal, pide confirmarlo, guarda su id en
        config/ambrnoir.json y sube el token como secreto de GitHub (no queda en disco).
        --link muestra el enlace en vez de abrir el navegador; --expect confirma solo si el
        canal autorizado se llama exactamente así (sin distinguir mayúsculas).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import ambrnoir, image_rotation, youtube
from core import ambrnoir_cloud as cloud
from core import wyrescapes_cloud as wc
from core import wyrescapes_upload as wu
from scripts.wyrescapes_bank import _safe_console, dropbox_client

REPO = 'Perree/video-type-beat-generator'
ENVIRONMENT = 'wyrescapes'  # ahí ya están los secretos de Dropbox
SECRET = 'AMBRNOIR_YT_TOKEN_JSON'


def seed(folder, dbx):
    images = image_rotation.scan_images(folder)
    if not images:
        raise ambrnoir.AmbrnoirError(f'no hay imágenes en {folder}')
    remote = {f['name']: f for f in wc.list_folder(cloud.IMAGES_DIR, dbx)}
    for path in images:
        name = Path(path).name
        if name in remote and wc.same_file(path, remote[name]):
            print(f'ya estaba: {name}')
            continue
        wc.upload_file(path, f'{cloud.IMAGES_DIR}/{name}', dbx)
        print(f'subida: {name}')
    print(f'estados creados: {cloud.create_missing_states(dbx) or "ninguno (ya existían)"}')


def set_secret(token_json):
    subprocess.run(['gh', 'secret', 'set', SECRET, '--env', ENVIRONMENT, '--repo', REPO],
                   input=token_json, text=True, encoding='utf-8', check=True)


def authorize_by_link(timeout=30 * 60):
    """Como ``youtube.authorize`` pero muestra el enlace para abrirlo donde se quiera."""
    import logging

    from google_auth_oauthlib.flow import InstalledAppFlow

    from core import cloud_login
    # El servidor local registra ``GET /?code=…`` en INFO: nunca a un log.
    logging.getLogger('google_auth_oauthlib.flow').setLevel(logging.WARNING)
    flow = InstalledAppFlow.from_client_config(cloud_login.client_secret_config(),
                                               youtube.SCOPES)
    try:
        creds = flow.run_local_server(port=0, prompt='consent select_account',
                                      authorization_prompt_message='ENLACE: {url}',
                                      open_browser=False, timeout_seconds=timeout)
    except Exception:
        raise ambrnoir.AmbrnoirError('no se completó la autorización.') from None
    if not creds.refresh_token:
        raise ambrnoir.AmbrnoirError('Google no devolvió un refresh token.')
    items = youtube._service(creds).channels().list(part='snippet', mine=True).execute().get(
        'items') or []
    if not items:
        raise ambrnoir.AmbrnoirError('la cuenta autorizada no tiene canal.')
    return creds.to_json(), items[0]['snippet']['title'], items[0]['id']


def expecting(name):
    """``ask`` que confirma solo si el canal autorizado se llama ``name``."""
    def ask(question, title):
        return 'si' if title.strip().casefold() == name.strip().casefold() else 'no'
    return ask


def connect(authorize=youtube.authorize, ask=input, save_secret=set_secret,
            config_path=ambrnoir.CONFIG_PATH, expect=None):
    print('Autorizá la cuenta del canal «ambrnoir».', flush=True)
    token_json, title, channel_id = authorize()
    if not channel_id:
        raise ambrnoir.AmbrnoirError('no se pudo leer el canal autorizado. No se guardó nada.')
    if channel_id == wu.CHANNEL_ID:
        raise ambrnoir.AmbrnoirError(f'«{title}» es AllusionBeatz, no ambrnoir. No se guardó nada.')
    print(f'\nCanal autorizado: «{title}»  (id {channel_id})')
    question = '¿Es el canal de ambrnoir? Escribí si para confirmar: '
    answer = expecting(expect)(question, title) if expect else ask(question)
    if answer.strip().lower() not in ('si', 'sí'):
        print('Cancelado: no se guardó nada.')
        return False
    save_secret(token_json)
    Path(config_path).write_text(json.dumps({'channel_id': channel_id}, indent=2) + '\n',
                                 encoding='utf-8')
    print('Listo: secreto subido a GitHub e id guardado en config/ambrnoir.json.')
    return True


def main(argv=None):
    _safe_console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('seed').add_argument('folder')
    link = sub.add_parser('connect')
    link.add_argument('--link', action='store_true')
    link.add_argument('--expect')
    args = parser.parse_args(argv)
    try:
        if args.command == 'seed':
            seed(args.folder, dropbox_client())
        else:
            authorize = authorize_by_link if args.link else youtube.authorize
            return 0 if connect(authorize, expect=args.expect) else 1
    except Exception as exc:
        print(f'Error: {exc}')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
