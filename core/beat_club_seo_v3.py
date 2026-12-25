"""Kiezah: the current club title alternates with the channel's classic one.

Every other publication (they go out every two days) uses
``(FREE) Club x {style} Type Beat - "{name}" | Melodic Latin House Instrumental``; the rest keep
``club_v2`` as before. A repeated beat takes a new name from ``docs/kiezah.nombres.txt``.
"""
import re
from datetime import date

from core import beat_club_seo_v2 as v2
from core.beat_names import clean_name
from core.beat_schema import instant

MODE = 'club_v3'
TOKENS = v2.TOKENS
REQUIRED = ()
EXTRA_FIELDS = ()
CLASSIC = '(FREE) Club x {style} Type Beat - "{name}" | Melodic Latin House Instrumental'
TITLE_LIMIT = 100
_START = date(2026, 12, 29)  # First publication not yet prepared when this mode was added.


def validate(profile):
    """Nothing beyond the shared checks."""


def classic(slot):
    return (instant(slot).date() - _START).days // 2 % 2 == 0


def variants(track, profile, slot, name=None):
    track = dict(track, title=name) if name else track
    options = v2.variants(track, profile)
    if not classic(slot):
        return options
    style = next((genre for genre in v2.genres(track) if genre.endswith('House')), 'House')
    head = CLASSIC.replace('{style}', style)
    budget = TITLE_LIMIT - len(head.replace('{name}', ''))
    title = head.replace('{name}', clean_name(track['title']).upper()[:budget].rstrip())
    return [dict(option, title=title) for option in options]


def experiment(track, profile, slot):
    return {'version': MODE, 'format': 'classic' if classic(slot) else 'current',
            'source_tags': list(track['tags'])}


def description(profile, track, option):
    """A renamed repeat must carry the title's name, not the BeatStars one."""
    value = v2.description(profile, track, option)
    quoted = re.search(r'"(.+)"', option.get('title', ''))
    return value.replace('{name}', quoted.group(1)) if quoted else value
