"""Reintentos de red del transporte de BeatStars (sin red ni esperas reales)."""
import http.client
import io
import json
import socket
import time
import unittest
import urllib.error
from email.message import Message
from unittest.mock import patch

from core import beat_retry
from core.beat_http import BeatError, PublicTransport
from core.beat_logs import quiet_dependencies
from core.beat_queries import PROFILE_QUERY

SECRET = "https://private.example/?token=secreto"


class Response(io.BytesIO):
    status = 200

    def __init__(self, payload=None):
        super().__init__(json.dumps(payload or {"data": {"ok": 1}}).encode())
        self.headers = Message()
        self.headers["Content-Type"] = "application/json"


def http_error(code):
    return urllib.error.HTTPError(SECRET, code, SECRET, Message(), None)


class RetryTests(unittest.TestCase):
    def run_query(self, effects, seconds=60, cancelled=lambda: False):
        transport = PublicTransport(cancelled=cancelled)
        self.log = io.StringIO()
        with patch.object(transport._opener, "open", side_effect=effects) as self.opened, \
                patch.object(beat_retry.time, "sleep") as self.sleep, \
                patch.object(beat_retry.sys, "__stderr__", self.log):
            return transport.query(PROFILE_QUERY, {"username": "x"}, time.monotonic() + seconds)

    def slept(self):
        return sum(call.args[0] for call in self.sleep.call_args_list)

    def test_recovers_after_network_errors(self):
        errors = [TimeoutError(SECRET), urllib.error.URLError(socket.gaierror(-3, SECRET)),
                  http.client.IncompleteRead(b"")]
        self.assertEqual(self.run_query(errors + [Response()]), {"ok": 1})
        self.assertEqual(self.opened.call_count, 4)
        self.assertEqual(self.slept(), sum(beat_retry.DELAYS))

    def test_gives_up_after_last_retry(self):
        with self.assertRaisesRegex(BeatError, "^request_failed$"):
            self.run_query([ConnectionResetError(104, SECRET)] * 9)
        self.assertEqual(self.opened.call_count, len(beat_retry.DELAYS) + 1)
        self.assertIn("intento 4 falló (ConnectionResetError 104); sin reintento", self.log.getvalue())

    def test_log_has_detail_without_secrets(self):
        self.run_query([urllib.error.URLError(socket.gaierror(-3, SECRET)), http_error(503), Response()])
        log = self.log.getvalue()
        self.assertIn("URLError/gaierror -3", log)
        self.assertIn("HTTPError 503", log)
        self.assertNotIn("secreto", log)
        self.assertNotIn("private", log)

    def test_client_errors_and_bad_json_are_not_retried(self):
        bad = Response()
        bad.seek(0)
        bad.write(b"{roto")
        bad.truncate()
        bad.seek(0)
        for effect in (http_error(403), bad):
            with self.assertRaisesRegex(BeatError, "^request_failed$"):
                self.run_query([effect, Response()])
            self.assertEqual(self.opened.call_count, 1)

    def test_respects_scan_deadline(self):
        with self.assertRaisesRegex(BeatError, "^request_failed$"):
            self.run_query([TimeoutError(), Response()], seconds=0.5)
        self.assertEqual(self.opened.call_count, 1)
        self.sleep.assert_not_called()

    def test_cancel_interrupts_the_wait(self):
        state = iter([False])  # solo el primer chequeo, antes del pedido, no está cancelado
        with self.assertRaisesRegex(BeatError, "^cancelled$"):
            self.run_query([TimeoutError(), Response()], cancelled=lambda: next(state, True))
        self.assertEqual(self.opened.call_count, 1)
        self.assertEqual(self.sleep.call_count, 1)

    def test_graphql_500_still_retried_once_and_keeps_network_budget(self):
        broken = {"errors": [{"extensions": {"statusCode": 500}}]}
        self.assertEqual(self.run_query([TimeoutError(), Response(broken), Response()]), {"ok": 1})
        with self.assertRaisesRegex(BeatError, "^request_failed$"):
            self.run_query([Response(broken), TimeoutError(), Response(broken), Response()])
        self.assertEqual(self.opened.call_count, 3)

    def test_log_survives_the_quiet_worker(self):
        log = io.StringIO()
        with patch.object(beat_retry.sys, "__stderr__", log), quiet_dependencies():
            beat_retry.report(TimeoutError(SECRET), 1, 1.0)
        self.assertEqual(log.getvalue(), "beatstars: intento 1 falló (TimeoutError); reintento en 1 s\n")


if __name__ == "__main__":
    unittest.main()
