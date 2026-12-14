import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from core import channel_images as ci

BASE = 'https://i.pinimg.com/originals/aa/'


def jpeg(color, size=(800, 900)):
    out = io.BytesIO()
    Image.new('RGB', size, color).save(out, 'JPEG')
    return out.getvalue()


class FakeDropbox:
    def __init__(self, hashes=()):
        self.entries = [SimpleNamespace(content_hash=h) for h in hashes]
        self.uploaded = []

    def files_list_folder(self, folder):
        return SimpleNamespace(entries=self.entries, has_more=False, cursor=None)

    def files_upload(self, raw, path, mode, autorename):
        assert mode.is_add() and not autorename
        self.uploaded.append(path)
        return SimpleNamespace(content_hash=ci.content_hash(raw))


class ChannelImagesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / 'canal'

    def test_download_skips_bad_images(self):
        data = {BASE + 'a.jpg': jpeg('red'), BASE + 'b.jpg': jpeg('red'),
                BASE + 'c.jpg': jpeg('blue', (300, 300)), BASE + 'd.jpg': b'<html>'}
        urls = list(data) + ['https://example.com/x.jpg']
        saved, skipped = ci.download(urls, self.folder, get=data.__getitem__)
        self.assertEqual(saved, ['a.jpg'])
        self.assertEqual(len(skipped), 4)

    def test_sheet_and_upload(self):
        self.folder.mkdir()
        for name, color in (('a.jpg', 'red'), ('b.jpg', 'blue'), ('c.jpg', 'green')):
            (self.folder / name).write_bytes(jpeg(color))
        self.assertEqual(ci.sheet(self.folder, self.folder.with_suffix('.jpg')), 3)
        dbx = FakeDropbox([ci.content_hash(jpeg('red'))])
        uploaded, present = ci.upload(self.folder, '/r', dbx, skip={2})
        self.assertEqual((uploaded, present), (['c.jpg'], ['a.jpg']))
        self.assertEqual(dbx.uploaded, ['/r/c.jpg'])
        with self.assertRaises(ci.ImageError):
            ci.upload(self.folder, '/r', dbx, skip={9})

    def test_folders_per_kind(self):
        self.assertTrue(ci.remote_folder('beats', 'ey mat').endswith('/canales/ey mat/fondos'))
        self.assertTrue(ci.remote_folder('kits', 'x').endswith('/referencias/x/fondos'))
        self.assertTrue(ci.remote_folder('musica', 'x').endswith('/canales/x/imagenes'))
        with self.assertRaises(ci.ImageError):
            ci.remote_folder('beats', '../otro')


if __name__ == '__main__':
    unittest.main()
