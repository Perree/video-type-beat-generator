"""poppyvibes (indie / bedroom pop) metadata.

One title format, ``[FREE] {style} Type Beat ~ "name" (prod. matwyre)``, with the name in lower
case and the style taken from the beat's real BeatStars tags. A repeated beat takes a new name
from ``docs/poppyvibes.nombres.txt`` (see `beat_blackwire_names`).
"""
from core import beat_indie_seo
from core.beat_names import clean_name

MODE = 'poppyvibes_v1'
TOKENS = ('{style}',)
TITLE = '[FREE] {style} Type Beat ~ "{name}" (prod. matwyre)'
TITLE_LIMIT = 100
TAG_BUDGET = 450
# From the style `beat_indie_seo` reads in the tags to the label the channel shows.
STYLES = {'Bedroom Pop': 'Indie x Bedroom Pop', 'Indie Pop x Bedroom Pop': 'Indie x Bedroom Pop',
          'Indie Pop': 'Indie x Bedroom Pop', 'Indie': 'Indie x Bedroom Pop',
          'Indie Rock': 'Indie Rock x Bedroom Pop', 'Indie Pop x Indie Rock': 'Indie Rock x Bedroom Pop',
          'Guitar Pop': 'Guitar Pop x Indie Pop', 'Sad Pop': 'Pop x Indie Pop', 'Pop': 'Pop x Indie Pop'}


def style(track):
    return STYLES[beat_indie_seo.style(track)]


def title(track, template=TITLE, name=None):
    name = (name or clean_name(track['title'])).lower()
    template = template.replace('{style}', style(track))
    # The name goes whole: collaborators that do not fit leave the title, from the last one
    # (`description` credits them all).
    people = [p.lower() for p in track.get('collaborators') or ()]
    while people:
        credit = '(prod. matwyre' + ''.join(' x ' + p for p in people) + ')'
        credited = template.replace('(prod. matwyre)', credit)
        if len(credited.replace('{name}', name)) <= TITLE_LIMIT:
            template = credited
            break
        people.pop()
    budget = TITLE_LIMIT - len(template.replace('{name}', ''))
    if budget < 1:
        raise ValueError('seo_title_too_long')
    return template.replace('{name}', name[:budget].rstrip())


def variants(track, profile, name=None):
    """Same title every time; only the tag order changes (repeats of the rotation)."""
    wanted = list(dict.fromkeys([f'{style(track).lower()} type beat'] + profile['tags']))
    tags = []
    for tag in wanted:
        if len(','.join(tags + [tag])) <= TAG_BUDGET:
            tags.append(tag)
    heading = title(track, profile.get('title_template', TITLE), name)
    return [{'title': heading, 'tags': tags[i:] + tags[:i]} for i in range(max(1, len(tags)))]


def description(profile, track, option):
    """Every co-producer is credited here, also the ones that did not fit in the title."""
    value = profile['description'].replace('{style}', style(track))
    people = track.get('collaborators')
    if not people:
        return value
    credit = 'Prod. MatWyre x ' + ' x '.join(people)
    head, rule, rest = value.partition('\n\n---')
    return f'{head}\n\n{credit}{rule}{rest}'
