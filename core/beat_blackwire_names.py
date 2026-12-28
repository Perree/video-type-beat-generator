"""Name bank (BLACKWIRE, luvflight, Seen 3AM, poppyvibes, MurrayBeats, AfroWyre, wavybeatz, RaveWave, matwyresoul, lovesickk, Kiezah, emotional-house, mattwyyre, IslaBeats, WyreLatinBeatz, ey mat, guitar-trap, mat produced this one): a repeated beat goes out under a new name.

A beat the channel never uploaded keeps its BeatStars name. A repeat takes the first name of
the channel's bank (``docs/blackwire.nombres.txt`` by default) that no job of the channel used; once the bank is spent, the least
recently used one. The chosen name lives in ``job['beat_name']``, so retries keep it.
"""
import re
from pathlib import Path

from core.beat_names import clean_name
from core.beat_rotation import previous_publication, publication_time

DOCS = Path(__file__).resolve().parent.parent / 'docs'
BANK = DOCS / 'blackwire.nombres.txt'
# luvflight writes its names in lowercase, not in capitals.
LUVFLIGHT = {'path': DOCS / 'luvflight.nombres.txt', 'case': str.lower}
SEEN3AM = {'path': DOCS / 'seen3am.nombres.txt', 'case': str.lower}
POPPYVIBES = {'path': DOCS / 'poppyvibes.nombres.txt', 'case': str.lower}
# MurrayBeats keeps a first upload's name as BeatStars writes it.
MURRAY = {'path': DOCS / 'murraybeats.nombres.txt', 'case': str}
AFROWYRE = {'path': DOCS / 'afrowyre.nombres.txt', 'case': str}
SAD_MELODIC = {'path': DOCS / 'sad-melodic.nombres.txt', 'case': str}
RAVEWAVE = {'path': DOCS / 'ravewavebeatz.nombres.txt', 'case': str}
MATWYRESOUL = {'path': DOCS / 'matwyresoul.nombres.txt', 'case': str}
LOVESICKK = {'path': DOCS / 'lovesickk.nombres.txt', 'case': str}
KIEZAH = {'path': DOCS / 'kiezah.nombres.txt', 'case': str}
MATTWYYRE = {'path': DOCS / 'mattwyyre.nombres.txt', 'case': str}
ISLABEATZ = {'path': DOCS / 'islabeatz.nombres.txt', 'case': str}
EMOTIONAL_HOUSE = {'path': DOCS / 'emotional-house.nombres.txt', 'case': str}
WYRELATIN = {'path': DOCS / 'wyrelatinbeatz.nombres.txt', 'case': str.upper}
EY_MAT = {'path': DOCS / 'ey-mat.nombres.txt', 'case': str}
GUITAR_TRAP = {'path': DOCS / 'guitar-trap.nombres.txt', 'case': str}
MAT_PRODUCED = {'path': DOCS / 'mat-produced-this-one.nombres.txt', 'case': str}
# Juice WRLD channels: every upload takes a bank name; each one owns half of the bank.
JUICE = {'path': DOCS / 'juicewrld.nombres.txt', 'case': str, 'always': True,
         'parts': {'kissxcurse': 0, 'vltnights': 1}}
EXHAUSTED = 'name_bank_exhausted'
_QUOTED = re.compile(r'“(.+)”')


def load_bank(path=BANK, case=str.upper):
    lines = Path(path).read_text(encoding='utf-8-sig').splitlines()
    # Banks may carry extra columns after '|' (chat bubble lines).
    names = list(dict.fromkeys(case(line.split('|')[0].strip()) for line in lines if line.strip()))
    if not names:
        raise ValueError('name_bank_missing')
    return names


def _name_of(job):
    """Name a job carries: the frozen one, or the one quoted in its saved title."""
    if job.get('beat_name'):
        return job['beat_name']
    title = ((job.get('seo_snapshot') or {}).get('selected') or {}).get('title', '')
    found = _QUOTED.search(title)
    return found.group(1) if found else None


def choose(state, job, track, bank=None, *, path=BANK, case=str.upper, always=False, parts=None):
    """``(name, bank_exhausted)`` for a job that has no name yet."""
    # ``always``: the BeatStars name is never used, not even the first time.
    original = '' if always else case(clean_name(track['title']))
    if not always and previous_publication(state, job) is None:
        return original, False
    bank = load_bank(path, case) if bank is None else bank
    if parts and job['channel'] in parts:
        bank = bank[parts[job['channel']]::len(parts)]
    last_use = {}
    for row in state['jobs'].values():
        # A cancelled job never published its name (lost uploads are cancelled too).
        if row['id'] == job['id'] or row['channel'] != job['channel'] or row['status'] == 'cancelled':
            continue
        name = _name_of(row)
        if name:
            key = name.upper()
            last_use[key] = max(publication_time(row), last_use.get(key, publication_time(row)))
    free = [name for name in bank if name.upper() not in last_use and name.upper() != original.upper()]
    if free:
        return free[0], False
    return min(bank, key=lambda name: last_use[name.upper()]), True
