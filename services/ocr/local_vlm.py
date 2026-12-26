"""Local model client (Ollama /api/chat) shared by the scene, agent and glass tiers.

Decision (11 Dec 2026, the user): everything the wristband does runs on Gemma on the user's own
server, not on Claude/Opus. Every tier sends its system prompt, the user text, optional images
and its JSON schema (Ollama `format`) and gets one JSON object back; each tier then runs its own
strict validator exactly as before, so a malformed or unsafe answer is still dropped.

Settings: REHBER_OLLAMA_URL (http://127.0.0.1:11434), REHBER_OLLAMA_MODEL (gemma4:e4b-it-q4_K_M),
REHBER_OLLAMA_NUM_CTX (8192). Ollama's own service settings: ollama/rehber.conf.

Prompt order (measured 20 Dec 2026, scripts/tests/probe_model_prefix.py): llama-server reuses a common prefix only from
its last checkpoint, and this model gets none below about 512 tokens. Fixed rules of 700+ tokens belong in the system
turn, BEFORE the image (scene 506 -> 199 ms of prompt time, the bridge's sign look 505 -> 133 ms); for the short prompts
(live look, panel guide, a question about the picture: 280-510 tokens with the image) the order makes no difference.
There is no other provider: the Claude path was deleted on 11 Dec 2026 at the user's request.
"""
import base64
import collections
import http.client
import json
import logging
import os
import re
import select
import socket
import threading
import time
import urllib.parse

OLLAMA_URL = 'http://127.0.0.1:11434'
OLLAMA_MODEL = 'gemma4:e4b-it-q4_K_M'
# One context length for EVERY request (server tiers, desk bridge, measurement scripts). Ollama reloads the
# whole model (about 4.8 s, measured 20 Dec 2026) when num_ctx changes, so per-tier sizes would cost far more
# than they save; 4096 -> 8192 takes only about 70 MB more VRAM.
NUM_CTX = 8192
KEEP_ALIVE = '30m'  # every tier resets the same timer, so a shorter value anywhere would unload the model early


def env_num_ctx():
    """REHBER_OLLAMA_NUM_CTX (2048..32768) or NUM_CTX; anything else falls back to the default."""
    try:
        value = int(os.environ.get('REHBER_OLLAMA_NUM_CTX', '') or NUM_CTX)
    except ValueError:
        return NUM_CTX
    return value if 2048 <= value <= 32768 else NUM_CTX


class LocalModelError(Exception):
    """reason: timeout | connection | api_error | context_length | cancelled | max_tokens | incomplete | malformed.

    context_length: Ollama refused the prompt because it does not fit num_ctx (HTTP 400, nothing was generated; it
    never cuts silently). The caller may shorten its longest context block (shorten_longest) and ask once more."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def env_url():
    return (os.environ.get('REHBER_OLLAMA_URL', '').strip() or OLLAMA_URL).rstrip('/')


def env_model():
    return os.environ.get('REHBER_OLLAMA_MODEL', '').strip() or OLLAMA_MODEL


def env_flag(name, default):
    """'1/true/yes/on' -> True, '0/false/no/off' -> False, unset/empty -> default."""
    raw = str(os.environ.get(name, '')).strip().lower()
    if raw in ('1', 'true', 'yes', 'on'):
        return True
    if raw in ('0', 'false', 'no', 'off'):
        return False
    return default


# --- transport -----------------------------------------------------------------------------------------------------
# http.client instead of urllib: the connection is kept between calls, and a call that is no longer wanted can have
# its socket shut. Ollama stops generating when its client goes away; without that an abandoned answer keeps the one
# GPU slot (`-np 1`) busy and the next question waits behind it.
MAX_IDLE = 4            # kept connections per server: the tiers rarely run more than two calls at once
STALE_S = 1.0           # a kept connection that breaks this soon after sending was already dead: sent once more


class OllamaHTTPError(OSError):
    """An HTTP error status from Ollama: `code`, and `message` (its short error text, never the prompt)."""

    def __init__(self, code, message=''):
        super().__init__(f'Ollama HTTP {code}')
        self.code = code
        self.message = message


class Call:
    """Handle of one model request: cancel() from another thread shuts its socket, which also stops the generation.
    chat_json(call=...) then raises LocalModelError('cancelled'); a cancelled handle refuses any later request."""

    def __init__(self):
        self._lock = threading.Lock()
        self._sock = None
        self.cancelled = False

    def _attach(self, sock):
        with self._lock:
            if self.cancelled:
                raise ConnectionAbortedError('cancelled')
            self._sock = sock

    def _detach(self):
        with self._lock:
            self._sock = None

    def cancel(self):
        with self._lock:
            self.cancelled = True
            if self._sock is not None:
                try:
                    self._sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass


class _Pool:
    """Idle keep-alive connections per (process, scheme, host, port)."""

    def __init__(self):
        self._lock = threading.Lock()
        self._idle = collections.defaultdict(list)

    def take(self, key):
        """A kept connection whose server has not hung up, or None."""
        while True:
            with self._lock:
                idle = self._idle.get(key)
                conn = idle.pop() if idle else None
            if conn is None:
                return None
            try:   # readable while idle = the server closed it (or sent something nobody asked for)
                if conn.sock is not None and not select.select([conn.sock], [], [], 0)[0]:
                    return conn
            except (OSError, ValueError):
                pass
            conn.close()

    def give(self, key, conn):
        with self._lock:
            if len(self._idle[key]) < MAX_IDLE:
                self._idle[key].append(conn)
                return
        conn.close()

    def clear(self):
        with self._lock:
            idle, self._idle = self._idle, collections.defaultdict(list)
        for conns in idle.values():
            for conn in conns:
                conn.close()


_POOL = _Pool()


def _left(deadline):
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError('model deadline')
    return left


def _read_body(response, sock, deadline):
    """The whole body; the socket's timeout shrinks with the deadline, so a slow drip cannot outlive it."""
    parts = []
    while not response.isclosed():   # closed by the last byte, and the socket with it when the server hangs up
        sock.settimeout(_left(deadline))
        parts.append(response.read1(65536))
    if response.length:   # the server went away in the middle of a Content-Length body
        raise ConnectionResetError('answer cut short')
    return b''.join(parts)


