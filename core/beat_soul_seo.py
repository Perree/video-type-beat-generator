"""matwyresoul (R&B with acoustic guitar): four title formats taking turns, one per video.

The turn comes from the publication day (Monday, Wednesday and Friday slots), so it is the same
on every retry and each format gets the same share. The format is kept in the snapshot's
``experiment`` so views can be compared later. ``long`` is the channel's own title template.
A repeated beat takes a new name from ``docs/matwyresoul.nombres.txt`` (see ``beat_blackwire_names``).
"""
import re
from datetime import date

from core.beat_names import clean_name
from core.beat_schema import instant

MODE = 'soul_v1'
TOKENS = ()
REQUIRED = ()
EXTRA_FIELDS = ()
FAMILIES = ('long', 'short', 'sad', 'summer_walker')
TITLES = {'short': '(FREE) R&B Acoustic Guitar Type Beat - "{name}"',
          'sad': '(FREE) Sad Acoustic Guitar Type Beat - "{name}" | Emotional R&B Instrumental',
          'summer_walker': '(FREE) Summer Walker x R&B Guitar Type Beat - "{name}"'}
TITLE_LIMIT = 100
_START = date(2027, 1, 4)  # A Monday.


def validate(profile):
    """Nothing beyond the shared checks."""


def family(slot):
    weeks, weekday = divmod((instant(slot).date() - _START).days, 7)
    turn = weeks * 3 + min(weekday // 2, 2)
    return FAMILIES[turn % len(FAMILIES)]


def variants(track, profile, slot, name=None):
    """One title per slot; repeats also rotate the tag order."""
    template = TITLES.get(family(slot), profile['title_template'])
    budget = TITLE_LIMIT - len(template.replace('{name}', ''))
    if budget < 1:
        raise ValueError('seo_title_too_long')
    title = template.replace('{name}', (name or clean_name(track['title']))[:budget].rstrip())
    tags = list(profile['tags'])
    return [{'title': title, 'tags': tags[i:] + tags[:i]} for i in range(max(1, len(tags)))]


def experiment(track, profile, slot):
    return {'version': MODE, 'family': family(slot)}


def description(profile, track, option):
    """A renamed repeat must carry the title's name, not the BeatStars one."""
    quoted = re.search(r'"(.+)"', option.get('title', ''))
    value = profile['description']
    return value.replace('{name}', quoted.group(1)) if quoted else value
