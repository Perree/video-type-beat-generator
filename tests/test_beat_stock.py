"""Descanso propio por canal (rueda continua) y aviso de beats por terminarse."""
import unittest
from datetime import datetime, timedelta

from core import beat_stock
from core.beat_rotation import check_repeat, repeat_ready, rest_days
from core.beat_run_summary import build, clean
from core.beat_schedule import apply_plan, plan
from core.beat_schema import BA, migrate

NOW = datetime(2026, 12, 9, 1, tzinfo=BA)


def channel(**extra):
    return dict(id='c', active=True, priority=0, slots=[], youtube_channel_id='x',
                interval_schedule={'days': 3, 'anchor': '2026-12-10T10:00:00-03:00'}, **extra)


def used_state(count=16):
    """``count`` beats ya publicados, uno por día hasta el 6/12."""
    state = migrate({}, 'state')
    from core.beat_schema import identity
    for index in range(count):
        slot = (datetime(2026, 12, 6, 10, tzinfo=BA) - timedelta(days=count - 1 - index)).isoformat()
        job = dict(track_id=f't{index:02}', channel='c', cycle=1, slot=slot, status='uploaded')
        job['id'] = identity(job['track_id'], 'c', 1, slot)
        state['jobs'][job['id']] = job
    return state


TRACKS = [{'id': f't{i:02}', 'tags': []} for i in range(16)]


class StockTests(unittest.TestCase):
    def test_without_override_the_channel_stops(self):
        assert plan({'channels': [channel()]}, used_state(), TRACKS, NOW) == []


    def test_override_keeps_the_wheel_every_three_days(self):
        state = used_state()
        config = {'channels': [channel(repeat_rest_days=14)]}
        seen = []
        for run in range(60):
            added = plan(config, state, TRACKS, NOW + timedelta(days=run))
            apply_plan(state, added)
            for job in state['jobs'].values():
                if job['status'] == 'planned':
                    job['status'] = 'uploaded'
            seen += added
        days = sorted(datetime.fromisoformat(job['slot']).date() for job in seen)
        assert days[0].isoformat() == '2026-12-10'
        assert {(b - a).days for a, b in zip(days, days[1:])} == {3}
        assert all(job['repeat_rest_days'] == 14 and job['cycle'] >= 2 for job in seen)
        assert all(job['repeat'] for job in seen)
        new = plan(config, used_state(), TRACKS + [{'id': 't99', 'tags': []}], NOW)
        assert 'repeat' not in next(job for job in new if job['track_id'] == 't99')


    def test_upload_check_uses_the_publication_slot(self):
        history = [dict(id='a', channel='c', track_id='t', status='uploaded',
                        slot='2026-11-26T10:00:00-03:00')]
        slot = '2026-12-10T10:00:00-03:00'
        assert repeat_ready(history, 't', slot, rest=timedelta(days=14))
        assert not repeat_ready(history, 't', slot)
        job = dict(id='b', channel='c', track_id='t', status='planned', slot=slot)
        state = {'jobs': {'a': history[0], 'b': job}, 'attempts': {}}
        with self.assertRaisesRegex(ValueError, 'repeat_not_ready'):
            check_repeat(state, job, NOW)
        job['repeat_rest_days'] = 14
        # Pasa el descanso y llega al siguiente control (imagen distinta).
        with self.assertRaisesRegex(ValueError, 'previous_image_unknown'):
            check_repeat(state, job, NOW)


    def test_invalid_rest_is_rejected(self):
        for value in (0, 181, '14', True, None):
            with self.assertRaisesRegex(ValueError, 'invalid_repeat_rest_days'):
                rest_days({'repeat_rest_days': value})


    def test_warnings(self):
        state = used_state(10)
        ids = [t['id'] for t in TRACKS]
        cases = [(channel(), ids[:12], 'beats_running_low', 2),
                 (channel(), ids[:10], 'beats_exhausted', 0),
                 (channel(repeat_rest_days=14), ids[:10], 'beats_repeating', 0)]
        for ch, tracks, code, fresh in cases:
            summary = {}
            beat_stock.warn(summary, ch, tracks, state)
            assert summary['stock'] == code and summary['fresh_beats'] == fresh
            text = build({'c': clean(summary, 'c')}, ['c'])
            assert text.startswith('AVISO DE BEATS:\n- c: ') and f'(nuevos: {fresh})' in text
        quiet = {}
        beat_stock.warn(quiet, channel(), ids, state)
        assert quiet == {}


    def test_few_images_warn_but_never_stop(self):
        class Assets:
            def __init__(self, n): self.n = n
            def list_images(self, folder):
                if self.n is None: raise RuntimeError('dropbox')
                return [folder] * self.n
        ch = channel(dropbox_images={'a': '/x', 'b': '/y'})
        summary = {}
        beat_stock.warn_images(summary, ch, Assets(31))
        assert summary == {'images': 31, 'image_stock': 'images_running_low'}
        text = build({'c': clean(summary, 'c')}, ['c'])
        assert 'AVISO DE BEATS:' in text and '(hay 31)' in text
        for assets, ch2 in ((Assets(50), ch), (Assets(None), ch), (Assets(3), channel())):
            quiet = {}
            beat_stock.warn_images(quiet, ch2, assets)
            assert quiet == {}


if __name__ == '__main__':
    unittest.main()