def http_post(url, payload, timeout_s, call=None):
    """POST JSON, JSON back, at most `timeout_s` in all. Every failure is an OSError (TimeoutError, OllamaHTTPError,
    ConnectionError) and closes the socket, or a ValueError for a body that is not JSON.

    The request is sent a second time only when a KEPT connection turns out to be dead before a byte of the answer
    (Ollama restarted meanwhile): nothing is being generated on it. A new connection is never retried."""
    deadline = time.monotonic() + float(timeout_s)
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ('http', 'https') or not parts.hostname:
        raise ConnectionError('unsupported model URL')
    key = (os.getpid(), parts.scheme, parts.hostname, parts.port)   # a forked worker opens its own
    target = (parts.path or '/') + (f'?{parts.query}' if parts.query else '')
    headers = {'Content-Type': 'application/json'}
    if parts.username:   # http://user:password@host: a server behind a proxy with basic authentication
        userinfo = f'{urllib.parse.unquote(parts.username)}:{urllib.parse.unquote(parts.password or "")}'
        headers['Authorization'] = 'Basic ' + base64.b64encode(userinfo.encode('utf-8')).decode('ascii')
    body = json.dumps(payload).encode('utf-8')
    conn = _POOL.take(key)
    while True:
        kept = conn is not None
        if conn is None:
            conn = (http.client.HTTPSConnection if parts.scheme == 'https' else http.client.HTTPConnection)(
                parts.hostname, parts.port)
        done = False
        try:
            if not kept:
                conn.timeout = _left(deadline)
                conn.connect()
            sock = conn.sock   # kept apart: http.client drops its own reference on "Connection: close"
            if call is not None:
                call._attach(sock)
            sent = time.monotonic()
            try:
                sock.settimeout(_left(deadline))
                conn.request('POST', target, body=body, headers=headers)
                sock.settimeout(_left(deadline))
                response = conn.getresponse()
            except (http.client.RemoteDisconnected, BrokenPipeError, ConnectionResetError):
                if kept and time.monotonic() - sent < STALE_S and not (call is not None and call.cancelled):
                    conn.close()
                    conn = None
                    continue
                raise
            data = _read_body(response, sock, deadline)
            done = not response.will_close
        except http.client.HTTPException as error:
            raise ConnectionError(f'broken answer: {type(error).__name__}') from error
        finally:
            if call is not None:
                call._detach()
            if conn is not None:
                if done and not (call is not None and call.cancelled):
                    _POOL.give(key, conn)
                else:
                    conn.close()
        if response.status >= 400:
            raise OllamaHTTPError(response.status, data[:400].decode('utf-8', 'replace'))
        return json.loads(data.decode('utf-8'))


http_post.takes_call = True   # injected `post`s (tests) have the plain (url, payload, timeout_s) signature


# --- what a call cost ------------------------------------------------------------------------------------------------
_LOG = logging.getLogger('rehber.model')
SLOW_MS = 3000          # a warm call is 0.3-1.5 s: above this the breakdown says whether it was loading, prompt or answer
TIMINGS = collections.deque(maxlen=200)   # the last calls' numbers; no text, no image, no key
on_timing = None        # optional callable(timing dict): app.py may write the numbers to its metrics file


def timing_of(data):
    """Ollama's own breakdown of a reply in ms and tokens, or None. Only numbers."""
    out = {}
    for name, src in (('load_ms', 'load_duration'), ('prompt_ms', 'prompt_eval_duration'), ('eval_ms', 'eval_duration'),
                      ('total_ms', 'total_duration')):
        if isinstance(data, dict) and isinstance(data.get(src), int):
            out[name] = round(data[src] / 1e6)
    if not out:
        return None
    for name, src in (('input', 'prompt_eval_count'), ('output', 'eval_count')):
        if isinstance(data.get(src), int):
            out[name] = data[src]
    return out


