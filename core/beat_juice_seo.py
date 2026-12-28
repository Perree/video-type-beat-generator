"""kissxcurse / vltnights (Juice WRLD x melodic) metadata.

The title never uses the BeatStars name: every upload takes one from the bank
(``docs/juicewrld.nombres.txt``, see `beat_blackwire_names`), so the on-screen chat bubble
and the title always tell the same thing.
"""
import hashlib

from core.beat_blackwire_names import JUICE, load_bank

MODE = 'juice_v1'
TOKENS = ('{detail}', '{title}')
REQUIRED = ()
TITLE = '(FREE) Juice WRLD x Melodic Type Beat - "{name}" | {detail} Trap Beat'
DETAILS = ('Sad Love', 'Emotional', 'Heartbreak', 'Lonely Love')
TITLE_LIMIT = 100
TAG_BUDGET = 480

TAGS = [
    'juice wrld type beat', 'free juice wrld type beat', 'juice wrld type beat free',
    'juice wrld type beat 2026', 'juice wrld melodic type beat', 'juice wrld type beat love',
    'juice wrld type beats', 'free juice wrld beat', 'melodic type beat',
    'free melodic type beat', 'melodic trap type beat', 'melodic rap type beat',
    'love type beat', 'love trap type beat', 'emotional type beat',
    'emotional trap type beat', 'type beat', 'free type beat', 'type beat 2026',
]

DESCRIPTION = """{title}

Buy this beat (untagged): {url}
Beat Store: https://www.beatstars.com/matwyre

{music_info}

FREE FOR NON-PROFIT USE ONLY. Credit (prod. matwyre) in your title and description.
Credit any co-producers listed in the original beat too.
Purchase a license for Spotify, Apple Music and other commercial releases: {url}
Do not register this instrumental or a song using it with Content ID.

📸 instagram: @matwyreoff
📩 email: contact@matwyre.com

#juicewrldtypebeat #melodictypebeat #lovetypebeat"""


def _name(track, name):
    if name:
        return name
    # Previews without a job: any bank name, never the BeatStars one.
    bank = load_bank(JUICE['path'], JUICE['case'])
    return bank[int(hashlib.sha256(track['id'].encode()).hexdigest(), 16) % len(bank)]


def title(track, template=TITLE, name=None):
    name = _name(track, name)
    start = int(hashlib.sha256(name.encode()).hexdigest(), 16) % len(DETAILS)
    for offset in range(len(DETAILS)):
        value = (template.replace('{name}', name)
                 .replace('{detail}', DETAILS[(start + offset) % len(DETAILS)]))
        if len(value) <= TITLE_LIMIT:
            return value
    raise ValueError('seo_title_too_long')


def variants(track, profile, name=None):
    """Same title for a name; only the tag order changes."""
    tags = []
    for tag in profile['tags']:
        if len(','.join(tags + [tag])) <= TAG_BUDGET:
            tags.append(tag)
    heading = title(track, profile.get('title_template', TITLE), name)
    return [{'title': heading, 'tags': tags[i:] + tags[:i]} for i in range(max(1, len(tags)))]


def description(profile, track, option):
    """{url} and {music_info} are filled by the caller."""
    value = profile['description'].replace('{title}', option['title'])
    people = track.get('collaborators')
    if people:
        value = value.replace('\n\nFREE FOR', '\n\nProd. MatWyre x ' + ' x '.join(people) + '\n\nFREE FOR', 1)
    return value
