"""AfroWyre: the afro packaging with a reference artist in the title, tags and hashtags.

``(FREE) Rema x {style} Type Beat - "name"``. The channel template stays as it was; only its
``{style}`` gains the artist. A repeated beat takes a new name from
``docs/afrowyre.nombres.txt`` (see `beat_blackwire_names`).
"""
from core import beat_afro_seo
from core.beat_afro import style
from core.beat_names import clean_name

MODE = 'afro_v2'
TOKENS = beat_afro_seo.TOKENS
ARTIST = 'Rema'
TITLE_LIMIT = 100
TAG_BUDGET = 500


def label(track):
    return f'{ARTIST} x {style(track)}'


def variants(track, profile, name=None):
    """Same title every time; only the tag order changes (repeats of the rotation)."""
    template = profile['title_template'].replace('{style}', label(track))
    budget = TITLE_LIMIT - len(template.replace('{name}', ''))
    if budget < 1:
        raise ValueError('seo_title_too_long')
    title = template.replace('{name}', (name or clean_name(track['title']))[:budget].rstrip())
    wanted = [f'{ARTIST.lower()} type beat', f'{label(track).lower()} type beat']
    wanted += beat_afro_seo.variants(track, profile)[0]['tags']
    tags, seen = [], set()
    for tag in wanted:
        # YouTube counts the quotes it adds around a tag with spaces.
        size = len(','.join(tags + [tag])) + 2 * sum(' ' in t for t in tags + [tag])
        if tag.casefold() not in seen and size <= TAG_BUDGET:
            tags.append(tag)
            seen.add(tag.casefold())
    return [{'title': title, 'tags': tags[i:] + tags[:i]} for i in range(max(1, len(tags)))]


def description(profile, track, option):
    profile = dict(profile, description=profile['description']
                   .replace('{style}', label(track))
                   .replace('{afro_hashtags}', '{afro_hashtags} #' + ARTIST.lower()))
    return beat_afro_seo.description(profile, track, option)
