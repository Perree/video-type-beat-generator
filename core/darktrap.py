"""Canal Dark Saint Beats: rutas, orden fijo de beats, registro y textos. Sin red propia."""
from core import alabama, dropbox_layout, melodic_saint as ms
from core.darktrap_names import BANK, DARK_FIRST

BEATS_DIR = '/Music Production Stuff/AI Beats - Pro/Dark Beats/Subidos a Payhip'
BACKGROUNDS_DIR = dropbox_layout.CHANNELS_DIR + '/darktrap/fondos'
STATE_PATH = dropbox_layout.DATA + '/darktrap.json'
TOKEN_NAME = 'darktrap'
STORE_URL = 'https://payhip.com/MelodicSaint'
TAGS = (
    'dark trap type beat', 'trap type beat', 'type beat trap', 'dark type beat', 'hard type beat',
    'freestyle type beat', 'free trap beat', 'hard trap beat', 'dark trap beat',
    'free hard type beat', 'trap beat', 'dark trap instrumental', 'hard freestyle beat',
    'free type beat', 'hard trap type beat', 'dark beat', 'melodic saint')


class Finished(RuntimeError):
    """Se llegó al corte de publicaciones: no se sube más hasta que el usuario decida."""


def catalog(dbx, profile):
    """Los beats con ficha, en el orden fijo de ``products``. Si falta uno, frena."""
    beats = alabama.with_links(alabama.list_beats(dbx, profile['beats_path']), profile['products'])
    found = {b['name'].casefold(): b for b in beats}
    missing = [n for n in profile['products'] if n.casefold() not in found]
    if missing:  # correr el orden acortaría los 24 días de descanso
        raise RuntimeError('missing Dark Trap beats: ' + ', '.join(missing))
    return [found[n.casefold()] for n in profile['products']]


def pick_name(beat, history):
    """Nombre real la primera vez que sale el beat; después, una palabra sin usar del banco."""
    if all(row['beat_name'].casefold() != beat['name'].casefold() for row in history):
        return beat['name'].upper()
    used = {}
    for index, row in enumerate(history):
        used[row['title_name']] = index
    return next((n for n in BANK if n not in used), None) or min(BANK, key=used.__getitem__)


def plan(beats, backgrounds, history, day, limit=16):
    """``beats`` viene de ``catalog``: la posición en la rueda es la cantidad de publicaciones."""
    if len(history) >= limit:
        raise Finished(f'Dark Saint Beats: {limit} publicaciones hechas')
    beat = beats[len(history) % len(beats)]
    return {'day': day, 'beat': beat,
            'background': ms.select(backgrounds, history, 'background_id', salt='darktrap-bg'),
            'title_name': pick_name(beat, history)}


def record(job):
    return {'day': job['day'], 'beat_id': job['beat']['id'], 'beat_name': job['beat']['name'],
            'background_id': job['background']['id'], 'title_name': job['title_name']}


def label(beat):
    """Etiqueta del video (no de la miniatura): «78 BPM · D MINOR»."""
    if not beat['key']:
        return f'{beat["bpm"]} BPM'
    note, mode = beat['key'].split(' ', 1)
    return f'{beat["bpm"]} BPM · {note} {mode.upper()}'  # el bemol queda «Eb», no «EB»


def title(name):
    quoted = f'"{name}"'
    dark = f'[FREE] DARK TRAP TYPE BEAT - {quoted} | HARD FREESTYLE BEAT | TRAP TYPE BEAT'
    trap = (f'[FREE] TRAP TYPE BEAT - {quoted} | FREESTYLE BEAT | HARD TYPE BEAT'
            ' | DARK TRAP TYPE BEAT')
    text = dark if name in DARK_FIRST or len(trap) > 100 else trap
    if len(text) > 100:
        raise ValueError('beat title exceeds YouTube limit')
    return text


def metadata(job):
    beat = job['beat']
    facts = f'BPM: {beat["bpm"]}' + (f' | Key: {beat["key"]}' if beat['key'] else '')
    description = (
        f'Buy / Free demo download: {beat["url"]}\n\n'
        'Free demo is for private evaluation only. '
        'A license is required for release or commercial use.\n\n'
        f'{facts}\nBeat: {beat["name"]} (prod. Melodic Saint)\nMore beats: {STORE_URL}\n\n'
        'Dark trap type beat / hard freestyle beat.\n\n'
        '#darktraptypebeat #traptypebeat #hardtypebeat')
    return {'title': title(job['title_name']), 'description': description, 'tags': list(TAGS)}
