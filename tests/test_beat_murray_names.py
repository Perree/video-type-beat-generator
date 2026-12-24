import json
import unittest
from pathlib import Path

from core import beat_blackwire_names, beat_murray_seo, beat_seo, beat_seo_store

NOW = '2026-12-24T18:00:00+00:00'
SLOT = '2027-01-15T21:00:00-03:00'


class MurrayNameTests(unittest.TestCase):
    def setUp(self):
        self.channel = json.loads((Path(__file__).resolve().parents[1] /
                                   'docs/murraybeats.channel.json').read_text(encoding='utf-8'))
        self.channel['seo'].update(title_mode=beat_murray_seo.EXPIRING_MODE,
                                   title_template='[FREE] REGGAETON TYPE BEAT - "{name}"')
        self.channel.pop('use_channel_templates', None)
        self.track = dict(id='TK1', title='Qué Pretendes', tags=['reggaeton'])

    def job(self, cycle=1, **extra):
        return dict(id='job', channel='murraybeats', track_id='TK1', cycle=cycle, slot=SLOT, **extra)

    def title_of(self, job):
        snapshot, _ = beat_seo.build_snapshot(job, self.track, self.channel, NOW)
        beat_seo.validate_snapshot(snapshot, job)
        return snapshot['selected']['title']

    def test_first_upload_keeps_the_name_as_written(self):
        name, _ = beat_blackwire_names.choose(dict(jobs={}), self.job(), self.track,
                                              **beat_blackwire_names.MURRAY)
        self.assertEqual(name, 'Qué Pretendes')
        self.assertEqual(self.title_of(self.job(beat_name=name)), self.title_of(self.job()))

    def test_repeated_beat_takes_a_bank_name(self):
        bank = beat_blackwire_names.load_bank(**beat_seo_store.NAME_BANKS[beat_murray_seo.EXPIRING_MODE])
        self.assertEqual((len(bank), len(set(bank))), (200, 200))
        title = self.title_of(self.job(2, beat_name=bank[0]))
        self.assertIn(f'- "{bank[0]}"', title)
        self.assertTrue(title.startswith('[FREE] REGGAETON TYPE BEAT'))

    def test_every_bank_name_fits(self):
        for name in beat_blackwire_names.load_bank(**beat_blackwire_names.MURRAY):
            self.assertIn(f'"{name}"', beat_murray_seo.title(self.track, self.channel['seo'], SLOT, name))


if __name__ == '__main__':
    unittest.main()
