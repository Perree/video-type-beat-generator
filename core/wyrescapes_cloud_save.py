# -*- coding: utf-8 -*-
"""WyreScapes en la nube: anota en los 3 estados de Dropbox un video que ya se subió.

Cada cambio se aplica sobre lo que haya en Dropbox al escribir (CAS): ante un conflicto se
relee y se reaplica. Aplicarlo dos veces no duplica nada, porque una escritura puede haber
entrado aunque la respuesta se haya perdido.
"""
import time

from core import image_rotation, kit_cloud, mixtape
from core import wyrescapes_cloud as cloud

SAVE_ATTEMPTS = 4
RETRY_SECONDS = 5


class StateSaveError(RuntimeError):
    """El video quedó subido pero algún estado no se pudo guardar."""

    def __init__(self, failed, entry):
        self.failed = list(failed)
        self.url = entry.get('url', '')
        super().__init__(f'subido ({self.url}) pero no se guardó: {", ".join(self.failed)}')


def add_published(log, new_entries):
    """``log`` + las entradas nuevas que falten (la subida por id, los días perdidos por día)."""
    out = list(log)
    for entry in new_entries:
        if entry.get('youtube_id'):
            present = any(e.get('youtube_id') == entry['youtube_id'] for e in out)
        else:
            video = 'wyrescapes_' + str(entry.get('day', '')).replace('-', '') + '.mp4'
            present = any(e.get('day') == entry.get('day')
                          or (e.get('youtube_id') and e.get('video') == video) for e in out)
        if not present:
            out.append(entry)
    return out


def apply_tracks(current, base, order):
    """Estado de tracks con ``order`` anotado. ``base`` es el leído antes del render."""
    state = {**mixtape.empty_state(), **current}
    if current != base and state['last_order'] == list(order):
        return current  # ya estaba anotado
    return mixtape.record_use(state, order)


def apply_image(current, base, new, name):
    """Estado de imágenes con ``name`` usada. ``new`` es lo que dio la rotación sobre ``base``."""
    if current == base:
        return new
    state = {**image_rotation.empty_state(), **current}
    if state['last'] == name:
        return current  # ya estaba anotado
    used, cycles = list(state['cycle_used']), int(state['cycles'] or 0)
    if name in used:  # otro la usó en esta vuelta: cuenta como vuelta nueva
        return {'cycle_used': [name], 'last': name, 'cycles': cycles + 1}
    return {'cycle_used': used + [name], 'last': name, 'cycles': max(cycles, 1)}


def _update(name, change, dbx, sleep):
    for attempt in range(1, SAVE_ATTEMPTS + 1):
        try:
            return cloud.update_state(name, change, dbx)
        except (kit_cloud.KitCloudError, cloud.WyreCloudError):
            if attempt == SAVE_ATTEMPTS:
                raise
            sleep(RETRY_SECONDS * attempt)


def save_upload(dbx, new_entries, tracks_base, order, image_base, image_new, image_name,
                sleep=time.sleep):
    """Guarda los 3 estados; ``published`` primero (es lo que evita subir dos veces).

    Un fallo en uno no frena los otros. Raises StateSaveError con los que no se guardaron.
    """
    changes = (
        ('published', lambda log: add_published(log, new_entries)),
        ('state', lambda current: apply_tracks(current, tracks_base, order)),
        ('images', lambda current: apply_image(current, image_base, image_new, image_name)),
    )
    failed = []
    for name, change in changes:
        try:
            _update(name, change, dbx, sleep)
        except (kit_cloud.KitCloudError, cloud.WyreCloudError):
            failed.append(f'{name}.json')
    if failed:
        raise StateSaveError(failed, new_entries[-1])
