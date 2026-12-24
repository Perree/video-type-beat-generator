import json
import unittest
from copy import deepcopy
from pathlib import Path

from core import beat_blackwire_names, beat_poppyvibes_seo, beat_seo, beat_seo_store
from core.beat_templates import apply_channel_templates

NOW = '2026-12-24T18:00:00+00:00'


class PoppyvibesTests(unittest.TestCase):
    def setUp(self):
        self.channel = json.loads((Path(__file__).resolve().parents[1] /
                                   'docs/poppyvibes.channel.json').read_text(encoding='utf-8'))
        self.channel['seo'].update(title_mode=beat_poppyvibes_seo.MODE, title_template=beat_poppyvibes_seo.TITLE)
        self.track = dict(id='TK1', title='Bleeding', tags=['indie pop', 'indie rock'])

    def job(self, cycle=1, **extra):
        return dict(id='job', channel='poppyvibes', track_id=self.track['id'], cycle=cycle, **extra)

    def test_style_follows_the_real_tags(self):
        for tags, expected in ((['bedroom pop'], 'Indie x Bedroom Pop'), (['indie'], 'Indie x Bedroom Pop'),
                               (['indie rock'], 'Indie Rock x Bedroom Pop'),
                               (['guitar pop'], 'Guitar Pop x Indie Pop'), (['sad pop'], 'Pop x Indie Pop')):
            self.assertEqual(beat_poppyvibes_seo.style({'tags': tags}), expected)

    def test_first_upload_keeps_its_name_in_lower_case(self):
        job = self.job()
        snapshot, _ = beat_seo.build_snapshot(job, self.track, self.channel, NOW)
        beat_seo.validate_snapshot(snapshot, job)
        self.assertEqual(snapshot['selected']['title'],
                         '[FREE] Indie Rock x Bedroom Pop Type Beat ~ "bleeding" (prod. matwyre)')

    def test_repeated_beat_takes_a_bank_name(self):
        bank = beat_blackwire_names.load_bank(**beat_seo_store.NAME_BANKS[beat_poppyvibes_seo.MODE])
        self.assertEqual((len(bank), len(set(bank))), (200, 200))
        job = self.job(2, beat_name=bank[0])
        snapshot, _ = beat_seo.build_snapshot(job, self.track, self.channel, NOW)
        beat_seo.validate_snapshot(snapshot, job)
        self.assertIn(f'~ "{bank[0]}" (prod. matwyre)', snapshot['selected']['title'])

    def test_every_bank_name_fits_whole_with_collaborators(self):
        track = dict(self.track, collaborators=['prodbymst', 'bino beats', 'prod. shokwave'])
        for name in beat_blackwire_names.load_bank(**beat_blackwire_names.POPPYVIBES):
            heading = beat_poppyvibes_seo.title(track, name=name)
            self.assertIn(f'"{name}"', heading)
            self.assertLessEqual(len(heading), 100)

    def test_description_credits_every_collaborator_once(self):
        track = dict(self.track, collaborators=['bino beats', 'prod. shokwave'])
        job = self.job()
        snapshot, _ = beat_seo.build_snapshot(job, track, self.channel, NOW)
        beat_seo.validate_snapshot(snapshot, job)
        text = snapshot['selected']['description']
        self.assertEqual(text.count('Prod. MatWyre x bino beats x prod. shokwave'), 1)
        self.assertEqual(text.count('bino beats'), 1)
        plain, _ = beat_seo.build_snapshot(job, self.track, self.channel, NOW)
        self.assertNotIn('Prod. MatWyre x', plain['selected']['description'])

    def test_old_indie_snapshot_still_validates(self):
        old = deepcopy(self.channel)
        old['seo'].update(title_mode='indie_v1',
                          title_template='[FREE] {style} Type Beat - "{name}" (prod. matwyre)')
        job = self.job()
        snapshot, _ = beat_seo.build_snapshot(job, self.track, old, NOW)
        beat_seo.validate_snapshot(snapshot, job)

    def test_saved_channel_templates_accept_the_mode(self):
        channel = dict(deepcopy(self.channel), use_channel_templates=True)
        saved = dict(title_template=beat_poppyvibes_seo.TITLE,
                     description_template=channel['seo']['description'])
        self.assertEqual(apply_channel_templates(channel, saved)['seo']['title_template'],
                         beat_poppyvibes_seo.TITLE)


if __name__ == '__main__':
    unittest.main()
