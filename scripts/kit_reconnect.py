# -*- coding: utf-8 -*-
"""Reconecta los canales de loop kits con permiso para editar videos.

Se corre en la PC: abre Chrome una vez por canal, verifica que se haya elegido el canal
correcto, sube el token a GitHub Secrets (por stdin, sin archivos) y al final lanza el sync.

    .venv\\Scripts\\python.exe scripts\\kit_reconnect.py [default wyreguitars ...]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import kit_channel, kit_cloud, kit_oauth, youtube  # noqa: E402
from core.kit_connections_form import push_kit_channel  # noqa: E402

CHANNELS = ('default', 'wyreguitars', 'kiezsa-loops', 'wyreafro')
CHROME = (r'C:\Program Files\Google\Chrome\Application\chrome.exe',
          r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe')


def _chrome():
    """Nombre registrado de Chrome para ``webbrowser``, o None (navegador por defecto)."""
    for path in CHROME:
        if os.path.exists(path):
            webbrowser.register('kit-chrome', None, webbrowser.BackgroundBrowser(path))
            return 'kit-chrome'
    return None


def is_right_channel(token_json, channel, state):
    """True si los videos que ya subió el robot son del canal que se autorizó."""
    from google.oauth2.credentials import Credentials
    yt = youtube._service(Credentials.from_authorized_user_info(json.loads(token_json)))
    mine = (yt.channels().list(part='snippet', mine=True).execute().get('items') or [{}])[0]
    ids = [r['youtube_id'] for r in (state.get('runs') or []) if r.get('youtube_id')][-10:]
    if ids:
        items = yt.videos().list(part='snippet', id=','.join(ids)).execute().get('items') or []
        if items:
            return all(i['snippet']['channelId'] == mine.get('id') for i in items)
    return kit_channel.slug((mine.get('snippet') or {}).get('title')) == kit_channel.slug(channel)


def reconnect(key, dbx, browser):
    paths = kit_channel.paths(key)
    config = kit_cloud.read_json(paths.config, dbx=dbx)
    channel = (config.get('kit_preview') or {}).get('channel')
    state = kit_cloud.read_json(paths.state, default={}, dbx=dbx) or {}
    print(f'\n>> En Chrome, elegí el canal «{channel}» y aceptá todos los permisos.')
    token, title, _ = youtube.authorize(scopes=kit_oauth.SCOPES, browser=browser)
    if not is_right_channel(token, channel, state):
        print(f'✘ Elegiste «{title}», que no es «{channel}». No se guardó nada.')
        return False
    push_kit_channel(kit_channel.environment(key), channel, token,
                     default_channel=channel if paths.is_default else None)
    print(f'✔ {channel} reconectado.')
    return True


def main(argv=None):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    keys = (argv if argv is not None else sys.argv[1:]) or CHANNELS
    os.chdir(ROOT)
    dbx, browser, pending = kit_cloud.client(), _chrome(), []
    for key in keys:
        try:
            ok = reconnect(key, dbx, browser)
        except Exception as exc:  # noqa: BLE001 - sin valores secretos en la salida
            print(f'✘ {key}: {type(exc).__name__}: {str(exc)[:200]}')
            ok = False
        if not ok:
            pending.append(key)
    if len(pending) < len(keys):
        subprocess.run(['gh', 'workflow', 'run', 'kit-promo-sync.yml', '-f', 'dry_run=false'],
                       check=False)
        print('\nSync de descripciones lanzado.')
    if pending:
        print('Faltan:', ' '.join(pending))
    return 1 if pending else 0


if __name__ == '__main__':
    raise SystemExit(main())
