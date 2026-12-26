import unittest

from core import beat_blackwire_names, beat_emotional_house_seo_v2 as v2, beat_seo, beat_seo_store

NOW = '2026-12-26T18:00:00+00:00'


class EmotionalHouseNameTests(unittest.TestCase):
    def setUp(self):
        self.channel = {'id': 'emotional-house', 'seo': {
            'title_mode': v2.MODE, 'title_template': '[FREE] {style} Type Beat - "{name}" | {detail}',
            'tags': ['house type beat'], 'description': '{name}\n{title}\n{url}'}}
        self.track = dict(id='TK1', title='Old Name', tags=['deep house', 'emotional'])
        self.bank = beat_blackwire_names.load_bank(**beat_seo_store.NAME_BANKS[v2.MODE])

    def snapshot(self, **extra):
        job = dict(id='job', channel='emotional-house', track_id='TK1', cycle=2,
                   slot='2027-02-01T18:00:00-03:00', **extra)
        value, _ = beat_seo.build_snapshot(job, self.track, self.channel, NOW)
        beat_seo.validate_snapshot(value, job)
        return value['selected']

    def test_repeat_carries_the_new_name(self):
        chosen = self.snapshot(beat_name=self.bank[0])
        self.assertIn(f'"{self.bank[0]}"', chosen['title'])
        self.assertNotIn('Old Name', chosen['title'] + chosen['description'])

    def test_first_publication_keeps_the_catalog_name(self):
        self.assertEqual(self.snapshot()['title'],
                         '[FREE] Deep House Type Beat - "Old Name" | Melodic Club Instrumental')

    def test_every_bank_name_fits(self):
        self.assertEqual((len(self.bank), len({n.casefold() for n in self.bank})), (200, 200))
        for name in self.bank:
            for option in v2.variants(self.track, self.channel['seo'], name):
                self.assertLessEqual(len(option['title']), 100)


if __name__ == '__main__':
    unittest.main()
