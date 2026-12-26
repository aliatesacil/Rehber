"""Ollama-shaped fakes shared by the model-tier tests (scene, agent and glass on local Gemma).

`FakeOllama` stands in for `local_vlm.http_post(url, payload, timeout_s)`: it records every request
payload (`calls`) with its URL and timeout (`posts`) and answers with an Ollama /api/chat dict built by
`ollama_reply`. Like the old fake SDK client it takes `response`, `error`, `delay` and `on_call`.

No test may reach a real model: an Ollama server with the user's GPU runs on 127.0.0.1:11434 on the
development machine. Importing this module therefore
- switches the three model tiers off for this test process unless the caller set them
  (REHBER_SCENE_ENABLED / REHBER_AGENT_LLM / REHBER_GLASS_VLM = 0, as scripts/check.sh does), and
- replaces `local_vlm.http_post` with a guard that refuses every call, so a tier built without a fake
  `post` fails loudly (RealModelReached, a BaseException the tiers' `except Exception` cannot swallow)
  instead of sending a request. `loopback_post` is the only way to the real urllib transport, and it
  only reaches the in-process fake servers it is given.
"""
import base64
import copy
import json
import os
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
import local_vlm  # noqa: E402

GEMMA = local_vlm.OLLAMA_MODEL
TIER_SWITCHES = ('REHBER_SCENE_ENABLED', 'REHBER_AGENT_LLM', 'REHBER_GLASS_VLM')
for _name in TIER_SWITCHES:
    os.environ.setdefault(_name, '0')


class RealModelReached(BaseException):
    """A tier tried the real model transport. Not an Exception: no tier may turn it into a fallback."""


# Every refused call, also kept here so a module can fail in tearDownModule if a refusal was swallowed.
REACHED = []


def _refuse_real_transport(url, payload, timeout_s):
    REACHED.append(url)
    raise RealModelReached(f'a test reached the real model transport ({url}): give the tier a FakeOllama post')


_refuse_real_transport.rehber_test_guard = True
if getattr(local_vlm.http_post, 'rehber_test_guard', False):   # imported twice under two names
    _REAL_HTTP_POST = local_vlm.http_post.real_http_post
else:
    _REAL_HTTP_POST = local_vlm.http_post
_refuse_real_transport.real_http_post = _REAL_HTTP_POST
local_vlm.http_post = _refuse_real_transport


def assert_no_real_model_reached():
    """For tearDownModule: fails when any test of the process tried the real model transport."""
    if REACHED:
        raise AssertionError(f'tests tried the real model transport: {REACHED}')


def loopback_post(*bases):
    """A `post` that uses the real urllib transport (local_vlm's own) but only towards `bases`, the
    in-process fake servers of a test; any other URL (the real Ollama included) is refused."""
    allowed = tuple(base.rstrip('/') + '/' for base in bases)

    def post(url, payload, timeout_s):
        if not url.startswith(allowed):
            REACHED.append(url)
            raise RealModelReached(f'{url} is not one of the test servers {bases}')
        return _REAL_HTTP_POST(url, payload, timeout_s)
    return post


def ollama_reply(content, model=GEMMA, done=True, done_reason='stop', prompt_eval_count=812, eval_count=64):
    """An Ollama /api/chat reply whose message content is `content` (JSON-encoded unless a str)."""
    text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
    data = {
        'model': model, 'created_at': '2026-12-11T09:00:00Z',
        'message': {'role': 'assistant', 'content': text},
        'done': done, 'done_reason': done_reason,
        'total_duration': 1_800_000_000, 'load_duration': 20_000_000,
        'prompt_eval_count': prompt_eval_count, 'eval_count': eval_count,
    }
    if done_reason is None:
        del data['done_reason']
    return data


class FakeOllama:
    """Callable like local_vlm.http_post; pass it as a tier's `post`."""

    def __init__(self, response=None, error=None, delay=0.0, on_call=None):
        self.response = response
        self.error = error
        self.delay = delay
        self.on_call = on_call
        self.calls = []   # request payloads, in order
        self.posts = []   # (url, timeout_s) of each request
        self._lock = threading.Lock()

    def __call__(self, url, payload, timeout_s):
        with self._lock:
            self.calls.append(payload)
            self.posts.append((url, timeout_s))
        if self.on_call is not None:
            self.on_call()
        if self.delay:
            time.sleep(self.delay)
        if self.error is not None:
            raise self.error
        return copy.deepcopy(self.response)


# --- reading a recorded request ----------------------------------------------------------------
def system_text(payload):
    return payload['messages'][0]['content']


def user_text(payload):
    return payload['messages'][1]['content']


def images(payload):
    """The JPEG bytes the request carries (base64-decoded `images` of the user message)."""
    return [base64.b64decode(item, validate=True) for item in payload['messages'][1].get('images', [])]
