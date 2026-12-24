"""Corrida compartida con ``channel=DARKTRAP``: estado, render, corte y canal, sin red (unittest)."""
from datetime import date, datetime, timezone
import json
import unittest
from unittest import mock

from core import alabama as al, alabama_run, darktrap as dt, kit_cloud
from core.darktrap_run import DARKTRAP
from tests.test_darktrap import NAMES, PROFILE, dropbox, entry

LIVE = dict(PROFILE, public_enabled=True)
FIRST = date(2026, 12, 27)


class DB:
    def __init__(self):
        self.state, self.rev = None, None
        self.beats = dropbox()

    def files_list_folder(self, folder, **kwargs):
        if folder == PROFILE['backgrounds_path']:
            rows = [entry(f'{folder}/{i:02}.jpg') for i in range(58)]
            return type('Page', (), {'entries': rows, 'has_more': False})
        return self.beats.files_list_folder(folder, **kwargs)


class Assets:
    downloads = []

    def __init__(self, client):
        pass

    def download(self, path, target, limit, rev):
        self.downloads.append(path)
        target.write_bytes(b'fake media')


class DarkTrapRunTest(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.paths, self.labels, self.uploads = set(), [], []
        Assets.downloads = []

        def read(path, dbx):
            self.paths.add(path)
            return dbx.state, dbx.rev

        def write(path, data, rev, dbx):
            self.paths.add(path)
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

    def renderer(self, beat, image, output, thumb, label):
        self.labels.append(label)
        output.write_bytes(b'fake video')
        thumb.write_bytes(b'fake thumb')

    def upload(self, token, video, title, description, **kwargs):
        self.uploads.append(dict(kwargs, token=token, title=title))
        number = len(self.uploads)
        return {'youtube_id': f'v{number}', 'url': f'https://youtu.be/v{number}'}

    def run_one(self, day=FIRST, profile=LIVE, **kwargs):
        options = dict(renderer=self.renderer, uploader=self.upload, assets_factory=Assets,
                       verifier=lambda *a: None, channel=DARKTRAP,
                       clock=lambda: datetime(2026, 12, 25, tzinfo=timezone.utc))
        options.update(kwargs)
        return alabama_run.run(self.db, profile, day, **options)

    def history(self, count):
        beats = dt.catalog(dropbox(), PROFILE)
        images, rows = [{'id': f'bg{i}'} for i in range(58)], []
        for i in range(count):
            row = dt.record(dt.plan(beats, images, rows, f'2026-10-{i + 1:02}', 16))
            rows.append(dict(row, youtube_id=f'old{i}'))
        self.db.state, self.db.rev = {'version': 1, 'published': rows, 'pending': None}, '1'

    def test_live_uses_its_own_state_token_label_and_slot(self):
        result = self.run_one(mode='live')
        self.assertEqual(result['status'], 'uploaded')
        self.assertEqual(self.paths, {dt.STATE_PATH})
        upload = self.uploads[0]
        self.assertEqual(upload['token'], dt.TOKEN_NAME)
        self.assertEqual(upload['publish_at'], '2026-12-27T18:00:00Z')
        self.assertTrue(upload['thumbnail'].endswith('thumbnail.jpg'))
        self.assertTrue(upload['synthetic_media'])
        self.assertEqual(self.labels, ['78 BPM · Eb MINOR'])
        self.assertEqual(self.db.state['published'][0]['beat_name'], NAMES[0])
        self.assertIsNone(self.db.state['pending'])
        self.assertEqual(self.run_one(mode='live')['status'], 'already')

    def test_paused_dry_run_and_cadence(self):
        with self.assertRaisesRegex(RuntimeError, 'disabled'):
            self.run_one(profile=PROFILE, mode='live')
        self.assertEqual(self.run_one(profile=PROFILE)['status'], 'dry-run')
        with self.assertRaisesRegex(ValueError, 'Dark Saint Beats publication cadence'):
            self.run_one(FIRST.replace(day=28), mode='live')
        self.assertIsNone(self.db.state)
        self.assertEqual(self.uploads, [])

    def test_preview_keeps_the_fixed_order_and_stops_at_sixteen(self):
        now = datetime(2026, 12, 25, tzinfo=timezone.utc)
        rows = alabama_run.preview(self.db, PROFILE, 40, now, channel=DARKTRAP)
        self.assertEqual([r['beat'] for r in rows], NAMES + NAMES)
        self.assertEqual((rows[0]['day'], rows[1]['day']), ('2026-12-27', '2026-12-30'))
        self.history(15)
        self.assertEqual(len(alabama_run.preview(self.db, PROFILE, 40, now, channel=DARKTRAP)), 1)

    def test_sixteenth_uploads_and_warns_then_nothing_else_happens(self):
        self.history(15)
        sent = []
        self.run_one(mode='live', notify=sent.append)
        self.assertEqual(len(self.db.state['published']), 16)
        self.assertIn('Dark Saint Beats: 16 publicaciones hechas; no sube más.', sent)
        Assets.downloads, rev = [], self.db.rev
        with self.assertRaises(dt.Finished):
            self.run_one(FIRST.replace(day=30), mode='live')
        self.assertEqual((Assets.downloads, self.db.rev, len(self.uploads)), ([], rev, 1))

    def test_channel_must_match_and_alabama_stays_default(self):
        def service(handle):
            listed = mock.Mock()
            listed.channels.return_value.list.return_value.execute.return_value = {
                'items': [{'id': 'UCx', 'snippet': {'customUrl': handle}}]}
            return listed

        with mock.patch.object(alabama_run.youtube, '_load_credentials') as load, \
                mock.patch.object(alabama_run.youtube, '_service',
                                  return_value=service('@DarkSaintBeats')):
            alabama_run.check_channel('UCx', 'tokens', DARKTRAP)
            load.assert_called_with(dt.TOKEN_NAME, 'tokens')
            with self.assertRaisesRegex(RuntimeError, 'does not match Alabama'):
                alabama_run.check_channel('UCx', 'tokens')
            load.assert_called_with(al.TOKEN_NAME, 'tokens')
        with mock.patch.object(alabama_run, 'check_channel') as check:
            self.run_one(mode='private-pilot', verifier=None)
        check.assert_called_once_with(None, None, DARKTRAP)
        self.assertIsNone(self.db.state)


if __name__ == '__main__':
    unittest.main()
