import unittest
from collections import Counter

from core import beat_blackwire_names, beat_seo, beat_seo_store, beat_soul_seo

NOW = '2026-12-25T18:00:00+00:00'
# Mondays, Wednesdays and Fridays at 18:00 in Argentina.
SLOTS = [f'2027-{day}T18:00:00-03:00' for day in (
    '01-04', '01-06', '01-08', '01-11', '01-13', '01-15', '01-18', '01-20', '01-22', '01-25', '01-27', '01-29')]


class SoulTitleTests(unittest.TestCase):
    def setUp(self):
        self.channel = {'id': 'matwyresoul', 'seo': {
            'title_mode': beat_soul_seo.MODE, 'tags': ['rnb type beat', 'guitar rnb type beat'],
            'title_template': '(FREE) R&B Acoustic Guitar Type Beat - "{name}" | Smooth R&B Instrumental',
            'description': 'Buy: {url}'}}
        self.track = dict(id='TK1', title='Old Name', tags=['acoustic guitar'])
        self.bank = beat_blackwire_names.load_bank(**beat_seo_store.NAME_BANKS[beat_soul_seo.MODE])

    def job(self, slot, **extra):
        return dict(id='job', channel='matwyresoul', track_id='TK1', cycle=2, slot=slot, **extra)

    def test_formats_take_turns_evenly(self):
        families = [beat_soul_seo.family(slot) for slot in SLOTS]
        self.assertEqual(families[:5], list(beat_soul_seo.FAMILIES) + ['long'])
        self.assertEqual(set(Counter(families).values()), {3})
        # A slot before the reference week keeps the turn.
        self.assertIn(beat_soul_seo.family('2026-12-30T18:00:00-03:00'), beat_soul_seo.FAMILIES)

    def test_snapshot_keeps_name_and_format(self):
        for slot in SLOTS[:4]:
            job = self.job(slot, beat_name=self.bank[0])
            snapshot, _ = beat_seo.build_snapshot(job, self.track, self.channel, NOW)
            beat_seo.validate_snapshot(snapshot, job)
            self.assertIn(f'"{self.bank[0]}"', snapshot['selected']['title'])
            self.assertNotIn('Old Name', snapshot['selected']['title'])
            self.assertEqual(snapshot['experiment']['family'], beat_soul_seo.family(slot))

    def test_every_bank_name_fits_every_format(self):
        self.assertEqual((len(self.bank), len({n.casefold() for n in self.bank})), (200, 200))
        for slot in SLOTS[:4]:
            for name in self.bank:
                title = beat_soul_seo.variants(self.track, self.channel['seo'], slot, name)[0]['title']
                self.assertIn(f'"{name}"', title)
                self.assertLessEqual(len(title), 100)


if __name__ == '__main__':
    unittest.main()
