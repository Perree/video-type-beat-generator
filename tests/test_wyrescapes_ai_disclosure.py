"""WyreScapes declara el uso de IA (imágenes); los demás canales no cambian."""
from types import SimpleNamespace

import pytest

from core import wyrescapes_upload as wu
from core import youtube


def test_note_replaces_the_music_line_once():
    text = wu.build_description(f'rest.\n\n{wu.MUSIC_LINE}\n\nhow are you?')
    assert text == f'{wu.SPOTIFY_URL}\n\nrest.\n\n{wu.AI_NOTE}\n\nhow are you?'
    assert wu.build_description(text) == text


def test_note_is_appended_when_the_music_line_is_missing():
    assert wu.build_description('rest.') == f'{wu.SPOTIFY_URL}\n\nrest.\n\n{wu.AI_NOTE}'
    assert wu.build_description('') == f'{wu.SPOTIFY_URL}\n\n{wu.AI_NOTE}'


@pytest.mark.parametrize('options, declared', [({}, None), ({'synthetic_media': True}, True)])
def test_upload_declares_synthetic_media_only_when_asked(tmp_path, monkeypatch, options,
                                                         declared):
    bodies = []

    class Google:
        def videos(self):
            return self

        def insert(self, **kwargs):
            bodies.append(kwargs['body'])
            return SimpleNamespace(next_chunk=lambda: (None, {'id': 'video000001'}))

    monkeypatch.setattr(youtube, '_service', lambda creds: Google())
    monkeypatch.setattr(youtube, '_load_credentials', lambda *args: object())
    video = tmp_path / 'video.mp4'
    video.write_bytes(b'fixture')
    youtube.upload('channel', str(video), 'Fixture', **options)
    assert bodies[0]['status'].get('containsSyntheticMedia') is declared
