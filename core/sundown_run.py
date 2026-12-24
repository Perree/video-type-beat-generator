"""Sundown Silk sobre la corrida compartida: ``run(..., channel=SUNDOWN)``."""
from core import sundown as sd, sundown_chapters
from core.alabama_render import render
from core.alabama_run import ALABAMA, Channel, ROW_KEYS


def _plan(profile, beats, images, history, day):
    return sd.plan(beats, images, history, day)


def _analyze(job, beat_path):
    return dict(job, chapters=sundown_chapters.chapters(beat_path, job['beat']['bpm']))


SUNDOWN = Channel(
    name='Sundown Silk', token=sd.TOKEN_NAME, handle=sd.HANDLE, state_path=sd.STATE_PATH,
    catalog=sd.catalog, plan=_plan, record=sd.record, metadata=sd.metadata,
    renderer=render, compose=ALABAMA.compose, analyze=_analyze, ready=sd.check_links,
    row_keys=ROW_KEYS + ('beat_name',))
