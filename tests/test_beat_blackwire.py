import unittest

from core import beat_blackwire_seo as blackwire
from core.beat_seo import build_snapshot, manual_profile, validate_snapshot

NOW = '2026-12-23T10:00:00+00:00'
TRACK = {'id': 'TK26802578', 'title': 'Don Toliver Type Beat - VERTIGO', 'tags': ['don toliver'],
         'bpm': 157, 'key': 'B♭m'}
TITLE = '[FREE] Travis Scott x Don Toliver Type Beat - “VERTIGO”'


def snapshot(track=TRACK, cycle=1):
    job = {'id': 'j1', 'channel': 'blackwire', 'track_id': track['id'], 'cycle': cycle,
           'slot': '2026-12-26T08:00:00-03:00'}
    result, _ = build_snapshot(job, track, {'id': 'blackwire', 'seo': blackwire.channel_seo()}, NOW)
    return result, job


class SeoTests(unittest.TestCase):
    def test_exact_title_and_description(self):
        result, job = snapshot()
        chosen = result['selected']
        self.assertEqual(chosen['title'], TITLE)
        text = chosen['description']
        self.assertTrue(text.startswith('PURCHASE THIS BEAT 💰: {url}\n\nBPM: 157\nKEY: Bbm\n\n'))
        for part in ('Instagram → @matwyreoff', 'free for non-profit use only',
                     'don toliver x travis scott type beat', '#TravisScott #DonToliver #TypeBeat',
                     '\nTAGS\n\ntravis scott type beat,', 'type beat jackboys 2'):
            self.assertIn(part, text)
        self.assertLess(len(text), 5000)
        self.assertEqual(validate_snapshot(result, job), result)

    def test_never_invents_bpm_or_key(self):
        bare = {'id': 'TK1', 'title': 'Don Toliver Type Beat - NITRO', 'tags': []}
        text = snapshot(bare)[0]['selected']['description']
        self.assertNotIn('BPM', text)
        self.assertNotIn('KEY', text)
        self.assertIn('{url}\n\n📲 FOLLOW ME:', text)
        only_bpm = snapshot(dict(bare, bpm=140))[0]['selected']['description']
        self.assertIn('BPM: 140\n', only_bpm)
        self.assertNotIn('KEY', only_bpm)

    def test_tags_fit_youtube_limit(self):
        tags = snapshot()[0]['selected']['tags']
        self.assertLessEqual(sum(len(t) + (2 if ' ' in t else 0) for t in tags) + len(tags) - 1, 500)
        self.assertIn('don toliver x travis scott type beat', tags)
        self.assertGreater(len(tags), 12)

    def test_repeat_keeps_title_and_rotates_tags(self):
        options_ = blackwire.variants(TRACK, blackwire.channel_seo())
        self.assertEqual({o['title'] for o in options_}, {TITLE})
        self.assertNotEqual(options_[0]['tags'], options_[1]['tags'])

    def test_long_name_is_cut_and_profile_is_valid(self):
        long = dict(TRACK, title='word ' * 30)
        self.assertLessEqual(len(blackwire.title(long)), 100)
        manual_profile({'id': 'blackwire', 'seo': blackwire.channel_seo()})


if __name__ == '__main__':
    unittest.main()