def _note_timing(data):
    timing = timing_of(data)
    if timing is None:
        return
    TIMINGS.append(timing)
    if timing.get('total_ms', 0) >= SLOW_MS:   # an ordinary call leaves no line at all (the privacy tests)
        _LOG.warning('slow model call %s', ' '.join(f'{k}={v}' for k, v in timing.items()))
    sink = on_timing
    if sink is not None:
        try:
            sink(timing)
        except Exception:  # noqa: BLE001 - bookkeeping must never cost an answer
            pass


def build_chat(model, system, user_text, schema, images=(), num_predict=700):
    """One /api/chat request. An empty `system` sends the user turn alone (the live look and panel guide
    prompts carry their rules themselves, as on the desk bridge's /api/generate)."""
    message = {'role': 'user', 'content': user_text}
    if images:
        message['images'] = [base64.standard_b64encode(jpeg).decode('ascii') for jpeg in images]
    return {
        'model': model, 'stream': False, 'think': False, 'format': schema, 'keep_alive': KEEP_ALIVE,
        'options': {'temperature': 0, 'num_predict': int(num_predict), 'num_ctx': env_num_ctx()},
        'messages': ([{'role': 'system', 'content': system}] if system else []) + [message],
    }


def parse_chat(data):
    """Ollama reply -> (parsed JSON object, usage dict or None); LocalModelError otherwise."""
    if not isinstance(data, dict):
        raise LocalModelError('malformed')
    if data.get('done_reason') == 'length':
        raise LocalModelError('max_tokens')
    if data.get('done') is False:
        raise LocalModelError('incomplete')
    text = (data.get('message') or {}).get('content')
    if not isinstance(text, str) or not text.strip():
        raise LocalModelError('malformed')
    try:
        parsed = json.loads(text)
    except (ValueError, TypeError) as error:
        raise LocalModelError('malformed') from error
    usage = {k: data[src] for k, src in (('input', 'prompt_eval_count'), ('output', 'eval_count'))
             if isinstance(data.get(src), int)}
    return parsed, (usage or None)


# Ollama 0.40.17: {"error":"the prompt is longer than the context length currently available to the model; ..."}
_CONTEXT_RE = re.compile(r'context (?:length|size|window)', re.IGNORECASE)


def _http_error(error):
    """An HTTP error status -> LocalModelError: the prompt that does not fit is told apart from every other failure."""
    message = getattr(error, 'message', None)
    if message is None and callable(getattr(error, 'read', None)):   # urllib's HTTPError from an injected post
        try:
            message = error.read(400).decode('utf-8', 'replace')
        except Exception:  # noqa: BLE001 - no body to read: a plain API error
            message = ''
    return LocalModelError('context_length' if error.code == 400 and _CONTEXT_RE.search(message or '') else 'api_error')


def shorten_longest(blocks, keep=0.5):
    """A copy of {name: context text} with the longest one cut to its LAST `keep` share, at a line or word start (the
    newest turns and the question stand at the end). For the one retry after 'context_length'."""
    blocks = dict(blocks)
    name = max(blocks, key=lambda k: len(blocks[k] or ''), default=None)
    text = blocks.get(name) or ''
    if len(text) < 200:
        return blocks
    tail = text[len(text) - int(len(text) * keep):]
    cut = re.search(r'\n|\s', tail)
    blocks[name] = tail[cut.end():] if cut else tail
    return blocks


def chat_json(url, payload, timeout_s, post=None, call=None):
    """POST one chat request; (parsed JSON, usage, model name) or LocalModelError. `timeout_s` bounds the whole call;
    `call` (a Call) lets another thread cut it."""
    post = post or http_post
    extra = {'call': call} if call is not None and getattr(post, 'takes_call', False) else {}
    try:
        data = post(url.rstrip('/') + '/api/chat', payload, max(1.0, float(timeout_s)), **extra)
    except TimeoutError as error:
        raise LocalModelError('timeout') from error
    except OSError as error:  # refused or cut connection, HTTP error status
        if call is not None and call.cancelled:
            raise LocalModelError('cancelled') from error
        raise (_http_error(error) if getattr(error, 'code', None) else LocalModelError('connection')) from error
    except (ValueError, TypeError) as error:
        raise LocalModelError('malformed') from error
    _note_timing(data)
    parsed, usage = parse_chat(data)
    model = data.get('model') if isinstance(data, dict) and isinstance(data.get('model'), str) else payload['model']
    return parsed, usage, model


def json_caller(url=None, model=None, timeout_s=20.0, post=None, num_predict=400):
    """A text-only `llm(prompt, schema=None, system='') -> JSON text` on local Gemma (chat_json): the model of the
    connector tool router (assistant_tools.ToolRouter json.loads what it gets) and of memory.AutoMemory. No schema =
    Ollama's plain JSON mode. Raises LocalModelError; the callers fall back."""
    url = (url or env_url()).rstrip('/')
    model = model or env_model()

    def llm(prompt, schema=None, system='', num_predict=num_predict):
        payload = build_chat(model, system, str(prompt), schema or 'json', num_predict=num_predict)
        return json.dumps(chat_json(url, payload, timeout_s, post=post)[0], ensure_ascii=False)
    llm.model = model
    return llm
