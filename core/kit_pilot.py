# -*- coding: utf-8 -*-
"""Piloto de loop kits: un video real, subido en privado y sin fecha, fuera de la rotación.

Config, catálogo y estado solo se leen: lo que el worker escribiría en Dropbox queda en
memoria (``ShadowDropbox``), así el kit del piloto sigue disponible para su horario. De verdad
se escriben la reserva del cupo de subidas y el recibo (``save_receipt``): título,
descripción, miniatura y un frame del video, en ``<carpeta del estado>/piloto/<fecha>/``.
"""
import contextlib
import io
import os
import subprocess
from types import SimpleNamespace

from core import kit_cloud, kit_slots
from core.ffmpeg_util import resolve_tool

# Segundo del video del que sale el frame del recibo.
FRAME_AT_S = 3


class ShadowDropbox:
    """Lee de ``real``; ``files_upload`` queda en memoria. No expone ninguna otra escritura."""

    READS = ('files_download_to_file', 'files_list_folder', 'files_list_folder_continue',
             'files_get_metadata')

    def __init__(self, real):
        self._real = real
        self.memory = {}

    def __getattr__(self, name):
        if name not in self.READS:
            raise AttributeError(f'el piloto no puede usar {name}')
        return getattr(self._real, name)

    def files_download(self, path):
        if path in self.memory:
            raw, rev = self.memory[path]
            return SimpleNamespace(rev=rev), SimpleNamespace(content=raw)
        return self._real.files_download(path)

    def files_upload(self, payload, path, **_kw):
        rev = f'{len(self.memory) + 1:09x}'
        self.memory[path] = (payload, rev)
        return SimpleNamespace(rev=rev)


def extract_frame(video, dest, ffmpeg=None):
    """Un frame del mp4 como JPG; devuelve ``dest`` o None si no se pudo."""
    ffmpeg = ffmpeg or resolve_tool('ffmpeg')
    if not ffmpeg:
        return None
    try:
        subprocess.run([ffmpeg, '-y', '-hide_banner', '-loglevel', 'error', '-ss', str(FRAME_AT_S),
                        '-i', video, '-frames:v', '1', '-q:v', '2', dest],
                       check=True, capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    return dest if os.path.isfile(dest) else None


def _read(path):
    if not path or not os.path.isfile(path):
        return None
    with open(path, 'rb') as f:
        return f.read()


def make(week, wanted, *, hooks=None, frame_fn=extract_frame, **video_kw):
    """Arma y sube el video del piloto con el primer kit que dé uno.

    ``week`` es la de ``kit_week.open_week``; ``wanted`` los géneros del horario imitado y
    ``video_kw`` los argumentos de ``kit_week.make_video``.

    Returns:
        ``(video, media, other_genre)``: el dict de ``make_video``, ``{nombre: bytes}`` con la
        miniatura y el frame que se pudieron guardar, y si salió un kit de otro género.
        None si ningún kit dio un video.
    """
    from core import kit_week
    queue = list(week['queue'])
    while queue:
        index, other_genre = kit_slots.pick(queue, week['entries'], wanted)
        selection = queue.pop(index)
        media = {}

        def keep(video, thumbnail, media=media):
            # Se copian los bytes: make_video borra su carpeta temporal al terminar.
            frame = frame_fn(video, video + '.jpg')
            for name, path in (('miniatura', thumbnail), ('frame', frame)):
                data = _read(path)
                if data:
                    media[name + os.path.splitext(path)[1].lower()] = data

        try:
            # Los módulos imprimen avisos con datos del kit; el log de Actions es público.
            with contextlib.redirect_stdout(io.StringIO()):
                video = kit_week.make_video(
                    selection, week['entries'].get(selection['pack']['dropbox_path']),
                    hooks=dict(hooks or {}, on_media=keep), schedule=False, **video_kw)
        except kit_week.KitSkip:
            continue
        return video, media, other_genre
    return None


def save_receipt(dbx, folder, receipt, media):
    """Escribe en ``folder`` (Dropbox real) la miniatura, el frame y ``recibo.json``."""
    from dropbox.files import WriteMode
    for name, data in media.items():
        dbx.files_upload(data, f'{folder}/{name}', mode=WriteMode.overwrite, mute=True)
    kit_cloud.write_json(f'{folder}/recibo.json', dict(receipt, files=sorted(media)), dbx=dbx)
