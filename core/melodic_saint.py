"""Melodic Saint: dynamic Dropbox catalog, filename metadata and independent rotations."""
import hashlib
import re
from pathlib import PurePosixPath
from urllib.parse import urlsplit

from core import dropbox_layout, melodic_saint_promos, melodic_saint_tags
from core.ai_contact import CONTACT

BEATS_DIR = '/Music Production Stuff/AI Beats - Pro'
BACKGROUNDS_DIR = dropbox_layout.CHANNELS_DIR + '/melodic-saint/fondos'
STATE_PATH = dropbox_layout.DATA + '/melodic-saint.json'
PAYHIP_LINKS_PATH = '/Music Production Stuff/AI Beats - Testing/payhip_links.json'  # lo escribe BeatOps
TOKEN_NAME = 'melodic-saint'
SOUNDS = ('Unanswered Call', 'Last Attempt', 'No Reply', 'Busy Line',
          'Lost Connection', 'Last Voicemail', 'Midnight Call', 'Hung Up',
          'Old Telephone', 'Unsent Message')
PHRASES = (
    "i still wait for your message.", "you promised you'd stay.", "maybe in another life.",
    "i wish we could rewind.", "we became strangers again.", "even together, we felt alone.",
    "i'm starting to forget your voice.", "i knew you wouldn't come back.", "nobody felt like you.",
    "you said forever.", "i still check my phone for you.", "i wasn't ready to let you go.",
    "we were so close to forever.", "i miss who we used to be.", "some nights still feel like you.",
    "your silence said everything.", "we left too much unsaid.", "i kept the memories anyway.",
    "you felt like home once.", "i wish i could call you.", "the hardest part was letting go.",
    "i still remember that night.", "we almost got it right.", "you never knew how much i cared.",
    "i miss the way we laughed.", "i loved you in silence.", "some goodbyes never end.",
    "we ran out of time.", "i thought you'd be different.", "i hope you remember me.")
_FILENAME = re.compile(r'^(.+)_(\d{2,3})bpm_([A-G][#b]?)(Major|Minor)_prod_melodicsaint\.mp3$', re.I)


def parse_filename(name):
    match = _FILENAME.fullmatch(name)
    if not match:
        raise ValueError('invalid Melodic Saint filename')
    title, bpm, note, mode = match.groups()
    if not title.strip() or not 30 <= int(bpm) <= 300 or any(ord(c) < 32 for c in title):
        raise ValueError('invalid beat metadata')
    name = title.strip().replace('-', ' ')  # «Halfway-Home» → «Halfway Home»
    if ' ' not in name:  # «FallingApart» → «Falling Apart»
        name = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', name)
    return {'name': name, 'bpm': int(bpm),
            'key': note[0].upper() + note[1:] + ' ' + mode.capitalize()}


def list_catalog(dbx, folder, *, beats=False):
    """Paginated; beats may sit in nested folders (stems skipped). Keep names and revision."""
    page = dbx.files_list_folder(folder, recursive=beats, limit=1000)
    result = []
    for _ in range(20):
        for item in page.entries:
            name, path = getattr(item, 'name', ''), getattr(item, 'path_lower', '')
            size = getattr(item, 'size', 0)
            if not path or not name or type(size) is not int or not 0 < size <= (80 if beats else 20)*1024**2:
                continue
            root, parent = PurePosixPath(folder.lower()), PurePosixPath(path).parent
            if parent != root and (not beats or root not in parent.parents
                                   or any('stems' in part for part in parent.relative_to(root).parts)):
                continue
            try:
                meta = parse_filename(name) if beats else {}
            except ValueError:
                continue
            if not beats and PurePosixPath(name).suffix.lower() not in {'.jpg', '.jpeg', '.jfif', '.png', '.webp'}:
                continue
            # Identical bytes under another name remain the same rotation resource.
            identity = getattr(item, 'content_hash', None) or getattr(item, 'id', None) or path
            result.append(dict(meta, id=identity, path=path, name_file=name, rev=item.rev, size=size))
        if not page.has_more:
            unique = {}
            for row in sorted(result, key=lambda x: x['path']):
                unique.setdefault(row['id'], row)
            return list(unique.values())
        page = dbx.files_list_folder_continue(page.cursor)
    raise RuntimeError('catalog pagination limit')


def empty_state():
    return {'version': 1, 'published': [], 'pending': None}


