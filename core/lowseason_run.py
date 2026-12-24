"""lowseason sobre la corrida compartida: ``run(..., channel=LOWSEASON)``."""
from core import lowseason as low, lowseason_render, sundown as sd
from core.alabama_run import Channel
from core.sundown_run import SUNDOWN, _analyze


def _compose(renderer, beat, loop, video, thumb, job):
    renderer(beat, loop, video, thumb, job['title_name'])
    return thumb if thumb.is_file() else None


LOWSEASON = Channel(
    name='lowseason', token=low.TOKEN_NAME, handle=low.HANDLE, state_path=low.STATE_PATH,
    catalog=sd.catalog, plan=low.plan, record=low.record, metadata=low.metadata,
    renderer=lowseason_render.render, compose=_compose, analyze=_analyze, ready=sd.check_links,
    row_keys=SUNDOWN.row_keys, assets=low.list_loops, asset_limit=150 * 1024 ** 2,
    low_images=0)    # los loops se repiten a propósito
