"""lovesickk: the v2 R&B titles, every other publication with a descriptive ending.

``rnb_test_v2`` picks the family (simple, melodic…) exactly as before; the ending
``| Smooth R&B Instrumental`` goes on every other slot (Tuesday, Thursday, Saturday), so both
formats get the same share. A repeated beat takes a new name from ``docs/lovesickk.nombres.txt``.
"""
import re
from datetime import date

from core import beat_rnb_seo as v1
from core import beat_rnb_seo_v2 as v2
from core.beat_names import clean_name
from core.beat_schema import instant

MODE = 'rnb_test_v3'
TOKENS = v1.TOKENS
REQUIRED = ()
EXTRA_FIELDS = ()
SUFFIX = ' | Smooth {style} Instrumental'
TITLE_LIMIT = 100
_START = date(2027, 1, 4)  # A Monday.


def validate(profile):
    """Nothing beyond the shared checks."""


def suffixed(slot):
    weeks, weekday = divmod((instant(slot).date() - _START).days, 7)
    return (weeks * 3 + min(max(weekday - 1, 0) // 2, 2)) % 2 == 1


def variants(track, profile, slot, name=None):
    track = dict(track, title=name) if name else track
    suffix = SUFFIX.format(style=v1.context(track)[0]) if suffixed(slot) else ''
    options = v2.variants(track, profile)
    if not suffix:
        return options
    result = []
    for option in options:
        head, value, _ = option['title'].split('"', 2)
        budget = TITLE_LIMIT - len(head) - len(suffix) - 2
        result.append(dict(option, title=f'{head}"{value[:budget].rstrip()}"{suffix}'))
    return result


def experiment(track, profile, selected):
    head = selected['title'].split('"')[0]
    family = next(family for family, option in v2._options(track, profile)
                  if option['title'].split('"')[0] == head)
    return {'version': MODE, 'family': family, 'suffix': selected['title'].endswith(' Instrumental'),
            'source_tags': list(track['tags'])}


def description(profile, track, option):
    """A renamed repeat must carry the title's name, not the BeatStars one."""
    value = v1.description(profile, track, option)
    quoted = re.search(r'"(.+)"', option.get('title', ''))
    return value.replace('{name}', quoted.group(1)) if quoted else value
