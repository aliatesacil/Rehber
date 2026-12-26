"""The Ollama client itself (services/ocr/local_vlm.py): one context length everywhere, kept connections, a total
deadline, cutting a call that nobody waits for, and what a failure is called. The server is an in-process socket fake;
the real Ollama on this machine is never reached (ollama_fakes)."""
import io
import json
import os
import socket
import sys
import threading
import time
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'services' / 'ocr'))
sys.path.insert(0, str(HERE))
import ollama_fakes  # noqa: E402  (also refuses the real model transport for the whole test process)
import local_vlm  # noqa: E402
from local_vlm import Call, LocalModelError, build_chat, chat_json  # noqa: E402
from ollama_fakes import ollama_reply  # noqa: E402

REAL_POST = local_vlm.http_post.real_http_post
CONTEXT_400 = {'error': 'the prompt is longer than the context length currently available to the model; shorten the '
                        'prompt, adjust the context length in settings, or use a model with a longer context length'}


def tearDownModule():
    local_vlm._POOL.clear()
    ollama_fakes.assert_no_real_model_reached()


class Server:
    """One thread per connection. `act(n, conn, request)` answers the n-th request; None = a good JSON reply."""

    def __init__(self, act=None):
        self.act = act
        self.requests, self.connections, self.hung_up = [], 0, threading.Event()
        self.sock = socket.create_server(('127.0.0.1', 0))
        self.url = f'http://127.0.0.1:{self.sock.getsockname()[1]}'
        threading.Thread(target=self._accept, daemon=True).start()

    def close(self):
        self.sock.close()

    def _accept(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            self.connections += 1
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn):
        with conn, conn.makefile('rb') as f:
            try:
                while True:
                    line = f.readline()
                    if not line:
                        self.hung_up.set()
                        return
                    headers = {}
                    while (h := f.readline()) not in (b'\r\n', b''):
                        name, _, value = h.decode('latin-1').partition(':')
                        headers[name.strip().lower()] = value.strip()
                    body = f.read(int(headers.get('content-length', 0)))
                    self.requests.append({'line': line.decode(), 'headers': headers, 'body': json.loads(body)})
                    if self.act is None:
                        self.reply(conn)
                    elif self.act(len(self.requests), conn, self) == 'close':
                        return
            except OSError:
                self.hung_up.set()

    @staticmethod
    def reply(conn, data=None, status=200, extra=''):
        raw = data if isinstance(data, bytes) else json.dumps(data or ollama_reply({'ok': True})).encode()
        conn.sendall(f'HTTP/1.1 {status} X\r\nContent-Type: application/json\r\nContent-Length: {len(raw)}\r\n{extra}'
                     '\r\n'.encode() + raw)


def loopback(url, payload, timeout_s, call=None):
    if not url.startswith('http://127.0.0.1:') or url.startswith('http://127.0.0.1:11434'):
        raise ollama_fakes.RealModelReached(url)
    return REAL_POST(url, payload, timeout_s, call=call)


loopback.takes_call = True
PAYLOAD = build_chat('gemma4', 'kural', 'soru', 'json')


class Requests(unittest.TestCase):
    def test_every_request_carries_the_one_context_length(self):
        # Ollama reloads the model when num_ctx changes (about 4.8 s): a second value anywhere would thrash it.
        with patch.dict(os.environ, {'REHBER_OLLAMA_NUM_CTX': ''}):
            self.assertEqual((PAYLOAD['options']['num_ctx'], PAYLOAD['keep_alive']), (8192, '30m'))
            for raw, want in (('12288', 12288), ('100', 8192), ('999999', 8192), ('çok', 8192)):
                os.environ['REHBER_OLLAMA_NUM_CTX'] = raw
                self.assertEqual(build_chat('m', '', 'x', 'json')['options']['num_ctx'], want, raw)

    def test_no_other_module_sets_its_own(self):
        import re
        root = HERE.parents[1] / 'services' / 'ocr'
        for path in sorted(root.glob('*.py')):
            if path.name == 'local_vlm.py':
                continue
            for m in re.finditer(r"""['"]num_ctx['"]\s*:\s*([^,}\n]+)""", path.read_text(encoding='utf-8')):
                self.assertIn('local_vlm.', m.group(1), path.name)


