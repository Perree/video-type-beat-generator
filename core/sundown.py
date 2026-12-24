"""Canal Sundown Silk (Afro x R&B): orden de beats, títulos, registro y textos. Sin red propia."""
from core import alabama, dropbox_layout, melodic_saint as ms

BEATS_DIR = '/Music Production Stuff/AI Beats - Pro/Afrowyre/Subidos a Payhip'
BACKGROUNDS_DIR = dropbox_layout.CHANNELS_DIR + '/afro-rnb/fondos'
STATE_PATH = dropbox_layout.DATA + '/sundownsilk.json'
TOKEN_NAME = 'sundownsilk'
HANDLE = '@sundownsilk'
ARTISTS = ('Rema', 'Odeal', 'Tems', 'Tyla', 'Omah Lay', 'Wizkid')
DANCEHALL_BEATS = ('Warm Shadows', 'Slow Motion')
# Los 30 aprobados, en orden: (nombre del título, artista, lleva Dancehall).
# La posición n usa el beat n % 12 de ``products``.
PLAN = (
    ('Warm Shadows', 'Rema', True), ('Golden Coast', 'Odeal', False),
    ('Satin Balcony', 'Tems', False), ('Slow Motion', 'Tyla', True),
    ('After the Sunset', 'Omah Lay', False), ('Lagos Breeze', 'Wizkid', False),
    ('Mango Season', 'Rema', False), ('Cocoa Nights', 'Odeal', False),
    ('Velvet Courtyard', 'Tems', False), ('Amber Horizon', 'Tyla', False),
    ('Candlelight Transit', 'Omah Lay', False), ('Palm Shade', 'Wizkid', False),
    ('Low Tide', 'Tems', False), ('Sun Kissed', 'Rema', False),
    ('Silk & Smoke', 'Odeal', False), ('Sway', 'Omah Lay', True),
    ('Last Light', 'Tyla', False), ('Island Air', 'Rema', False),
    ('Nectar', 'Tyla', False), ('Brown Sugar Hours', 'Wizkid', False),
    ('Secret Garden', 'Odeal', False), ('Honey Sky', 'Tems', False),
    ('Late Ride', 'Rema', False), ('Cool Breeze', 'Omah Lay', False),
    ('After Hours', 'Odeal', True), ('Coastline', 'Tyla', False),
    ('Rooftop', 'Wizkid', False), ('Take Your Time', 'Rema', True),
    ('Stay a While', 'Tems', False), ('Palm Wine', 'Odeal', False),
)
RESERVE = (
    'Ocean Drive', 'Mirage', 'Peach Skies', 'Soft Landing', 'Moonlit', 'Tangerine',
    'Paradise Hill', 'Velvet Rain', 'Sea Salt', 'Slow Sunday', 'Midnight Mango', 'Golden Hour',
    'Riviera', 'Cinnamon', 'Faraway', 'Lantern', 'Hibiscus', 'Driftwood', 'Amber Room', 'Bloom')


def catalog(dbx, profile):
    """Los beats con ficha, en el orden fijo de ``products``. Si falta uno, frena."""
    beats = alabama.with_links(alabama.list_beats(dbx, profile['beats_path']), profile['products'])
    found = {b['name'].casefold(): b for b in beats}
    missing = [n for n in profile['products'] if n.casefold() not in found]
    if missing:  # correr el orden cambiaría qué título le toca a cada beat
        raise RuntimeError('missing Sundown Silk beats: ' + ', '.join(missing))
    return [found[n.casefold()] for n in profile['products']]


def check_links(profile):
    """En vivo, cada link de Payhip tiene que estar verificado como público (sin sesión).

    Payhip responde 403 a los scripts, así que la verificación se hace en un navegador y se
    anota en ``verified_public`` de la configuración.
    """
    missing = [n for n in profile['products'] if n not in profile.get('verified_public', ())]
    if missing:
        raise RuntimeError('Payhip link not verified as public: ' + ', '.join(missing))


def pick_name(history):
    used = {}
    for index, row in enumerate(history):
        used[row['title_name']] = index
    return next((n for n in RESERVE if n not in used), None) or min(
        RESERVE, key=lambda n: used.get(n, -1))


def plan(beats, backgrounds, history, day):
    """``beats`` viene de ``catalog``: la posición en la rueda es la cantidad de publicaciones."""
    position = len(history)
    beat = beats[position % len(beats)]
    if position < len(PLAN):
        name, artist, dancehall = PLAN[position]
    else:
        name = pick_name(history)
        artist = ARTISTS[(position + position // len(beats)) % len(ARTISTS)]
        dancehall = beat['name'] in DANCEHALL_BEATS
    return {'day': day, 'beat': beat, 'title_name': name, 'artist': artist,
            'dancehall': dancehall,
            'background': ms.select(backgrounds, history, 'background_id', salt='sundown-bg')}


def record(job):
    return {'day': job['day'], 'beat_id': job['beat']['id'], 'beat_name': job['beat']['name'],
            'background_id': job['background']['id'], 'title_name': job['title_name'],
            'artist': job['artist']}


def tags(artist, dancehall):
    found = ['afro rnb type beat', 'rnb afro type beat', 'afro type beat', 'afrobeat type beat',
             f'{artist.lower()} type beat']
    if dancehall:
        found += ['dancehall type beat', 'r&b dancehall type beat', 'dancehall rnb type beat']
    return found + ['afroswing type beat', 'smooth rnb type beat', 'afrobeat instrumental',
                    'free afrobeat']


def metadata(job):
    beat, artist, name = job['beat'], job['artist'], job['title_name']
    style = 'Afro RnB x Dancehall' if job['dancehall'] else 'Afro RnB'
    title = f'[FREE] {artist} x {style} Type Beat - "{name}"'
    if len(title) > 100:
        raise ValueError('beat title exceeds YouTube limit')
    words = tags(artist, job['dancehall'])
    facts = f'{beat["bpm"]} BPM'
    if beat['key']:
        note, mode = beat['key'].split(' ')
        facts += f' | {note} {mode.lower()}'
    blocks = [f'💰 Buy this beat: {beat["url"]}\n⬇️ Free Demo Download: {beat["url"]}', facts]
    if job.get('chapters'):
        blocks.append('\n'.join(job['chapters']))
    if name != beat['name']:
        blocks.append(f'Original beat name: {beat["name"]}')
    sound = 'Afro R&B x Dancehall' if job['dancehall'] else 'Afro R&B'
    blocks += [
        f'"{name}" (prod. Sundown Silk): a warm {sound} instrumental with a relaxed pocket, '
        'made for smooth melodies and late-night lyrics.',
        '⚠️ FREE FOR NON-PROFIT USE ONLY. Credit (prod. Sundown Silk) in your title. '
        'A license is required to release it for profit.',
        f'Tags (ignore): {", ".join(words)}',
        '#afrornb #afrobeats #typebeat']
    return {'title': title, 'description': '\n\n'.join(blocks), 'tags': words}
