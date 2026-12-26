"""Preserve meaningful FREE in catalog names; v1 snapshots remain replayable.

A repeated beat takes a new name from ``docs/emotional-house.nombres.txt``.
"""
import re
from core import beat_emotional_house_seo as previous
from core.beat_emotional_house_seo import TOKENS
from core.beat_names import clean_name

MODE = 'emotional_house_v2'


def catalog_name(title):
    # Remove structured file metadata, without the file parser's global FREE
    # removal (which also changes "I'm free" and "Carefree").
    name = re.sub(r'^\s*\(BEAT(?:\s+[^)]*)?\)\s*', '', title, flags=re.I)
    name = re.sub(r'\[[^\]]*\]', ' ', name)
    name = re.sub(r'\s+[-–—|]\s+(?:\d{2,3}(?:\.\d+)?\s*bpm\b|key\b).*$', '', name, flags=re.I)
    return clean_name(name)


def variants(track, profile, name=None):
    return previous.variants(track, profile, name=name or catalog_name(track['title']))


def description(profile, track, option):
    """A renamed repeat must carry the title's name, not the BeatStars one."""
    value = previous.description(profile, track, option)
    quoted = re.search(r'"(.+)"', option.get('title', ''))
    return value.replace('{name}', quoted.group(1)) if quoted else value
