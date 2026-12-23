import json
from datetime import date, timedelta
from pathlib import Path

from core import melodic_saint as ms, melodic_saint_promos as promos

PROFILE = json.loads((Path(__file__).resolve().parents[1] / 'config/melodic_saint.json').read_text(encoding='utf-8'))
BEAT = {'id': 'x', 'name': 'Still Here', 'bpm': 140, 'key': 'B Major'}
URL = 'https://payhip.com/b/abc'


def day(n):
    return (date.fromisoformat(PROFILE['promos']['start']) + timedelta(days=n)).isoformat()


def test_cycle_alternates_promo_and_nothing():
    texts = PROFILE['promos']['texts']
    expected = [texts['bogo'], None, texts['half'], None, texts['coupon'], None]
    assert [promos.pick(PROFILE, day(n)) for n in range(12)] == expected * 2


def test_nothing_before_start_or_without_config():
    assert promos.pick(PROFILE, day(-1)) is None
    assert promos.pick({}, day(0)) is None


def test_description_carries_promo_only_with_purchase_link():
    promo = PROFILE['promos']['texts']['bogo']
    with_link = ms.metadata(BEAT, PROFILE, URL, day(0))['description']
    assert promo in with_link and len(with_link) <= 5000 and '<' not in with_link
    assert promo not in ms.metadata(BEAT, PROFILE, None, day(0))['description']
    assert promo not in ms.metadata(BEAT, PROFILE, URL, day(1))['description']
