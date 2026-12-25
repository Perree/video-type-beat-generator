import unittest

from core import beat_blackwire_names, beat_club_seo_v2 as v2, beat_club_seo_v3 as v3
from core import beat_seo, beat_seo_store

NOW = '2026-12-25T18:00:00+00:00'
SLOTS = [f'{day}T15:00:00-03:00' for day in ('2026-12-29', '2026-12-31', '2027-01-02', '2027-01-04')]


class KiezahTitleTests(unittest.TestCase):
    def setUp(self):
        self.channel = {'id': 'kiezah', 'seo': {
            'title_mode': v3.MODE, 'title_template': '[FREE] {style} Type Beat - "{name}" | {detail}',
            'tags': ['house type beat'], 'description': '{name} {style} {detail}\n{url}'}}
        self.track = dict(id='TK1', title='Old Name', tags=['deep house', 'club'])
        self.bank = beat_blackwire_names.load_bank(**beat_seo_store.NAME_BANKS[v3.MODE])

    def job(self, slot):
        return dict(id='job', channel='kiezah', track_id='TK1', cycle=2, slot=slot,
                    beat_name=self.bank[0])

    def test_the_two_formats_alternate(self):
        self.assertEqual([v3.classic(s) for s in SLOTS], [True, False] * 2)

    def test_snapshot_keeps_name_and_format(self):
        for slot in SLOTS[:2]:
            job = self.job(slot)
            snapshot, _ = beat_seo.build_snapshot(job, self.track, self.channel, NOW)
            beat_seo.validate_snapshot(snapshot, job)
            chosen = snapshot['selected']
            self.assertIn(f'"{self.bank[0].upper()}"', chosen['title'])
            self.assertNotIn('Old Name', chosen['title'] + chosen['description'])
            self.assertEqual(chosen['title'].startswith('(FREE) Club x Deep House'), v3.classic(slot))

    def test_current_format_is_unchanged(self):
        self.assertEqual(v3.variants(self.track, self.channel['seo'], SLOTS[1]),
                         v2.variants(self.track, self.channel['seo']))

    def test_every_bank_name_fits(self):
        self.assertEqual((len(self.bank), len({n.casefold() for n in self.bank})), (200, 200))
        for name in self.bank + ['x' * 120]:
            for option in v3.variants(self.track, self.channel['seo'], SLOTS[0], name):
                self.assertLessEqual(len(option['title']), 100)


if __name__ == '__main__':
    unittest.main()
