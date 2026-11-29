"""WyreScapes: abre, actualiza o cierra el issue de banco bajo (paso del workflow).

Uso (en Actions, con ``if: always()``):
    python scripts/wyrescapes_bank_alert.py [--status ARCHIVO]

El archivo lo escribe la corrida (``WYRESCAPES_BANK_STATUS``). Sin archivo no hace nada.
Requiere ``gh`` con ``GH_TOKEN`` (en Actions, ``github.token`` con ``issues: write``).
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import wyrescapes_bank_alert as alert  # noqa: E402  (sin dependencias)


def gh(args, text=None):
    """Corre ``gh`` y devuelve su salida; sin mensajes de error que puedan traer datos."""
    done = subprocess.run(['gh', *args], input=text, capture_output=True, text=True,
                          encoding='utf-8', errors='replace')
    if done.returncode != 0:
        raise SystemExit(f'gh {args[0]} {args[1]} falló (código {done.returncode}).')
    return done.stdout


def open_issue_numbers():
    listed = json.loads(gh(['issue', 'list', '--state', 'open', '--limit', '100',
                            '--json', 'number,title']) or '[]')
    return [item['number'] for item in listed if item.get('title') == alert.TITLE]


def main(argv=None, env=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--status', help='Archivo de estado de la corrida')
    args = parser.parse_args(argv)
    source = os.environ if env is None else env
    path = args.status or source.get('WYRESCAPES_BANK_STATUS', '')
    if not path or not os.path.isfile(path):
        print('Sin estado de banco de esta corrida: no hay aviso que hacer.')
        return 0
    with open(path, 'r', encoding='utf-8') as fh:
        status = alert.read_status(fh.read())
    plan = alert.decide(status, open_issue_numbers())
    if plan['action'] == 'create':
        gh(['issue', 'create', '--title', alert.TITLE, '--body-file', '-'], plan['body'])
        print(f'Issue abierto: quedan {status["titles_left"]} título(s).')
    elif plan['action'] == 'update':
        gh(['issue', 'edit', str(plan['number']), '--body-file', '-'], plan['body'])
        print(f'Issue #{plan["number"]} actualizado: quedan {status["titles_left"]} título(s).')
    elif plan['action'] == 'close':
        gh(['issue', 'comment', str(plan['number']), '--body-file', '-'], plan['body'])
        gh(['issue', 'close', str(plan['number'])])
        print(f'Issue #{plan["number"]} cerrado: banco con {status["titles_left"]} títulos.')
    else:
        print('Banco sin aviso pendiente.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
