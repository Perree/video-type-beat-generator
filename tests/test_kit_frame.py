"""Cuadro uniforme de Loops (``kit_preview.frame``): recorte, tamaño fijo, nombre y logo."""
import io
import os
import random
import sys
import tempfile
import unittest
from datetime import datetime
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for path in (ROOT, os.path.join(ROOT, 'scripts')):
    if path not in sys.path:
        sys.path.insert(0, path)

from PIL import Image, ImageChops

import smoke_kit_weekly as weekly
from core import kit_art, kit_frame, kit_source, youtube
from run_kit_preview import run_preview

LOGO = 'assets/wyresounds_logo.png'


def _image(path, size, color=(200, 40, 40)):
    Image.new('RGB', size, color).save(path)
    return path


def _config(**over):
    return kit_frame.settings(over)


class SettingsTests(unittest.TestCase):
    def test_off_without_key_or_disabled(self):
        for raw in (None, False, {'enabled': False}):
            with self.subTest(raw=raw):
                self.assertIsNone(kit_frame.settings(raw))
                self.assertIsNone(kit_frame.for_video(raw, 'no-existe.png', 'X', 'nada'))

    def test_empty_object_turns_it_on_without_logo(self):
        cfg = kit_frame.settings({})
        self.assertEqual(cfg['position'], 'bottom')
        self.assertEqual(cfg['name']['font'], 'great_vibes')
        self.assertEqual(cfg['logo']['path'], '')

    def test_partial_override_keeps_the_rest(self):
        cfg = _config(name={'size': 150}, logo={'path': LOGO})
        self.assertEqual((cfg['name']['size'], cfg['name']['min_size']), (150, 120))
        self.assertEqual(cfg['logo']['corner'], 'top_right')

    def test_bad_values(self):
        for raw in ('si', {'position': 'x'}, {'name': {'font': 'comic'}},
                    {'logo': {'corner': 'middle'}}):
            with self.subTest(raw=raw), self.assertRaises(kit_frame.KitFrameError):
                kit_frame.settings(raw)


class CropTests(unittest.TestCase):
    def test_portrait_is_cut_towards_the_top(self):
        img = Image.new('RGB', (100, 200), (0, 0, 0))
        img.paste((255, 0, 0), (0, 0, 100, 40))       # la "cara", arriba
        out = kit_frame.square_crop(img, 100, 0.15)   # recorta 15 px arriba
        self.assertEqual(out.size, (100, 100))
        self.assertEqual(out.getpixel((50, 10)), (255, 0, 0))
        centered = kit_frame.square_crop(img, 100, 0.5)
        self.assertEqual(centered.getpixel((50, 10)), (0, 0, 0))

    def test_landscape_is_centered(self):
        img = Image.new('RGB', (300, 100), (0, 0, 0))
        img.paste((0, 255, 0), (100, 0, 200, 100))
        out = kit_frame.square_crop(img, 100, 0.15)
        self.assertEqual(out.getpixel((2, 50)), (0, 255, 0))
        self.assertEqual(out.getpixel((97, 50)), (0, 255, 0))


class SourceImageTests(unittest.TestCase):
    def test_crop_exception_by_file_name(self):
        cfg = _config(crop_by_file={'Foto.JPG': 0.7})
        self.assertEqual(kit_frame.crop_for(cfg, os.path.join('a', 'foto.jpg')), 0.7)
        self.assertEqual(kit_frame.crop_for(cfg, 'otra.jpg'), cfg['crop_top'])

    def test_dropbox_mode_hands_over_the_original_only_with_frame(self):
        chosen = [{'name': 'vertical.png', 'path': '/refs/g/vertical.png'}]
        art = {'refs_root': '/refs', 'genre': 'g'}

        def fetch(items, dest):
            return [_image(os.path.join(dest, 'vertical.png'), (300, 500))]
        for extra, expected in (({}, ('kit_free.png', (1024, 1024))),
                                ({'frame': {}}, ('vertical.png', (300, 500)))):
            with self.subTest(extra=extra),                     tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp,                     mock.patch.object(kit_art, 'dropbox_candidates', return_value=chosen),                     mock.patch('sys.stdout', new_callable=io.StringIO):
                path, refs = kit_art.dropbox_image({'art': art, **extra}, None,
                                                   random.Random(1), tmp, fetch=fetch)
                with Image.open(path) as image:
                    self.assertEqual((os.path.basename(path), image.size), expected)
                self.assertEqual(len(refs), 1)


