"""Several wristbands on one server: REHBER_DEVICE_TOKENS_FILE (hashes only) and per-device stores."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'services' / 'ocr'))
sys.path.insert(0, str(HERE))
import agent_test as at  # noqa: E402  (fake engine, agent and HTTP helpers)
from app import load_device_tokens  # noqa: E402

TOKEN_B = 'b7' * 32
TOKEN_C = 'd9' * 32


def sha(token):
    return hashlib.sha256(token.encode('ascii')).hexdigest()


class TokensFile(unittest.TestCase):
    def parse(self, text):
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(text)
        try:
            return load_device_tokens(f.name)
        finally:
            Path(f.name).unlink()

    def test_reads_hashes_and_comments(self):
        tokens = self.parse(f'# aile\nannem {sha(TOKEN_B)}\n\nbabam {sha(TOKEN_C).upper()}  # yedek\n')
        self.assertEqual(tokens, {sha(TOKEN_B): 'annem', sha(TOKEN_C): 'babam'})

    def test_rejects_plain_tokens_bad_ids_and_repeats(self):
        for text in (f'annem kısa\n', f'anne m {sha(TOKEN_B)}\n', f'ann€m {sha(TOKEN_B)}\n',
                     f'annem {sha(TOKEN_B)}\nannem {sha(TOKEN_C)}\n', f'annem {sha(TOKEN_B)}\nbabam {sha(TOKEN_B)}\n'):
            with self.assertRaises(ValueError, msg=text):
                self.parse(text)


class PerDeviceStores(at.HttpBase):
    def make_app(self, **kw):
        app = super().make_app(**kw)
        app.device_tokens = {sha(TOKEN_B): 'annem', sha(TOKEN_C): 'babam'}
        return app

    def as_device(self, token):
        return {'HTTP_AUTHORIZATION': 'Bearer ' + token}

    def test_tokens_open_the_api_and_unknown_ones_do_not(self):
        app = self.make_app()
        for token in (at.TOKEN, TOKEN_B, TOKEN_C):
            self.assertEqual(self.call(app, '/v1/ping', **self.as_device(token))[0], '200 OK', token)
        for header in ('Bearer ' + 'e1' * 32, 'Bearer ' + sha(TOKEN_B), sha(TOKEN_B), ''):
            self.assertEqual(self.call(app, '/v1/ping', HTTP_AUTHORIZATION=header)[0], '401 Unauthorized', header)
        app.device_tokens = {}
        self.assertEqual(self.call(app, '/v1/ping', **self.as_device(TOKEN_B))[0], '401 Unauthorized')

    def test_turns_and_read_memory_stay_with_their_device(self):
        app = self.make_app()
        _, headers, _ = self.call(app, headers={'X-Agent-Text': 'karekodu oku'}, **self.as_device(TOKEN_B))
        turn = headers['X-Agent-Turn']
        # Device C cannot consume B's camera turn: it gets a plain read instead of the QR turn.
        _, _, body = self.call(app, '/v1/agent/look', at.make_jpeg(), 'image/jpeg', headers={'X-Agent-Turn': turn},
                               **self.as_device(TOKEN_C))
        self.assertEqual(body, b'mp3-read')
        key_b, key_c = app._authorize(('Bearer ' + TOKEN_B).encode()), app._authorize(('Bearer ' + TOKEN_C).encode())
        self.assertNotIn(key_b, (key_c, app.token_key))
        self.assertEqual(self.agent.memory.latest(key_c), at.MEMORY_TEXT)  # C's own read
        self.assertIsNone(self.agent.memory.latest(key_b))
        self.assertIsNone(self.agent.memory.latest(app.token_key))
        # B's turn is still there for B.
        status, _, _ = self.call(app, '/v1/agent/look', at.make_jpeg(), 'image/jpeg',
                                 headers={'X-Agent-Turn': turn}, **self.as_device(TOKEN_B))
        self.assertEqual(status, '200 OK')
        self.assertIsNone(self.agent.turns.take(key_b, turn))  # consumed by its owner

    def test_keys_do_not_depend_on_the_token(self):
        # Same device id, new token (a re-provisioned wristband): same stores.
        app = self.make_app()
        before = app._authorize(('Bearer ' + TOKEN_B).encode())
        app.device_tokens = {sha(TOKEN_C): 'annem'}
        self.assertEqual(app._authorize(('Bearer ' + TOKEN_C).encode()), before)


if __name__ == '__main__':
    unittest.main()
