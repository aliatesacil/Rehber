"""REHBER_CLOUD_DAILY_LIMIT (per-wristband scene-model quota) and REHBER_METRICS_FILE (privacy-preserving log)."""
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'services' / 'ocr'))
sys.path.insert(0, str(HERE))
import ollama_fakes  # noqa: E402  (also refuses the real model transport for the whole test process)
import scene_test as st  # noqa: E402  (JPEG, scene reply and subprocess fakes)
from app import App, CloudQuota, Engine  # noqa: E402
from metrics import summarize  # noqa: E402
from ollama_fakes import FakeOllama  # noqa: E402
from scene import SceneDescriber  # noqa: E402

TOKEN = 'c3' * 32
TOKEN_B = 'b7' * 32


def tearDownModule():
    ollama_fakes.assert_no_real_model_reached()


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class Quota(unittest.TestCase):
    def test_counts_per_key_and_day(self):
        clock = Clock(86400 * 20000 + 100)
        quota = CloudQuota(limit=2, clock=clock)
        self.assertTrue(quota.allows('a'))
        quota.spend('a')
        quota.spend('a')
        self.assertFalse(quota.allows('a'))
        self.assertTrue(quota.allows('b'))
        clock.t += 86400  # next UTC day
        self.assertEqual(quota.used('a'), 0)
        self.assertTrue(quota.allows('a'))
        self.assertTrue(CloudQuota(limit=0).allows('a'))
        with patch.dict(os.environ, {'REHBER_CLOUD_DAILY_LIMIT': 'çok'}):
            self.assertEqual(CloudQuota().limit, 0)

    def request(self, app, token=TOKEN, path='/v1/describe', question=''):
        jpeg = st.make_jpeg()
        env = {'PATH_INFO': path, 'REQUEST_METHOD': 'POST', 'HTTP_AUTHORIZATION': 'Bearer ' + token,
               'HTTP_X_REQUEST_ID': '0a' * 16, 'CONTENT_TYPE': 'image/jpeg', 'CONTENT_LENGTH': str(len(jpeg)),
               'wsgi.input': io.BytesIO(jpeg), 'HTTP_X_CLOUD_CONSENT': '1', 'HTTP_X_QUESTION': question}
        out = {}
        data = b''.join(app(env, lambda s, h: out.update(status=s, headers=dict(h))))
        return out['status'], out['headers'], json.loads(data) if data.startswith(b'{') else data

    def test_over_the_limit_the_answer_comes_from_ocr_and_says_why(self):
        fake = FakeOllama(st.ok_reply())
        describer = SceneDescriber(url=st.TEST_URL, post=fake, enabled=True)
        self.addCleanup(describer.close)
        with patch.dict(os.environ, {'REHBER_CLOUD_DAILY_LIMIT': '1'}):
            app = App(TOKEN, Engine(enable_cache=False, scene_describer=describer))
        app.device_tokens = {hashlib.sha256(TOKEN_B.encode()).hexdigest(): 'annem'}
        with patch('app.subprocess.run', side_effect=st.fake_run_factory('PAROL 500 mg')):
            _, headers, first = self.request(app)
            self.assertEqual(first['vlm_status'], 'ok')
            self.assertNotIn('X-Cloud-Quota', headers)
            _, headers, second = self.request(app)
            self.assertEqual((second['vlm_status'], headers['X-Cloud-Quota']), ('quota', 'exhausted'))
            self.assertTrue(second['speech'].startswith('Görsel asistanın bugünkü hakkı doldu'), second['speech'])
            _, _, other = self.request(app, token=TOKEN_B)  # another wristband has its own day
            self.assertEqual(other['vlm_status'], 'ok')
        self.assertEqual(len(fake.calls), 2)


class Metrics(unittest.TestCase):
    def test_log_keeps_only_coarse_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'metrics.jsonl'
            with patch.dict(os.environ, {'REHBER_METRICS_FILE': str(path)}):
                app = App(TOKEN, Engine(enable_cache=False, scene_describer=SceneDescriber(enabled=False)))
            q = Quota()
            with patch('app.subprocess.run', side_effect=st.fake_run_factory('GİZLİ METİN SKT: 08.2099')):
                q.request(app, path='/v1/ask', question='Son kullanma tarihi ne?')
            app({'PATH_INFO': '/v1/ping', 'REQUEST_METHOD': 'POST', 'HTTP_AUTHORIZATION': 'Bearer yanlis',
                 'wsgi.input': io.BytesIO(b'')}, lambda s, h: None)
            app({'PATH_INFO': '/health', 'REQUEST_METHOD': 'GET', 'wsgi.input': io.BytesIO(b'')}, lambda s, h: None)
            app({'PATH_INFO': '/v1/../etc', 'REQUEST_METHOD': 'GET', 'wsgi.input': io.BytesIO(b'')}, lambda s, h: None)
            text = path.read_text(encoding='utf-8')
            rows = [json.loads(line) for line in text.splitlines()]
            self.assertEqual([(r['path'], r['status']) for r in rows],
                             [('/v1/ask', 200), ('/v1/ping', 401), ('/health', 200), ('other', 404)])
            for secret in (TOKEN, 'yanlis', '0a' * 16, 'GİZLİ', '08.2099', 'etc'):
                self.assertNotIn(secret, text)
            self.assertTrue(all(r['t'] % 60 == 0 for r in rows))
            self.assertLessEqual(set().union(*rows), {'t', 'path', 'status', 'ms', 'quality', 'aim', 'source', 'vlm',
                                                       'offline_check', 'critical', 'cache', 'low_light', 'quota'})
            summary = summarize(path)
            self.assertEqual((summary['requests'], summary['by_path']['/v1/ask']['n']), (4, 1))
            self.assertEqual(summary['offline_check'], {'agree': 1})

    def test_no_file_no_log(self):
        with patch.dict(os.environ, {'REHBER_METRICS_FILE': ''}):
            self.assertIsNone(App(TOKEN, Engine(enable_cache=False)).metrics)


if __name__ == '__main__':
    unittest.main()
