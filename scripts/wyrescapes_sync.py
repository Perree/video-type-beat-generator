"""WyreScapes: copia una vez el material y los estados locales a Dropbox.

Uso:
    python scripts/wyrescapes_sync.py [--dry-run] [--force]

Sube ``Desktop/WyreScapes/Tracks`` e ``Imagenes`` (sin subcarpetas: ``Refes`` nunca va; los
``.asd`` y ``.gif`` tampoco) y los tres JSON de ``config/``. Idempotente: saltea el material
que ya está igual (tamaño y hash). Un JSON que ya existe en Dropbox no se pisa; ``--force``
lo reemplaza con el local (ojo: borra lo que la nube haya registrado). No borra nada.
Credenciales: las mismas que ``scripts/wyrescapes_bank.py``.
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import image_rotation, kit_cloud, mixtape
from core import wyrescapes_cloud as cloud
from core import wyrescapes_upload as wu
from scripts.wyrescapes_bank import _safe_console, dropbox_client

DEFAULT_SOURCE = Path.home() / 'Desktop' / 'WyreScapes'
STATE_FILES = {'state': mixtape.DEFAULT_STATE_PATH,
               'images': image_rotation.DEFAULT_STATE_PATH,
               'published': wu.DEFAULT_LOG_PATH}


def local_states(config_dir):
    """``{nombre: data}`` de los JSON locales. Si falta o está roto alguno, no se sigue."""
    states = {}
    for name, default in STATE_FILES.items():
        path = os.path.join(str(config_dir), os.path.basename(default))
        try:
            with open(path, 'r', encoding='utf-8') as fh:
                data = json.load(fh)
        except (OSError, ValueError) as exc:
            raise cloud.WyreCloudError(f'no se pudo leer {path}: {exc}') from exc
        states[name] = cloud.check_state(name, data)
    return states


def sync_folder(paths, folder, dbx, dry_run):
    """Sube los archivos de ``paths`` que falten o difieran. Devuelve cuántos subió (o subiría)."""
    # Dropbox no distingue mayúsculas en los nombres.
    remote = {f['name'].lower(): f for f in cloud.list_folder(folder, dbx)}
    pending = 0
    for path in paths:
        name = os.path.basename(path)
        entry = remote.get(name.lower())
        if entry and cloud.same_file(path, entry):
            print(f'  igual      {name}')
            continue
        pending += 1
        action = 'reemplazar' if entry else 'subir'
        print(f'  {action:<10} {name} ({os.path.getsize(path) / 1e6:.1f} MB)', flush=True)
        if not dry_run:
            cloud.upload_file(path, f'{folder}/{name}', dbx)
    return pending


def sync_state(name, data, dbx, dry_run, force):
    """Crea el JSON remoto; uno existente solo se reemplaza con ``force``."""
    path = cloud.state_path(name)
    remote, rev = kit_cloud.read_json_rev(path, dbx=dbx)
    if remote is None and rev is None:
        action, rev = 'subir', kit_cloud.NEW
    elif remote == data:
        action = 'igual'
    elif force:
        action = 'reemplazar'
    else:
        action = 'se deja'
    note = ' (difiere del local; --force para reemplazar)' if action == 'se deja' else ''
    print(f'  {action:<10} {name}.json{note}')
    if action in ('subir', 'reemplazar') and not dry_run:
        cloud.write_state(name, data, rev, dbx)


def main(argv=None, client_factory=dropbox_client):
    _safe_console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--dry-run', action='store_true', help='Solo muestra qué haría')
    parser.add_argument('--force', action='store_true', help='Reemplaza los JSON remotos')
    parser.add_argument('--source', default=str(DEFAULT_SOURCE), help='Carpeta WyreScapes')
    parser.add_argument('--config', default=str(ROOT / 'config'), help='Carpeta de los JSON')
    args = parser.parse_args(argv)

    try:
        tracks = mixtape.scan_tracks(os.path.join(args.source, 'Tracks'))
        images = image_rotation.scan_images(os.path.join(args.source, 'Imagenes'))
        if not tracks or not images:
            raise cloud.WyreCloudError(f'en {args.source} hay {len(tracks)} tracks y '
                                       f'{len(images)} imágenes; no se sube nada')
        states = local_states(args.config)
        dbx = client_factory()
        if args.dry_run:
            print('Simulación: no se escribe nada.')
        for label, paths, folder in (('Tracks', tracks, cloud.TRACKS_DIR),
                                     ('Imágenes', images, cloud.IMAGES_DIR)):
            print(f'{label} ({len(paths)}) → {folder}')
            pending = sync_folder(paths, folder, dbx, args.dry_run)
            print(f'  {"por subir" if args.dry_run else "subidos"}: {pending}')
        print(f'Estados → {cloud.DATA_DIR}')
        for name, data in states.items():
            sync_state(name, data, dbx, args.dry_run, args.force)
    except (cloud.WyreCloudError, kit_cloud.KitCloudError) as exc:
        print(f'Error: {exc}')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