def select(resources, history, key, *, salt='', rest=0):
    """Never-used resources first, then fresh shuffled cycles; include additions dynamically."""
    if not resources:
        raise ValueError(f'empty catalog: {key}')
    active = {row['id'] for row in resources}
    ever, cycle = set(), set()
    for entry in history:
        value = entry[key]
        if value not in active: continue
        ever.add(value)
        cycle.add(value)
        if cycle == active: cycle.clear()
    pool = [row for row in resources if row['id'] not in ever]
    if not pool: pool = [row for row in resources if row['id'] not in cycle]
    recent = {entry[key] for entry in history[-rest:]} if rest else set()
    pool = [row for row in pool if row['id'] not in recent] or pool
    last = history[-1][key] if history else None
    if len(pool) > 1: pool = [row for row in pool if row['id'] != last]
    return min(pool, key=lambda row: hashlib.sha256(
        f'{salt}:{len(history)}:{row["id"]}'.encode()).hexdigest())


def plan(beats, backgrounds, history, day):
    # Un beat descansa medio catálogo, también al empezar una vuelta nueva.
    return {'day': day, 'beat': select(beats, history, 'beat_id', salt='beats', rest=len(beats)//2),
            'background': select(backgrounds, history, 'background_id', salt='backgrounds'),
            'phrase': select([{'id': str(i), 'text': p} for i,p in enumerate(PHRASES)],
                             history, 'phrase_id', salt='phrases'),
            'sound': select([{'id': str(i), 'name': s} for i,s in enumerate(SOUNDS)],
                            history, 'sound_id', salt='sounds')}


def record(job):
    return {'day': job['day'], 'beat_id': job['beat']['id'], 'background_id': job['background']['id'],
            'phrase_id': job['phrase']['id'], 'sound_id': job['sound']['id'],
            'beat_name': job['beat']['name'], 'bpm': job['beat']['bpm'], 'key': job['beat']['key']}


def script_name(name):
    """Mathematical bold script letters, as in the provided title examples."""
    return ''.join(chr(0x1D4D0 + ord(c)-ord('A')) if 'A' <= c <= 'Z' else
                   chr(0x1D4EA + ord(c)-ord('a')) if 'a' <= c <= 'z' else c for c in name)


def payhip_links(data):
    """Validate a versioned exact-filename map; reject links reused for different beats."""
    if data is None: return {}
    if not isinstance(data, dict) or data.get('version') != 1 or not isinstance(data.get('links'), dict):
        raise ValueError('invalid payhip_links.json')
    result = {}; urls = set()
    for filename, url in data['links'].items():
        parse_filename(filename)
        if not isinstance(url, str) or any(c.isspace() for c in url): raise ValueError('invalid Payhip URL')
        parsed = urlsplit(url)
        if (parsed.scheme != 'https' or parsed.netloc.lower() not in ('payhip.com','www.payhip.com')
                or not re.fullmatch(r'/b/[A-Za-z0-9_-]+/?',parsed.path) or parsed.fragment):
            raise ValueError('invalid Payhip product URL')
        identity = parsed.path.rstrip('/')
        key = filename.casefold()
        if key in result or identity in urls: raise ValueError('duplicate Payhip product mapping')
        urls.add(identity); result[key] = url
    return result


def metadata(beat, profile, purchase_url=None, day=None, title_name=None):
    name = beat['name'].replace('<', '').replace('>', '')
    prefix = '[FREE] Juice WRLD x Guitar Type Beat - '
    styled = script_name(title_name or name)
    mood = melodic_saint_tags.mood(day, profile.get('schedule_anchor', '1970-01-01'))
    suffixes = (f' | {mood} Melodic Trap Beat | Chill Rap Type Beat',
                f' | {mood} Melodic Trap Beat | Chill Rap Beat',
                f' | {mood} Melodic Trap | Chill Rap Beat',
                f' | {mood} Melodic Trap Beat', ' | Emotional Guitar Beat', '')
    title = next((prefix+styled+s for s in suffixes if len(prefix+styled+s)<=100), None)
    if title is None: raise ValueError('beat title exceeds YouTube limit')
    buy = (f'💰 Purchase This Beat: {purchase_url}\n⬇️ Free Demo Download: {purchase_url}'
           if purchase_url else 'Purchase link: pending (private preview only)')
    if title_name:  # repetición: el comprador busca la ficha por el nombre original
        buy += f'\n🎧 Original beat name: {name}'
    promo = melodic_saint_promos.pick(profile, day) if purchase_url else None
    if promo:
        buy += f'\n\n{promo}'
    buy += f'\n\n{CONTACT}'
    tags, hashtags = melodic_saint_tags.pick(day, profile.get('schedule_anchor', '1970-01-01'))
    description = profile['description_template'].format(
        name=name, bpm=beat['bpm'], key=beat['key'], purchase_line=buy,
        tags_line=', '.join(tags), hashtags=' '.join(hashtags))
    return {'title': title, 'description': description, 'tags': tags}
