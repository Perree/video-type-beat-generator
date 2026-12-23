import unittest
from copy import deepcopy

from core import beat_blackwire_names as names
from core import beat_blackwire_seo as blackwire
from core.beat_rotation import check_repeat
from core.beat_schema import identity
from core.beat_seo import build_snapshot, manual_profile, validate_snapshot
from core.beat_seo_store import prepare_seo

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


CHANNEL = {'id': 'blackwire', 'seo': blackwire.channel_seo()}


class Cloud:
    def __init__(self, jobs):
        self.state = {'schema_version': 1, 'namespace': 'type-beats', 'jobs': {row['id']: row for row in jobs}, 'attempts': {}, 'lock': None}
        self.new = jobs[-1]['id']

    def read(self, kind):
        return deepcopy(self.state), 1

    def update(self, kind, change):
        return change(self.state)


def job(tag, track=TRACK['id'], status='planned', day='2027-01-10', **extra):
    slot = day + 'T08:00:00-03:00'
    return dict(id=identity(track, 'blackwire', 1, slot), channel='blackwire', track_id=track, cycle=1,
                status=status, slot=slot, **extra)


def uploaded(tag, track=TRACK['id'], day='2026-10-01', **extra):
    return job(tag, track, 'uploaded', day, **extra)


class NameBankTests(unittest.TestCase):
    def prepare(self, cloud, track=TRACK, warnings=None):
        return prepare_seo(cloud, cloud.new, track, CHANNEL, NOW,
                           on_warning=None if warnings is None else warnings.append)

    def test_bank_is_readable(self):
        self.assertGreater(len(names.load_bank()), 200)

    def test_first_upload_keeps_beatstars_name(self):
        cloud = Cloud([job('new')])
        self.assertEqual(self.prepare(cloud)['selected']['title'], TITLE)
        self.assertEqual(cloud.state['jobs'][cloud.new]['beat_name'], 'VERTIGO')

    def test_repeat_takes_unused_name_and_keeps_link_bpm_key_of_the_same_beat(self):
        first, second = names.load_bank()[:2]
        cloud = Cloud([uploaded('hand'), uploaded('other', 'TK2', '2026-09-01', beat_name=first), job('new')])
        chosen = self.prepare(cloud)
        self.assertEqual(chosen['selected']['title'], TITLE.replace('VERTIGO', second))
        # Same beat as the audio: its id drives audio and buy link, and its BPM and key are shown.
        self.assertEqual(chosen['track']['id'], cloud.state['jobs'][cloud.new]['track_id'])
        text = chosen['selected']['description']
        self.assertIn('{url}\n\nBPM: 157\nKEY: Bbm', text)
        self.assertNotIn('VERTIGO', text)

    def test_retry_keeps_the_name(self):
        cloud = Cloud([uploaded('hand'), job('new')])
        first = self.prepare(cloud)
        cloud.state['jobs'][cloud.new]['status'] = 'failed'
        late = uploaded('late', 'TK2', '2026-09-01', beat_name='ABYSS')
        cloud.state['jobs'][late['id']] = late
        self.assertEqual(self.prepare(cloud), first)
        del cloud.state['jobs'][cloud.new]['seo_snapshot']
        self.assertEqual(self.prepare(cloud)['selected'], first['selected'])

    def test_exhausted_bank_warns_and_reuses_the_oldest(self):
        bank = names.load_bank()
        days = ['2025-01-01' if i == 5 else '2026-%02d-%02d' % (1 + i // 28, 1 + i % 28)
                for i in range(len(bank))]
        rows = [uploaded('u', 'TK%d' % (i + 10), days[i], beat_name=name) for i, name in enumerate(bank)]
        warnings = []
        chosen = self.prepare(Cloud(rows + [uploaded('hand'), job('new')]), warnings=warnings)
        self.assertEqual(warnings, [names.EXHAUSTED])
        self.assertIn('“%s”' % bank[5], chosen['selected']['title'])

    def test_repeat_of_a_hand_upload_passes_the_publish_barrier(self):
        hand = uploaded('hand', day='2026-01-01', visual_snapshot={'path': '/a.jpg', 'sha256': 'a' * 64})
        cloud = Cloud([hand, job('new', visual_snapshot={'path': '/b.jpg', 'sha256': 'b' * 64})])
        self.prepare(cloud)
        check_repeat(cloud.state, cloud.state['jobs'][cloud.new], '2027-01-10T08:00:00-03:00')


if __name__ == '__main__':
    unittest.main()
