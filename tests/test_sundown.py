import json
import unittest
from pathlib import Path

from core import sundown as sd, sundown_chapters as ch

ROOT = Path(__file__).resolve().parents[1]
PROFILE = json.loads((ROOT / 'config/sundown.json').read_text(encoding='utf-8'))
NAMES = list(PROFILE['products'])
BEATS = [{'id': n, 'name': n, 'bpm': 100, 'key': None if n == 'Palm Shade' else 'D Minor',
          'url': f'https://payhip.com/b/{s}'} for n, s in PROFILE['products'].items()]
PHOTOS = [{'id': str(i)} for i in range(5)]


def history(count):
    rows = []
    for i in range(count):
        rows.append(sd.record(sd.plan(BEATS, PHOTOS, rows, f'd{i}')))
    return rows


class SundownTests(unittest.TestCase):
    def test_plan_follows_the_approved_order(self):
        rows = history(30)
        for i, row in enumerate(rows):
            self.assertEqual(row['beat_name'], NAMES[i % 12])
            self.assertEqual(row['title_name'], sd.PLAN[i][0])
        for i in range(12):
            self.assertNotIn(sd.PLAN[i][0], NAMES)

    def test_wheel_never_stops_and_keeps_beat_order(self):
        rows = history(80)
        self.assertEqual(rows[30]['beat_name'], NAMES[6])
        self.assertEqual(rows[30]['title_name'], sd.RESERVE[0])
        self.assertEqual(rows[50]['title_name'], sd.RESERVE[0])

    def test_first_title_and_description(self):
        job = dict(sd.plan(BEATS, PHOTOS, [], 'd'), chapters=['0:00 Intro', '0:20 Hook', '0:40 Verse'])
        meta = sd.metadata(job)
        self.assertEqual(meta['title'], '[FREE] Rema x Afro RnB x Dancehall Type Beat - "Cankaya"')
        self.assertTrue(meta['description'].startswith('💰 Buy this beat: https://payhip.com/b/Sr8sH\n'))
        self.assertIn('0:20 Hook', meta['description'])
        self.assertIn('Original beat name: Warm Shadows', meta['description'])
        self.assertLessEqual(len(', '.join(meta['tags'])), 500)

    def test_repeat_names_the_original_and_omits_unknown_key(self):
        job = sd.plan(BEATS, PHOTOS, history(23), 'd')
        description = sd.metadata(job)['description']
        self.assertIn('Original beat name: Palm Shade', description)
        self.assertIn('\n\n100 BPM\n\n', description)
        self.assertNotIn('dancehall type beat', sd.metadata(job)['tags'])

    def test_live_needs_every_link_verified(self):
        with self.assertRaises(RuntimeError):
            sd.check_links(dict(PROFILE, verified_public=NAMES[:-1]))
        sd.check_links(dict(PROFILE, verified_public=NAMES))

    def test_channel_is_paused(self):
        self.assertFalse(PROFILE['public_enabled'])
        ficha = json.loads((ROOT / 'docs/sundownsilk.channel.json').read_text(encoding='utf-8'))
        self.assertFalse(ficha['active'])


class ChapterTests(unittest.TestCase):
    def test_boundaries_follow_the_energy(self):
        import numpy as np
        levels = np.full((56, 3), -20.0)
        levels[:8] = -40.0      # intro
        levels[24:] = -30.0     # el verso baja 16 compases después del hook
        self.assertEqual(ch.boundaries(levels), (8, 24))

    def test_chapters_are_at_least_ten_seconds_apart(self):
        import numpy as np
        noise = np.random.default_rng(0).normal(0, 0.1, ch.RATE * 120).astype('float32')
        lines = ch.chapters('x', 105, decoder=lambda path: noise)
        times = [int(m) * 60 + int(s) for m, s in (line.split(' ')[0].split(':') for line in lines)]
        self.assertEqual(len(times), 3)
        self.assertTrue(all(later - earlier >= 10 for earlier, later in zip(times, times[1:])))
        self.assertEqual(ch.chapters('x', 105, decoder=lambda path: noise[:ch.RATE * 30]), [])


if __name__ == '__main__':
    unittest.main()
