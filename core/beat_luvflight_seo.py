"""luvflight (young nudy x lucki) metadata.

Fixed title ``[FREE] young nudy x lucki type beat – name``; the description follows
``docs/luvflight.investigacion.md`` and ends with the same tags as YouTube's tag field.
BPM and key appear only when BeatStars has them.
"""
from core.beat_blackwire_seo import TITLE_LIMIT, bounded_tags
from core.beat_names import clean_name
from core.beat_title import parse_track

MODE = 'luvflight_v1'
TOKENS = ('{title}', '{music}')
REQUIRED = ()
TITLE = '[FREE] young nudy x lucki type beat – {name}'

# Most relevant first: the 500-character budget cuts the tail.
TAGS = [
    'young nudy type beat', 'lucki type beat', 'young nudy x lucki type beat',
    'lucki x young nudy type beat', 'lucki type beat chill', 'lucki type beat free',
    'young nudy type beat free', 'free lucki type beat', 'free young nudy type beat',
    'young nudy type beat 2026', 'lucki type beat 2026', 'young nudy type beat 2027',
    'pierre bourne type beat', 'dark pluggnb type beat', 'young nudy type beats',
    'lucki type beats', 'nudy type beat', 'type beat', 'free type beat', 'luvflight',
]

# The {url}, {title} and {music} lines are filled per beat.
DESCRIPTION = """💎 purchase: {url}

📌 free for non-profit use only – must credit (prod. matwyre)
📌 for non-exclusive leased beats, the use of Content ID or any similar system is strictly prohibited

{title}
{music}

🌐 website: https://beatstars.com/matwyre
📸 instagram: @matwyreoff
📩 email: contact@matwyre.com
loop email: matwyreloops@gmail.com

#youngnudytypebeat #luckitypebeat #freeyoungnudytypebeat

""" + ', '.join(bounded_tags(TAGS))


def title(track, template=TITLE, name=None):
    budget = TITLE_LIMIT - len(template.replace('{name}', ''))
    if budget < 1:
        raise ValueError('seo_title_too_long')
    return template.replace('{name}', (name or clean_name(track['title']).lower())[:budget].rstrip())


def variants(track, profile, name=None):
    """Same title every time; only the tag order changes (repeats of the rotation)."""
    tags = bounded_tags(profile['tags'])
    heading = title(track, profile.get('title_template', TITLE), name)
    return [{'title': heading, 'tags': tags[i:] + tags[:i]} for i in range(max(1, len(tags)))]


def music(track):
    """«🥁 bpm: 157» / «🎼 key: Bbm», only what BeatStars has."""
    info = parse_track(track)
    lines = []
    if info['bpm']:
        lines.append('🥁 bpm: ' + info['bpm'])
    if info['key']:
        lines.append('🎼 key: ' + info['key'].replace('♭', 'b').replace('♯', '#'))
    return '\n'.join(lines)


def description(profile, track, option):
    """{url} is left to the caller."""
    value = profile['description']
    technical = music(track)
    if not technical:
        value = value.replace('\n{music}', '')
    return value.replace('{music}', technical).replace('{title}', option['title'])


def channel_seo():
    """``seo`` block for the channel card (Phase 3)."""
    return {'title_mode': MODE, 'title_template': TITLE, 'description': DESCRIPTION,
            'tags': list(TAGS)}
