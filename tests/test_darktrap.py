"""Canal Dark Saint Beats: orden fijo, textos, cuadro y catálogo (unittest)."""
from datetime import date, timedelta
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest import mock

from PIL import Image, ImageChops

from core import darktrap as dt, darktrap_render, melodic_saint as ms
from core.darktrap_names import BANK

ROOT = Path(__file__).resolve().parents[1]
PROFILE = json.loads((ROOT / 'config/darktrap.json').read_text(encoding='utf-8'))
NAMES = list(PROFILE['products'])
FILES = {n: f'{n.replace(" ", "-")}_78bpm_EbMinor_prod_darkbeats.mp3' for n in NAMES}
EXTRA = 'Black Signal'


def entry(path):
    return NS(name=path.rsplit('/', 1)[1], path_display=path, path_lower=path.lower(),
              size=10, rev='r', content_hash=path, id=path)


def dropbox(names=NAMES):
    folder = PROFILE['beats_path']
    rows = [entry(f'{folder}/{n}/{FILES[n]}') for n in names]
    rows += [entry(f'{folder}/{EXTRA}/{EXTRA}_75bpm_prod_darkbeats.mp3'),
             entry(f'{folder}/{NAMES[0]}/{NAMES[0]}_Preview.mp3')]
    return NS(files_list_folder=lambda *a, **k: NS(entries=rows, has_more=False))


def publish(count):
    beats = dt.catalog(dropbox(), PROFILE)
    images = [{'id': str(i)} for i in range(58)]
    history, jobs, day = [], [], date(2026, 12, 27)
    for _ in range(count):
        job = dt.plan(beats, images, history, day.isoformat(), PROFILE['max_publications'])
        jobs.append(job)
        history.append(dt.record(job))
        day += timedelta(days=PROFILE['publish_every_days'])
    return jobs, history, beats, images


class DarkTrapTest(unittest.TestCase):
    def test_config_is_paused_and_matches_the_paths(self):
        self.assertIs(PROFILE['public_enabled'], False)
        self.assertEqual((PROFILE['publish_hour_ar'], PROFILE['publish_every_days']), (15, 3))
        self.assertEqual(PROFILE['beats_path'], dt.BEATS_DIR)
        self.assertEqual(PROFILE['backgrounds_path'], dt.BACKGROUNDS_DIR)
        self.assertEqual(len(NAMES), 8)

    def test_only_listed_beats_and_a_missing_one_stops(self):
        self.assertEqual([b['name'] for b in dt.catalog(dropbox(), PROFILE)], NAMES)
        with self.assertRaisesRegex(RuntimeError, NAMES[2]):
            dt.catalog(dropbox(NAMES[:2] + NAMES[3:]), PROFILE)

    def test_fixed_order_rest_new_words_and_cut_at_sixteen(self):
        jobs, history, beats, images = publish(16)
        self.assertEqual([j['beat']['name'] for j in jobs], NAMES + NAMES)
        self.assertEqual([j['title_name'] for j in jobs[:8]], [n.upper() for n in NAMES])
        self.assertEqual([j['title_name'] for j in jobs[8:]], list(BANK[:8]))
        self.assertEqual(len({j['background']['id'] for j in jobs}), 16)
        days = {}
        for job in jobs:
            day = date.fromisoformat(job['day'])
            if job['beat']['name'] in days:
                self.assertGreaterEqual((day - days[job['beat']['name']]).days, 24)
            days[job['beat']['name']] = day
        with self.assertRaises(dt.Finished):
            dt.plan(beats, images, history, '2027-02-13', PROFILE['max_publications'])

    def test_titles_and_tags_fit_youtube(self):
        for name in [n.upper() for n in NAMES] + list(BANK):
            self.assertLessEqual(len(dt.title(name)), 100, name)
        self.assertEqual(len(set(BANK)), len(BANK))
        self.assertEqual(
            dt.title('NIGHT PRESSURE'),
            '[FREE] TRAP TYPE BEAT - "NIGHT PRESSURE" | FREESTYLE BEAT | HARD TYPE BEAT'
            ' | DARK TRAP TYPE BEAT')
        self.assertTrue(dt.title('BLACKOUT PROTOCOL').startswith('[FREE] DARK TRAP TYPE BEAT'))
        self.assertLessEqual(sum(len(t) + (2 if ' ' in t else 0) + 1 for t in dt.TAGS), 500)

    def test_description_and_label(self):
        job = publish(9)[0][8]
        meta = dt.metadata(job)
        self.assertEqual(meta['description'].splitlines()[0],
                         'Buy / Free demo download: https://payhip.com/b/wu3jv')
        self.assertIn(f'Beat: {NAMES[0]} (prod. Melodic Saint)', meta['description'])
        self.assertEqual(dt.label(job['beat']), '78 BPM · Eb MINOR')

    def test_melodic_saint_ignores_dark_beats(self):
        self.assertEqual(ms.list_catalog(dropbox(), ms.BEATS_DIR, beats=True), [])

    def test_frame_size_and_label_only_in_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            Image.new('RGB', (600, 800), (200, 30, 50)).save(root / 'photo.png')
            darktrap_render.compose(root / 'photo.png', root / 'a.png')
            with Image.open(root / 'a.png') as frame:
                self.assertEqual(frame.size, (1920, 1080))
                self.assertEqual(frame.getpixel((419, 540)), (0, 0, 0))
                self.assertEqual(frame.getpixel((420, 0)), (200, 30, 50))
                self.assertEqual(frame.getpixel((1499, 0)), (200, 30, 50))
                self.assertEqual(frame.getpixel((1500, 540)), (0, 0, 0))

            def fake(beat, still, output):
                output.write_bytes(b'video')

            with mock.patch.object(darktrap_render.alabama_render, 'render', fake):
                darktrap_render.render(root / 'beat.mp3', root / 'photo.png', root / 'video.mp4',
                                       root / 'thumb.jpg', '78 BPM · D MINOR')
            box = (1100, 980, 1500, 1080)
            with Image.open(root / 'frame.png') as video, Image.open(root / 'clean.png') as clean:
                self.assertIsNotNone(ImageChops.difference(video.crop(box), clean.crop(box)).getbbox())
            with Image.open(root / 'thumb.jpg') as thumb:
                self.assertEqual(thumb.size, (1280, 720))


if __name__ == '__main__':
    unittest.main()