class Transport(unittest.TestCase):
    def serve(self, act=None):
        server = Server(act)
        self.addCleanup(server.close)
        self.addCleanup(local_vlm._POOL.clear)
        return server

    def ask(self, server, timeout_s=5, **kw):
        return chat_json(server.url, PAYLOAD, timeout_s, post=loopback, **kw)

    def test_the_connection_is_kept(self):
        server = self.serve()
        for _ in range(3):
            self.assertEqual(self.ask(server)[0], {'ok': True})
        self.assertEqual((len(server.requests), server.connections), (3, 1))

    def test_threads_never_share_one(self):
        gate = threading.Barrier(3, timeout=5)

        def act(n, conn, server):
            if n <= 3:
                gate.wait()   # all three are open at the same time
            server.reply(conn)
        server = self.serve(act)
        out = []
        threads = [threading.Thread(target=lambda: out.append(self.ask(server)[0])) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(5)
        self.assertEqual((out, server.connections), ([{'ok': True}] * 3, 3))

    def test_a_server_that_went_away_meanwhile_is_asked_again_once(self):
        # Ollama restarted between two calls: the kept connection is dead, nothing is being generated on it.
        def act(n, conn, server):
            server.reply(conn)
            return 'close'
        server = self.serve(act)
        self.ask(server)
        time.sleep(0.05)
        self.assertEqual(self.ask(server)[0], {'ok': True})
        self.assertEqual((len(server.requests), server.connections), (2, 2))

    def test_a_generation_is_never_started_twice(self):
        # The server took the request and died over it: a new connection is not retried ...
        server = self.serve(lambda n, conn, s: 'close')
        with self.assertRaises(LocalModelError) as ctx:
            self.ask(server)
        self.assertEqual((ctx.exception.reason, len(server.requests)), ('connection', 1))

        # ... and neither is a kept one once the model has been at work for a moment.
        def act(n, conn, s):
            if n == 1:
                return s.reply(conn)
            time.sleep(0.3)
            return 'close'
        server = self.serve(act)
        self.ask(server)
        with patch.object(local_vlm, 'STALE_S', 0.1), self.assertRaises(LocalModelError) as ctx:
            self.ask(server)
        self.assertEqual((ctx.exception.reason, len(server.requests)), ('connection', 2))

    def test_the_deadline_is_for_the_whole_call(self):
        # A byte every 0.2 s never trips a per-read timeout; Ollama must still see its client go.
        def drip(n, conn, server):
            conn.sendall(b'HTTP/1.1 200 X\r\nContent-Length: 1000\r\n\r\n')
            for _ in range(100):
                conn.sendall(b' ')
                time.sleep(0.2)
        server = self.serve(drip)
        start = time.monotonic()
        with self.assertRaises(LocalModelError) as ctx:
            self.ask(server, timeout_s=1.0)
        self.assertEqual(ctx.exception.reason, 'timeout')
        self.assertLess(time.monotonic() - start, 2.0)
        self.assertTrue(server.hung_up.wait(3))

    def test_cancel_cuts_the_waiting_call(self):
        asked = threading.Event()

        def silent(n, conn, server):
            asked.set()   # generating: nothing comes back
        server = self.serve(silent)
        call, out = Call(), {}

        def run():
            try:
                self.ask(server, timeout_s=30, call=call)
            except LocalModelError as error:
                out['reason'] = error.reason
        worker = threading.Thread(target=run)
        worker.start()
        self.assertTrue(asked.wait(5))
        start = time.monotonic()
        call.cancel()
        worker.join(5)
        self.assertLess(time.monotonic() - start, 1.0)
        self.assertEqual(out, {'reason': 'cancelled'})
        self.assertTrue(server.hung_up.wait(3))          # this is what makes Ollama stop
        with self.assertRaises(LocalModelError) as ctx:   # cancelled while still queued: never sent
            self.ask(server, call=call)
        self.assertEqual((ctx.exception.reason, len(server.requests)), ('cancelled', 1))

    def test_http_errors(self):
        answers = [(400, CONTEXT_400, 'context_length'), (400, {'error': 'invalid format'}, 'api_error'),
                   (404, {'error': 'model not found'}, 'api_error'), (500, {'error': 'context size'}, 'api_error')]
        server = self.serve(lambda n, conn, s: s.reply(conn, answers[n - 1][1], answers[n - 1][0]))
        for _status, _body, reason in answers:
            with self.assertRaises(LocalModelError) as ctx:
                self.ask(server)
            self.assertEqual(ctx.exception.reason, reason)
        # an injected post (tests, another transport) may still raise urllib's HTTPError
        body = io.BytesIO(json.dumps(CONTEXT_400).encode())
        with urllib.error.HTTPError('http://g', 400, 'Bad Request', {}, body) as error, \
                self.assertRaises(LocalModelError) as ctx:
            chat_json('http://g', PAYLOAD, 5, post=lambda *a: (_ for _ in ()).throw(error))
        self.assertEqual(ctx.exception.reason, 'context_length')

    def test_a_cut_answer_is_not_json_by_luck(self):
        def act(n, conn, server):
            conn.sendall(b'HTTP/1.1 200 X\r\nContent-Length: 500\r\n\r\n{"message": {}}')
            return 'close'
        with self.assertRaises(LocalModelError) as ctx:
            self.ask(self.serve(act))
        self.assertEqual(ctx.exception.reason, 'connection')

    def test_credentials_in_the_url(self):
        server = self.serve()
        url = server.url.replace('http://', 'http://kap%C4%B1:gizli@')

        def post(url, payload, timeout_s):
            return REAL_POST(url, payload, timeout_s)
        self.assertEqual(chat_json(url, PAYLOAD, 5, post=post)[0], {'ok': True})
        self.assertEqual(server.requests[0]['headers']['authorization'], 'Basic a2FwxLE6Z2l6bGk=')
        self.assertEqual(server.requests[0]['line'], 'POST /api/chat HTTP/1.1\r\n')

    def test_https_and_other_schemes(self):
        seen = {}

        class Conn:
            sock = None

            def __init__(self, host, port):
                seen['to'] = (host, port)

            def connect(self):
                raise ConnectionRefusedError(111, 'refused')

            def close(self):
                pass
        with patch.object(local_vlm.http.client, 'HTTPSConnection', Conn), self.assertRaises(LocalModelError) as ctx:
            chat_json('https://gemma.example:8443', PAYLOAD, 5, post=REAL_POST)
        self.assertEqual((ctx.exception.reason, seen['to']), ('connection', ('gemma.example', 8443)))
        for url in ('ftp://x', 'http://'):
            with self.assertRaises(LocalModelError) as ctx:
                chat_json(url, PAYLOAD, 5, post=REAL_POST)
            self.assertEqual(ctx.exception.reason, 'connection')


class Bookkeeping(unittest.TestCase):
    def test_only_numbers_and_only_for_a_slow_call(self):
        sink = []
        reply = {**ollama_reply({'speech': 'gizli söz'}), 'prompt_eval_duration': 101_000_000,
                 'eval_duration': 209_000_000}
        with patch.object(local_vlm, 'on_timing', sink.append), self.assertNoLogs('rehber', level='DEBUG'):
            chat_json('http://g', PAYLOAD, 5, post=lambda *a: reply)
        self.assertEqual(sink, [{'load_ms': 20, 'prompt_ms': 101, 'eval_ms': 209, 'total_ms': 1800, 'input': 812,
                                 'output': 64}])
        self.assertEqual(local_vlm.TIMINGS[-1], sink[0])
        slow = {**reply, 'total_duration': 4_700_000_000}
        with patch.object(local_vlm, 'on_timing', lambda t: 1 / 0), self.assertLogs('rehber', level='DEBUG') as logs:
            self.assertEqual(chat_json('http://g', PAYLOAD, 5, post=lambda *a: slow)[0], {'speech': 'gizli söz'})
        self.assertEqual(logs.output, ['WARNING:rehber.model:slow model call load_ms=20 prompt_ms=101 eval_ms=209 '
                                       'total_ms=4700 input=812 output=64'])
        self.assertIsNone(local_vlm.timing_of({'message': {}}))

    def test_shorten_longest(self):
        blocks = {'konusma': 'eski söz\n' * 100 + 'en yeni söz', 'hafiza': 'kısa', 'belge': ''}
        out = local_vlm.shorten_longest(blocks)
        self.assertEqual((out['hafiza'], out['belge']), ('kısa', ''))
        self.assertTrue(out['konusma'].startswith('eski söz\n') or out['konusma'].startswith('söz\n'))
        self.assertTrue(out['konusma'].endswith('en yeni söz'))
        self.assertLess(len(out['konusma']), len(blocks['konusma']) * 0.51)
        self.assertEqual(local_vlm.shorten_longest({'a': 'kısa'}), {'a': 'kısa'})   # nothing worth cutting
        self.assertEqual(local_vlm.shorten_longest({}), {})


if __name__ == '__main__':
    unittest.main()
