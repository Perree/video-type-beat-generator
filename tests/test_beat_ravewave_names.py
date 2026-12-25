import unittest

from core import beat_blackwire_names, beat_house_seo, beat_seo_store
from core.beat_seo import candidates, description

PROFILE = {'title_mode': 'house_v1', 'title_template': '(FREE) Makar x {style} Type Beat - "{name}"',
           'description': 'Makar x {style} Type Beat - "{name}"', 'tags': ['makar type beat']}
TRACK = {'id': 'TK1', 'title': 'Old Name', 'tags': ['deep house']}


class RaveWaveNamesTests(unittest.TestCase):
    def test_bank_is_connected(self):
        self.assertIs(beat_seo_store.NAME_BANKS[beat_house_seo.MODE], beat_blackwire_names.RAVEWAVE)
        names = beat_blackwire_names.load_bank(**beat_blackwire_names.RAVEWAVE)
        self.assertEqual(200, len(names))

    def test_new_name_reaches_title_and_description(self):
        option = candidates(TRACK, PROFILE, {}, {'beat_name': 'MINUIT'})[0]
        self.assertEqual('(FREE) Makar x Deep House Type Beat - "MINUIT"', option['title'])
        self.assertEqual('Makar x Deep House Type Beat - "MINUIT"', description(PROFILE, TRACK, option))

    def test_first_upload_keeps_beatstars_name(self):
        option = candidates(TRACK, PROFILE, {}, {})[0]
        self.assertIn('"Old Name"', option['title'])
        self.assertIn('"Old Name"', description(PROFILE, TRACK, option))


if __name__ == '__main__':
    unittest.main()
