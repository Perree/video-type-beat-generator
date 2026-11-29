"""WyreScapes: valida el banco mensual de títulos y lo sube a Dropbox.

Uso:
    python scripts/wyrescapes_bank.py check  [--file config/wyrescapes_bank_AAAA-MM.json]
    python scripts/wyrescapes_bank.py upload [--file ...]

Sin ``--file`` usa el banco más nuevo de ``config/``. ``check`` cuenta como usados los títulos
del registro local de subidas. ``upload`` reemplaza el banco de ese mes en Dropbox y lo relee.
Credenciales: ``BEAT_DROPBOX_APP_KEY``/``BEAT_DROPBOX_REFRESH_TOKEN`` si están; si no, las de
la app de escritorio (llavero de Windows).
"""
import argparse
import glob
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import kit_cloud
from core import wyrescapes_bank as bank_mod
from core import wyrescapes_upload as wu


def _safe_console():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors='replace')
        except (AttributeError, ValueError):
            pass


def latest_bank(folder=ROOT / 'config'):
    found = sorted(glob.glob(os.path.join(str(folder), 'wyrescapes_bank_*.json')))
    if not found:
        raise bank_mod.BankError(f'no hay bancos en {folder}')
    return found[-1]


def dropbox_client(env=None):
    """Cliente de Dropbox: secretos ``BEAT_*`` del entorno o el de la app de escritorio."""
    env = os.environ if env is None else env
    key, token = (env.get(n) for n in ('BEAT_DROPBOX_APP_KEY', 'BEAT_DROPBOX_REFRESH_TOKEN'))
    if key and token:
        import dropbox
        return dropbox.Dropbox(app_key=key, oauth2_refresh_token=token)
    return kit_cloud.client()


def upload(bank, dbx):
    """Sube el banco (pisa el del mismo mes) y verifica releyéndolo. Devuelve la ruta."""
    path = bank_mod.dropbox_path(bank['month'])
    kit_cloud.write_json(path, bank, dbx=dbx)
    stored, _ = kit_cloud.read_json_rev(path, dbx=dbx)
    if stored != bank:
        raise bank_mod.BankError(f'lo leído de {path} no coincide con lo subido')
    return path


def main(argv=None, client_factory=dropbox_client):
    _safe_console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('check', 'upload'))
    parser.add_argument('--file', help='Banco local (por defecto, el más nuevo de config/)')
    parser.add_argument('--log', default=str(ROOT / wu.DEFAULT_LOG_PATH),
                        help='Registro de publicados')
    args = parser.parse_args(argv)

    try:
        path = args.file or latest_bank()
        bank = bank_mod.load_bank(path)
        published = wu.load_log(args.log)
        left = bank_mod.remaining(bank, published)
        upcoming = bank_mod.next_entry(bank, published)
        print(f'Banco {bank["month"]} OK: {path}\n'
              f'Sin usar: {left} de {len(bank["items"])}\n'
              f'Próximo título: {upcoming["title"] if upcoming else "(banco terminado)"}')
        if args.command == 'upload':
            print(f'Subido y releído: {upload(bank, client_factory())}')
    except (bank_mod.BankError, kit_cloud.KitCloudError) as exc:
        print(f'Error: {exc}')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
