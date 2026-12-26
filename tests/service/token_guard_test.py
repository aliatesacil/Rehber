#!/usr/bin/env python3
"""Üst üste yanlış belirteç yavaşlatılır (EN 303 645, 5.1-5); doğru belirteç hiçbir adresten, hiçbir zaman beklemez."""
import json
import logging
import os
import pathlib
import socket
import sys
import threading
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services' / 'ocr'), str(ROOT / 'tests' / 'service'), str(ROOT / 'scripts' / 'hardware')]

import agent_test as at  # noqa: E402  (fake engine, agent and HTTP helpers)
import run_server  # noqa: E402
import service  # noqa: E402
import token_guard  # noqa: E402

GOOD, BAD = 'Bearer ' + at.TOKEN, 'Bearer ' + 'e1' * 32
PHONE, THIEF = '203.0.113.7', '198.51.100.9'


class TokenGuardTest(at.HttpBase):
    def setUp(self):
        super().setUp()
        logging.getLogger('rehber.token').setLevel(logging.ERROR)
        self.addCleanup(logging.getLogger('rehber.token').setLevel, logging.NOTSET)
        self.now = 1000.0
        self.app = token_guard.install(self.make_app(), clock=lambda: self.now)

    def ask(self, token=GOOD, source=PHONE, path='/v1/ping', proxy='172.18.0.3', **env):
        head = {'HTTP_X_FORWARDED_FOR': source} if proxy else {}
        got = self.call(self.app, path, HTTP_AUTHORIZATION=token, REMOTE_ADDR=proxy or source, **{**head, **env})
        self.head, self.body = got[1], got[2]
        return int(got[0][:3])

    def guess(self, n=token_guard.FREE, **kw):
        return [self.ask(BAD, **{'source': THIEF, **kw}) for _ in range(n)]

    def test_the_eleventh_guess_waits(self):
        self.assertEqual(set(self.guess()), {401})
        self.assertEqual(self.ask(BAD, THIEF), 429)
        self.assertEqual(self.head['Retry-After'], '1')
        self.assertEqual(json.loads(self.body), {'ok': False, 'error': 'rate_limited', 'retry_after': 1})

    def test_the_right_token_never_waits(self):
        """Someone else's broken device behind the same address must not close the way to help ("yardım çağır" is /v1/agent)."""
        for path in ('/v1/ping', '/v1/agent', '/v1/sos', '/v1/read/stream', '/v1/manage/status'):
            self.guess(40)
            self.assertEqual(self.ask(BAD, THIEF), 429)
            self.assertNotIn(self.ask(GOOD, THIEF, path=path), (401, 429), path)
            self.assertEqual(self.ask(BAD, THIEF), 429)      # and the wrong ones still wait

    def test_a_day_beside_a_device_with_an_old_token(self):
        """One home, one address, no other sign of the watch: every question is answered."""
        for second in range(24 * 3600):
            self.now += 1
            if second % 5 == 0:
                self.ask(BAD, PHONE)
            if second % 1800 == 1799:
                self.assertEqual(self.ask(GOOD, PHONE), 200)

    def test_the_right_token_does_not_free_the_wrong_ones(self):
        self.guess(source=PHONE)
        self.assertEqual(self.ask(GOOD, PHONE), 200)
        self.assertEqual(self.ask(BAD, PHONE), 429)

    def test_the_wait_doubles_up_to_a_minute(self):
        self.guess()
        waits = []
        for _ in range(9):
            waits.append(self.ask(BAD, THIEF) == 429 and int(self.head['Retry-After']))
            self.now += waits[-1] + 0.1
            self.assertEqual(self.ask(BAD, THIEF), 401)
        self.assertEqual(waits, [1, 2, 4, 8, 16, 32, 60, 60, 60])

    def test_the_watch_at_another_address_never_waits(self):
        self.guess(40)
        self.assertEqual(self.ask(GOOD, PHONE), 200)

    def test_a_call_for_help_never_waits(self):
        self.guess(40)
        self.assertNotIn(self.ask(GOOD, THIEF, path='/v1/sos'), (401, 429))
        self.assertEqual(self.ask(BAD, THIEF, path='/v1/sos'), 401)

    def test_only_a_checked_token_counts_as_good(self):
        self.guess()
        self.ask(BAD, THIEF, path='/health', REQUEST_METHOD='GET')      # 200 without a look at the token
        self.assertEqual(self.ask(BAD, THIEF), 429)

    def test_forgotten_after_a_quiet_quarter_of_an_hour(self):
        self.guess(9)
        self.now += token_guard.FORGET_S + 1
        self.assertEqual(set(self.guess(9)), {401})

    def test_the_address_the_proxy_saw_counts_not_the_one_the_client_wrote(self):
        for n in range(token_guard.FREE):
            self.assertEqual(self.ask(BAD, f'10.0.0.{n}, {THIEF}'), 401)
        self.assertEqual(self.ask(BAD, f'10.9.9.9, {THIEF}'), 429)
        self.assertEqual(self.ask(BAD, 'garbage'), 401)

    def test_a_direct_client_cannot_name_another_address(self):
        public = '8.8.8.8'      # Python counts the documentation addresses above as private ones
        for n in range(token_guard.FREE):
            self.ask(BAD, public, proxy=None, HTTP_X_FORWARDED_FOR=f'10.0.0.{n}')
        self.assertEqual(self.ask(BAD, public, proxy=None, HTTP_X_FORWARDED_FOR='10.0.0.99'), 429)

    def test_one_ipv6_home_is_one_address(self):
        for n in range(token_guard.FREE):
            self.ask(BAD, f'2001:db8:1:2::{n + 1:x}')
        self.assertEqual(self.ask(BAD, '2001:db8:1:2:ffff::1'), 429)
        self.assertEqual(self.ask(BAD, '2001:db8:1:3::1'), 401)

    def test_the_memory_is_bounded(self):
        for n in range(token_guard.MAX_SOURCES + 50):
            self.ask(BAD, f'203.0.{n >> 8}.{n & 255}')
        self.assertLessEqual(len(self.app.token_guard), token_guard.MAX_SOURCES)

    def test_the_log_names_no_address_and_no_token(self):
        logging.getLogger('rehber.token').setLevel(logging.NOTSET)
        with self.assertLogs('rehber.token', 'WARNING') as log:
            self.guess()
        self.assertEqual(len(log.output), 1)
        self.assertNotRegex(log.output[0], r'198|e1e1')

    def test_a_header_with_an_underscore_names_no_address(self):
        """WSGI writes both names the same way; gunicorn drops the underscore, wsgiref added it as the last address."""
        seen = []

        def application(env, start):
            seen.append(token_guard.source_of(env))
            start('200 OK', [('Content-Length', '0')])
            return [b'']
        server = run_server.make(application, 0)
        self.addCleanup(server.server_close)
        for name in ('X_Forwarded_For', 'x_forwarded-for', 'X-Forwarded_For'):
            worker = threading.Thread(target=server.handle_request)
            worker.start()
            with socket.create_connection(server.server_address, timeout=5) as s:
                s.sendall(f'POST / HTTP/1.1\r\nHost: x\r\nX-Forwarded-For: {THIEF}\r\n{name}: 10.9.9.9\r\n'
                          'Connection: close\r\n\r\n'.encode())
                self.assertIn(b'200 OK', s.recv(4096))
            worker.join(5)
        self.assertEqual(seen, [THIEF] * 3)

    def test_the_server_does_not_start_with_a_weak_token(self):
        weak = ('', 'kisa', 'a1' * 32, '0' * 64, 'abcdefghij' * 4, 'rehber-belirteci ' * 3, 'rehberrehberrehberrehberrehberrehber')
        with mock.patch.object(service.app, 'create_app', side_effect=AssertionError('started')):
            for token in weak:
                with self.subTest(token), mock.patch.dict(os.environ, {'REHBER_TOKEN': token}):
                    with self.assertRaises(ValueError) as error:
                        service.create_app()
                    self.assertNotIn(token or 'belirteç yok', str(error.exception))      # the message may reach a log

    def test_every_random_token_is_strong_enough(self):
        for size in (16, 24, 32, 48):
            for _ in range(2000):
                token_guard.check_token(run_server.secrets.token_hex(size))
                token_guard.check_token(run_server.secrets.token_urlsafe(size + 8))

    def test_the_server_starts_with_it(self):
        text = (ROOT / 'services/ocr/service.py').read_text(encoding='utf-8')
        self.assertIn('return token_guard.install(', text)      # the outermost: also before /v1/firmware


if __name__ == '__main__':
    unittest.main()
