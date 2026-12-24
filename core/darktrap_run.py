"""Dark Saint Beats sobre la corrida compartida: ``run(..., channel=DARKTRAP)``."""
from core import darktrap as dt, darktrap_render
from core.alabama_run import Channel, ROW_KEYS

# Handle propuesto: la fase 3 lo confirma al conectar el canal (check_channel frena si no coincide).
HANDLE = '@darksaintbeats'


def _limit(profile):
    return profile['max_publications']


def _plan(profile, beats, images, history, day):
    return dt.plan(beats, images, history, day, _limit(profile))


def _compose(renderer, beat, image, video, thumb, job):
    """La etiqueta BPM/tono va en el video; la miniatura sale del mismo cuadro sin ella."""
    renderer(beat, image, video, thumb, dt.label(job['beat']))
    return thumb if thumb.is_file() else None


DARKTRAP = Channel(
    name='Dark Saint Beats', token=dt.TOKEN_NAME, handle=HANDLE, state_path=dt.STATE_PATH,
    catalog=dt.catalog, plan=_plan, record=dt.record, metadata=dt.metadata,
    renderer=darktrap_render.render, compose=_compose, limit=_limit,
    row_keys=ROW_KEYS + ('beat_name',))    # el nombre decide si el título ya se estrenó
