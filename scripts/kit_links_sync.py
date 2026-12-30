# -*- coding: utf-8 -*-
"""Actualiza los links (``core/kit_links``) en las descripciones de todos los videos de un canal.

Corre en el Environment del canal (``KIT_AUTOMATION``). Es idempotente: si se corta por el cupo
de YouTube, la corrida siguiente sigue con lo que falte.

``--dry-run`` solo cuenta lo que cambiaría. El log es público: imprime cantidades, nunca nombres.
"""
from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))

from core import kit_channel, kit_cloud, kit_links  # noqa: E402

# Campos que ``videos.update`` acepta dentro de ``snippet``.
_WRITABLE = ('title', 'description', 'tags', 'categoryId', 'defaultLanguage',
             'defaultAudioLanguage')
# Cada ``videos.update`` cuesta 50 unidades del cupo diario que también usan las subidas.
MAX_UPDATES = 30


class NoEditPermission(Exception):
    """El token del canal solo permite subir y leer."""


def _credentials(channel):
    """Token del canal con los permisos que tiene guardados (editar pide uno más que subir)."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from core import youtube
    creds = Credentials.from_authorized_user_file(youtube._token_path(channel, None))
    if not creds.valid:
        creds.refresh(Request())
    return creds


def _video_ids(yt):
    """Todos los videos del canal autorizado, incluidos privados y programados."""
    mine = yt.channels().list(part='contentDetails', mine=True).execute()['items'][0]
    playlist = mine['contentDetails']['relatedPlaylists']['uploads']
    token, ids = None, []
    while True:
        page = yt.playlistItems().list(part='contentDetails', playlistId=playlist,
                                       maxResults=50, pageToken=token).execute()
        ids += [item['contentDetails']['videoId'] for item in page.get('items') or []]
        token = page.get('nextPageToken')
        if not token:
            return ids


def sync(yt, dry_run=False, limit=MAX_UPDATES):
    """``(revisados, con cambios, fallidos)``. Corta en el primer error de cupo."""
    ids = _video_ids(yt)
    changed = failed = 0
    for start in range(0, len(ids), 50):
        page = yt.videos().list(part='snippet', id=','.join(ids[start:start + 50])).execute()
        for item in page.get('items') or []:
            snippet = item['snippet']
            old = snippet.get('description', '')
            new = kit_links.update_description(old)
            if new == old:
                continue
            if not dry_run and changed >= limit:
                return len(ids), changed, failed
            if not dry_run:
                body = {k: snippet[k] for k in _WRITABLE if k in snippet}
                body['description'] = new
                try:
                    yt.videos().update(part='snippet',
                                       body={'id': item['id'], 'snippet': body}).execute()
                except Exception as exc:
                    if 'insufficient' in str(exc).lower():
                        raise NoEditPermission() from None
                    failed += 1
                    if 'quota' in str(exc).lower():
                        return len(ids), changed, failed
                    continue
            changed += 1
    return len(ids), changed, failed


def main(argv=None):
    parser = argparse.ArgumentParser(description='Links vigentes en videos ya subidos.')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--automation', default=os.environ.get(kit_channel.ENV_AUTOMATION))
    args = parser.parse_args(argv)
    try:
        paths = kit_channel.paths(args.automation)
        from run_kit_weekly import _local_credentials, _public_log
        from run_kit_preview import resolve_channel
        with _public_log(), (kit_cloud.credentials_dir() if kit_cloud.in_cloud()
                             else _local_credentials()):
            app_config = kit_cloud.read_json(paths.config, dbx=kit_cloud.client())
            channel, _ = resolve_channel(app_config, (app_config.get('kit_preview') or {}).get('channel'))
            kit_channel.check_owner(
                paths, channel,
                kit_cloud.secret(kit_cloud.ENV_YT_CHANNEL) if kit_cloud.in_cloud() else None)
            from core import youtube
            yt = youtube._service(_credentials(channel))
            try:
                total, changed, failed = sync(yt, args.dry_run)
            except NoEditPermission:
                print('links: sin cambios, falta el permiso para editar videos en este canal.')
                return 0
            print(f"links: {total} videos, {changed} "
                  f"{'cambiarían' if args.dry_run else 'actualizados'}, {failed} con error.")
        return 1 if failed else 0
    except (Exception, SystemExit) as exc:
        print(f"Fallo en el sync de links ({type(exc).__name__}).")
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
