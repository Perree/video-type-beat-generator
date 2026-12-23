"""Canal Alabama: rotaciones, textos, audio sin recodificar y estado CAS (unittest)."""
from datetime import date, datetime, timezone
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest import mock

from PIL import Image

from core import alabama as al, alabama_render, alabama_run, kit_cloud
from core.alabama_names import BANK

ROOT = Path(__file__).resolve().parents[1]
PROFILE = json.loads((ROOT / 'config/alabama.json').read_text(encoding='utf-8'))
LIVE = dict(PROFILE, public_enabled=True)
NAMES = list(PROFILE['products'])


def entry(path, size=10):
    return NS(name=path.rsplit('/', 1)[1], path_display=path, path_lower=path.lower(),
              size=size, rev='r', content_hash=path, id=path)


class DB:
    def __init__(self):
        self.state, self.rev = None, None

    def files_list_folder(self, folder, **kwargs):
        if folder == PROFILE['backgrounds_path']:
            rows = [entry(f'{folder}/{i:02}.jpg') for i in range(69)]
        else:
            rows = [entry(f'{folder}/{n}/{n.replace(" ", "-")}_75bpm_GMinor_prod_alabamatrap.mp3')
                    for n in NAMES]
            rows.append(entry(f'{folder}/Side Street/Side Street_Preview.mp3'))
        return NS(entries=rows, has_more=False)


class Assets:
    def __init__(self, client):
        pass

    def download(self, path, target, limit, rev):
        target.write_bytes(b'fake media')


def renderer(beat, image, output):
    output.write_bytes(b'fake video')


