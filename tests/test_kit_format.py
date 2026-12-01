# -*- coding: utf-8 -*-
"""Formato corto y largo por horario de loop kits (sin red ni ffmpeg)."""
import json
import os
import random
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for path in (ROOT, os.path.join(ROOT, 'scripts'), os.path.join(ROOT, 'tests')):
    if path not in sys.path:
        sys.path.insert(0, path)

import smoke_kit_weekly as weekly
from smoke_kit_weekly import Counters, FakeDropbox, FakeTelegram
from test_kit_slots import DOC, SUNDAY
from core import kit_cloud, kit_format, kit_settings, kit_slots, kit_source, kit_state, youtube
from core.kit_trim import KitTrimError


def _pack(count, name='K'):
    return {'name': name, 'dropbox_path': f'/smoke/{name}',
            'loops': [{'name': f'L{i}.wav', 'path': f'/smoke/{name}/l{i}.wav'}
                      for i in range(count)],
            'images': [{'name': 'a.png', 'path': 'a.png', 'source': 'local'}]}


def _plan(loops, fmt, seconds=20.0, used=(), end_fn=None):
    return kit_format.plan_audio(_pack(loops), list(used), random.Random(1), fmt,
                                 end_fn=end_fn or (lambda path, **_k: seconds))


def _paths(plan):
    return [seg['path'] for seg in plan['segments']]


class PlanTests(unittest.TestCase):
    def test_short_takes_four_loops(self):
        plan = _plan(20, 'short')
        self.assertEqual((plan['ok'], plan['format'], len(plan['segments'])), (True, 'short', 4))
        self.assertEqual(plan['warnings'], [])

    def test_long_adds_loops_until_two_minutes(self):
        for seconds, count in ((25.0, 6), (18.0, 7), (15.0, 8)):
            with self.subTest(seconds=seconds):
                plan = _plan(20, 'long', seconds)
                self.assertEqual((plan['format'], len(plan['segments'])), ('long', count))
                self.assertGreaterEqual(plan['duration'], 120.0)
                self.assertEqual(plan['warnings'], [])
                self.assertEqual(len(set(_paths(plan))), count)

    def test_long_stops_at_six_even_past_three_minutes(self):
        plan = _plan(20, 'long', 38.0)
        self.assertEqual((len(plan['segments']), plan['duration']), (6, 228.0))

    def test_long_under_two_minutes_with_eight_loops_warns(self):
        plan = _plan(20, 'long', 10.0)
        self.assertEqual((plan['format'], len(plan['segments'])), ('long', 8))
        self.assertIn('no llega a 120s', plan['warnings'][0])

    def test_long_with_a_six_loop_kit_uses_all_of_it(self):
        plan = _plan(6, 'long', 18.0)
        self.assertEqual((plan['format'], len(set(_paths(plan)))), ('long', 6))
        self.assertTrue(plan['exhausted'])

    def test_kit_without_six_loops_comes_out_short_with_a_warning(self):
        for loops in (4, 5):
            with self.subTest(loops=loops):
                plan = _plan(loops, 'long')
                self.assertEqual((plan['ok'], plan['format'], len(plan['segments'])),
                                 (True, 'short', 4))
                self.assertEqual(len(set(_paths(plan))), 4)
                self.assertEqual(plan['duration'], 80.0)
                self.assertIn('formato corto', plan['warnings'][-1])

    def test_unusable_loops_count_against_the_long_format(self):
        def end(path, **_k):
            if path.endswith(('l0.wav', 'l1.wav')):
                raise KitTrimError('sin corte')
            return 20.0
        plan = _plan(7, 'long', end_fn=end)
        self.assertEqual((plan['format'], len(plan['segments'])), ('short', 4))
        self.assertEqual(len(plan['warnings']), 2)

    def test_less_than_four_loops_gives_no_video(self):
        for fmt in kit_format.FORMATS:
            with self.subTest(fmt=fmt):
                plan = _plan(3, fmt)
                self.assertFalse(plan['ok'])
                self.assertEqual(plan['segments'], [])
                self.assertIn('4 loops', plan['warnings'][-1])

    def test_unused_loops_go_first(self):
        first = _plan(12, 'long', 20.0)
        second = _plan(12, 'long', 20.0, used=[first])
        fresh = set(_paths(second)) - set(_paths(first))
        self.assertEqual(len(fresh), 6)
        self.assertEqual(_paths(second)[:6], [p for p in _paths(second) if p in fresh])

    def test_cycle_stays_open_while_four_loops_are_unused(self):
        self.assertFalse(_plan(10, 'long', 20.0)['exhausted'])  # quedan 4
        self.assertTrue(_plan(9, 'long', 20.0)['exhausted'])    # quedan 3

    def test_clean(self):
        self.assertEqual(kit_format.clean(' Long '), 'long')
        for bad in ('', 'medio', 6, None, ['long']):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                kit_format.clean(bad)


class SlotCheckTests(unittest.TestCase):
    SLOT = {'weekday': 0, 'hour': 18, 'minute': 0}

    def test_format_is_normalized_next_to_genres(self):
        slots, warnings = kit_slots.check(
            [{**self.SLOT, 'genres': ['guitarras'], 'format': ' LONG'}], ['guitarras'])
        self.assertEqual(slots, [{**self.SLOT, 'genres': ['guitarras'], 'format': 'long'}])
        self.assertEqual(warnings, [])

    def test_bad_format_is_dropped_with_a_warning(self):
        slots, warnings = kit_slots.check([{**self.SLOT, 'format': 'largo'}])
        self.assertEqual(slots, [self.SLOT])
        self.assertIn('Horario 1: "format"', warnings[0])

    def test_bad_genres_do_not_drop_the_format(self):
        slots, warnings = kit_slots.check(
            [{**self.SLOT, 'genres': 'guitarras', 'format': 'long'}])
        self.assertEqual(slots, [{**self.SLOT, 'format': 'long'}])
        self.assertEqual(len(warnings), 1)


