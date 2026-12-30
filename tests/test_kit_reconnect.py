# -*- coding: utf-8 -*-
import unittest
from unittest import mock

from core import youtube
from scripts import kit_reconnect


class FakeCall:
    def __init__(self, data):
        self.data = data

    def execute(self):
        return self.data


def fake_youtube(owner):
    yt = mock.Mock()
    yt.channels().list.return_value = FakeCall(
        {'items': [{'id': 'UC1', 'snippet': {'title': 'Otro nombre'}}]})
    yt.videos().list.return_value = FakeCall({'items': [{'snippet': {'channelId': owner}}]})
    return yt


class RightChannelTest(unittest.TestCase):
    def check(self, owner, state):
        with mock.patch.object(youtube, '_service', return_value=fake_youtube(owner)), \
                mock.patch('google.oauth2.credentials.Credentials.from_authorized_user_info'):
            return kit_reconnect.is_right_channel('{}', 'WyreSounds', state)

    def test_uploaded_videos_decide(self):
        state = {'runs': [{'youtube_id': 'abc'}]}
        self.assertTrue(self.check('UC1', state))
        self.assertFalse(self.check('UC2', state))

    def test_without_videos_the_title_must_match(self):
        self.assertFalse(self.check('UC1', {}))


if __name__ == '__main__':
    unittest.main()