class NameTests(unittest.TestCase):
    def test_uppercase_words_are_capitalized(self):
        cases = {'MIDNIGHT': 'Midnight', 'ESTAMOS BIEN': 'Estamos Bien', '999': '999',
                 'Lucid Dreams': 'Lucid Dreams', 'R&B AFRO Guitars': 'R&B Afro Guitars',
                 '': ''}
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(kit_frame.display_text(raw), expected)

    def test_short_name_stays_in_one_big_line(self):
        cfg = _config()['name']
        lines, font, key = kit_frame.fit_name('Midnight', cfg, 900)
        self.assertEqual((lines, font.size, key), (['Midnight'], cfg['size'], 'great_vibes'))

    def test_long_names_shrink_wrap_or_change_font_and_always_fit(self):
        cfg = _config()['name']
        for name in ('Take Me Back', 'R&B Afro Guitars Bundle Pack',
                     'Un Nombre Larguisimo Que No Entra Nunca En Dos Lineas De La Cursiva',
                     'Supercalifragilisticoespialidoso' * 2):
            with self.subTest(name=name):
                lines, font, _ = kit_frame.fit_name(name, cfg, 900)
                self.assertLessEqual(max(font.getlength(s) for s in lines), 900)
                self.assertEqual(' '.join(lines), name)
        _, _, key = kit_frame.fit_name('Supercalifragilisticoespialidoso' * 2, cfg, 900)
        self.assertEqual(key, 'oswald')


class ComposeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)

    def path(self, name):
        return os.path.join(self.tmp.name, name)

    def render(self, size, cfg, name='999', out='frame.png'):
        source = _image(self.path('src.png'), size)
        kit_frame.compose(source, name, self.path(out), cfg)
        with Image.open(self.path(out)) as image:
            return image.convert('RGB')

    def test_every_input_gives_the_same_square(self):
        for position, place in kit_frame.POSITIONS.items():
            cfg = _config(position=position, name={'enabled': False})
            left = (1920 - place['square']) // 2
            top, side = place['square_top'], place['square']
            for size in ((600, 1400), (1600, 700), (500, 500)):
                with self.subTest(position=position, size=size):
                    frame = self.render(size, cfg)
                    self.assertEqual(frame.size, (1920, 1080))
                    # Dentro del cuadrado el color original; afuera, el fondo oscurecido.
                    for point in ((left + 3, top + 3), (left + side - 4, top + side - 4)):
                        self.assertEqual(frame.getpixel(point), (200, 40, 40))
                    self.assertLess(frame.getpixel((left - 60, 540))[0], 120)

    def test_name_changes_only_the_area_around_it(self):
        for position, place in kit_frame.POSITIONS.items():
            with self.subTest(position=position):
                plain = self.render((800, 800), _config(position=position,
                                                        name={'enabled': False}), out='a.png')
                named = self.render((800, 800), _config(position=position),
                                    name='ESTAMOS BIEN', out='b.png')
                diff = ImageChops.difference(plain, named).point(
                    lambda v: 255 if v > 60 else 0).getbbox()
                self.assertIsNotNone(diff)
                self.assertLessEqual(abs((diff[0] + diff[2]) / 2 - 960), 40)
                self.assertLessEqual(abs((diff[1] + diff[3]) / 2 - place['name_y']), 70)

    def test_logo_goes_to_the_chosen_corner(self):
        boxes = {'top_left': (40, 40), 'bottom_right': (1920 - 191, 1080 - 191)}
        for corner, (x, y) in boxes.items():
            with self.subTest(corner=corner):
                plain = self.render((800, 800), _config(name={'enabled': False}), out='a.png')
                logo = self.render((800, 800), _config(
                    name={'enabled': False}, logo={'path': LOGO, 'corner': corner}), out='b.png')
                box = ImageChops.difference(plain, logo).getbbox()
                self.assertGreaterEqual(box[0], x - 2)
                self.assertGreaterEqual(box[1], y - 2)
                self.assertLessEqual(box[2] - box[0], 153)
                self.assertLessEqual(box[3] - box[1], 151)

    def test_notice_goes_on_the_image_above_the_youtube_player_bar(self):
        text = ('By downloading this kit, you agree to the Terms of Use\n'
                'listed in the description. Please read them first.')
        cfg = _config(name={'enabled': False}, notice={'text': text})
        place = kit_frame.layout(cfg)
        # La imagen sigue centrada y del mismo tamaño que sin aviso.
        self.assertEqual((place['square'], place['square_top']), (972, 54))
        plain = self.render((800, 800), _config(name={'enabled': False}), out='a.png')
        frame = self.render((800, 800), cfg, out='b.png')
        box = frame.convert('L').point(lambda v: 255 if v > 190 else 0).crop(
            (474, 700, 1446, 1080)).getbbox()
        left, top, right, bottom = box[0] + 474, box[1] + 700, box[2] + 474, box[3] + 700
        self.assertLessEqual(abs((left + right) / 2 - 960), 6)
        self.assertGreater(left, (1920 - place['square']) // 2)
        self.assertLess(right, (1920 + place['square']) // 2)
        self.assertGreater(top, 850)
        self.assertLess(bottom, 1080 - 120)
        self.assertEqual(plain.getpixel((960, 200)), frame.getpixel((960, 200)))

    def test_thumbnail_leaves_the_notice_out_unless_asked(self):
        source = _image(os.path.join(self.tmp.name, 'src.png'), (800, 800))
        for wanted in (False, True):
            with self.subTest(thumbnail=wanted):
                frame, thumb = kit_frame.for_video(
                    {'notice': {'text': 'Terms of Use', 'thumbnail': wanted}}, source, '999',
                    self.tmp.name)
                with Image.open(frame) as a, Image.open(thumb) as b:
                    band = (600, 885, 1320, 940)
                    diff = ImageChops.difference(a.convert('RGB').crop(band),
                                                 b.convert('RGB').crop(band))
                    changed = diff.convert('L').point(lambda v: 255 if v > 90 else 0).getbbox()
                    self.assertEqual(changed is None, wanted)
                    # Fuera del aviso son la misma imagen.
                    top = ImageChops.difference(a.convert('RGB').crop((0, 0, 1920, 860)),
                                                b.convert('RGB').crop((0, 0, 1920, 860)))
                    self.assertLess(max(high for _, high in top.getextrema()), 40)

    def test_name_stays_above_the_notice(self):
        for name in ('Cyprus', 'Lucid Dreams', 'Estamos Bien', '999'):
            with self.subTest(name=name):
                cfg = _config(notice={'text': 'una linea\ndos lineas'})
                quiet = {**cfg, 'name': {**cfg['name'], 'enabled': False}}
                without = self.render((800, 800), quiet, out='a.png')
                named = self.render((800, 800), cfg, name=name, out='b.png')
                letters = ImageChops.difference(without, named).convert('L').point(
                    lambda v: 255 if v > 120 else 0).getbbox()
                self.assertLess(letters[3], cfg['notice']['y'] - 20)

    def test_blank_notice_keeps_the_layout_and_bad_font_is_rejected(self):
        for position in kit_frame.POSITIONS:
            cfg = _config(position=position, notice={'text': ' '})
            self.assertEqual(kit_frame.layout(cfg), kit_frame.POSITIONS[position])
        with self.assertRaises(kit_frame.KitFrameError):
            kit_frame.settings({'notice': {'font': 'comic'}})

    def test_missing_logo_file_is_an_error(self):
        with self.assertRaises(kit_frame.KitFrameError):
            self.render((300, 300), _config(logo={'path': 'assets/no-existe.png'}))

    def test_exif_rotation_is_applied_and_thumbnail_comes_from_the_frame(self):
        source = self.path('rot.jpg')
        image = Image.new('RGB', (400, 200), (0, 0, 200))
        exif = image.getexif()
        exif[274] = 6  # girar 90°
        image.save(source, exif=exif)
        frame, thumb = kit_frame.for_video({}, source, 'CYPRUS', self.tmp.name)
        with Image.open(frame) as a, Image.open(thumb) as b:
            self.assertEqual((a.size, b.size, b.format), ((1920, 1080), (1920, 1080), 'JPEG'))


class WiringTests(unittest.TestCase):
    """El worker semanal y el preview usan el cuadro solo si la config lo pide."""

    def setUp(self):
        self.out = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.out.cleanup)

        for target, name, fake in ((kit_source, 'download_pack_files', weekly._fake_download),
                                   (youtube, 'upload', weekly._fake_upload)):
            patcher = mock.patch.object(target, name, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        weekly._reset()

    def test_weekly_uses_the_uniform_frame_with_the_kit_name(self):
        rendered = []

        def render(image, wavs, output):
            with Image.open(image) as frame:
                rendered.append((os.path.basename(image), frame.size))
            return weekly._fake_render(image, wavs, output)
        config = weekly._config(self.out.name)
        config['kit_preview']['frame'] = {'logo': {'path': LOGO}}
        photo = _image(os.path.join(self.out.name, 'foto.png'), (700, 1200))
        packs = [{**p, 'images': [{'name': 'foto.png', 'path': photo, 'source': 'local'}]}
                 for p in weekly._packs()]
        with mock.patch.object(kit_frame, 'compose', wraps=kit_frame.compose) as compose:
            code, _ = weekly._run(weekly.FakeDropbox(), weekly.FakeTelegram(), self.out.name,
                                  config=config, extra_hooks={
                                      'render_fn': render,
                                      'list_packs_fn': lambda *_a, **_k: packs})
        self.assertEqual(code, 0)
        self.assertEqual(rendered, [('kit_frame.png', (1920, 1080))] * 3)
        self.assertTrue({call.args[1] for call in compose.call_args_list}
                        <= set(weekly.PACK_NAMES))

    def test_preview_uses_frame_and_ignores_it_when_absent(self):
        source = _image(os.path.join(self.out.name, 'bg.png'), (900, 600))
        pack = [{'name': 'CYPRUS - Melodic (Loop Kit)', 'dropbox_path': '/k/c',
                 'loops': [{'name': 'a.wav', 'path': '/k/c/a.wav'}],
                 'images': [{'name': 'bg.png', 'path': source, 'source': 'local'}]}]
        for extra in ({}, {'frame': {}}):
            with self.subTest(extra=extra):
                seen = {}

                def render(image, wavs, output):
                    seen['render'] = image
                    return output

                def publish(channel, video, thumbnail, *args, **kw):
                    seen['thumb'] = thumbnail and os.path.basename(thumbnail)
                    return {'youtube_id': 'x', 'title': 't'}
                with mock.patch.object(kit_frame, 'compose', wraps=kit_frame.compose) as compose, \
                        mock.patch('sys.stdout', new_callable=io.StringIO):
                    run_preview(
                        app_config={'kit_preview': {'dropbox_root': '/k', **extra}},
                        channel='c', channel_templates={}, now=datetime(2026, 11, 1, 10),
                        seed=1, db_path=os.path.join(self.out.name, f'{len(extra)}.db'),
                        list_packs_fn=lambda *_a, **_k: pack, render_fn=render,
                        publish_fn=publish,
                        trim_fn=lambda src, dest, **_k: open(dest, 'wb').close(),
                        output_dir=self.out.name)
                if extra:
                    self.assertEqual(compose.call_args.args[1], 'CYPRUS')
                    self.assertEqual(seen['thumb'], 'kit_thumb.jpg')
                else:
                    compose.assert_not_called()
                    self.assertEqual((seen['render'], seen['thumb']), (source, None))


if __name__ == '__main__':
    unittest.main()