class DocumentedBlockTests(unittest.TestCase):
    def test_wyresounds_block_is_short_monday_and_long_wednesday_and_friday(self):
        slots = json.loads(DOC.read_text(encoding='utf-8'))['slots']
        self.assertEqual({s['weekday']: s['format'] for s in slots},
                         {0: 'short', 2: 'long', 4: 'long'})


class WeeklyFormatTests(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.out.cleanup)
        for target, name, fake in ((kit_source, 'download_pack_files', weekly._fake_download),
                                   (youtube, 'upload', weekly._fake_upload)):
            patcher = mock.patch.object(target, name, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        weekly._reset()

    def run_week(self, formats, loops=(16, 16, 16), kit_extra=None, **kw):
        """Semana lun/mié/vie; ``formats`` es el de cada horario (None = sin la clave)."""
        packs = [_pack(count, f'K{i}') for i, count in enumerate(loops, 1)]
        slots = [dict({'weekday': day, 'hour': 18, 'minute': 0},
                      **({'format': fmt} if fmt else {}))
                 for day, fmt in zip((0, 2, 4), formats)]
        dbx = FakeDropbox()
        kit_cloud.write_json(kit_settings.KITS_PATH, [
            {'folder': p['name'], 'name': p['name'], 'genre': 'guitarras', 'active': True,
             'payhip_url': f'https://example.com/{p["name"]}'} for p in packs], dbx=dbx)
        tg = FakeTelegram()
        config = {'kit_preview': {'dropbox_root': '/smoke', 'genres': ['guitarras'],
                                  'slots': slots, 'autoadd_enabled': False, **(kit_extra or {})}}
        kw.setdefault('now', SUNDAY)
        code, log = weekly._run(dbx, tg, self.out.name, config=config,
                                extra_hooks={'list_packs_fn': lambda *a, **k: packs,
                                             'end_fn': lambda path, **_k: 20.0}, **kw)
        runs = sorted(kit_state.load(dbx=dbx)['runs'], key=lambda r: r['id'])
        return code, log, runs, tg

    @staticmethod
    def lengths(runs):
        return [(r.get('format'), r.get('loop_count'), r.get('duration_s')) for r in runs]

    def test_each_run_records_format_count_and_duration(self):
        code, log, runs, tg = self.run_week(['short', 'long', 'short'])
        self.assertEqual(code, 0)
        self.assertEqual(self.lengths(runs),
                         [('short', 4, 80.0), ('long', 6, 120.0), ('short', 4, 80.0)])
        self.assertEqual([len(r['loops_json']) for r in runs], [4, 6, 4])
        self.assertNotIn('formato corto', log + ''.join(tg.sent))

    def test_plan_b_publishes_short_records_it_and_warns(self):
        code, log, runs, tg = self.run_week(['long', 'long', None], loops=(5, 16, 16))
        self.assertEqual(code, 0)
        self.assertEqual(Counters.uploads, 3)
        self.assertEqual(self.lengths(runs)[:2], [('short', 4, 80.0), ('long', 6, 120.0)])
        self.assertEqual(log.count('va en formato corto'), 1)
        self.assertIn('formato corto', tg.sent[-1])
        self.assertNotIn('K1', log)

    def test_without_the_key_the_run_is_the_same_as_before(self):
        code, _, runs, _ = self.run_week([None, None, None])
        self.assertEqual(code, 0)
        self.assertEqual([len(r['loops_json']) for r in runs], [4, 4, 4])
        for run in runs:
            self.assertFalse({'format', 'loop_count', 'duration_s'} & set(run))

    def test_without_the_key_loops_per_video_still_rules(self):
        code, _, runs, _ = self.run_week([None, 'short', None], kit_extra={'loops_per_video': 5})
        self.assertEqual(code, 0)
        self.assertEqual([len(r['loops_json']) for r in runs], [5, 4, 5])

    def test_title_loop_count_follows_the_format(self):
        seen = []

        def upload(channel, video, title, *a, **kw):
            seen.append(title)
            return weekly._fake_upload(channel, video, title, *a, **kw)
        with mock.patch.object(youtube, 'upload', upload), \
                mock.patch.object(weekly.run_kit_weekly, 'run_weekly',
                                  _with_templates(weekly.run_kit_weekly.run_weekly)):
            code, *_ = self.run_week(['long', 'short', None])
        self.assertEqual(code, 0)
        self.assertEqual([t.split()[-2] for t in seen], ['6', '4', '4'])

    def test_bad_format_warns_and_publishes_as_always(self):
        code, _, runs, tg = self.run_week(['largo', None, None])
        self.assertEqual(code, 0)
        self.assertEqual(len(runs[0]['loops_json']), 4)
        self.assertNotIn('format', runs[0])
        self.assertIn('Horario 1: "format"', tg.sent[-1])

    def test_dry_run_with_formats_uploads_nothing(self):
        code, _, runs, tg = self.run_week(['long', 'long', 'long'], loops=(5, 5, 5),
                                          dry_run=True)
        self.assertEqual((code, runs, Counters.uploads), (0, [], 0))
        self.assertIn('3 kit(s) distintos', tg.sent[0])


def _with_templates(real):
    """La misma corrida, con una plantilla de título que cuenta los loops."""
    def run(**kw):
        kw['channel_templates'] = {'title_template': '{name} {loop_count} loops'}
        return real(**kw)
    return run


if __name__ == '__main__':
    unittest.main()
