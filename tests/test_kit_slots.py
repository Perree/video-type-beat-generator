# -*- coding: utf-8 -*-
"""Reparto por género: cada horario de loop kits elige entre sus géneros (sin red)."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for path in (ROOT, os.path.join(ROOT, 'scripts')):
    if path not in sys.path:
        sys.path.insert(0, path)

import smoke_kit_weekly as weekly
from smoke_kit_weekly import Counters, FakeDropbox, FakeTelegram, scheduled_row
from core import (human_schedule, kit_cloud, kit_settings, kit_slots, kit_source, kit_state,
                  youtube)
from core.kit_publish import next_slot

# Domingo 11/10 10:00 en Buenos Aires: salen lunes 12, miércoles 14 y viernes 16.
SUNDAY = datetime(2026, 10, 11, 10, 0)
GUITAR, HOUSE, AFRO = 'guitarras', 'reggaeton house', 'guitarras afro rnb'
GENRES = [GUITAR, HOUSE, AFRO]
DOC = Path(ROOT) / 'docs' / 'wyresounds.slots.json'
# Orden del recorrido: con todo sin usar, la prioridad es esta.
KITS = {'H1': HOUSE, 'H2': HOUSE, 'A1': AFRO, 'G1': GUITAR, 'G2': GUITAR, 'G3': GUITAR}


def _slots(*rules):
    """Slots lun/mié/vie 18:00; ``None`` deja el horario sin regla."""
    return [dict({'weekday': day, 'hour': 18, 'minute': 0},
                 **({} if rule is None else {'genres': rule}))
            for day, rule in zip((0, 2, 4), rules)]


RULES = _slots([GUITAR], [HOUSE, AFRO], [GUITAR])


def _packs(names):
    def list_packs(*_a, **_k):
        return [{'name': name, 'dropbox_path': f'/smoke/{name}',
                 'loops': [{'name': f'L{i}.wav', 'path': f'/smoke/{name}/l{i}.wav'}
                           for i in range(16)],
                 'images': [{'name': 'a.png', 'path': 'a.png', 'source': 'local'}]}
                for name in names]
    return list_packs


class WeeklyGenreTests(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.out.cleanup)
        for target, name, fake in ((kit_source, 'download_pack_files', weekly._fake_download),
                                   (youtube, 'upload', weekly._fake_upload)):
            patcher = mock.patch.object(target, name, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        weekly._reset()

    def dropbox(self, kits=KITS):
        dbx = FakeDropbox()
        kit_cloud.write_json(kit_settings.KITS_PATH, [
            {'folder': name, 'name': name, 'payhip_url': f'https://example.com/{name}',
             'genre': genre, 'active': True} for name, genre in kits.items()], dbx=dbx)
        return dbx

    def run_week(self, slots=RULES, dbx=None, kits=KITS, hooks=None, **kw):
        dbx = dbx or self.dropbox(kits)
        tg = FakeTelegram()
        config = {'kit_preview': {'dropbox_root': '/smoke', 'genres': GENRES, 'slots': slots,
                                  'autoadd_enabled': False}}
        kw.setdefault('now', SUNDAY)
        code, log = weekly._run(dbx, tg, self.out.name, config=config,
                                extra_hooks={'list_packs_fn': _packs(kits), **(hooks or {})}, **kw)
        return code, log, dbx, tg

    def published(self, dbx):
        """``[(publish_at, kit)]`` en el orden de las subidas."""
        state = kit_state.load(dbx=dbx)
        names = {p['id']: path.rsplit('/', 1)[-1] for path, p in state['packs'].items()}
        return [(run['publish_at'], names[run['pack_id']])
                for run in sorted(state['runs'], key=lambda r: r['id'])]

    def kits_of(self, dbx):
        return [name for _iso, name in self.published(dbx)]

    def test_each_slot_takes_its_genres_in_priority_order(self):
        code, log, dbx, tg = self.run_week()
        self.assertEqual(code, 0)
        self.assertEqual(self.kits_of(dbx), ['G1', 'H1', 'G2'])
        self.assertNotIn('otro género', log + ''.join(tg.sent))

    def test_least_recently_used_goes_first_across_the_two_genres_of_a_slot(self):
        dbx = self.dropbox()
        for name, when in (('H1', '2026-10-01'), ('H2', '2026-10-02'), ('A1', '2026-09-01')):
            pack = kit_state.upsert_pack(f'/smoke/{name}', name, dbx=dbx)
            kit_state.record_run(pack, dbx=dbx, canal='canal-smoke', estado='uploaded',
                                 publish_at=f'{when}T21:00:00Z', youtube_id=name,
                                 audio_mode='assembled', subido_en=f'{when}T10:00:00')
        before = len(kit_state.load(dbx=dbx)['runs'])
        # Los nunca usados van primero; entre los del horario mixto gana A1, el más viejo.
        code, _, dbx, _ = self.run_week(dbx=dbx)
        self.assertEqual(code, 0)
        self.assertEqual(self.kits_of(dbx)[before:], ['G1', 'A1', 'G2'])

    def test_next_week_continues_the_rotation(self):
        _, _, dbx, _ = self.run_week()
        code, _, dbx, _ = self.run_week(dbx=dbx, now=SUNDAY + timedelta(days=7))
        self.assertEqual(code, 0)
        self.assertEqual(self.kits_of(dbx)[3:], ['G3', 'H2', 'G1'])

    def test_without_the_key_everything_goes_in_priority_order(self):
        code, log, dbx, tg = self.run_week(slots=_slots(None, None, None))
        self.assertEqual(code, 0)
        self.assertEqual(self.kits_of(dbx), ['H1', 'H2', 'A1'])
        self.assertNotIn('género', log + ''.join(tg.sent))

    def test_slot_without_rule_next_to_slots_with_rule(self):
        code, _, dbx, _ = self.run_week(slots=_slots([GUITAR], None, [GUITAR]))
        self.assertEqual(code, 0)
        self.assertEqual(self.kits_of(dbx), ['G1', 'H1', 'G2'])

    def test_no_kit_of_the_genre_uses_another_and_warns(self):
        kits = {'H1': HOUSE, 'H2': HOUSE, 'A1': AFRO, 'G1': GUITAR}
        code, log, dbx, tg = self.run_week(kits=kits)
        self.assertEqual(code, 0)
        self.assertEqual(self.kits_of(dbx), ['G1', 'H1', 'H2'])
        self.assertEqual(Counters.uploads, 3)
        self.assertEqual(log.count('va uno de otro género'), 1)
        summary = tg.sent[-1]
        self.assertIn('16/10 no tenía kit disponible de sus géneros (guitarras)', summary)
        self.assertNotIn('H2', log)

    def test_every_missing_slot_has_its_own_warning(self):
        code, _, dbx, tg = self.run_week(kits={'H1': HOUSE, 'H2': HOUSE, 'H3': HOUSE})
        self.assertEqual(code, 0)
        self.assertEqual(self.kits_of(dbx), ['H1', 'H2', 'H3'])
        self.assertIn('12/10', tg.sent[-1])
        self.assertIn('16/10', tg.sent[-1])
        self.assertNotIn('14/10 no tenía', tg.sent[-1])

    def test_failed_kit_tries_the_next_of_the_same_genre(self):
        real = weekly._fake_cut

        def cut(plan, dest_dir, local_fn=None):
            if any('/G1/' in str(seg) for seg in plan['segments']):
                raise OSError('roto')
            return real(plan, dest_dir, local_fn)
        code, _, dbx, tg = self.run_week(hooks={'cut_fn': cut})
        self.assertEqual(code, 0)
        self.assertEqual(self.kits_of(dbx), ['G2', 'H1', 'G3'])
        self.assertIn('no dieron un video', tg.sent[-1])

    def test_slot_taken_returns_the_kit_to_its_place(self):
        # El lunes se ocupa antes de subir: G1 vuelve a su lugar y no se adelanta a H1.
        ticks = iter(range(0, 10 ** 6, 1500))
        monday = [scheduled_row('2026-10-12T18:00:00Z')]
        answers = iter([[], monday, monday, monday])
        code, _, dbx, _ = self.run_week(slots=_slots([GUITAR], None, None),
                                        calendar_fn=lambda ch: next(answers),
                                        hooks={'monotonic': lambda: next(ticks)})
        self.assertEqual(code, 0)
        self.assertEqual(self.published(dbx), [('2026-10-14T21:00:00Z', 'H1'),
                                               ('2026-10-16T21:00:00Z', 'H2')])

    def test_taken_day_keeps_the_rule_of_the_new_slot(self):
        monday = [scheduled_row('2026-10-12T18:00:00Z')]
        code, _, dbx, _ = self.run_week(calendar_fn=lambda ch: monday)
        self.assertEqual(code, 0)
        self.assertEqual(self.published(dbx), [('2026-10-14T21:00:00Z', 'H1'),
                                               ('2026-10-16T21:00:00Z', 'G1'),
                                               ('2026-10-19T21:00:00Z', 'G2')])

    def test_catch_up_uses_the_rule_of_each_missing_slot(self):
        code, _, dbx, _ = self.run_week(now=SUNDAY + timedelta(days=2), catch_up=2,
                                        calendar_fn=lambda ch: [])
        self.assertEqual(code, 0)
        self.assertEqual(self.published(dbx), [('2026-10-14T21:00:00Z', 'H1'),
                                               ('2026-10-16T21:00:00Z', 'G1')])

    def test_dry_run_follows_the_rule_and_reports_the_plan_b(self):
        code, log, dbx, tg = self.run_week(dry_run=True, kits={'H1': HOUSE, 'H2': HOUSE,
                                                               'G1': GUITAR})
        self.assertEqual(code, 0)
        self.assertEqual(Counters.uploads, 0)
        self.assertIn('3 kit(s) distintos', tg.sent[0])
        self.assertIn('16/10 no tenía', tg.sent[0])

    def test_badly_written_rule_warns_and_publishes(self):
        code, _, dbx, tg = self.run_week(slots=_slots('guitarras', ['guitaras'], None))
        self.assertEqual(code, 0)
        self.assertEqual(self.kits_of(dbx), ['H1', 'H2', 'A1'])
        self.assertIn('Horario 1: "genres" está mal cargado', tg.sent[-1])
        self.assertIn('Horario 2: el género "guitaras"', tg.sent[-1])


class SlotRuleTests(unittest.TestCase):
    def test_spec_for_finds_the_slot_even_with_human_variation(self):
        slots = human_schedule.annotate(RULES, {'minutes': 90, 'days': 2})
        when = SUNDAY
        for _ in range(40):
            when = next_slot(when, slots)
            spec = kit_slots.spec_for(when, slots)
            self.assertIn(spec, slots)
            self.assertEqual(next_slot(when - timedelta(minutes=1), [spec]), when)

    def test_spec_for_unknown_time_is_empty(self):
        self.assertEqual(kit_slots.spec_for(datetime(2026, 10, 13, 18, 0), RULES), {})

    def test_pick(self):
        queue = [{'pack': {'dropbox_path': p}} for p in ('/a', '/b', '/c')]
        entries = {'/a': {'genre': HOUSE}, '/b': {'genre': 'Guitarras '}}
        self.assertEqual(kit_slots.pick(queue, entries, None), (0, False))
        self.assertEqual(kit_slots.pick(queue, entries, [GUITAR]), (1, False))
        self.assertEqual(kit_slots.pick(queue, entries, [AFRO]), (0, True))
        self.assertEqual(kit_slots.pick(queue, {}, [GUITAR]), (0, True))

    def test_documented_block_is_valid_and_splits_two_plus_one(self):
        slots = json.loads(DOC.read_text(encoding='utf-8'))['slots']
        self.assertEqual(kit_slots.check(slots, GENRES), (slots, []))
        self.assertEqual(sorted(tuple(s['genres']) for s in slots),
                         [(GUITAR,), (GUITAR,), (HOUSE, AFRO)])
        self.assertEqual(sorted(s['weekday'] for s in slots), [0, 2, 4])
        self.assertTrue(all((s['hour'], s['minute']) == (18, 0) for s in slots))


class SettingsSlotRuleTests(unittest.TestCase):
    def config(self, slots=RULES):
        return {'kit_preview': {'channel': 'c', 'genres': GENRES, 'slots': slots,
                                'cover_mode': 'manual'}}

    def panel_form(self, slots):
        """El formulario como lo arma el panel: solo día y hora."""
        return {'channel': 'c', 'genres': GENRES, 'cover_mode': 'manual', 'refs_root': '',
                'slots': [{k: s[k] for k in kit_slots.TIME_KEYS} for s in slots]}

    def saved(self, form_slots, config=None):
        settings = kit_settings.validate_settings(self.panel_form(form_slots))
        return kit_settings.apply_to_config(config or self.config(), settings)['kit_preview']['slots']

    def test_saving_from_the_panel_keeps_the_rules(self):
        self.assertEqual(self.saved(RULES), RULES)

    def test_rules_follow_day_and_time_when_rows_are_reordered(self):
        self.assertEqual(self.saved([RULES[1], RULES[0], RULES[2]]),
                         [RULES[1], RULES[0], RULES[2]])

    def test_changed_time_keeps_the_rule_of_its_row(self):
        moved = [RULES[0], {**RULES[1], 'weekday': 3, 'hour': 20}, RULES[2]]
        self.assertEqual(self.saved(moved), moved)

    def test_removed_row_does_not_pass_its_rule_to_another(self):
        self.assertEqual(self.saved([RULES[0], RULES[2]]), [RULES[0], RULES[2]])
        added = [RULES[0], {'weekday': 5, 'hour': 12, 'minute': 0}]
        self.assertEqual(self.saved(added, self.config(RULES[:1])), added)

    def test_unknown_slot_keys_survive(self):
        slots = [{**RULES[0], 'format': 'long'}]
        self.assertEqual(self.saved(slots, self.config(slots)), slots)

    def test_configs_without_rules_are_unchanged(self):
        plain = _slots(None, None, None)
        self.assertEqual(self.saved(plain, self.config(plain)), plain)

    def test_form_roundtrip_validates_and_normalizes_the_rule(self):
        form = kit_settings.form_from_config(self.config())
        form['slots'][0]['genres'] = [' Guitarras', 'guitarras']
        self.assertEqual(kit_settings.validate_settings(form)['slots'], RULES)

    def test_invalid_rules_are_rejected(self):
        for bad in ('guitarras', [], [''], [3], ['salsa']):
            with self.subTest(bad=bad), self.assertRaises(kit_settings.SettingsError) as caught:
                kit_settings.validate_settings(
                    {**self.panel_form(RULES), 'slots': [{**RULES[0], 'genres': bad}]})
            self.assertIn('Horario 1', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
