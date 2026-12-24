"""Seen 3AM (plugg / pluggnb / new jazz / west coast) metadata.

One fixed title like the channel's competitors, `(FREE) plugg x suei type beat - "{name}"`,
with the name in lower case. A repeated beat takes a new name from `docs/seen3am.nombres.txt`
(see `beat_blackwire_names`). Tags keep the newest year valid on the publication day.
The description credits seen3am plus the collaborators listed on the BeatStars page.
"""
import re
from datetime import date

from core.beat_names import clean_name
from core.beat_schema import instant
from core.beat_title import parse_track
from core.beat_year import years_for

MODE = 'seen3am_v1'
TOKENS = ('{year}', '{title}', '{music}', '{producers}')
REQUIRED = ()
EXTRA_FIELDS = ()
PRODUCER = 'seen3am'
YEAR_TAGS = ('plugg x suei type beat {year}', 'plugg type beat {year}', 'type beat {year}')
TAG_BUDGET = 450
TITLE_LIMIT = 100
# Formats used by the uploads of 2026-12-10/13/16. Only to keep validating those saved snapshots.
_OLD_REPEAT_TITLES = (
    '(FREE) suei type beat - "{name}"',
    '[FREE] pluggnb type beat x suei - "{name}" {year}',
    '"{name}" - suei x underaiki type beat (free)',
    '(FREE) nvscvr x suei plugg type beat - "{name}"',
    '(FREE) mnzr type beat x plugg - "{name}" {year}',
    '[FREE] new jazz x plugg type beat - "{name}"',
)
_YEAR = re.compile(r'\b20\d{2}\b')


def validate(profile):
    """Nothing beyond the shared checks: a single title template."""


def plan(profile, slot):
    day = instant(slot).date()
    return {'year': str(max(years_for(day))), 'publication_day': day.isoformat()}


def _title(track, template, year, name=None):
    template = template.replace('{year}', year)
    budget = TITLE_LIMIT - len(template.replace('{name}', ''))
    if budget < 1:
        raise ValueError('seo_title_too_long')
    return template.replace('{name}', (name or clean_name(track['title'])).lower()[:budget].rstrip())


def _tags(profile, year):
    """Channel tags with every year rewritten to the title's year, plus the year tags."""
    wanted = [_YEAR.sub(year, t) for t in profile['tags']] + [t.format(year=year) for t in YEAR_TAGS]
    bounded, seen = [], set()
    for tag in wanted:
        if tag.casefold() in seen:
            continue
        # Includes YouTube's implicit quotes for tags containing spaces.
        if sum(len(t) + (2 if ' ' in t else 0) + 1 for t in bounded + [tag]) <= TAG_BUDGET:
            bounded.append(tag)
            seen.add(tag.casefold())
    return bounded


def variants(track, profile, slot, name=None):
    """Same title format every time; only the tag order changes."""
    year = plan(profile, slot)['year']
    tags = _tags(profile, year)
    title = _title(track, profile['title_template'], year, name)
    return [{'title': title, 'tags': tags[i:] + tags[:i]} for i in range(max(1, len(tags)))]


def old_repeat_variants(track, profile, slot):
    """Candidates a repeated beat had before every title became the fixed one."""
    year = plan(profile, slot)['year']
    tags = _tags(profile, year)
    start = (instant(slot).date() - date(2026, 12, 10)).days // 3 % len(_OLD_REPEAT_TITLES)
    formats = _OLD_REPEAT_TITLES[start:] + _OLD_REPEAT_TITLES[:start]
    return [{'title': _title(track, template, year), 'tags': tags[1:] + tags[:1]} for template in formats]


def experiment(track, profile, slot):
    return dict(plan(profile, slot), version=MODE)


def music(track):
    """«BPM: 122» / «KEY: G♯m», only what BeatStars has."""
    info = parse_track(track)
    return '\n'.join(label + info[key] for label, key in (('BPM: ', 'bpm'), ('KEY: ', 'key')) if info[key])


def producers(track):
    """seen3am first; MatWyre (the same producer on BeatStars) is never listed as a collaborator."""
    own = {PRODUCER, 'matwyre'}
    people = [n for n in track.get('collaborators') or () if n.strip().casefold() not in own]
    return ' x '.join([PRODUCER] + people)


def description(profile, track, option):
    """{url} and {chapters} are left to the caller."""
    year = _YEAR.search(option['title'])
    value = profile['description']
    technical = music(track)
    if not technical:
        value = re.sub(r'\{music\}\n', '', value)
    for token, text in (('{year}', year.group() if year else ''), ('{title}', option['title']),
                        ('{music}', technical), ('{producers}', producers(track))):
        value = value.replace(token, text)
    return value
