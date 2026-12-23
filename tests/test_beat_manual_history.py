"""Hand uploads without a known image, and image/video turns on an every-N-days calendar."""
import unittest

from core.beat_rotation import changed_image, check_repeat, publication_visual
from core.beat_visual_schedule import job_options


def state(manual=True):
    old = {'id': 'old', 'channel': 'c', 'track_id': 'TK1', 'status': 'uploaded',
           'slot': '2026-11-21T17:00:00-03:00'}
    if manual:
        old['manual_upload'] = True
    new = {'id': 'new', 'channel': 'c', 'track_id': 'TK1', 'status': 'planned',
           'slot': '2027-01-05T08:00:00-03:00', 'repeat_rest_days': 14,
           'beat_name': 'ABYSS', 'seo_snapshot': {'selected': {}}}
    return {'jobs': {'old': old, 'new': new}}


class ManualHistoryTests(unittest.TestCase):
    def test_manual_upload_allows_repeat_without_previous_image(self):
        data = state()
        check_repeat(data, data['jobs']['new'], '2027-01-03T08:00:00-03:00')
        rows = [{'path': '/a.jpg'}]
        self.assertEqual(changed_image(rows, data, data['jobs']['new']), rows)

    def test_automatic_upload_still_requires_the_image(self):
        data = state(manual=False)
        with self.assertRaisesRegex(ValueError, 'previous_image_unknown'):
            publication_visual(data, data['jobs']['old'])

    def test_manual_upload_with_known_image_keeps_the_barrier(self):
        data = state()
        data['jobs']['old']['visual_snapshot'] = {'path': '/a.jpg'}
        with self.assertRaisesRegex(ValueError, 'repeat_image_exhausted'):
            changed_image([{'path': '/a.jpg'}], data, data['jobs']['new'])


class IntervalAlternationTests(unittest.TestCase):
    def test_image_and_video_take_turns(self):
        channel = {'slots': [], 'visual': {'mode': 'alternate'},
                   'interval_schedule': {'days': 3, 'anchor': '2026-12-24T08:00:00-03:00'}}
        modes = [job_options(channel, {'slot': f'{day}T08:00:00-03:00'})['mode']
                 for day in ('2026-12-24', '2026-12-27', '2026-12-30', '2027-01-02')]
        self.assertEqual(modes, ['image', 'video', 'image', 'video'])


if __name__ == '__main__':
    unittest.main()
