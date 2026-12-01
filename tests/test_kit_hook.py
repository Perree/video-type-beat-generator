"""Gancho de la descripción: si no sale, el aviso dice por qué, sin datos privados."""
import io
import json
import os
import sys
import unittest
import urllib.error
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import kit_http, kit_llm, kit_seo

CFG = {'base_url': 'https://api.openai.com/v1', 'model': 'm'}
KEY = 'CLAVE-SECRETA'
SEO = {'phrase': 'Guitar Loop Kit', 'tags': ['Sad'], 'artists': []}


def _http_error(status, body):
    def boom(*_a, **_k):
        raise urllib.error.HTTPError(CFG['base_url'], status, f'texto con {KEY}', {},
                                     io.BytesIO(body))
    return boom


class HookFailureTests(unittest.TestCase):
    def run_hook(self, **kw):
        reasons = []
        kw.setdefault('cfg', CFG)
        text = kit_seo.hook('', 'guitarras', SEO, key=KEY, on_fail=reasons.append, **kw)
        return text, reasons

    def test_api_error_reports_status_and_known_code_only(self):
        body = json.dumps({'error': {'code': 'insufficient_quota', 'message': KEY}}).encode()
        with mock.patch.object(kit_http, 'open_request', _http_error(429, body)):
            text, reasons = self.run_hook()
            checked = kit_llm.check(CFG, KEY)
        self.assertEqual(text, '')
        self.assertEqual(reasons, ['El LLM no respondió (HTTP 429 insufficient_quota).'])
        self.assertEqual(checked, reasons[0])

    def test_unknown_code_or_broken_body_leaves_only_the_status(self):
        for body in (json.dumps({'error': {'code': KEY, 'type': KEY}}).encode(), b'<html>'):
            with mock.patch.object(kit_http, 'open_request', _http_error(401, body)):
                self.assertEqual(self.run_hook()[1], ['El LLM no respondió (HTTP 401).'])

    def test_other_errors_report_only_their_type(self):
        def boom(_system, _user):
            raise RuntimeError(KEY)

        self.assertEqual(self.run_hook(llm_call=boom), ('', ['RuntimeError']))

    def test_rejected_text_says_so(self):
        text, reasons = self.run_hook(llm_call=lambda *_a: 'Free at www.example.com')
        self.assertEqual(text, '')
        self.assertIn('no pasó las reglas', reasons[0])

    def test_good_hook_and_missing_config_report_nothing(self):
        good = 'Moody guitar loops for sad beats.'
        self.assertEqual(self.run_hook(llm_call=lambda *_a: good), (good, []))
        self.assertEqual(self.run_hook(cfg={}), ('', []))


if __name__ == '__main__':
    unittest.main()
