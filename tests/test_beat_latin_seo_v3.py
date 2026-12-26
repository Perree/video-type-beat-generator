import unittest

from core import beat_latin_seo_v3 as v3
from core.beat_seo import build_snapshot, validate_snapshot
from core.beat_seo_store import NAME_BANKS

CHANNEL = {'id': 'mattwyyre', 'seo': {'title_mode': 'latin_v3', 'tags': ['type beat'],
           'title_template': '(FREE) {artists} - "{name}" | {style} Type Beat 2026',
           'description': '{artists} | {style} Type Beat\n{bpm} BPM - {key}'}}
TRACK = {'id': 'TK123', 'title': 'what u doing', 'tags': ['reggaeton']}
NOW = '2027-01-10T12:00:00-03:00'
A, B, C = ('2027-01-11T10:00:00-03:00', '2027-01-13T10:00:00-03:00', '2027-01-15T10:00:00-03:00')


class LatinV3Tests(unittest.TestCase):
    def job(self, slot, **extra):
        return dict({'id': 'j1', 'channel': 'mattwyyre', 'track_id': 'TK123', 'cycle': 1, 'slot': slot}, **extra)

    def test_formats_alternate_across_three_weekly_publications(self):
        self.assertEqual([v3.format_a(s) for s in (A, B, C, '2027-01-18T10:00:00-03:00')],
                         [True, False, True, False])

    def test_both_titles_and_matching_descriptions(self):
        for slot, start, end in ((A, '(FREE) ', ' | Reggaeton Type Beat 2027'), (B, '', ' | Reggaeton Type Beat')):
            job = self.job(slot)
            snapshot, _ = build_snapshot(job, TRACK, CHANNEL, NOW)
            title = snapshot['selected']['title']
            self.assertTrue(title.startswith(start) and title.endswith(end), title)
            self.assertIn('"WHAT U DOING"', title)
            self.assertIn(title.split(' - ')[0].replace('(FREE) ', '').replace(' Type Beat', ''),
                          snapshot['selected']['description'])
            self.assertNotIn('{', snapshot['selected']['description'])
            validate_snapshot(snapshot, job)

    def test_repeat_takes_the_bank_name(self):
        job = self.job(B, cycle=2, beat_name='NOCHES SIN TI')
        snapshot, _ = build_snapshot(job, TRACK, CHANNEL, NOW)
        self.assertIn('"NOCHES SIN TI"', snapshot['selected']['title'])
        validate_snapshot(snapshot, job)

    def test_afro_tag_changes_the_style(self):
        track = dict(TRACK, tags=['reggaeton', 'afro reggaeton'])
        self.assertIn('| Afro Reggaeton Type Beat', v3.variants(track, CHANNEL['seo'], A)[0]['title'])

    def test_bank_is_registered_with_200_unique_names(self):
        names = NAME_BANKS['latin_v3']['path'].read_text(encoding='utf-8').split('\n')
        names = [n for n in names if n.strip()]
        self.assertEqual((len(names), len(set(names))), (200, 200))


if __name__ == '__main__':
    unittest.main()
