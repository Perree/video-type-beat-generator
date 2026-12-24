import json
import unittest
from pathlib import Path

from core import lowseason as low, lowseason_loop, lowseason_render

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


PROFILE = load('config/lowseason.json')
NAMES = list(PROFILE['products'])
BEATS = [{'id': n, 'name': n, 'bpm': 100, 'key': 'D Minor', 'url': f'https://payhip.com/b/{s}'}
         for n, s in PROFILE['products'].items()]
LOOPS = [{'id': 'a'}]


def history(count):
    rows = []
    for i in range(count):
        rows.append(low.record(low.plan(PROFILE, BEATS, LOOPS, rows, f'd{i}')))
    return rows


class LowseasonTests(unittest.TestCase):
    def test_starts_at_the_seventh_with_its_artist(self):
        job = low.plan(PROFILE, BEATS, LOOPS, [], 'd')
        self.assertEqual(low.metadata(job)['title'],
                         '(FREE) Afro R&B x Rema x Dancehall Type Beat - Her Name '
                         '| Free Afrobeat Type Beat')

    def test_approved_artists_in_the_first_round(self):
        artists = {row['beat_name']: row['artist'] for row in history(6)}
        self.assertEqual(artists['Mango Season'], 'Tems')
        job = low.plan(PROFILE, BEATS, LOOPS, history(6), 'd')    # la séptima: el puesto 1
        self.assertEqual((job['beat']['name'], job['artist']), ('Warm Shadows', 'Rema'))

    def test_never_the_same_beat_as_sundown_in_the_same_turn(self):
        other = list(load('config/sundown.json')['products'])
        mine = [row['beat_name'] for row in history(12)]
        self.assertTrue(all(a != b for a, b in zip(mine, other)))

    def test_repeats_take_new_names_and_every_title_fits(self):
        rows = history(90)
        self.assertEqual(rows[12]['title_name'], low.RESERVE[0])
        self.assertEqual(set(low.NAMES), set(NAMES))
        titles = list(low.NAMES.values()) + list(low.RESERVE)
        self.assertEqual(len(titles), len(set(titles)))
        for artist in low.ARTISTS:
            for name in list(low.NAMES.values()) + list(low.RESERVE):
                job = {'beat': BEATS[0], 'title_name': name, 'artist': artist}
                self.assertLessEqual(len(low.metadata(job)['title']), 100)

    def test_paused(self):
        self.assertFalse(PROFILE['public_enabled'])
        self.assertFalse(load('docs/lowseason.channel.json')['active'])

    def test_audio_is_copied(self):
        burn, mux = lowseason_render.commands('ffmpeg', 'l', 'n', 'b.mp3', 100.0, 't', 'o')
        self.assertIn('-an', burn)
        self.assertEqual(mux[mux.index('-c') + 1], 'copy')

    def test_loop_graph_uses_every_shot(self):
        shots = load('config/lowseason_loops.json')['loop_playa_v2']
        sources = list(dict.fromkeys(s[0] for s in shots))
        graph = lowseason_loop.graph(shots, {s: '1:1:0:0' for s in sources}, sources)
        self.assertIn(f'concat=n={len(shots)}', graph)


if __name__ == '__main__':
    unittest.main()
