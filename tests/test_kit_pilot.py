"""Piloto de loop kits: un video privado sin fecha que no usa horarios ni toca el estado."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for path in (ROOT, os.path.join(ROOT, 'scripts'), os.path.dirname(os.path.abspath(__file__))):
    if path not in sys.path:
        sys.path.insert(0, path)

import run_kit_weekly
import smoke_kit_weekly as weekly
from test_kit_slots import GENRES, KITS, SUNDAY, _packs
from core import kit_cloud, kit_pilot, kit_settings, kit_source, kit_state, youtube

SLOTS = [{'weekday': 0, 'hour': 18, 'minute': 0, 'genres': ['guitarras'], 'format': 'long'},
         {'weekday': 2, 'hour': 18, 'minute': 0,
          'genres': ['reggaeton house', 'guitarras afro rnb'], 'format': 'long'},
         {'weekday': 4, 'hour': 18, 'minute': 0, 'genres': ['guitarras'], 'format': 'short'}]


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.out.cleanup)
        self.uploads = []

        def upload(channel, video, title, description='', tags=None, thumbnail=None,
                   privacy='private', publish_at=None, **_kw):
            self.uploads.append((title, privacy, publish_at))
            return weekly._fake_upload(channel, video, title, privacy=privacy,
                                       publish_at=publish_at)

        for target, name, fake in ((kit_source, 'download_pack_files', weekly._fake_download),
                                   (youtube, 'upload', upload)):
            patcher = mock.patch.object(target, name, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        weekly._reset()
        self.dbx = weekly.FakeDropbox()
        catalog = [{'folder': name, 'name': name, 'genre': genre, 'active': True,
                    'payhip_url': f'https://example.com/{name}', 'description': ''}
                   for name, genre in KITS.items()]
        kit_cloud.write_json(kit_settings.KITS_PATH, catalog, dbx=self.dbx)
        self.config = {'kit_preview': {'dropbox_root': '/smoke', 'genres': GENRES,
                                       'slots': SLOTS, 'autoadd_enabled': False}}

    def weekly_run(self):
        hooks = {'list_packs_fn': _packs(KITS), 'render_fn': weekly._fake_render,
                 'cut_fn': weekly._fake_cut, 'end_fn': lambda path, **_k: 28.0}
        with contextlib.redirect_stdout(io.StringIO()):
            code = run_kit_weekly.run_weekly(
                app_config=self.config, channel='canal', channel_templates={}, dbx=self.dbx,
                now=SUNDAY, seed=1, notifier=weekly.FakeTelegram(), hooks=hooks,
                output_dir=self.out.name)
        self.assertEqual(code, 0)

    def pilot(self, now=SUNDAY, **extra):
        def frame(video, dest):
            with open(dest, 'wb') as f:
                f.write(b'frame')
            return dest

        def cover(_cfg, background, _name, work_dir):
            thumbnail = os.path.join(work_dir, 'thumb.png')
            with open(thumbnail, 'wb') as f:
                f.write(b'thumb')
            return background, thumbnail

        hooks = {'list_packs_fn': _packs(KITS), 'render_fn': weekly._fake_render,
                 'cut_fn': weekly._fake_cut, 'end_fn': lambda path, **_k: 28.0,
                 'frame_fn': frame, 'cover_fn': cover, **extra}
        telegram, log = weekly.FakeTelegram(), io.StringIO()
        with contextlib.redirect_stdout(log):
            code = run_kit_weekly.run_pilot(
                app_config=self.config, channel='canal', channel_templates={}, dbx=self.dbx,
                now=now, seed=1, notifier=telegram, hooks=hooks, output_dir=self.out.name)
        return code, telegram.sent, log.getvalue()

    def receipts(self):
        return [path for path in self.dbx.files if path.endswith('/recibo.json')]

    def test_uploads_private_without_date_and_leaves_state_and_catalog_alone(self):
        before = dict(self.dbx.files)
        code, sent, log = self.pilot()
        self.assertEqual((code, log.strip()), (0, 'piloto: ok.'))
        self.assertEqual(len(self.uploads), 1)
        self.assertEqual(self.uploads[0][1:], ('private', None))
        for path, value in before.items():
            self.assertEqual(self.dbx.files[path], value)
        self.assertNotIn(kit_state.STATE_PATH, self.dbx.files)
        added = sorted(path.rsplit('/', 1)[-1] for path in set(self.dbx.files) - set(before))
        self.assertEqual(added, ['frame.jpg', 'miniatura.png', 'recibo.json'])
        receipt = kit_cloud.read_json(self.receipts()[0], dbx=self.dbx)
        # Primer horario libre: el lunes, de guitarras y largo.
        self.assertEqual((receipt['pack_path'], receipt['format'], receipt['loop_count']),
                         ('/smoke/G1', 'long', 6))
        self.assertTrue(receipt['youtube_id'] and receipt['title'] and receipt['description'])
        self.assertIn(receipt['youtube_id'], sent[-1])

    def test_imitates_the_first_slot_without_a_video_and_does_not_take_it(self):
        self.weekly_run()
        state = self.dbx.files[kit_state.STATE_PATH]
        scheduled = len(self.uploads)
        code, _sent, _log = self.pilot()
        self.assertEqual(code, 0)
        self.assertEqual(self.dbx.files[kit_state.STATE_PATH], state)
        self.assertEqual(self.uploads[scheduled:][0][2], None)
        receipt = kit_cloud.read_json(self.receipts()[0], dbx=self.dbx)
        # Lun 12, mié 14 y vie 16 ya tienen video: toma las reglas del lunes 19.
        self.assertEqual(receipt['like_slot'], datetime(2026, 10, 19, 18, 0).isoformat())

    def test_a_failure_uploads_nothing_and_writes_no_receipt(self):
        def boom(*_a, **_k):
            raise RuntimeError('sin carpetas')

        code, sent, log = self.pilot(list_packs_fn=boom)
        self.assertEqual((code, self.uploads, self.receipts()), (1, [], []))
        self.assertIn('Fallo en piloto', log)

    def test_the_shadow_client_cannot_write_or_delete(self):
        shadow = kit_pilot.ShadowDropbox(self.dbx)
        shadow.files_upload(json.dumps({'a': 1}).encode(), '/x.json')
        self.assertNotIn('/x.json', self.dbx.files)
        self.assertEqual(kit_cloud.read_json('/x.json', dbx=shadow), {'a': 1})
        with self.assertRaises(AttributeError):
            shadow.files_delete_v2


if __name__ == '__main__':
    unittest.main()
