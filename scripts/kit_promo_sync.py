# -*- coding: utf-8 -*-
"""Sincroniza la promo (config/kit_promo.json) con los videos ya subidos de un canal.

Para cada video de un kit que participa: si sale dentro de la ventana y no tiene el bloque de
oferta, se lo agrega; si la campaña ya venció, se lo quita. Los videos de otros kits no se tocan.
Corre en el Environment del canal (``KIT_AUTOMATION``) todos los días: es idempotente.

``--dry-run`` solo cuenta lo que cambiaría. El log es público: imprime cantidades, nunca nombres.
"""
from __future__ import annotations

import argparse
import os
import posixpath
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))

from core import kit_channel, kit_cloud, kit_oauth, kit_promo  # noqa: E402

TZ = ZoneInfo('America/Argentina/Buenos_Aires')


def _day(iso):
    """Fecha en Buenos Aires de un ISO de YouTube (``...Z``), o None."""
    try:
        return datetime.fromisoformat(str(iso).replace('Z', '+00:00')).astimezone(TZ).date()
    except ValueError:
        return None


def participating_runs(state, catalog, channel, campaigns):
    """``[(youtube_id, folder, link)]`` de las corridas de kits de la campaña."""
    packs = {str(p.get('id')): path for path, p in (state.get('packs') or {}).items()}
    links = {kit_promo._norm(k['folder']): k.get('payhip_url') or '' for k in catalog or []}
    out = []
    for run in state.get('runs') or []:
        path = packs.get(str(run.get('pack_id')))
        if not path or not run.get('youtube_id'):
            continue
        folder = posixpath.basename(path.rstrip('/'))
        if kit_promo._find(campaigns, channel, folder):
            out.append((run['youtube_id'], folder, links.get(kit_promo._norm(folder), '')))
    return out


def sync(channel, runs, campaigns, today, dry_run=False, yt=None):
    """Aplica ``kit_promo.sync_text`` a cada video; devuelve cuántos cambiaron."""
    if yt is None:
        from core import youtube
        yt = youtube._service(kit_oauth.stored_credentials(channel))
    changed = 0
    for video_id, folder, link in runs:
        items = yt.videos().list(part='snippet,status', id=video_id).execute().get('items') or []
        if not items:
            continue
        snippet, status = items[0]['snippet'], items[0].get('status') or {}
        day = _day(status.get('publishAt') or snippet.get('publishedAt')) or today
        new = kit_promo.sync_text(campaigns, channel, folder, snippet.get('title', ''),
                                  snippet.get('description', ''), day, today, link)
        if not new or new == (snippet.get('title', ''), snippet.get('description', '')):
            continue
        changed += 1
        if dry_run:
            continue
        body = {'id': video_id, 'snippet': {**snippet, 'title': new[0], 'description': new[1]}}
        for key in ('publishedAt', 'channelId', 'thumbnails', 'channelTitle', 'liveBroadcastContent',
                    'localized'):
            body['snippet'].pop(key, None)
        yt.videos().update(part='snippet', body=body).execute()
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description='Promo NEW20 en videos ya subidos.')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--automation', default=os.environ.get(kit_channel.ENV_AUTOMATION))
    args = parser.parse_args(argv)
    try:
        paths = kit_channel.paths(args.automation)
        campaigns = kit_promo.load()
        from run_kit_weekly import _local_credentials, _public_log
        from run_kit_preview import resolve_channel
        with _public_log(), (kit_cloud.credentials_dir() if kit_cloud.in_cloud()
                             else _local_credentials()):
            dbx = kit_cloud.client()
            app_config = kit_cloud.read_json(paths.config, dbx=dbx)
            channel, _ = resolve_channel(app_config, (app_config.get('kit_preview') or {}).get('channel'))
            kit_channel.check_owner(
                paths, channel,
                kit_cloud.secret(kit_cloud.ENV_YT_CHANNEL) if kit_cloud.in_cloud() else None)
            state = kit_cloud.read_json(paths.state, dbx=dbx) or {}
            catalog = kit_cloud.read_json(paths.kits, dbx=dbx) or []
            runs = participating_runs(state, catalog, channel, campaigns)
            changed = sync(channel, runs, campaigns, datetime.now(TZ).date(), args.dry_run)
            print(f"promo: {len(runs)} videos de kits de la campaña, {changed} "
                  f"{'cambiarían' if args.dry_run else 'actualizados'}.")
        return 0
    except (Exception, SystemExit) as exc:
        print(f"Fallo en el sync de promo ({type(exc).__name__}).")
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
