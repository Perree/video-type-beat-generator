"""BLACKWIRE (Travis Scott x Don Toliver) metadata.

Fixed title `[FREE] Travis Scott x Don Toliver Type Beat - “NAME”` with the beat name in capitals.
The description keeps the channel's layout (buy link, BPM, KEY, Instagram, disclaimer and the TAGS
block copied from video V1k84W9EmGQ) plus one natural sentence and three hashtags.
BPM and key appear only when BeatStars has them.
"""
import re

from core.beat_names import clean_name
from core.beat_title import parse_track

MODE = 'blackwire_v1'
TOKENS = ('{title}', '{music}')
REQUIRED = ()
TITLE = '[FREE] Travis Scott x Don Toliver Type Beat - “{name}”'
TITLE_LIMIT = 100
# YouTube admits 500; tags with spaces count two extra (implicit quotes) and each one its comma.
TAG_BUDGET = 500

# The {url} and {music} lines are filled per beat.
DESCRIPTION = """PURCHASE THIS BEAT 💰: {url}

{music}

📲 FOLLOW ME:
Instagram → @matwyreoff


If you were looking for a don toliver x travis scott type beat with dark synths and hard drums, this one is for you.

Disclaimer: This beat is free for non-profit use only. To publish a song on streaming platforms, you must purchase a lease or the exclusive rights to this beat.


#TravisScott #DonToliver #TypeBeat


TAGS

travis scott type beat,free travis scott type beat,utopia type beat,free utopia type beat,mike dean travis scott,mike dean don toliver type beat,mike dean travis scott outro type beat,fein type beat,free fein type beat,free no tags travis scott type beat,travis scott x playboi carti type beat,free travis scott playboi carti type beat,free no tags travis scott type beat feat playboi carti,old travis scott type beat,utopia free type beat,travis scott jack boys type beat,jackboys type beat,free jackboys type beat,synth travis scott type beat,free no tags playboi carti fein type beat,free carti beats,2025 travis scott type beat,don toliver x travis scott type beat,mike dean x travis scott type beat,utopia type beat no tags,type beats 2025,playboi carti x travis scott type beat,carti travis type beat,unique travis type beat,rodeo travis type beat,utopia travis scott beats,free no tags utopia type beat,no tag beats,no tag travis type beat,playboi carti hard beat,experimental travis scott type beat,experimental don toliver type beat,type beat,don toliver type beat,travis scott x don toliver type beat,type beat don toliver,travis scott type beat free,don toliver type beat free,travis scott don toliver type beat,free don toliver type beat,free type beat,don toliver type beats,type beat travis scott,free don toliver x travis scott type beat,don toliver type beat 2026,free travis scott x don toliver type beat,travis scott type beat free for profit,travis scott type beat 2025,don toliver type beat free for profit,travis scott type beat 2024,travis scott type beat hard,travis scott type beat 2026,free for profit travis scott type beat,type beat 2026,free for profit type beat,travis scott type beat for profit,travis scott x don toliver type beat 2025,free travis scott type beat 2024,don toliver type beat for profit use,trap type beat,melodic type beat,don toliver type beat melodic,free travis scott type beat 2025,travis scott,don toliver,don toliver type beat hard,type beat jackboys 2"""

# Candidates for YouTube's tag field, most searched first; the budget cuts the tail.
TAGS = [
    'don toliver type beat', 'travis scott type beat', 'travis scott x don toliver type beat',
    'don toliver x travis scott type beat', 'type beat', 'free travis scott type beat',
    'free don toliver type beat', 'travis scott don toliver type beat',
    'don toliver type beat 2026', 'travis scott type beat 2026', 'utopia type beat',
    'jackboys type beat', 'mike dean type beat', 'fein type beat', 'dark type beat',
    'melodic type beat', 'trap type beat', 'free type beat', 'travis scott', 'don toliver',
    'type beat 2026', 'blackwire',
]


def bounded_tags(tags):
    result, used, seen = [], 0, set()
    for tag in tags:
        cost = len(tag) + (2 if ' ' in tag else 0) + (1 if result else 0)
        if tag.casefold() not in seen and used + cost <= TAG_BUDGET:
            result.append(tag)
            seen.add(tag.casefold())
            used += cost
    return result


def title(track, template=TITLE, name=None):
    budget = TITLE_LIMIT - len(template.replace('{name}', ''))
    if budget < 1:
        raise ValueError('seo_title_too_long')
    return template.replace('{name}', (name or clean_name(track['title']).upper())[:budget].rstrip())


def variants(track, profile, name=None):
    """Same title every time; only the tag order changes (repeats of the rotation)."""
    tags = bounded_tags(profile['tags'])
    heading = title(track, profile.get('title_template', TITLE), name)
    return [{'title': heading, 'tags': tags[i:] + tags[:i]} for i in range(max(1, len(tags)))]


def music(track):
    """«BPM: 157» / «KEY: Bbm», only what BeatStars has."""
    info = parse_track(track)
    lines = []
    if info['bpm']:
        lines.append('BPM: ' + info['bpm'])
    if info['key']:
        lines.append('KEY: ' + info['key'].replace('♭', 'b').replace('♯', '#'))
    return '\n'.join(lines)


def description(profile, track, option):
    """{url} is left to the caller."""
    value = profile['description']
    technical = music(track)
    if not technical:
        value = re.sub(r'\{music\}\n+', '', value)
    return value.replace('{music}', technical).replace('{title}', option['title'])


def channel_seo():
    """``seo`` block for the channel card (Phase 4)."""
    return {'title_mode': MODE, 'title_template': TITLE, 'description': DESCRIPTION,
            'tags': list(TAGS)}
