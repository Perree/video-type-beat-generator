"""Melodic Saint CLI: dry-run by default, private pilot, guarded daily live mode."""
import argparse
from datetime import date, datetime, timedelta
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from core import melodic_saint as ms, youtube
from core.melodic_saint_run import run, check_channel, ARGENTINA, scheduled_day
from scripts.wyrescapes_bank import dropbox_client, _safe_console


def connect(folder):
    token, title, channel = youtube.authorize()
    if title.strip().casefold() != 'melodic saint' or not channel.startswith('UC'):
        raise RuntimeError('Select the Melodic Saint channel; no token saved')
    folder.mkdir(exist_ok=True,parents=True)
    (folder / 'melodic-saint.json').write_text(token,encoding='utf-8')
    (folder / 'melodic-saint.identity.json').write_text(json.dumps({'channel_id':channel}),encoding='utf-8')
    check_channel(channel,folder)
    print(f'Connected: {title} ({channel})')


def main():
    _safe_console()
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--connect',action='store_true'); modes.add_argument('--check',action='store_true')
    modes.add_argument('--private-pilot',action='store_true'); modes.add_argument('--live',action='store_true')
    p.add_argument('--date',type=date.fromisoformat); p.add_argument('--output',type=Path)
    p.add_argument('--ahead',type=int,choices=(0,1,2),default=0)
    args=p.parse_args(); profile=json.loads((ROOT/'config/melodic_saint.json').read_text(encoding='utf-8'))
    folder=ROOT/'tokens'
    if args.connect: connect(folder); return
    secret=os.environ.pop('MELODIC_SAINT_YT_TOKEN_JSON','')
    channel=os.environ.get('MELODIC_SAINT_CHANNEL_ID')
    if not channel and (folder/'melodic-saint.identity.json').exists(): channel=json.loads((folder/'melodic-saint.identity.json').read_text())['channel_id']
    with TemporaryDirectory(prefix='ms-oauth-') as tmp:
        if secret:
            folder=Path(tmp); (folder/'melodic-saint.json').write_text(secret,encoding='utf-8')
        if args.check: check_channel(channel,folder); print('Melodic Saint OAuth verified'); return
        mode='live' if args.live else 'private-pilot' if args.private_pilot else 'dry-run'
        creds={k:os.environ.pop(k) for k in ('BEAT_DROPBOX_APP_KEY','BEAT_DROPBOX_REFRESH_TOKEN') if k in os.environ}
        if args.ahead and (mode!='live' or args.output): p.error('--ahead requires live mode without --output')
        dbx=dropbox_client(creds)
        day=args.date
        if args.ahead and day is None:
            now=datetime.now(ARGENTINA)
            slot=now.replace(hour=profile['publish_hour_ar'],minute=0,second=0,microsecond=0)
            day=now.date() if slot>now+timedelta(minutes=30) else now.date()+timedelta(days=1)
        if args.date and mode=='live' and not scheduled_day(profile,args.date):p.error('--date is outside publication cadence')
        for i in range(args.ahead+1):
            target=day+timedelta(days=i) if day else None
            if mode=='live' and target and not scheduled_day(profile,target):
                print(f'{target}: no publication scheduled',flush=True);continue
            result=run(dbx,profile,target,mode=mode,output=args.output,tokens_dir=folder,expected_channel=channel)
            print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':
    try: main()
    except Exception as exc:
        # SDK errors may include URLs or token data. Only project-owned messages are visible in cloud logs.
        print(f'Melodic Saint error: {type(exc).__name__}' if os.environ.get('GITHUB_ACTIONS')=='true' else f'Melodic Saint error: {exc}')
        sys.exit(1)
