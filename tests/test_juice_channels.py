import json
import tempfile
import unittest
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageChops

from core import beat_blackwire_names, beat_chat_bubble as bubble, juice_beats
from core import beat_juice_seo as seo, beat_seo, beat_seo_store
from core import beat_start
from core.beat_cloud import BeatCloud
from core.beat_daily import run_daily
from core.beat_fakes import MemoryDropbox
from core.beat_schedule import plan
from core.beat_schema import migrate
from core.beat_selection import eligible_tracks
from core.beat_render import compose
from core.beat_visual import image_focus_x, options

DOCS = Path(__file__).resolve().parent.parent / 'docs'
CHANNELS = [json.loads((DOCS / f'{slug}.channel.json').read_text(encoding='utf-8'))
            for slug in ('kissxcurse', 'vltnights')]
BANNED = ('bed', 'sleep', 'tonight', 'night together', 'stay the night', 'kiss me',
          'your place', 'my place', 'shower', 'naked')


def track(tid, title='Broken', tags=('juice wrld',), duration=160.0):
    return {'id': tid, 'title': title, 'tags': list(tags), 'duration': duration, 'active': True}


class SelectionTests(unittest.TestCase):
    def test_channels_never_share_a_beat(self):
        tracks = [track(tid) for tid in juice_beats.ranking()] + [track(f'TK{n}') for n in range(1, 40)]
        a, b = ({t['id'] for t in eligible_tracks(channel, tracks)} for channel in CHANNELS)
        self.assertFalse(a & b)
        self.assertEqual(a | b, {t['id'] for t in tracks})
        self.assertLessEqual(abs(len(a) - len(b)), 5)

    def test_duration_tag_and_genre_filters(self):
        ok = track('TK10')
        self.assertTrue(juice_beats.playable(ok))
        for bad in (track('TK10', duration=149.0), track('TK10', duration=181.0),
                    track('TK10', duration=None), track('TK10', tags=('iann dior',)),
                    track('TK10', title='house type beat - gold skies'),
                    track('TK10', title='KHEA x Asan Type Beat')):
            self.assertFalse(juice_beats.playable(bad), bad)

    def test_new_beats_first_then_most_played(self):
        ranked = list(juice_beats.ranking())
        channel = dict(CHANNELS[0], active=True)
        tracks = [track(ranked[i]) for i in (4, 0, 2)] + [track('TK2')]
        config = migrate({'channels': [channel]}, 'config')
        jobs = plan(config, {}, tracks, datetime(2027, 1, 4, tzinfo=timezone.utc))
        self.assertEqual([j['track_id'] for j in jobs[:4]], ['TK2', ranked[0], ranked[2], ranked[4]])


class CalendarTests(unittest.TestCase):
    def test_nothing_is_uploaded_before_the_start_date(self):
        cloud = BeatCloud(MemoryDropbox(), sleep=lambda _: None)
        cloud.write('config', migrate({'channels': CHANNELS}, 'config'), None)

        def forbidden(*args, **kwargs):
            raise AssertionError('uploaded before upload_from')

        for channel, last in zip(CHANNELS, ('2027-01-03T17:59:00-03:00', '2027-01-05T17:59:00-03:00')):
            summary = run_daily(cloud, channel['id'], None, forbidden, 'unused',
                                clock=lambda: datetime.fromisoformat(last))
            self.assertEqual((summary['blocked'], summary['planned'], summary['uploaded']), (1, 0, 0))
            self.assertFalse(beat_start.waiting(channel, channel['upload_from']))

    def test_one_starts_monday_and_the_other_wednesday(self):
        tracks = [track(tid) for tid in juice_beats.ranking()]
        cards = [dict(channel, active=True) for channel in CHANNELS]
        config = migrate({'channels': cards}, 'config')
        jobs = plan(config, {}, tracks, datetime(2026, 12, 29, tzinfo=timezone.utc))
        for cid, day, hour in (('kissxcurse', 4, 16), ('vltnights', 6, 20)):
            slots = sorted(datetime.fromisoformat(j['slot']).astimezone(timezone(timedelta(hours=-3)))
                           for j in jobs if j['channel'] == cid)
            first = datetime(2027, 1, day, hour, tzinfo=timezone(timedelta(hours=-3)))
            self.assertEqual(slots[:3], [first + timedelta(days=d) for d in range(3)])
        self.assertEqual(len({j['track_id'] for j in jobs}), len(jobs))


