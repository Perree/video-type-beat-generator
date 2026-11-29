# -*- coding: utf-8 -*-
"""WyreScapes en la nube: material y estados en Dropbox.

    contenido/canales/wyrescapes/{tracks,imagenes}/
    datos/wyrescapes/{state,images,published}.json     (CAS)
    datos/wyrescapes/titulos/banco_AAAA-MM.json        (``wyrescapes_bank.dropbox_path``)

Los nombres de archivo se conservan tal cual: los estados de tracks e imágenes se guardan
por nombre. Todas las funciones reciben el cliente de Dropbox (``dbx``).
"""
import contextlib
import hashlib
import os
import re
import tempfile
from pathlib import Path

from core import dropbox_layout, image_rotation, kit_cloud, mixtape
from core import wyrescapes_bank as bank_mod
from core.beat_assets import DropboxAssets

MEDIA_DIR = dropbox_layout.CHANNELS_DIR + '/wyrescapes'
TRACKS_DIR = MEDIA_DIR + '/tracks'
IMAGES_DIR = MEDIA_DIR + '/imagenes'
DATA_DIR = dropbox_layout.DATA + '/wyrescapes'

# nombre → tipo del documento
STATES = {'state': dict, 'images': dict, 'published': list}

TRACK_MAX_BYTES = 1024 * 1024 * 1024
IMAGE_MAX_BYTES = 20 * 1024 * 1024
CAS_ATTEMPTS = 3
CHUNK_BYTES = 8 * 1024 * 1024  # más grande que esto se sube por sesión (el tope simple es 150 MB)
HASH_BLOCK = 4 * 1024 * 1024  # bloque del content_hash de Dropbox
_BANK_FILE = re.compile(r'^banco_(\d{4}-(?:0[1-9]|1[0-2]))\.json$')


class WyreCloudError(RuntimeError):
    pass


# --- estados ---------------------------------------------------------------

def state_path(name):
    if name not in STATES:
        raise WyreCloudError(f'estado desconocido: {name!r}')
    return f'{DATA_DIR}/{name}.json'


def check_state(name, data):
    """Devuelve ``data`` si tiene el tipo que corresponde a ``name``."""
    if not isinstance(data, STATES[name]):
        raise WyreCloudError(f'{name}.json tiene que ser un {STATES[name].__name__} JSON')
    return data


def read_state(name, dbx):
    """``(data, rev)``. Si falta es un error: un estado vacío podría duplicar subidas."""
    path = state_path(name)
    data, rev = kit_cloud.read_json_rev(path, dbx=dbx)
    if data is None and rev is None:
        raise WyreCloudError(f'falta {path} (correr scripts/wyrescapes_sync.py)')
    return check_state(name, data), rev


def write_state(name, data, rev, dbx):
    """Escribe solo si nadie cambió el archivo desde ``rev`` (``kit_cloud.NEW`` = crear)."""
    if rev is None:
        raise WyreCloudError('write_state necesita el rev leído (o kit_cloud.NEW)')
    return kit_cloud.write_json(state_path(name), check_state(name, data), rev=rev, dbx=dbx)


def update_state(name, change, dbx, attempts=CAS_ATTEMPTS):
    """Lee, aplica ``change(data) -> data`` y escribe; ante un conflicto relee y reintenta.

    ``change`` se puede llamar más de una vez: tiene que partir de lo que recibe.
    Devuelve lo escrito.
    """
    for attempt in range(1, attempts + 1):
        data, rev = read_state(name, dbx)
        new = change(data)
        try:
            write_state(name, new, rev, dbx)
            return new
        except kit_cloud.KitCloudConflict:
            if attempt == attempts:
                raise


# --- banco -----------------------------------------------------------------

def previous_month(month):
    bank_mod.dropbox_path(month)  # valida el formato
    year, number = int(month[:4]), int(month[5:])
    return f'{year - 1}-12' if number == 1 else f'{year}-{number - 1:02d}'


def _months_between(a, b):
    return (int(a[:4]) * 12 + int(a[5:])) - (int(b[:4]) * 12 + int(b[5:]))


def available_banks(dbx):
    """Meses (``AAAA-MM``) con banco subido a Dropbox, ordenados."""
    found = set()
    for entry in list_folder(bank_mod.DROPBOX_DIR, dbx):
        match = _BANK_FILE.match(entry['name'])
        if match:
            found.add(match.group(1))
    return sorted(found)


def bank_order(month, available):
    """Meses del más cercano al más lejano; a igual distancia gana el anterior."""
    return sorted(available, key=lambda m: (abs(_months_between(m, month)),
                                            _months_between(m, month) > 0))