class AlabamaTest(unittest.TestCase):
    def setUp(self):
        self.db = DB()

        def read(path, dbx):
            return dbx.state, dbx.rev

        def write(path, data, rev, dbx):
            if (rev is kit_cloud.NEW and dbx.rev is not None) or (
                    rev is not kit_cloud.NEW and rev != dbx.rev):
                raise kit_cloud.KitCloudConflict('conflict')
            dbx.state = json.loads(json.dumps(data))
            dbx.rev = str(int(dbx.rev or 0) + 1)
            return dbx.rev

        for name, fake in (('read_json_rev', read), ('write_json', write)):
            patcher = mock.patch.object(kit_cloud, name, fake)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_one(self, profile=LIVE, day=date(2026, 12, 24), **kwargs):
        options = dict(renderer=renderer, assets_factory=Assets, verifier=lambda *a: None,
                       clock=lambda: datetime(2026, 12, 23, 12, tzinfo=timezone.utc))
        options.update(kwargs)
        return alabama_run.run(self.db, profile, day, **options)

    def test_beats_without_key_and_previews(self):
        folder = PROFILE['beats_path']
        rows = [entry(f'{folder}/Corner Store/Corner Store_77bpm_prod_darkbeats.mp3'),
                entry(f'{folder}/Corner Store/Corner Store_Preview.mp3')]
        dbx = NS(files_list_folder=lambda *a, **k: NS(entries=rows, has_more=False))
        beats = al.with_links(al.list_beats(dbx, folder), PROFILE['products'])
        self.assertEqual([(b['name'], b['bpm'], b['key']) for b in beats],
                         [('Corner Store', 77, None)])
        self.assertEqual(beats[0]['url'], 'https://payhip.com/b/GK9rk')

    def test_preview_rotates_and_never_stops(self):
        rows = alabama_run.preview(self.db, PROFILE, 80, datetime(2026, 12, 23, tzinfo=timezone.utc))
        self.assertEqual(len(rows), 80)
        days = [date.fromisoformat(r['day']) for r in rows]
        self.assertTrue(all((b - a).days == 2 for a, b in zip(days, days[1:])))
        for start in (0, 12, 24):
            self.assertEqual(len({r['beat'] for r in rows[start:start + 12]}), 12)
        self.assertTrue(rows[0]['title'].startswith('[FREE] Fox BD Type Beat - "STEP BACK"'))
        self.assertTrue(rows[12]['title'].startswith('[FREE] Fox BD x YTB Fatt Type Beat'))
        self.assertEqual(len({r['title'].split('"')[1] for r in rows[:len(BANK)]}), min(80, len(BANK)))
        self.assertIsNone(self.db.state)

    def test_metadata_is_within_youtube_limits(self):
        beat = {'name': 'Corner Store', 'bpm': 77, 'key': None, 'url': 'https://payhip.com/b/GK9rk'}
        for artist in al.ARTISTS:
            meta = al.metadata({'beat': beat, 'artist': artist, 'title_name': max(BANK, key=len)})
            self.assertLessEqual(len(meta['title']), 100)
            self.assertLessEqual(sum(len(t) + (2 if ' ' in t else 0) + 1 for t in meta['tags']), 500)
            self.assertTrue(meta['description'].splitlines()[0].endswith(beat['url']))
            self.assertNotIn('Key:', meta['description'])

    def test_live_reserves_declares_ai_and_is_idempotent(self):
        calls = []

        def upload(*args, **kwargs):
            self.assertTrue(self.db.state['pending'])
            calls.append(kwargs)
            return {'youtube_id': 'ok', 'url': 'https://youtu.be/ok'}

        self.assertEqual(self.run_one(mode='live', uploader=upload)['status'], 'uploaded')
        self.assertTrue(calls[0]['synthetic_media'])
        self.assertEqual(calls[0]['publish_at'], '2026-12-24T21:00:00Z')
        self.assertIsNone(self.db.state['pending'])
        self.assertEqual(self.run_one(mode='live', uploader=upload)['status'], 'already')
        self.assertEqual(len(calls), 1)

    def test_uncertain_upload_blocks_the_next_one(self):
        def fail(*args, **kwargs):
            raise OSError('lost response')

        with self.assertRaises(OSError):
            self.run_one(mode='live', uploader=fail)
        with self.assertRaisesRegex(RuntimeError, 'uncertain'):
            self.run_one(mode='live', uploader=fail, day=date(2026, 12, 26))

    def test_paused_profile_cannot_go_live_and_dry_run_writes_nothing(self):
        with self.assertRaisesRegex(RuntimeError, 'disabled'):
            self.run_one(dict(PROFILE, public_enabled=False), mode='live')
        self.assertEqual(self.run_one()['status'], 'dry-run')
        self.assertIsNone(self.db.state)

    def test_low_stock_alert_only_when_a_new_beat_leaves_five(self):
        beats = [{'id': str(i)} for i in range(12)]
        history = [{'beat_id': str(i)} for i in range(7)]
        self.assertEqual(len(alabama_run.alerts(history, beats, range(69))), 1)
        self.assertEqual(alabama_run.alerts(history + [{'beat_id': '0'}], beats, range(69)), [])

    def test_audio_is_copied_and_photo_is_centered_uncropped(self):
        command = alabama_render.command('ffmpeg', 'still.png', 'beat.mp3', 175.2, 'video.mp4')
        self.assertEqual(command[command.index('-c:a') + 1], 'copy')
        self.assertNotIn('-af', command)
        self.assertNotIn('-filter_complex', command)
        with tempfile.TemporaryDirectory() as tmp:
            source, still = Path(tmp, 'source.png'), Path(tmp, 'still.png')
            Image.new('RGB', (600, 800), (200, 30, 50)).save(source)
            alabama_render.make_still(source, still)
            with Image.open(still) as frame:
                self.assertEqual(frame.size, (1920, 1080))
                self.assertEqual(frame.getpixel((554, 540)), (0, 0, 0))
                self.assertEqual(frame.getpixel((555, 0)), (200, 30, 50))
                self.assertEqual(frame.getpixel((1364, 1079)), (200, 30, 50))
                self.assertEqual(frame.getpixel((1365, 540)), (0, 0, 0))


if __name__ == '__main__':
    unittest.main()
