"""The scene tier on a local Ollama server (local Gemma), end to end through the real urllib transport:
same schema and dual reader. The server is an in-process fake on an ephemeral port; the tier's `post`
(ollama_fakes.loopback_post) reaches only that server, never the real Ollama on this machine."""
import base64
import json
import os
import socket
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'services' / 'ocr'))
sys.path.insert(0, str(HERE))
import ollama_fakes  # noqa: E402  (also refuses the real model transport for the whole test process)
import scene  # noqa: E402
from ollama_fakes import loopback_post  # noqa: E402
from scene import OllamaDescriber, SceneDescriber, SceneUnavailable, make_scene_describer, parse_scene_response  # noqa: E402

GOOD = {'speech': 'Elinde bir ilaç kutusu var. Son kullanma tarihi 03.2027.', 'hazards': [],
        'visible_text': 'PAROL SKT 03.2027', 'critical_values': [{'kind': 'expiry', 'value': '03.2027'}],
        'confidence': 'high', 'retake_advice': 'none'}


def tearDownModule():
    ollama_fakes.assert_no_real_model_reached()


def closed_port_url():
    """A loopback URL nothing listens on (the port was just released): the connection is refused."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    return f'http://127.0.0.1:{port}'


class FakeOllamaServer(BaseHTTPRequestHandler):
    reply = None
    status = 200
    raw = None          # bytes sent instead of the JSON reply
    seen = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        FakeOllamaServer.seen.append((self.path, body))
        data = FakeOllamaServer.raw if FakeOllamaServer.raw is not None else json.dumps(FakeOllamaServer.reply).encode('utf-8')
        self.send_response(FakeOllamaServer.status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Provider(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), FakeOllamaServer)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f'http://127.0.0.1:{cls.server.server_address[1]}'
        cls.post = staticmethod(loopback_post(cls.url))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        FakeOllamaServer.seen = []
        FakeOllamaServer.status, FakeOllamaServer.raw = 200, None
        FakeOllamaServer.reply = {'model': 'gemma4:e4b-it-q4_K_M', 'done': True, 'done_reason': 'stop',
                                  'message': {'role': 'assistant', 'content': json.dumps(GOOD, ensure_ascii=False)},
                                  'prompt_eval_count': 812, 'eval_count': 64}

    def describer(self, **kw):
        describer = OllamaDescriber(url=kw.pop('url', self.url), enabled=True, deadline_s=5,
                                    post=kw.pop('post', self.post), **kw)
        self.addCleanup(describer.close)
        return describer

    def test_request_and_parse(self):
        out = self.describer().describe_jpeg(b'\xff\xd8jpeg', question='Bu ne?', profile='yasli')
        self.assertEqual(out['critical_values'], [{'kind': 'expiry', 'value': '03.2027'}])
        self.assertEqual((out['model'], out['usage']), ('gemma4:e4b-it-q4_K_M', {'input': 812, 'output': 64}))
        path, body = FakeOllamaServer.seen[-1]
        self.assertEqual(path, '/api/chat')
        self.assertEqual((body['stream'], body['think'], body['format']), (False, False, scene.SCENE_SCHEMA))
        self.assertEqual(body['options']['num_predict'], scene.OLLAMA_NUM_PREDICT)
        self.assertEqual(body['messages'][0], {'role': 'system', 'content': scene.SYSTEM_PROMPT})
        self.assertEqual(base64.b64decode(body['messages'][1]['images'][0]), b'\xff\xd8jpeg')
        self.assertIn('PROFİL: yasli', body['messages'][1]['content'])

    def test_bad_answers_degrade_to_ocr_never_raise_otherwise(self):
        describer = self.describer()
        for reply, reason in (({'done': True, 'done_reason': 'length', 'message': {'content': '{'}}, 'max_tokens'),
                              ({'done': True, 'message': {'content': 'olmayan json'}}, 'malformed'),
                              ({'done': True, 'message': {'content': json.dumps({'speech': 'x'})}}, 'malformed'),
                              ({'done': False, 'message': {'content': '{}'}}, 'incomplete')):
            FakeOllamaServer.reply = reply
            with self.assertRaises(SceneUnavailable) as ctx:
                describer.describe_jpeg(b'jpeg')
            self.assertEqual(ctx.exception.reason, reason)
        # Transport errors through the real urllib stack.
        FakeOllamaServer.raw = b'<html>502 Bad Gateway</html>'          # a body that is not JSON
        with self.assertRaises(SceneUnavailable) as ctx:
            describer.describe_jpeg(b'jpeg')
        self.assertEqual(ctx.exception.reason, 'malformed')
        FakeOllamaServer.raw, FakeOllamaServer.status = None, 500     # HTTPError (has .code)
        with self.assertRaises(SceneUnavailable) as ctx:
            describer.describe_jpeg(b'jpeg')
        self.assertEqual(ctx.exception.reason, 'api_error')
        refused = closed_port_url()                                    # URLError (no .code)
        with self.assertRaises(SceneUnavailable) as ctx:
            self.describer(url=refused, post=loopback_post(refused)).describe_jpeg(b'jpeg')
        self.assertEqual(ctx.exception.reason, 'connection')
        self.assertEqual(OllamaDescriber(url=self.url, enabled=False).status(), 'disabled')
        self.assertEqual(OllamaDescriber(url='ftp://x', enabled=True).status(), 'client_init')
        with self.assertRaises(SceneUnavailable):
            parse_scene_response([], 'm')

    def test_env_configures_the_local_tier(self):
        with patch.dict(os.environ, {'REHBER_OLLAMA_URL': self.url, 'REHBER_OLLAMA_MODEL': 'gemma4:e2b',
                                     'REHBER_SCENE_ENABLED': '1'}):
            describer = make_scene_describer()
            self.assertIsInstance(describer, OllamaDescriber)
            self.assertEqual((describer.url, describer.model, describer.status()), (self.url, 'gemma4:e2b', 'ok'))
        # The provider switch was deleted with the Claude path: whatever it says, the tier is local Gemma.
        self.assertIs(OllamaDescriber, SceneDescriber)
        for value in ('', 'ollama', 'başka', 'anthropic'):
            with patch.dict(os.environ, {'REHBER_VLM_PROVIDER': value, 'REHBER_SCENE_ENABLED': '1'}):
                describer = make_scene_describer()
                self.assertIs(type(describer), SceneDescriber, value)
                self.assertTrue(describer.local)

    def test_dual_reader_still_guards_the_local_model(self):
        # The local model invents a dose; OCR does not see it: the number is not spoken (Engine path).
        import io
        from PIL import Image, ImageDraw
        from app import Engine
        invented = dict(GOOD, speech='Ağrı kesici kutusu. Doz 1000 mg.', critical_values=[{'kind': 'dosage', 'value': '1000 mg'}])
        FakeOllamaServer.reply['message']['content'] = json.dumps(invented, ensure_ascii=False)
        engine = Engine(enable_cache=False, scene_describer=self.describer())
        img = Image.new('RGB', (320, 240), (235, 235, 235))
        ImageDraw.Draw(img).rectangle((20, 100, 300, 110), fill=(30, 30, 30))
        buf = io.BytesIO()
        img.save(buf, 'JPEG')

        def run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                Path(cmd[2] + '.txt').write_text('AĞRI KESİCİ 500 mg tablet', encoding='utf-8')
                if 'tsv' in cmd:
                    Path(cmd[2] + '.tsv').write_text('', encoding='utf-8')
        with patch('app.subprocess.run', side_effect=run):
            out = engine.describe(buf.getvalue(), question='Bu ne?', cloud_consent=True)
        self.assertNotIn('1000', out['speech'])
        self.assertEqual(out['critical_values'][0]['status'], 'conflict')
        self.assertEqual(len(FakeOllamaServer.seen), 1)


if __name__ == '__main__':
    unittest.main()
