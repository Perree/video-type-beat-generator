import unittest

from core.beat_names import clean_name

from core.beat_seo import build_snapshot, validate_snapshot
from core.beat_seo_store import NAME_BANKS

CHANNEL = {'id': 'islabeatz', 'seo': {'title_mode': 'latin_dysmo_v3', 'tags': ['type beat'],
           'title_template': '(FREE) {style} Type Beat - "{name}"{detail}', 'description': '{url}'}}
TRACK = {'id': 'TK123', 'title': 'so pretty', 'tags': ['reggaeton', 'mora']}
NOW = '2027-01-10T12:00:00-03:00'


class IslaBeatsNameTests(unittest.TestCase):
    def build(self, **extra):
        job = dict({'id': 'j1', 'channel': 'islabeatz', 'track_id': 'TK123', 'cycle': 1,
                    'slot': '2027-01-11T15:00:00-03:00'}, **extra)
        snapshot, _ = build_snapshot(job, TRACK, CHANNEL, NOW)
        validate_snapshot(snapshot, job)
        return snapshot['selected']['title']

    def test_first_upload_keeps_the_beatstars_name(self):
        self.assertEqual(self.build(), self.build(beat_name=clean_name(TRACK['title'])))
        self.assertIn('"so pretty"', self.build().lower())

    def test_repeat_takes_the_bank_name(self):
        self.assertIn('"Te debo una noche"', self.build(cycle=2, beat_name='Te debo una noche'))

    def test_bank_has_200_unique_names(self):
        names = NAME_BANKS['latin_dysmo_v3']['path'].read_text(encoding='utf-8').splitlines()
        self.assertEqual((len(names), len(set(names))), (200, 200))


if __name__ == '__main__':
    unittest.main()
