# -*- coding: utf-8 -*-
"""ambrnoir: estados e imágenes en Dropbox (la música es la carpeta de WyreScapes, sin copiar).

    contenido/canales/ambrnoir/imagenes/
    datos/ambrnoir/{state,images,published}.json     (CAS)
"""
import contextlib
import os
import tempfile
import time

from core import dropbox_layout, image_rotation, kit_cloud, mixtape
from core import wyrescapes_cloud as wc
from core import wyrescapes_cloud_save as wsave

IMAGES_DIR = dropbox_layout.CHANNELS_DIR + '/ambrnoir/imagenes'
TRACKS_DIR = wc.TRACKS_DIR
DATA_DIR = dropbox_layout.DATA + '/ambrnoir'
STATES = {'state': dict, 'images': dict, 'published': list}
# Tienen insignias y patentes inventadas: recién salen en la segunda vuelta.
HELD_IMAGES = ['ambrnoir_07_garage.png', 'ambrnoir_09_hotel.png']
ATTEMPTS = 4
RETRY_SECONDS = 5


def initial_state(name):
    if name == 'state':
        return mixtape.empty_state()
    if name == 'images':
        return {'cycle_used': list(HELD_IMAGES), 'last': None, 'cycles': 1}
    return []


def state_path(name):
    return f'{DATA_DIR}/{name}.json'


def read_state(name, dbx):
    """``(data, rev)``. Si falta es un error: un estado vacío podría duplicar subidas."""
    path = state_path(name)
    data, rev = kit_cloud.read_json_rev(path, dbx=dbx)
    if data is None and rev is None:
        raise wc.WyreCloudError(f'falta {path} (correr scripts/ambrnoir_setup.py seed)')
    if not isinstance(data, STATES[name]):
        raise wc.WyreCloudError(f'{path} tiene que ser un {STATES[name].__name__} JSON')
    return data, rev


def create_missing_states(dbx):
    """Crea los estados que falten sin pisar los que existan. Devuelve los creados."""
    created = []
    for name in STATES:
        if kit_cloud.read_json_rev(state_path(name), dbx=dbx) == (None, None):
            kit_cloud.write_json(state_path(name), initial_state(name), rev=kit_cloud.NEW,
                                 dbx=dbx)
            created.append(name)
    return created


def _update(name, change, dbx, sleep):
    for attempt in range(1, ATTEMPTS + 1):
        try:
            data, rev = read_state(name, dbx)
            kit_cloud.write_json(state_path(name), change(data), rev=rev, dbx=dbx)
            return
        except (kit_cloud.KitCloudError, wc.WyreCloudError):
            if attempt == ATTEMPTS:
                raise
            sleep(RETRY_SECONDS * attempt)


def save_upload(dbx, entry, tracks_base, order, image_base, image_new, sleep=time.sleep):
    """Guarda los 3 estados; ``published`` primero (es lo que evita subir dos veces).

    Raises StateSaveError con los que no se guardaron.
    """
    changes = (
        ('published', lambda log: wsave.add_published(log, [entry])),
        ('state', lambda current: wsave.apply_tracks(current, tracks_base, order)),
        ('images', lambda current: wsave.apply_image(current, image_base, image_new,
                                                     entry['image'])),
    )
    failed = []
    for name, change in changes:
        try:
            _update(name, change, dbx, sleep)
        except (kit_cloud.KitCloudError, wc.WyreCloudError):
            failed.append(f'{name}.json')
    if failed:
        raise wsave.StateSaveError(failed, entry)


@contextlib.contextmanager
def downloaded_media(dbx):
    """``(tracks, imagenes)`` en un temporal que se borra al salir."""
    tracks = [f for f in wc.list_folder(TRACKS_DIR, dbx)
              if f['name'].lower().endswith(mixtape.AUDIO_EXTS)]
    images = [f for f in wc.list_folder(IMAGES_DIR, dbx)
              if f['name'].lower().endswith(image_rotation.IMAGE_EXTS)]
    if not tracks or not images:
        raise wc.WyreCloudError(f'material incompleto en Dropbox: {len(tracks)} tracks, '
                                f'{len(images)} imágenes')
    with tempfile.TemporaryDirectory(prefix='ambrnoir_media_') as tmp:
        yield (wc.download(tracks, os.path.join(tmp, 'tracks'), dbx, wc.TRACK_MAX_BYTES),
               wc.download(images, os.path.join(tmp, 'imagenes'), dbx, wc.IMAGE_MAX_BYTES))
