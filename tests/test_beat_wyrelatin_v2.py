import json
import unittest
from pathlib import Path

from core.beat_seo import build_snapshot, validate_snapshot
from core.beat_seo_store import NAME_BANKS

ROOT = Path(__file__).resolve().parents[1]
NOW = '2027-01-10T12:00:00-03:00'
TRACK = {'id': 'TK123', 'title': 'Luna | Feid x Saiko Type Beat 2024', 'tags': ['reggaeton']}


class WyreLatinV2Tests(unittest.TestCase):
    def channel(self):
        data = json.loads((ROOT / 'docs/wyrelatinbeatz.channel.json').read_text(encoding='utf-8'))
        data['seo']['title_mode'] = 'wyrelatin_v2'
        return data

    def title(self, **extra):
        job = dict({'id': 'j1', 'channel': 'wyrelatinbeatz', 'track_id': 'TK123', 'cycle': 1,
                    'slot': '2027-01-11T15:00:00-03:00'}, **extra)
        snapshot, _ = build_snapshot(job, TRACK, self.channel(), NOW)
        validate_snapshot(snapshot, job)
        return snapshot['selected']['title']

    def test_free_prefix_and_clean_name(self):
        self.assertEqual(self.title(), '(FREE) Bad Bunny x Feid Type Beat - "LUNA" | Latin Reggaeton Type Beat')

    def test_repeat_takes_the_bank_name(self):
        self.assertIn('"CALOR DE JULIO"', self.title(cycle=2, beat_name='CALOR DE JULIO'))

    def test_bank_is_registered_with_200_unique_names(self):
        text = NAME_BANKS['wyrelatin_v2']['path'].read_text(encoding='utf-8')
        names = [n for n in text.split('\n') if n.strip()]
        self.assertEqual((len(names), len(set(names))), (200, 200))


if __name__ == '__main__':
    unittest.main()
