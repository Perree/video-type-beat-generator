import unittest

from core import beat_blackwire_names, beat_rnb_seo_v3 as v3, beat_seo, beat_seo_store

NOW = '2026-12-25T18:00:00+00:00'
# Tuesdays, Thursdays and Saturdays at 18:00 in Argentina.
SLOTS = [f'2027-01-{day}T18:00:00-03:00' for day in ('05', '07', '09', '12', '14', '16')]


class LovesickkTitleTests(unittest.TestCase):
    def setUp(self):
        self.channel = {'id': 'lovesickk', 'seo': {
            'title_mode': v3.MODE, 'title_template': '(FREE) {style} Type Beat - "{name}"',
            'tags': ['rnb type beat'], 'description': '{name} {style}\n{url}\n{context}'}}
        self.track = dict(id='TK1', title='Old Name', tags=['rnb', 'sad rnb'])
        self.bank = beat_blackwire_names.load_bank(**beat_seo_store.NAME_BANKS[v3.MODE])

    def job(self, slot, **extra):
        return dict(id='job', channel='lovesickk', track_id='TK1', cycle=2, slot=slot, **extra)

    def test_every_other_slot_gets_the_ending(self):
        self.assertEqual([v3.suffixed(s) for s in SLOTS], [False, True] * 3)

    def test_snapshot_keeps_name_and_format(self):
        for slot in SLOTS[:2]:
            job = self.job(slot, beat_name=self.bank[0])
            snapshot, _ = beat_seo.build_snapshot(job, self.track, self.channel, NOW)
            beat_seo.validate_snapshot(snapshot, job)
            chosen = snapshot['selected']
            self.assertIn(f'"{self.bank[0]}"', chosen['title'])
            self.assertIn(self.bank[0], chosen['description'])
            self.assertNotIn('Old Name', chosen['title'] + chosen['description'])
            self.assertEqual(chosen['title'].endswith('| Smooth R&B Instrumental'), v3.suffixed(slot))
            self.assertEqual(snapshot['experiment']['suffix'], v3.suffixed(slot))

    def test_every_bank_name_fits(self):
        self.assertEqual((len(self.bank), len({n.casefold() for n in self.bank})), (200, 200))
        for name in self.bank + ['x' * 120]:
            for option in v3.variants(self.track, self.channel['seo'], SLOTS[1], name):
                self.assertLessEqual(len(option['title']), 100)


if __name__ == '__main__':
    unittest.main()
