"""Frases que rotan y etiquetas fijas en la ficha de SEO de loop kits."""
import json
import random
from datetime import datetime, timezone
from pathlib import Path

import pytest

from core import kit_seo, kit_trends

DOC = Path(__file__).resolve().parent.parent / 'docs' / 'wyresounds.seo.json'
NAMES = ['999', 'MIDNIGHT', 'Lucid Dreams', 'Take Me Back', 'Cold Summer', 'SAUCO', 'Yourself']


def raw():
    return json.loads(DOC.read_text(encoding='utf-8'))['seo']['guitarras']


def run(seo, name, count, seed=1):
    rng, used = random.Random(seed), []
    for _ in range(count):
        title, variant = kit_seo.build_title(seo, name, used, rng, [v['title'] for v in used])
        used.append(variant)
    return used


@pytest.mark.parametrize('seed', range(20))
def test_phrases_rotate_before_repeating(seed):
    seo = kit_seo.validate(raw())
    used = run(seo, 'MIDNIGHT', 8, seed)
    assert {v['phrase'] for v in used[:4]} == set(seo['phrases'])
    assert [v['phrase'] for v in used[4:]] == [v['phrase'] for v in used[:4]]
    assert len({v['title'] for v in used}) == 8


@pytest.mark.parametrize('name', NAMES + ['L' * 30])
def test_limits_and_fixed_tags(name):
    seo = kit_seo.validate(raw())
    for variant in run(seo, name, 12):
        title, phrase = variant['title'], variant['phrase']
        assert title.startswith(f'[FREE] {phrase} - "{name}" | (')
        assert title.index(phrase) + len(phrase) <= kit_seo.PHRASE_WITHIN
        assert len(title) <= kit_seo.TITLE_MAX
        assert {'Guitar', 'Sample Pack'} <= set(variant['tags'])
        assert len(variant['tags']) <= kit_seo.TAGS_PER_TITLE


def test_fixed_tags_change_position():
    used = run(kit_seo.validate(raw()), 'SAUCO', 20)
    assert len({v['tags'].index('Guitar') for v in used}) > 1


def test_name_that_does_not_fit_gives_no_title():
    seo = kit_seo.validate(raw())
    assert kit_seo.build_title(seo, 'L' * 60, [], random.Random(1)) == (None, None)


def test_without_phrases_nothing_changes():
    old = {'phrase': 'Guitar Loop Kit', 'artists': ['Juice WRLD'], 'tags': ['Dark', 'Sad']}
    seo = kit_seo.validate(old)
    assert 'phrases' not in seo and 'fixed_tags' not in seo
    assert kit_seo.to_config(seo) == old
    _title, variant = kit_seo.build_title(seo, 'NOVA', [], random.Random(1))
    assert variant['phrase'] == 'Guitar Loop Kit'


def test_config_round_trip_through_panel_form():
    seo = kit_seo.validate(raw())
    again = kit_seo.validate(kit_seo.form(kit_seo.to_config(seo)))
    assert again == seo
    assert seo['phrase'] == seo['phrases'][0]
    assert not kit_seo.is_blank({'phrases': ['A']})


@pytest.mark.parametrize('change', [
    {'phrases': ['Juice WRLD Loop Kit', 'A Search Phrase That Is Far Too Long Here']},
    {'fixed_tags': ['a', 'b', 'c', 'd', 'e']},
    {'fixed_tags': ['x' * 50, 'y' * 50]},
    {'title_template': '{phrase} "{name}"'},
])
def test_invalid_ficha_is_rejected(change):
    with pytest.raises(kit_seo.KitSeoError):
        kit_seo.validate({**raw(), **change})


def test_trends_leave_a_ficha_with_phrases_untouched():
    now = datetime.now(timezone.utc)
    plain = {'phrase': 'Guitar Loop Kit', 'artists': [], 'tags': ['Dark', 'Sad']}
    keywords = [{'keyword': 'dark guitar loop kit', 'monthly_searches': 9000}]
    report = json.dumps({'version': 1, 'generated_at': now.isoformat(),
                         'genres': {'guitarras': {'keywords': keywords},
                                    'otro': {'keywords': keywords}}})
    cfg = {'seo': {'guitarras': raw(), 'otro': plain}}
    new, _warnings = kit_trends.apply(cfg, dbx=object(), path='/x.json', fetch=lambda: report,
                                      now=now)
    assert new['seo']['guitarras'] == raw()
    assert new['seo']['otro']['phrase'] == 'Dark Guitar Loop Kit'   # control: sí se aplican
