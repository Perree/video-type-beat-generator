import json
import unittest
from pathlib import Path

from core import beat_afrowyre_seo, beat_blackwire_names, beat_seo, beat_seo_store, beat_share

NOW = '2026-12-24T18:00:00+00:00'
SLOT = '2027-01-20T14:00:00-03:00'
LINK = 'https://bsta.rs/abc123'


class AfrowyreTests(unittest.TestCase):
    def setUp(self):
        self.channel = json.loads((Path(__file__).resolve().parents[1] /
                                   'docs/afrowyre.channel.json').read_text(encoding='utf-8'))
        self.channel['seo']['title_mode'] = beat_afrowyre_seo.MODE
        self.channel.pop('use_channel_templates', None)
        self.track = dict(id='TK1', title='Touches', tags=['afrobeat', 'afro'])

    def build(self, **extra):
        job = dict(id='job', channel='afrowyre', track_id='TK1', cycle=1, slot=SLOT, **extra)
        snapshot, _ = beat_seo.build_snapshot(job, self.track, self.channel, NOW)
        beat_seo.validate_snapshot(snapshot, job)
        return snapshot['selected']

    def test_artist_goes_in_title_tags_and_description(self):
        selected = self.build()
        self.assertEqual(selected['title'], '(FREE) Rema x Afrobeat Type Beat - "Touches"')
        self.assertIn('rema type beat', selected['tags'])
        text = beat_seo.description(self.channel['seo'], self.track, selected, LINK)
        self.assertIn('Rema x Afrobeat', text)
        self.assertIn('#rema', text)

    def test_repeat_uses_a_bank_name(self):
        bank = beat_blackwire_names.load_bank(**beat_seo_store.NAME_BANKS[beat_afrowyre_seo.MODE])
        self.assertEqual((len(bank), len(set(bank))), (200, 200))
        self.assertIn(f'- "{bank[0]}"', self.build(beat_name=bank[0])['title'])

    def test_still_requires_the_short_link(self):
        with self.assertRaises(ValueError):
            beat_share.publication_link(self.channel, self.track, None)


if __name__ == '__main__':
    unittest.main()
