import unittest

from core import beat_blackwire_names, beat_melodic_seo as melodic, beat_seo
from core.beat_seo_store import NAME_BANKS
from core.beat_selection import eligible_tracks


class MelodicSeoTests(unittest.TestCase):
    def profile(self):
        return dict(title_mode='melodic_v1',
                    title_template='(FREE) {style} Type Beat - "{name}"',
                    tags=['type beat', 'matwyre'], description='{style}: {url}')

    def test_only_tagged_artists_appear(self):
        for tags, expected in [(['topoppgen', 'fattmack'], 'Fattmack x Topoppgen'),
                               (['juice wrld'], 'Juice WRLD'),
                               (['duki type beat', 'khea'], 'Duki x Khea'),
                               (['melodic'], 'Melodic'),
                               (['melodic hard type beat'], 'Melodic')]:
            self.assertEqual(melodic.style(dict(tags=tags)), expected)
        for tag in ['melodic house', 'melodic deep house', 'trap', 'not juice wrld']:
            with self.assertRaises(ValueError):
                melodic.style(dict(tags=[tag]))

    def test_snapshot_replay_and_repeat(self):
        track = dict(id='TK123', title='Call me', tags=['topoppgen'])
        job = dict(id='job', channel='test', track_id=track['id'], cycle=2)
        channel = dict(id='test', seo=self.profile())
        snapshot, _ = beat_seo.build_snapshot(job, track, channel, '2026-11-06T12:00:00+00:00')
        beat_seo.validate_snapshot(snapshot, job)
        self.assertIn('Topoppgen Type Beat', snapshot['selected']['title'])
        self.assertNotIn('Fattmack', snapshot['selected']['title'])
        self.assertEqual(snapshot['selected']['description'], 'Topoppgen: {url}')
        changed, _ = beat_seo.build_snapshot(job, track, channel, '2026-11-06T12:00:00+00:00',
                                             previous_selected=snapshot['selected'])
        self.assertNotEqual(snapshot['selected']['title'], changed['selected']['title'])

    def test_repeat_takes_the_bank_name(self):
        track = dict(id='TK123', title='Call me', tags=['juice wrld'])
        profile = dict(self.profile(), title_mode='melodic_fixed_v1', description='{name} {style}: {url}',
                       title_template='(FREE) Fattmack x Topoppgen Type Beat - "{name}"')
        channel = dict(id='test', seo=profile)
        job = dict(id='job', channel='test', track_id=track['id'], cycle=1)
        now = '2026-11-06T12:00:00+00:00'
        first, _ = beat_seo.build_snapshot(job, track, channel, now)
        same, _ = beat_seo.build_snapshot(dict(job, beat_name='Call me'), track, channel, now)
        self.assertEqual(first['selected'], same['selected'])
        again = dict(job, cycle=2, beat_name='Read Receipts')
        repeat, _ = beat_seo.build_snapshot(again, track, channel, now)
        beat_seo.validate_snapshot(repeat, again)
        self.assertEqual(repeat['selected']['title'],
                         '(FREE) Fattmack x Topoppgen Type Beat - "Read Receipts"')
        self.assertEqual(repeat['selected']['description'], 'Read Receipts Juice WRLD: {url}')
        self.assertIs(NAME_BANKS['melodic_fixed_v1'], beat_blackwire_names.MAT_PRODUCED)
        self.assertEqual(len(beat_blackwire_names.load_bank(**beat_blackwire_names.MAT_PRODUCED)), 200)

    def test_title_and_tag_budgets(self):
        track = dict(id='TK1', title='Long name ' * 40, tags=['juicewrld', 'melodic'])
        profile = self.profile()
        profile['tags'] = ['long tag ' + str(i) for i in range(50)]
        for option in melodic.variants(track, profile):
            self.assertLessEqual(len(option['title']), 100)
            self.assertLessEqual(sum(len(t) + (2 if ' ' in t else 0) + 1
                                     for t in option['tags']), 450)

    def test_selection_uses_exact_tags(self):
        channel = dict(selection_tags=['melodic', 'juice wrld'])
        tracks = [dict(id='1', tags=['melodic house']),
                  dict(id='2', tags=['melodic']), dict(id='3', tags=['juice wrld'])]
        self.assertEqual([t['id'] for t in eligible_tracks(channel, tracks)], ['2', '3'])

    def test_fixed_channel_titles_do_not_change_with_artists_or_repeat(self):
        from core import beat_melodic_fixed_seo
        profile = self.profile()
        profile.update(title_mode='melodic_fixed_v1',
                       title_template='(FREE) Fattmack x Topoppgen Type Beat - "{name}"')
        channel = dict(id='test', seo=profile)
        job = dict(id='job', channel='test', track_id='TK1', cycle=2)
        for tags in [['juice wrld'], ['duki'], ['melodic']]:
            track = dict(id='TK1', title='Percocet Love', tags=tags)
            options = beat_melodic_fixed_seo.variants(track, profile)
            self.assertTrue(all(option['title'] ==
                '(FREE) Fattmack x Topoppgen Type Beat - "Percocet Love"' for option in options))
            self.assertEqual(options[0]['tags'], melodic.variants(track, profile)[0]['tags'])
            snapshot, _ = beat_seo.build_snapshot(job, track, channel, '2026-11-06T12:00:00+00:00')
            beat_seo.validate_snapshot(snapshot, job)
            repeated, _ = beat_seo.build_snapshot(job, track, channel, '2026-11-06T12:00:00+00:00',
                                                 previous_selected=snapshot['selected'])
            beat_seo.validate_snapshot(repeated, job)
            self.assertEqual(repeated['selected']['title'], snapshot['selected']['title'])
