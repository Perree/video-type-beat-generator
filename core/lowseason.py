"""Canal lowseason (variante B Afro x R&B): orden, títulos, loops y textos. Sin red propia."""
from core import dropbox_layout, melodic_saint as ms, sundown

BACKGROUNDS_DIR = dropbox_layout.CHANNELS_DIR + '/afro-rnb-b/loops'
STATE_PATH = dropbox_layout.DATA + '/lowseason.json'
TOKEN_NAME = 'lowseason'
HANDLE = '@lowseason-e3o'
ARTISTS = ('Rema', 'Tyla', 'Omah Lay', 'Wizkid', 'Tems', 'Odeal')
# Nombres para las repeticiones (distintos de los de Sundown Silk). Sin aprobar todavía.
RESERVE = (
    'Shoreline', 'Coconut Rum', 'High Tide', 'Sunburn', 'Dune', 'Lemonade', 'Passion Fruit',
    'Night Swim', 'Sandbar', 'Bonfire', 'Guava', 'Heatwave', 'Blue Lagoon', 'Seashell',
    'Sundress', 'Boardwalk', 'Papaya', 'Low Sun', 'Waistline', 'Island Time', 'Pineapple',
    'After Party', 'Warm Sand', 'Sail Away')
TAGS = (
    'r&b dancehall type beat', 'dancehall type beat', 'afroswing type beat',
    'dancehall rnb type beat', 'afro r&b type beat', 'afro dancehall type beat',
    'afrobeat type beat', 'dancehall instrumental', 'afroswing instrumental',
    'free dancehall type beat')


def list_loops(dbx, profile):
    page = dbx.files_list_folder(profile['backgrounds_path'], limit=1000)
    found = [{'id': i.content_hash, 'path': i.path_lower, 'name_file': i.name, 'rev': i.rev,
              'size': i.size}
             for i in page.entries
             if getattr(i, 'name', '').lower().endswith('.mp4') and getattr(i, 'size', 0) > 0]
    return sorted(found, key=lambda row: row['name_file'])


def plan(profile, beats, loops, history, day):
    """``beats`` viene en el orden de ``products``; se empieza por ``start_at``."""
    count = len(history)
    position = count + profile['start_at'] - 1
    beat = beats[position % len(beats)]
    if all(row['beat_name'] != beat['name'] for row in history):
        name = beat['name']
    else:
        used = {row['title_name']: i for i, row in enumerate(history)}
        name = next((n for n in RESERVE if n not in used), None) or min(
            RESERVE, key=lambda n: used.get(n, -1))
    # Primera vuelta: el artista aprobado para cada puesto; después se corre un lugar.
    artist = ARTISTS[(position + count // len(beats)) % len(ARTISTS)]
    return {'day': day, 'beat': beat, 'title_name': name, 'artist': artist,
            'background': ms.select(loops, history, 'background_id', salt='lowseason-loop')}


def metadata(job):
    beat, name = job['beat'], job['title_name']
    title = (f'(FREE) Afro R&B x {job["artist"]} x Dancehall Type Beat - {name} '
             '| Free Afrobeat Type Beat')
    if len(title) > 100:
        raise ValueError('beat title exceeds YouTube limit')
    facts = f'{beat["bpm"]} BPM'
    if beat['key']:
        note, mode = beat['key'].split(' ')
        facts += f' | {note} {mode.lower()}'
    blocks = [f'💰 Buy this beat: {beat["url"]}\n⬇️ Free Demo Download: {beat["url"]}', facts]
    if job.get('chapters'):
        blocks.append('\n'.join(job['chapters']))
    if name != beat['name']:
        blocks.append(f'Original beat name: {beat["name"]}')
    blocks += [
        f'"{name}" (prod. lowseason): a warm Afro R&B x Dancehall instrumental with a relaxed '
        'pocket, made for smooth melodies and late-night lyrics.',
        '⚠️ FREE FOR NON-PROFIT USE ONLY. Credit (prod. lowseason) in your title. '
        'A license is required to release it for profit.',
        f'Tags (ignore): {", ".join(TAGS)}',
        '#dancehall #afroswing #typebeat']
    return {'title': title, 'description': '\n\n'.join(blocks), 'tags': list(TAGS)}


record = sundown.record
