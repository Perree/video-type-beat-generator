"""Imágenes de un canal nuevo.

    python scripts/channel_images.py bajar <slug> <urls.txt>
    python scripts/channel_images.py subir <slug> --tipo beats|kits|musica [--sacar 3,7]
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import channel_images as ci


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    get = sub.add_parser('bajar')
    get.add_argument('slug')
    get.add_argument('urls')
    put = sub.add_parser('subir')
    put.add_argument('slug')
    put.add_argument('--tipo', choices=ci.KINDS, required=True)
    put.add_argument('--sacar', default='', help='números de la hoja que no van')
    args = parser.parse_args(argv)

    folder = ROOT / 'tokens' / f'{ci.check_slug(args.slug)}_pinterest'
    if args.action == 'bajar':
        saved, skipped = ci.download(Path(args.urls).read_text(encoding='utf-8').split(), folder)
        for url, reason in skipped:
            print(f'salteada: {url} ({reason})')
        target = folder.with_suffix('.jpg')
        total = ci.sheet(folder, target)
        print(f'bajadas {len(saved)}, en la carpeta {total}. Hoja para aprobar: {target}')
        return

    import dropbox
    from core.cloud_login import dropbox_credentials
    login = dropbox_credentials()
    dbx = dropbox.Dropbox(app_key=login['app_key'], oauth2_refresh_token=login['refresh_token'])
    skip = {int(n) for n in args.sacar.split(',') if n.strip()}
    remote = ci.remote_folder(args.tipo, args.slug)
    uploaded, present = ci.upload(folder, remote, dbx, skip)
    print(f'subidas {len(uploaded)}, ya estaban {len(present)}: {remote}')


if __name__ == '__main__':
    main()