def read_bank(month, dbx, published=None):
    """Banco validado para ``month`` (``AAAA-MM``): el más cercano subido, anterior o posterior.

    Con ``published`` (registro de subidas) prefiere el más cercano que todavía tenga títulos
    sin usar. Si no hay ningún banco, error; un banco que existe pero es inválido también error
    (no se salta a otro).
    """
    available = available_banks(dbx)
    if not available:
        raise WyreCloudError(f'no hay banco de títulos para {month} (ni otro mes subido)')
    order = bank_order(month, available)
    chosen = order[0]
    if published is not None:
        for candidate in order:
            data, _ = kit_cloud.read_json_rev(bank_mod.dropbox_path(candidate), dbx=dbx)
            if data is not None and bank_mod.next_entry(bank_mod.validate_bank(data), published):
                chosen = candidate
                break
    data, rev = kit_cloud.read_json_rev(bank_mod.dropbox_path(chosen), dbx=dbx)
    if data is None and rev is None:
        raise WyreCloudError(f'el banco {chosen} desapareció de Dropbox')
    return bank_mod.validate_bank(data)


# --- archivos --------------------------------------------------------------

def list_folder(folder, dbx):
    """Archivos de ``folder`` (sin subcarpetas); lista vacía si la carpeta no existe."""
    try:
        page = dbx.files_list_folder(folder)
        entries = list(page.entries)
        while page.has_more:
            page = dbx.files_list_folder_continue(page.cursor)
            entries += page.entries
    except Exception as exc:
        if 'not_found' in str(exc) or 'not_found' in repr(exc):
            return []
        raise WyreCloudError(f'no se pudo listar {folder}: {exc}') from exc
    found = [{'name': e.name, 'path': f'{folder}/{e.name}', 'rev': e.rev, 'size': e.size,
              'content_hash': getattr(e, 'content_hash', None)}
             for e in entries if isinstance(getattr(e, 'size', None), int)]  # sin carpetas
    return sorted(found, key=lambda f: f['name'])


def _with_ext(folder, extensions, dbx):
    return [f for f in list_folder(folder, dbx) if f['name'].lower().endswith(extensions)]


def list_tracks(dbx):
    return _with_ext(TRACKS_DIR, mixtape.AUDIO_EXTS, dbx)


def list_images(dbx):
    return _with_ext(IMAGES_DIR, image_rotation.IMAGE_EXTS, dbx)


def download(entries, folder, dbx, limit):
    """Baja las entradas de ``list_folder`` a ``folder``. Devuelve las rutas locales."""
    os.makedirs(folder, exist_ok=True)
    assets = DropboxAssets(dbx)
    paths = []
    for entry in entries:
        name = entry['name']
        if name in ('.', '..') or os.path.basename(name) != name:
            raise WyreCloudError(f'nombre de archivo inválido: {name!r}')
        target = Path(folder) / name
        assets.download(entry['path'], target, limit, rev=entry['rev'])
        paths.append(str(target))
    return paths


@contextlib.contextmanager
def downloaded_media(dbx):
    """Temporal con ``Tracks/`` e ``Imagenes/``: ``(carpeta, tracks, imagenes)``; se borra al salir."""
    tracks, images = list_tracks(dbx), list_images(dbx)
    if not tracks or not images:
        raise WyreCloudError(f'material incompleto en Dropbox: {len(tracks)} tracks, '
                             f'{len(images)} imágenes')
    with tempfile.TemporaryDirectory(prefix='wyrescapes_') as tmp:
        yield (tmp,
               download(tracks, os.path.join(tmp, 'Tracks'), dbx, TRACK_MAX_BYTES),
               download(images, os.path.join(tmp, 'Imagenes'), dbx, IMAGE_MAX_BYTES))


# --- subida ----------------------------------------------------------------

def content_hash(path):
    """El ``content_hash`` de Dropbox: sha256 de los sha256 de cada bloque de 4 MB."""
    digests = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(HASH_BLOCK), b''):
            digests.update(hashlib.sha256(block).digest())
    return digests.hexdigest()


def same_file(local, entry):
    """True si el archivo remoto (entrada de ``list_folder``) es igual al local."""
    return (os.path.getsize(local) == entry['size']
            and content_hash(local) == entry['content_hash'])


def upload_file(local, remote, dbx, chunk=CHUNK_BYTES):
    """Sube (pisando) ``local`` a ``remote``; los grandes van por partes."""
    from dropbox.files import CommitInfo, UploadSessionCursor, WriteMode
    size = os.path.getsize(local)
    try:
        with open(local, 'rb') as stream:
            if size <= chunk:
                dbx.files_upload(stream.read(), remote, mode=WriteMode.overwrite, mute=True)
                return
            first = stream.read(chunk)
            session = dbx.files_upload_session_start(first).session_id
            sent = len(first)
            while size - sent > chunk:
                data = stream.read(chunk)
                dbx.files_upload_session_append_v2(
                    data, UploadSessionCursor(session_id=session, offset=sent))
                sent += len(data)
            dbx.files_upload_session_finish(
                stream.read(), UploadSessionCursor(session_id=session, offset=sent),
                CommitInfo(path=remote, mode=WriteMode.overwrite, mute=True))
    except Exception as exc:
        raise WyreCloudError(f'no se pudo subir {local}: {exc}') from exc
