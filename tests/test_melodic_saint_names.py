import json
from datetime import date, timedelta
from pathlib import Path

from core import melodic_saint as ms, melodic_saint_names as names
from core.melodic_saint_tags import MOODS

PROFILE = json.loads((Path(__file__).resolve().parents[1] / 'config/melodic_saint.json').read_text(encoding='utf-8'))


def beat(name, identity=None):
    return {'id': identity or name, 'name': name, 'bpm': 140, 'key': 'B Major'}


def row(day, name, **extra):
    return dict(day=day, beat_id=name, beat_name=name, **extra)


def test_bank_is_large_unique_and_well_formed():
    assert len(names.BANK) >= 200
    assert len({names._key(n) for n in names.BANK}) == len(names.BANK)
    for name in names.BANK:
        assert 2 <= len(name.split()) <= 4, name
        assert all(c == ' ' or ('a' <= c.lower() <= 'z') for c in name), name


def test_every_bank_name_keeps_title_format_and_limit():
    for i, mood in enumerate(MOODS):
        day = (date.fromisoformat(PROFILE['schedule_anchor']) + timedelta(days=i)).isoformat()
        for name in names.BANK:
            title = ms.metadata(beat('Still Here'), PROFILE, None, day, name)['title']
            assert len(title) <= 100, name
            assert title.startswith('[FREE] Juice WRLD x Guitar Type Beat - ' + ms.script_name(name) + f' | {mood} ')


def test_first_publication_keeps_own_name():
    assert names.pick(beat('Still Here'), [], ['Still Here']) is None
    assert names.pick(beat('Porcelain'), [row('2026-12-05', 'Still Here')], ['Porcelain']) is None


def test_repeat_takes_unused_deterministic_name():
    history = [row('2026-12-05', 'Still Here')]  # entrada vieja, sin title_name
    first = names.pick(beat('Still Here'), history, ['Still Here'])
    assert first in names.BANK and first == names.pick(beat('Still Here'), history, ['Still Here'])
    history.append(row('2026-12-06', 'Still Here', title_name=first))
    assert names.pick(beat('Still Here'), history, ['Still Here']) not in (None, first)


def test_repeat_detected_after_file_replaced():
    assert names.pick(beat('Paper Hearts', 'new-hash'), [row('d', 'Paper Hearts')], []) in names.BANK


def test_never_a_beat_name_or_used_name():
    free = names.BANK[-1]
    history = [row('d0', 'Still Here')] + [row(f'd{i}', 'x', title_name=n) for i, n in enumerate(names.BANK[:-2])]
    assert names.pick(beat('Still Here'), history, [names.BANK[-2].upper()]) == free


def test_exhausted_bank_reuses_oldest_instead_of_stopping():
    history = [row('2026-01-01', 'Still Here')] + [
        row((date(2027, 1, 1) + timedelta(days=i)).isoformat(), 'x', title_name=n)
        for i, n in enumerate(names.BANK)]
    assert names.pick(beat('Still Here'), history, ['Still Here']) == names.BANK[0]


def test_description_keeps_original_name_only_on_repeats():
    url = 'https://payhip.com/b/abc'
    assert 'Original beat name' not in ms.metadata(beat('Still Here'), PROFILE, url)['description']
    repeated = ms.metadata(beat('Still Here'), PROFILE, url, None, 'Empty Passenger Seat')
    assert '🎧 Original beat name: Still Here' in repeated['description']
    assert ms.script_name('Empty Passenger Seat') in repeated['title']
    assert repeated['tags'] == ms.metadata(beat('Still Here'), PROFILE, url)['tags']