class BankTests(unittest.TestCase):
    def test_channels_never_share_a_name(self):
        bank = beat_seo_store.NAME_BANKS[seo.MODE]
        picked = {}
        for channel in ('kissxcurse', 'vltnights'):
            state = {'jobs': {}}
            for n in range(96):
                job = {'id': str(n), 'channel': channel, 'track_id': 'TK1', 'status': 'uploaded',
                       'slot': f'2027-01-04T16:00:{n % 60:02d}-03:00'}
                job['beat_name'] = beat_blackwire_names.choose(state, job, track('TK1'), **bank)[0]
                state['jobs'][job['id']] = job
            picked[channel] = {j['beat_name'] for j in state['jobs'].values()}
            self.assertEqual(len(picked[channel]), 96)
        self.assertFalse(picked['kissxcurse'] & picked['vltnights'])

    def test_every_name_has_two_clean_lines(self):
        lines = bubble.lines()
        names = beat_blackwire_names.load_bank(beat_blackwire_names.JUICE['path'], str)
        self.assertEqual(names, list(lines))
        self.assertGreaterEqual(len(names), 190)
        for name, texts in lines.items():
            joined = ' '.join((name,) + texts).lower()
            for word in BANNED:
                self.assertNotRegex(joined, rf'\b{word}\b', name)
            self.assertTrue(all(len(t) <= 40 for t in texts), name)

    def test_beatstars_name_is_never_used(self):
        bank = beat_seo_store.NAME_BANKS[seo.MODE]
        picked = []
        for channel in ('kissxcurse', 'vltnights'):
            job = {'id': 'x', 'channel': channel, 'track_id': 'TK1'}
            name, _ = beat_blackwire_names.choose({'jobs': {}}, job, track('TK1', 'Still Awake'), **bank)
            self.assertIn(name, bubble.lines())
            picked.append(name)
        self.assertNotEqual(*picked)


class SeoTests(unittest.TestCase):
    def test_snapshot_uses_the_bank_name(self):
        channel = CHANNELS[0]
        beat = dict(track('TK7', 'SECRET BEATSTARS NAME'), bpm=140, key='C')
        job = {'id': 'j', 'track_id': 'TK7', 'channel': 'kissxcurse', 'cycle': 1,
               'slot': '2027-01-05T16:00:00-03:00', 'beat_name': 'Left On Read'}
        snapshot, _ = beat_seo.build_snapshot(job, beat, channel, '2027-01-01T00:00:00+00:00')
        chosen = snapshot['selected']
        self.assertRegex(chosen['title'], r'^\(FREE\) Juice WRLD x Melodic Type Beat - "Left On Read" \| .+ Trap Beat$')
        self.assertTrue(chosen['description'].startswith(chosen['title']))
        self.assertIn('BPM: 140', chosen['description'])
        self.assertNotIn('SECRET', chosen['title'] + chosen['description'])
        self.assertLessEqual(len(','.join(chosen['tags'])), 500)
        beat_seo.validate_snapshot(snapshot, job)


class BubbleTests(unittest.TestCase):
    def test_styles_rotate_one_per_video(self):
        slots = [f'2027-01-{d:02d}T16:00:00-03:00' for d in range(1, 10)]
        self.assertEqual(Counter(bubble.style_for(s) for s in slots), {'A': 3, 'B': 3, 'C': 3})
        self.assertTrue(all(bubble.style_for(s) != bubble.style_for(s, 1) for s in slots))

    def test_each_style_draws_on_the_frame_and_thumbnail(self):
        with tempfile.TemporaryDirectory() as folder:
            frame, thumb = Path(folder) / 'f.png', Path(folder) / 't.jpg'
            base = Image.new('RGB', (1920, 1080), (20, 40, 80))
            drawn = []
            for style in bubble.STYLES:
                base.save(frame)
                bubble.apply_bubble(frame, thumb, 'Left On Read', style)
                with Image.open(frame) as picture:
                    self.assertEqual(picture.size, (1920, 1080))
                    self.assertIsNotNone(ImageChops.difference(picture.convert('RGB'), base).getbbox())
                    drawn.append(picture.tobytes())
                with Image.open(thumb) as picture:
                    self.assertEqual(picture.size, (1280, 720))
            self.assertEqual(len(set(drawn)), 3)

    def test_bubbles_stay_inside_the_photo_between_the_black_bars(self):
        black = Image.new('RGB', (1920, 1080), 'black')
        for style in bubble.STYLES:
            for first, second in bubble.lines().values():
                box = bubble.draw_bubble(black, style, first, second).getbbox()
                self.assertTrue(344 <= box[0] and box[2] <= 1576, (style, first, second, box))

    def test_horizontal_focus_moves_the_fixed_bars_crop(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'a.png'
            half = Image.new('RGB', (1920, 1080), 'red')
            half.paste(Image.new('RGB', (960, 1080), 'blue'), (960, 0))
            half.save(source)
            colors = []
            for x in (0, 1):
                compose(source, 'x', Path(folder) / 'f.png', Path(folder) / 't.jpg', plain=True,
                        fit='fixed_bars', focus_x=x)
                with Image.open(Path(folder) / 'f.png') as frame:
                    colors.append(frame.getpixel((960 + 100, 500)))
                    self.assertEqual(frame.getpixel((100, 500)), (0, 0, 0))
            self.assertEqual(colors, [(255, 0, 0), (0, 0, 255)])
        spec = options(CHANNELS[0])
        name = next(iter(spec['image_focus_x_by_file']))
        self.assertEqual(image_focus_x(spec, '/x/' + name.upper()), spec['image_focus_x_by_file'][name])
        self.assertEqual(image_focus_x(spec, 'other.jpg'), .5)

    def test_unknown_name_and_options_are_rejected(self):
        with self.assertRaises(ValueError):
            bubble.apply_bubble('none.png', 'none.jpg', 'Nope', 'A')
        with self.assertRaises(ValueError):
            bubble.bubble_options({'shift': 3})

    def test_cards_are_valid(self):
        config = migrate({'channels': CHANNELS}, 'config')
        for channel in config['channels']:
            self.assertIn('chat_bubble', options(channel))
            beat_seo.manual_profile(channel)


if __name__ == '__main__':
    unittest.main()
