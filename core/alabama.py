"""Canal Alabama (@DIRTBOY-i6x): catálogo en Dropbox, rotaciones y textos. Sin red propia."""
import re
from pathlib import PurePosixPath

from core import dropbox_layout, melodic_saint as ms
from core.alabama_names import BANK
from core.ai_contact import CONTACT

BEATS_DIR = '/Music Production Stuff/AI Beats - Pro/Alabama Trap'
BACKGROUNDS_DIR = dropbox_layout.CHANNELS_DIR + '/alabama/fondos'
STATE_PATH = dropbox_layout.DATA + '/alabama.json'
TOKEN_NAME = 'alabama'
HANDLE = '@dirtboy-i6x'
ARTISTS = ('Fox BD', 'Fox BD x YTB Fatt', 'YTB Fatt', 'Fox BD', 'Fox BD x YTB Fatt', 'FattMack')
BASE_TAGS = (
    'fox bd type beat', 'ytb fatt type beat', 'fox bd x ytb fatt type beat',
    'ytb fatt fox bd type beat', 'fox bd', 'ytb fatt beat', 'memphis type beat',
    'moneybagg yo type beat', 'pooh shiesty type beat', 'veeze fox bd type beat', 'sett type beat',
    'hard fox bd type beat', 'free moneybagg yo type beat', 'big30 type beat', 'alabama type beat',
    'free type beat', 'type beat')
_FILE = re.compile(r'_(\d{2,3})bpm(?:_([A-G][#b]?)(Major|Minor))?_prod_[a-z]+\.mp3$', re.I)


def list_beats(dbx, folder):
    """Un beat por carpeta: nombre = carpeta, BPM y tono del archivo (tono solo si figura)."""
    page = dbx.files_list_folder(folder, recursive=True, limit=1000)
    found = {}
    for _ in range(20):
        for item in page.entries:
            name, path = getattr(item, 'name', ''), getattr(item, 'path_display', '')
            size = getattr(item, 'size', 0)
            match = _FILE.search(name)
            if not match or not path or type(size) is not int or not 0 < size <= 80 * 1024 ** 2:
                continue
            title = PurePosixPath(path).parent.name
            bpm, note, mode = match.groups()
            found[title.casefold()] = {
                'id': item.content_hash, 'name': title, 'bpm': int(bpm), 'path': path,
                'key': f'{note[0].upper()}{note[1:]} {mode.capitalize()}' if note else None,
                'rev': item.rev, 'size': size}
        if not page.has_more:
            return [found[k] for k in sorted(found)]
        page = dbx.files_list_folder_continue(page.cursor)
    raise RuntimeError('catalog pagination limit')


def with_links(beats, products):
    """Solo se publica un beat con su ficha de Payhip cargada en la configuración."""
    links = {k.casefold(): v for k, v in products.items()}
    return [dict(b, url=f'https://payhip.com/b/{links[b["name"].casefold()]}')
            for b in beats if b['name'].casefold() in links]


def artist_for(count, catalog_size):
    """Rueda de artistas; en cada vuelta del catálogo se corre un lugar."""
    return ARTISTS[(count + count // catalog_size) % len(ARTISTS)]


def pick_name(history):
    used = {}
    for index, row in enumerate(history):
        used[row['title_name']] = index
    for name in BANK:
        if name not in used:
            return name
    return min(BANK, key=used.__getitem__)


def plan(beats, backgrounds, history, day):
    return {'day': day,
            'beat': ms.select(beats, history, 'beat_id', salt='alabama', rest=len(beats) // 2),
            'background': ms.select(backgrounds, history, 'background_id', salt='alabama-bg'),
            'artist': artist_for(len(history), len(beats)),
            'title_name': pick_name(history)}


def record(job):
    return {'day': job['day'], 'beat_id': job['beat']['id'], 'beat_name': job['beat']['name'],
            'background_id': job['background']['id'], 'title_name': job['title_name'],
            'artist': job['artist']}


def metadata(job):
    beat, artist = job['beat'], job['artist']
    title = f'[FREE] {artist} Type Beat - "{job["title_name"]}"'
    facts = f'BPM: {beat["bpm"]}' + (f' | Key: {beat["key"]}' if beat['key'] else '')
    tags = list(BASE_TAGS)
    if artist == 'FattMack':
        tags = ['fattmack type beat', 'fattmack'] + [t for t in tags if t not in (
            'free moneybagg yo type beat', 'veeze fox bd type beat')]
    hashtags = [f'#{a.replace(" ", "").lower()}typebeat' for a in artist.split(' x ')]
    hashtags.append('#memphistypebeat')
    description = (
        f'Buy / Free demo download: {beat["url"]}\n\n'
        # Mismos términos que la ficha de Payhip: la demo gratis no permite publicar.
        'Free demo is for private evaluation only. '
        'A license is required for release or commercial use.\n'
        f'{facts}\nBeat: {beat["name"]} (prod. Melodic Saint)\n\n'
        f'{CONTACT}\n\n{" ".join(hashtags)}')
    return {'title': title, 'description': description, 'tags': tags}
