"""Sundown Silk CLI: dry-run por defecto, piloto privado o programación real."""
import argparse
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import kit_notify, youtube
from core.alabama_run import run, preview, check_channel
from core.sundown_run import SUNDOWN
from core.melodic_saint_run import ARGENTINA, next_scheduled_day, scheduled_day
from scripts.wyrescapes_bank import dropbox_client, _safe_console


CHROME = Path(os.environ.get('PROGRAMFILES', '')) / 'Google/Chrome/Application/chrome.exe'


def connect(folder, spec=SUNDOWN):
    if CHROME.is_file():  # la autorización se abre en Chrome, no en el navegador por defecto
        os.environ['BROWSER'] = f'"{CHROME.as_posix()}" %s'
    token, title, channel = youtube.authorize()
    if not channel.startswith('UC'):
        raise RuntimeError('no channel selected; no token saved')
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / f'{spec.token}.json'
    path.write_text(token, encoding='utf-8')
    try:
        check_channel(channel, folder, spec)
    except Exception:
        path.unlink(missing_ok=True)
        raise RuntimeError(
            f'Elegiste «{title}», no {spec.handle}; no se guardó el token') from None
    (folder / f'{spec.token}.identity.json').write_text(
        json.dumps({'channel_id': channel}), encoding='utf-8')
    print(f'Connected: {title} ({channel})')


def main(spec=SUNDOWN, key='SUNDOWN', config='sundown'):
    _safe_console()
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group()
    for flag in ('--connect', '--check', '--private-pilot', '--live'):
        modes.add_argument(flag, action='store_true')
    modes.add_argument('--preview', type=int, metavar='N', help='lista las próximas N publicaciones')
    p.add_argument('--date', type=date.fromisoformat)
    p.add_argument('--output', type=Path)
    p.add_argument('--ahead', type=int, choices=range(0, 5), default=0)
    args = p.parse_args()
    profile = json.loads((ROOT / f'config/{config}.json').read_text(encoding='utf-8'))
    folder = ROOT / 'tokens'
    if args.connect:
        connect(folder, spec)
        return
    secret = os.environ.pop(f'{key}_YT_TOKEN_JSON', '')
    channel = os.environ.get(f'{key}_CHANNEL_ID')
    identity = folder / f'{spec.token}.identity.json'
    if not channel and identity.exists():
        channel = json.loads(identity.read_text(encoding='utf-8'))['channel_id']
    telegram = {k: os.environ.pop(k) for k in ('KIT_TELEGRAM_TOKEN', 'KIT_TELEGRAM_CHAT_ID')
                if k in os.environ}
    with TemporaryDirectory(prefix='sundown-oauth-') as tmp:
        if secret:
            folder = Path(tmp)
            (folder / f'{spec.token}.json').write_text(secret, encoding='utf-8')
        if args.check:
            check_channel(channel, folder, spec)
            print(f'{spec.name} OAuth verified')
            return
        mode = 'live' if args.live else 'private-pilot' if args.private_pilot else 'dry-run'
        creds = {k: os.environ.pop(k) for k in ('BEAT_DROPBOX_APP_KEY', 'BEAT_DROPBOX_REFRESH_TOKEN')
                 if k in os.environ}
        if args.ahead and (mode != 'live' or args.output or args.date):
            p.error('--ahead requires live mode without --date or --output')
        dbx = dropbox_client(creds)
        if args.preview:
            rows = preview(dbx, profile, args.preview, datetime.now(timezone.utc), spec)
            print(json.dumps(rows, ensure_ascii=False, indent=2))
            return
        days = [args.date]
        if args.ahead:
            first = next_scheduled_day(profile, datetime.now(ARGENTINA))
            days = [d for d in (first + timedelta(days=i) for i in range(args.ahead + 1))
                    if scheduled_day(profile, d)]
        send = (lambda text: kit_notify.send(text, env=telegram)) if telegram else None
        for day in days:
            result = run(dbx, profile, day, mode=mode, output=args.output, tokens_dir=folder,
                         expected_channel=channel, notify=send, channel=spec)
            print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # Los errores del SDK pueden traer URLs o tokens: en la nube solo el tipo.
        cloud = os.environ.get('GITHUB_ACTIONS') == 'true'
        print(f'Sundown Silk error: {type(exc).__name__ if cloud else exc}')
        sys.exit(1)
