import json
import unittest
from pathlib import Path

from core import beat_blackwire_names, beat_sad_seo, beat_seo, beat_seo_store

NOW = '2026-12-24T18:00:00+00:00'
SLOT = '2027-01-15T20:00:00-03:00'


class SadMelodicNameTests(unittest.TestCase):
    def setUp(self):
        self.channel = json.loads((Path(__file__).resolve().parents[1] /
                                   'docs/sad-melodic.channel.json').read_text(encoding='utf-8'))
        self.channel.pop('use_channel_templates', None)
        self.track = dict(id='TK1', title='Old Name', tags=['juice wrld'])
        self.bank = beat_blackwire_names.load_bank(**beat_seo_store.NAME_BANKS[beat_sad_seo.MODE])

    def job(self, **extra):
        return dict(id='job', channel='sad-melodic', track_id='TK1', cycle=2, slot=SLOT, **extra)

    def test_repeated_beat_takes_a_bank_name(self):
        job = self.job(beat_name=self.bank[0])
        snapshot, _ = beat_seo.build_snapshot(job, self.track, self.channel, NOW)
        beat_seo.validate_snapshot(snapshot, job)
        self.assertIn(f'- "{self.bank[0]}"', snapshot['selected']['title'])
        self.assertNotIn('Old Name', snapshot['selected']['title'])

    def test_every_bank_name_fits(self):
        self.assertEqual((len(self.bank), len({n.casefold() for n in self.bank})), (200, 200))
        track = dict(self.track, tags=['juice wrld', 'the kid laroi', 'sad beat'])
        for name in self.bank:
            title = beat_sad_seo.variants(track, self.channel['seo'], name)[0]['title']
            self.assertIn(f'"{name}"', title)
            self.assertLessEqual(len(title), 100)


if __name__ == '__main__':
    unittest.main()
