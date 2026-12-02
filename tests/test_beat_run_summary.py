import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import beat_run_summary as rs


class RunSummaryTests(unittest.TestCase):
    def test_write_and_read_roundtrip_is_sanitized(self):
        with tempfile.TemporaryDirectory() as folder:
            rs.write_summary({'uploaded': 3, 'failed': 1, 'error': 'SECRET', 'url': 'https://x.invalid',
                              'reasons': {'youtube_quota': 1, 'Bad Code': 2, 'other_code': 'SECRET'}},
                             'ey-mat', folder)
            data = json.loads((Path(folder) / 'ey-mat.json').read_text())
            self.assertEqual((data['slug'], data['uploaded'], data['failed']), ('ey-mat', 3, 1))
            self.assertEqual(data['reasons'], {'youtube_quota': 1})
            self.assertNotIn('error', data)
            self.assertNotIn('url', data)
            self.assertEqual(rs.read_summaries(folder)['ey-mat'], data)

    def test_invalid_slug_is_refused_and_bad_files_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                rs.write_summary({}, '../x', folder)
            (Path(folder) / 'a.json').write_text('not json')
            (Path(folder) / 'Bad Name.json').write_text('{}')
            self.assertEqual(rs.read_summaries(folder), {})

    def test_expected_channels_parses_matrix(self):
        self.assertEqual(rs.expected_channels('[{"channel":"a"},{"channel":"b-1"},{"channel":"A!"}]'), ['a', 'b-1'])
        self.assertEqual(rs.expected_channels('garbage'), [])

    def test_message_summarizes_and_flags_missing(self):
        summaries = {'a': rs.clean({'uploaded': 14}, 'a'),
                     'b': rs.clean({'uploaded': 2, 'failed': 1, 'blocked': 1,
                                    'reasons': {'youtube_token_expired': 1}}, 'b')}
        text = rs.build(summaries, ['a', 'b', 'c'])
        self.assertIn('Type Beats daily — 3 canales, 16 subidos, 1 fallidos, 1 sin resumen', text)
        self.assertIn('a: subidos 14\n', text)
        self.assertIn('b: subidos 2, fallidos 1, bloqueados 1', text)
        self.assertIn('c: sin resumen (cancelado o colgado)', text)
        self.assertNotIn('a: subidos 14, ', text)

    def test_actions_go_first_with_slug(self):
        summaries = {'b': rs.clean({'failed': 1, 'reasons': {'youtube_token_expired': 1}}, 'b')}
        text = rs.build(summaries, ['b'])
        if rs.action_lines(['youtube_token_expired']):
            self.assertTrue(text.startswith('ACCIÓN NECESARIA:'))
            self.assertIn('[b]', text.split('Type Beats daily')[0])

    def test_pilot_prefix(self):
        text = rs.build({'a': rs.clean({'uploaded': 1, 'private_pilot': True}, 'a')}, ['a'])
        self.assertTrue(text.startswith('Type Beats PRIVATE PILOT — 1 canales'))

    def test_long_message_is_truncated(self):
        slugs = [f'canal-{i:03d}' + 'x' * 30 for i in range(100)]
        text = rs.build({}, slugs)
        self.assertLessEqual(len(text), 4096)
        self.assertIn('canales más', text)

    def test_main_sends_one_message(self):
        sent = []
        with tempfile.TemporaryDirectory() as folder:
            rs.write_summary({'uploaded': 1}, 'a', folder)
            env = {'BEAT_TELEGRAM_TOKEN': '123:abc', 'BEAT_TELEGRAM_CHAT_ID': '456',
                   'BEAT_SUMMARY_DIR': folder, 'BEAT_EXPECTED_MATRIX': '[{"channel":"a"}]'}
            with patch.object(rs.Telegram, 'send_text', lambda self, text: sent.append(text)):
                self.assertEqual(rs.main(env), 0)
        self.assertEqual(len(sent), 1)
        self.assertIn('a: subidos 1', sent[0])

    def test_main_requires_telegram_config(self):
        with self.assertRaises(ValueError):
            rs.main({})


if __name__ == '__main__':
    unittest.main()
