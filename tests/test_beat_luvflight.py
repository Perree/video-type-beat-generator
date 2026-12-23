import tempfile
import unittest
from pathlib import Path

from PIL import Image

from core import beat_blackwire_names as names
from core import beat_luvflight_seo as luvflight
from core.beat_render import compose
from core.beat_rotation import check_repeat
from core.beat_schema import identity
from core.beat_seo import build_snapshot, manual_profile, validate_snapshot
from core.beat_seo_store import prepare_seo
from core.beat_visual import options
from tests.test_beat_blackwire import Cloud

NOW = '2026-12-23T10:00:00+00:00'
TRACK = {'id': 'TK26802578', 'title': 'Young Nudy x Lucki Type Beat - vertigo', 'tags': ['lucki'],
         'bpm': 157, 'key': 'B♭m'}
TITLE = '[FREE] young nudy x lucki type beat – vertigo'
CHANNEL = {'id': 'luvflight', 'seo': luvflight.channel_seo()}


def snapshot(track=TRACK):
    job = {'id': 'j1', 'channel': 'luvflight', 'track_id': track['id'], 'cycle': 1,
           'slot': '2026-12-26T20:00:00-03:00'}
    return build_snapshot(job, track, CHANNEL, NOW)[0], job


def job(track=TRACK['id'], status='planned', day='2027-01-10', **extra):
    slot = day + 'T20:00:00-03:00'
    return dict(id=identity(track, 'luvflight', 1, slot), channel='luvflight', track_id=track, cycle=1,
                status=status, slot=slot, **extra)


def uploaded(track=TRACK['id'], day='2026-12-01', **extra):
    return job(track, 'uploaded', day, **extra)


class SeoTests(unittest.TestCase):
    def test_title_and_description(self):
        result, row = snapshot()
        self.assertEqual(result['selected']['title'], TITLE)
        text = result['selected']['description']
        self.assertTrue(text.startswith('💎 purchase: {url}\n\n📌 free for non-profit'))
        for part in ('must credit (prod. matwyre)', TITLE + '\n🥁 bpm: 157\n🎼 key: Bbm\n\n🌐',
                     'loop email: matwyreloops@gmail.com', '#freeyoungnudytypebeat',
                     '\n\nyoung nudy type beat, lucki type beat, '):
            self.assertIn(part, text)
        self.assertNotIn('BUY 2', text.upper())
        self.assertNotIn('prod. luvflight', text)
        self.assertLess(len(text), 4000)
        self.assertEqual(validate_snapshot(result, row), result)
        manual_profile(CHANNEL)

    def test_never_invents_bpm_or_key(self):
        bare = {'id': 'TK1', 'title': 'Lucki Type Beat - nitro', 'tags': []}
        text = snapshot(bare)[0]['selected']['description']
        self.assertNotIn('bpm:', text)
        self.assertNotIn('key:', text)
        self.assertIn('type beat – nitro\n\n🌐', text)
        only_key = snapshot(dict(bare, key='F♯m'))[0]['selected']['description']
        self.assertIn('nitro\n🎼 key: F#m\n\n🌐', only_key)

    def test_tags_fit_youtube_limit_and_match_description(self):
        chosen = snapshot()[0]['selected']
        tags = chosen['tags']
        self.assertLessEqual(sum(len(t) + (2 if ' ' in t else 0) for t in tags) + len(tags) - 1, 500)
        self.assertEqual(tags, luvflight.TAGS[:len(tags)])
        self.assertTrue(chosen['description'].endswith('\n\n' + ', '.join(tags)))

    def test_long_name_is_cut(self):
        self.assertLessEqual(len(luvflight.title(dict(TRACK, title='word ' * 30))), 100)


class NameBankTests(unittest.TestCase):
    def prepare(self, cloud, warnings=None):
        return prepare_seo(cloud, cloud.new, TRACK, CHANNEL, NOW,
                           on_warning=None if warnings is None else warnings.append)

    def bank(self):
        return names.load_bank(**names.LUVFLIGHT)

    def test_bank_is_lowercase_and_blackwire_keeps_its_own(self):
        self.assertEqual(self.bank()[0], 'really paid')
        self.assertGreater(len(self.bank()), 190)
        self.assertTrue(all(name == name.upper() for name in names.load_bank()))

    def test_first_upload_keeps_beatstars_name(self):
        cloud = Cloud([job()])
        self.assertEqual(self.prepare(cloud)['selected']['title'], TITLE)
        self.assertEqual(cloud.state['jobs'][cloud.new]['beat_name'], 'vertigo')

    def test_repeat_never_reuses_a_name_whatever_its_case(self):
        first, second, third = self.bank()[:3]
        cloud = Cloud([uploaded(), uploaded('TK2', '2026-11-01', beat_name=first.upper()),
                       uploaded('TK3', '2026-11-02', beat_name=second), job()])
        chosen = self.prepare(cloud)['selected']
        self.assertEqual(chosen['title'], TITLE.replace('vertigo', third))
        self.assertNotIn('vertigo', chosen['description'])

    def test_exhausted_bank_warns_and_reuses_the_oldest(self):
        bank = self.bank()
        days = ['2025-01-01' if i == 5 else '2026-%02d-%02d' % (1 + i // 28, 1 + i % 28)
                for i in range(len(bank))]
        rows = [uploaded('TK%d' % (i + 10), days[i], beat_name=name) for i, name in enumerate(bank)]
        warnings = []
        chosen = self.prepare(Cloud(rows + [uploaded(), job()]), warnings)
        self.assertEqual(warnings, [names.EXHAUSTED])
        self.assertTrue(chosen['selected']['title'].endswith('– ' + bank[5]))

    def test_repeat_of_a_hand_upload_passes_the_publish_barrier(self):
        hand = uploaded(day='2026-01-01', visual_snapshot={'path': '/a.jpg', 'sha256': 'a' * 64})
        cloud = Cloud([hand, job(visual_snapshot={'path': '/b.jpg', 'sha256': 'b' * 64})])
        self.prepare(cloud)
        check_repeat(cloud.state, cloud.state['jobs'][cloud.new], '2027-01-10T20:00:00-03:00')


class SquareFrameTests(unittest.TestCase):
    def test_centered_square_between_black_bars_without_text(self):
        spec = options({'visual': {'image_fit': 'square', 'plain_image': True}})
        for size in ((600, 1000), (1000, 1000), (1600, 900)):
            with self.subTest(size=size), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                Image.new('RGB', size, (220, 30, 30)).save(root / 'source.png')
                compose(root / 'source.png', 'Beat', root / 'frame.png', root / 'thumb.jpg',
                        plain=spec['plain_image'], fit=spec['image_fit'])
                with Image.open(root / 'frame.png') as frame:
                    self.assertEqual(frame.size, (1920, 1080))
                    self.assertEqual(frame.getbbox(), (420, 0, 1500, 1080))
                    # A single flat colour inside the square: nothing written over the photo.
                    self.assertEqual(len(frame.crop((420, 0, 1500, 1080)).getcolors()), 1)
                with Image.open(root / 'thumb.jpg') as thumb:
                    self.assertEqual(thumb.size, (1280, 720))
                    self.assertLess(max(thumb.getpixel((270, 360))), 5)
                    self.assertGreater(thumb.getpixel((290, 360))[0], 180)


if __name__ == '__main__':
    unittest.main()
