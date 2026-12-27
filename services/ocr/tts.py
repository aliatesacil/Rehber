"""In-process Turkish speech: one Piper voice kept in memory, the wrist-speaker filter and MP3, no subprocess.

Until 20 Dec 2026 every spoken answer started `piper` (a new Python, ONNX Runtime and the 63 MB voice file) and
then `ffmpeg`, with three temporary files. This module does the same work inside the process:

    PiperSpeech    one loaded voice per model file (lazy, shared by the 8 gunicorn threads, 1 ONNX thread per run so
                   the container's 64-PID cap holds), same settings as the `piper` command line app.py used:
                   noise 0.45 / width noise 0.6 / 0.15 s between sentences / the caller's length_scale;
    wrist_pcm      the ffmpeg chain of app.py as one FFT pass: 80 Hz high-pass, +2.5 dB one octave around 3 kHz, gain,
                   then 22,05 -> 16 kHz (same biquad responses, magnitude and phase);
    encode_mp3     libmp3lame through ctypes: 32 kbit/s, 16 kHz, mono, MPEG-2 Layer III, no Xing/ID3 (the only
                   format the wristband's decoder accepts: firmware/esp32/RehberV10/Mp3Speech.h);
    PiperWorker    the same voice in a long-lived child process, for callers whose Python has no piper_tts (the desk
                   bridge runs in .tools/placement-python, the voice lives in .tools/agent-e2e).

Nothing here is required: without piper_tts, numpy or libmp3lame.so the functions answer None / SpeechUnavailable and
the caller keeps its old path (piper CLI -> espeak-ng, ffmpeg). A stuck voice cannot hold a request: waiting for a free
slot, every sentence and the whole text share one deadline, and ONNX Runtime is told to stop when it passes. A voice
that never comes back from any slot is not used again (STUCK_AFTER_S), so later answers do not wait for it.
Tests: tests/service/tts_test.py. Equivalence with ffmpeg and timings: scripts/tests/bench_tts_engine.py.
"""
import io
import json
import logging
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
import wave

LOG = logging.getLogger('rehber.tts')

# ONNX Runtime 1.29+ sends usage events to Microsoft by default (its Privacy.md). Off before it loads: the desk and the
# server promise that nothing leaves this computer (27 Dec 2026: DNS log of a run without a network). Children inherit it.
os.environ.setdefault('ORT_DISABLE_TELEMETRY', '1')

WRIST_RATE = 16000
MP3_KBPS = 32
NOISE_SCALE, NOISE_W, SENTENCE_SILENCE_S = 0.45, 0.6, 0.15
DEFAULT_TIMEOUT_S = 15.0        # as the `piper` subprocess had
MAX_SPEECH_S = 60.0             # the device plays at most 60 s (Mp3Speech.h); longer text is refused, not cut
MAX_PARALLEL = 2                # the container has 2 CPUs
FAILURES_BEFORE_OFF = 3         # a voice that keeps failing is left to the command line for the rest of the process
STUCK_AFTER_S = 10.0            # a sentence this far past its own deadline is not slow, it will not come back

HIGHPASS_HZ = 80.0
PRESENCE_HZ, PRESENCE_DB, PRESENCE_OCTAVES = 3000.0, 2.5, 1.0


class SpeechUnavailable(Exception):
    """The in-process voice cannot speak now; `reason` says why (no text, ever)."""
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class SpeechTooLong(ValueError):
    """Over MAX_SPEECH_S: the caller says "text_too_long" (HTTP 422), it does not try another voice."""
    def __init__(self):
        super().__init__('text_too_long')


class SpeechTimeout(SpeechUnavailable):
    """The deadline passed: the machine is too busy, so another Piper would be late as well."""


def in_process_enabled():
    """REHBER_TTS_INPROCESS=0 goes back to one `piper` + `ffmpeg` per sentence."""
    return os.environ.get('REHBER_TTS_INPROCESS', '1').strip().lower() not in ('0', 'false', 'no', 'off')


def _threads():
    try:
        return max(1, min(4, int(os.environ.get('REHBER_TTS_THREADS', '1'))))
    except ValueError:
        return 1


# --- Text -----------------------------------------------------------------------------------------------------
_END = re.compile(r'(?<=[.!?…])\s+')
_NUMBER_WORDS = frozenset(
    'sıfır bir iki üç dört beş altı yedi sekiz dokuz on yirmi otuz kırk elli altmış yetmiş seksen doksan yüz bin milyon '
    'milyar trilyon virgül nokta eksi artı yüzde binde bölü kere ile'.split())


_CONTROL = re.compile(r'[\x00-\x08\x0e-\x1f\x7f]')      # a NUL stops the phonemiser (fuzzed 20 Dec 2026)


def _cut(text, limit):
    """Where to break a sentence longer than `limit`: after a comma, else between two words, but never inside a
    number ("iki bin | yirmi yedi" would be heard as two numbers) nor between a number and its unit."""
    comma = max(text.rfind(mark, 0, limit) for mark in (', ', '; ', ': '))
    if comma >= limit // 3:
        return comma + 1
    at = text.rfind(' ', 0, limit)
    while at > 0:
        before = text[:at].rsplit(' ', 1)[-1].strip('.,;:!?').lower()
        if before not in _NUMBER_WORDS:
            return at
        at = text.rfind(' ', 0, at)
    space = text.rfind(' ', 0, limit)
    return space if space > 0 else limit


def split_spoken(text, first_max=140, rest_max=220, min_chars=18):
    """Speakable pieces of an already normalised text (tr_speech.normalize), for speaking while the rest is made.

    The first piece is at most `first_max` characters (it decides how soon the user hears something), the others whole
    sentences of at most `rest_max`. Very short sentences are joined to the next one: each piece is its own MP3 and its
    own breath. Dots inside numbers and abbreviations are gone after normalisation, so a dot ends a sentence."""
    pieces, pending = [], ''
    for sentence in _END.split((text or '').strip()):
        sentence = f'{pending} {sentence.strip()}'.strip()
        pending = ''
        while True:
            limit = rest_max if pieces else first_max
            if len(sentence) <= limit:
                break
            at = _cut(sentence, limit)
            pieces.append(sentence[:at].strip())
            sentence = sentence[at:].strip()
        if len(sentence) < min_chars:
            pending = sentence
        elif sentence:
            pieces.append(sentence)
    if pending:
        if pieces and len(pieces[-1]) + 1 + len(pending) <= (rest_max if len(pieces) > 1 else first_max):
            pieces[-1] = f'{pieces[-1]} {pending}'
        else:
            pieces.append(pending)
    return pieces


# --- Voice ----------------------------------------------------------------------------------------------------
class _DeadlineSession:
    """onnxruntime session whose run() ends at the calling thread's deadline (RunOptions.terminate)."""
    def __init__(self, session, run_options):
        self._session, self._run_options = session, run_options
        self._local = threading.local()

    def set_deadline(self, deadline):
        self._local.deadline = deadline

    def run(self, outputs, inputs):
        left = getattr(self._local, 'deadline', None)
        left = DEFAULT_TIMEOUT_S if left is None else left - time.monotonic()
        if left <= 0:
            raise SpeechTimeout('timeout')
        options = self._run_options()
        timer = threading.Timer(left, setattr, (options, 'terminate', True))
        timer.daemon = True
        timer.start()
        try:
            return self._session.run(outputs, inputs, options)
        except Exception as error:
            if options.terminate:
                raise SpeechTimeout('timeout') from error
            raise
        finally:
            timer.cancel()


def load_piper(model):
    """(voice, SynthesisConfig class) of piper-tts 1.9.0, built by hand: PiperVoice.load has no thread setting and
    ONNX Runtime would start one thread per host core."""
    import onnxruntime
    from piper_tts import PiperVoice, SynthesisConfig
    from piper_tts.config import PiperConfig
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = _threads()
    options.inter_op_num_threads = 1
    # No growing arena: the server also holds Whisper, and an arena keeps the largest sentence's memory for good.
    options.enable_cpu_mem_arena = False
    session = onnxruntime.InferenceSession(str(model), sess_options=options, providers=['CPUExecutionProvider'])
    config = PiperConfig.from_dict(json.loads(Path(f'{model}.json').read_text(encoding='utf-8')))
    return PiperVoice(config=config, session=_DeadlineSession(session, onnxruntime.RunOptions)), SynthesisConfig


class PiperSpeech:
    """samples(spoken, length_scale) -> (float32 mono, rate). Loads the voice on the first call."""
    def __init__(self, model, loader=load_piper, timeout=DEFAULT_TIMEOUT_S):
        self.model, self.loader, self.timeout = str(model), loader, float(timeout)
        self._load_lock = threading.Lock()
        self._slots = threading.BoundedSemaphore(MAX_PARALLEL)
        self._running = {}      # thread -> deadline of the sentence it is speaking
        self._voice = None      # (voice, SynthesisConfig), or False after a failed load
        self._failures = 0

    @property
    def usable(self):
        """False once the voice could not be loaded or kept failing (callers use the command line then)."""
        return self._voice is not False

    def _loaded(self, deadline):
        if self._voice is None:
            if not self._load_lock.acquire(timeout=max(0.0, deadline - time.monotonic())):
                raise SpeechTimeout('timeout')
            try:
                if self._voice is None:
                    try:
                        self._voice = self.loader(self.model)
                    except ImportError:
                        self._voice = False   # normal outside the server image: the caller has its own path
                    except Exception as error:   # noqa: BLE001 - a broken voice file must not break the answer
                        self._voice = False
                        LOG.error('in-process Piper could not be loaded (%s)', type(error).__name__)
            finally:
                self._load_lock.release()
        if self._voice is False:
            raise SpeechUnavailable('not_loaded')
        return self._voice

    def warm_up(self):
        """Load the voice and run it once; True when it can speak."""
        try:
            self.samples('Hazır.', 1.0)
            return True
        except SpeechUnavailable:
            return False

    def samples(self, spoken, length_scale=1.0, timeout=None):
        """SpeechTooLong over MAX_SPEECH_S; SpeechUnavailable / SpeechTimeout when it cannot speak."""
        deadline = time.monotonic() + (self.timeout if timeout is None else float(timeout))
        voice, config_class = self._loaded(deadline)
        if self._stuck():
            self._voice = False
            LOG.error('in-process Piper is stuck; it is not used again')
            raise SpeechUnavailable('stuck')
        if not self._slots.acquire(timeout=max(0.0, deadline - time.monotonic())):
            raise SpeechTimeout('timeout')
        self._running[threading.get_ident()] = deadline
        try:
            result = self._samples(voice, config_class, spoken, length_scale, deadline)
            self._failures = 0
            return result
        except (SpeechTimeout, SpeechTooLong):
            raise
        except Exception as error:   # noqa: BLE001
            self._failures += 1
            LOG.error('in-process Piper failed (%s)', type(error).__name__)
            if self._failures >= FAILURES_BEFORE_OFF:
                self._voice = False
            raise SpeechUnavailable('failed') from error
        finally:
            self._running.pop(threading.get_ident(), None)
            self._slots.release()

    def _stuck(self):
        """Every slot is held by a sentence long past its deadline: without this, each later answer would wait its
        full 15 s for a slot before espeak-ng speaks."""
        running = list(self._running.values())
        return len(running) >= MAX_PARALLEL and time.monotonic() - max(running) > STUCK_AFTER_S

    @staticmethod
    def _samples(voice, config_class, spoken, length_scale, deadline):
        import numpy as np
        config = config_class(length_scale=float(length_scale), noise_scale=NOISE_SCALE, noise_w_scale=NOISE_W)
        set_deadline = getattr(voice.session, 'set_deadline', None)
        if set_deadline is not None:
            set_deadline(deadline)
        parts, total, rate = [], 0, voice.config.sample_rate
        silence = np.zeros(int(rate * SENTENCE_SILENCE_S), dtype=np.float32)
        for line in _CONTROL.sub(' ', str(spoken)).splitlines():      # the command line also reads line by line
            if not line.strip():
                continue
            for chunk in voice.synthesize(line.strip(), config):
                if parts:
                    parts.append(silence)
                    total += len(silence)
                parts.append(chunk.audio_float_array)
                total += len(chunk.audio_float_array)
                if total > MAX_SPEECH_S * rate:
                    raise SpeechTooLong()
                if time.monotonic() >= deadline:
                    raise SpeechTimeout('timeout')
        return (np.concatenate(parts) if parts else np.zeros(0, dtype=np.float32)), rate


_VOICES, _VOICES_LOCK = {}, threading.Lock()


def piper_voice(model):
    """The process-wide PiperSpeech of a voice file (several Engines share one loaded model)."""
    key = str(Path(model).resolve())
    with _VOICES_LOCK:
        if key not in _VOICES:
            _VOICES[key] = PiperSpeech(key)
        return _VOICES[key]


def wav_bytes(samples, rate):
    """float mono [-1, 1] -> 16-bit WAV bytes (the same rounding as the piper command line)."""
    import numpy as np
    pcm = np.clip(np.asarray(samples) * 32767.0, -32767.0, 32767.0).astype('<i2')
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm.tobytes())
    return buffer.getvalue()


# --- Wrist speaker filter and 16 kHz -------------------------------------------------------------------------
def _biquad_response(np, w, b, a):
    z1 = np.exp(-1j * w)
    z2 = z1 * z1
    return (b[0] + b[1] * z1 + b[2] * z2) / (a[0] + a[1] * z1 + a[2] * z2)


def _speaker_response(np, w, rate):
    """ffmpeg's `highpass=f=80,equalizer=f=3000:t=o:w=1:g=2.5` (RBJ biquads) at angular frequencies w."""
    w0 = 2.0 * math.pi * HIGHPASS_HZ / rate
    alpha, cos = math.sin(w0) / (2.0 * 0.707), math.cos(w0)
    high = _biquad_response(np, w, ((1 + cos) / 2, -(1 + cos), (1 + cos) / 2), (1 + alpha, -2 * cos, 1 - alpha))
    w0 = 2.0 * math.pi * PRESENCE_HZ / rate
    amp, cos = 10.0 ** (PRESENCE_DB / 40.0), math.cos(w0)
    alpha = math.sin(w0) * math.sinh(math.log(2.0) / 2.0 * PRESENCE_OCTAVES * w0 / math.sin(w0))
    bell = _biquad_response(np, w, (1 + alpha * amp, -2 * cos, 1 - alpha * amp),
                            (1 + alpha / amp, -2 * cos, 1 - alpha / amp))
    return high * bell


def _fast_length(n):
    """Smallest 2^a * 3^b >= n (the FFT is quick for it)."""
    best, three = None, 1
    while three < 3 * n:
        two = three
        while two < n:
            two *= 2
        best = two if best is None else min(best, two)
        three *= 3
    return best


def wrist_pcm(samples, rate, gain):
    """Voice samples -> float32 at 16 kHz for the wrist speaker: filter, gain and resampling in one FFT pass."""
    import numpy as np
    x = np.asarray(samples, dtype=np.float64)
    if not len(x):
        return np.zeros(0, dtype=np.float32)
    common = math.gcd(int(rate), WRIST_RATE)
    down, up = int(rate) // common, WRIST_RATE // common
    # Whole blocks of `down` samples in and `up` samples out; 0.2 s of padding swallows the filters' tails.
    blocks = _fast_length(math.ceil((len(x) + 0.2 * rate) / down))
    n_in, n_out = blocks * down, blocks * up
    spectrum = np.fft.rfft(x, n_in)
    freqs = np.arange(len(spectrum)) * (float(rate) / n_in)
    spectrum *= _speaker_response(np, 2.0 * math.pi * freqs / rate, rate) * float(gain)
    # Anti-alias: flat to 7,6 kHz, gone at 8 kHz (raised cosine).
    edge = np.clip((freqs - 7600.0) / 400.0, 0.0, 1.0)
    spectrum *= 0.5 + 0.5 * np.cos(np.pi * edge)
    keep = n_out // 2 + 1
    if len(spectrum) < keep:
        spectrum = np.concatenate([spectrum, np.zeros(keep - len(spectrum), dtype=spectrum.dtype)])
    y = np.fft.irfft(spectrum[:keep], n_out) * (n_out / n_in)
    return np.clip(y[:math.ceil(len(x) * up / down)], -1.0, 1.0).astype(np.float32)


# --- MP3 -----------------------------------------------------------------------------------------------------
_LAME, _LAME_LOCK = None, threading.Lock()


def _lame():
    """libmp3lame with its prototypes, or False. ffmpeg depends on the same library, so the image has it."""
    global _LAME
    with _LAME_LOCK:
        if _LAME is None:
            _LAME = _open_lame()
        return _LAME


def _open_lame():
    import ctypes
    from ctypes import POINTER, c_float, c_int, c_ubyte, c_void_p
    lib = None
    for name in ('libmp3lame.so.0', 'libmp3lame.so'):
        try:
            lib = ctypes.CDLL(name)
            break
        except OSError:
            continue
    if lib is None:
        LOG.warning('libmp3lame not found: ffmpeg encodes')
        return False
    try:
        lib.lame_init.restype = c_void_p
        lib.lame_init.argtypes = []
        for name in ('lame_set_in_samplerate', 'lame_set_out_samplerate', 'lame_set_num_channels', 'lame_set_brate',
                     'lame_set_mode', 'lame_set_bWriteVbrTag', 'lame_set_write_id3tag_automatic'):
            getattr(lib, name).argtypes = [c_void_p, c_int]
        lib.lame_init_params.argtypes = [c_void_p]
        lib.lame_encode_buffer_ieee_float.argtypes = [c_void_p, POINTER(c_float), POINTER(c_float), c_int,
                                                      POINTER(c_ubyte), c_int]
        lib.lame_encode_flush.argtypes = [c_void_p, POINTER(c_ubyte), c_int]
        lib.lame_close.argtypes = [c_void_p]
    except AttributeError:
        LOG.warning('libmp3lame is missing a function: ffmpeg encodes')
        return False
    return lib


def encode_mp3(pcm):
    """float32 16 kHz mono -> MP3 bytes as ffmpeg's `-b:a 32k -write_xing 0 -id3v2_version 0`; None without LAME."""
    import ctypes
    import numpy as np
    lib = _lame()
    if not lib:
        return None
    x = np.ascontiguousarray(pcm, dtype=np.float32)
    state = lib.lame_init()      # one encoder per call: nothing is shared between threads
    if not state:
        return None
    try:
        for setting, value in (('in_samplerate', WRIST_RATE), ('out_samplerate', WRIST_RATE), ('num_channels', 1),
                               ('brate', MP3_KBPS), ('mode', 3), ('bWriteVbrTag', 0), ('write_id3tag_automatic', 0)):
            getattr(lib, f'lame_set_{setting}')(state, value)
        if lib.lame_init_params(state) < 0:
            return None
        size = int(1.25 * len(x)) + 7200      # LAME's documented worst case
        out = (ctypes.c_ubyte * size)()
        data = x.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
        written = lib.lame_encode_buffer_ieee_float(state, data, data, len(x), out, size)
        if written < 0:
            return None
        tail = ctypes.cast(ctypes.byref(out, written), ctypes.POINTER(ctypes.c_ubyte))
        flushed = lib.lame_encode_flush(state, tail, size - written)
        if flushed < 0:
            return None
        return bytes(memoryview(out)[:written + flushed])
    finally:
        lib.lame_close(state)


# --- A voice in a child process (the desk bridge) -------------------------------------------------------------
class PiperWorker:
    """wav(spoken, length_scale) -> WAV bytes from a long-lived `python tts.py --worker MODEL`.

    For a caller whose own Python cannot import piper_tts. The child is started on the first call, asked over its
    pipes, killed when it misses the deadline and started again next time; it ends with its parent (stdin closes)."""
    def __init__(self, python, model, timeout=DEFAULT_TIMEOUT_S, popen=subprocess.Popen):
        self.python, self.model, self.timeout, self.popen = str(python), str(model), float(timeout), popen
        self._lock = threading.Lock()
        self._process = None
        self._failures = 0

    @property
    def usable(self):
        return self._failures < FAILURES_BEFORE_OFF

    def _start(self):
        self._process = self.popen([self.python, str(Path(__file__).resolve()), '--worker', self.model],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def close(self):
        process, self._process = self._process, None
        if process is None:
            return
        process.kill()
        for pipe in (process.stdin, process.stdout):
            try:
                pipe.close()
            except (OSError, ValueError):
                pass
        process.wait()

    def wav(self, spoken, length_scale=1.0, timeout=None):
        deadline = time.monotonic() + (self.timeout if timeout is None else float(timeout))
        if not self._lock.acquire(timeout=max(0.0, deadline - time.monotonic())):
            raise SpeechTimeout('timeout')
        try:
            for last in (False, True):
                try:
                    data = self._ask(spoken, length_scale, deadline)
                    break
                except (OSError, ValueError, KeyError, TypeError) as error:
                    self.close()
                    if time.monotonic() >= deadline:
                        raise SpeechTimeout('timeout') from error
                    if last:       # the first failure may be a child that had died since the last sentence
                        self._failures += 1
                        raise SpeechUnavailable('worker') from error
            self._failures = 0
        finally:
            self._lock.release()
        if not data:
            raise SpeechUnavailable('empty')
        return data

    def _ask(self, spoken, length_scale, deadline):
        if self._process is None or self._process.poll() is not None:
            self.close()
            self._start()
        process = self._process
        timer = threading.Timer(max(0.01, deadline - time.monotonic()), process.kill)   # a blocked read then ends
        timer.daemon = True
        timer.start()
        try:
            request = {'text': str(spoken), 'scale': float(length_scale)}
            process.stdin.write(json.dumps(request).encode('ascii') + b'\n')
            process.stdin.flush()
            size = int(json.loads(process.stdout.readline())['bytes'])
            data = process.stdout.read(size) if size else b''
        finally:
            timer.cancel()
        if len(data) != size:
            raise ValueError('answer')
        return data


def worker_main(model):
    """Requests on stdin ({"text", "scale"} per line), answers on stdout ({"bytes": n} line, then n WAV bytes)."""
    answers = os.fdopen(os.dup(1), 'wb')
    os.dup2(2, 1)       # nothing a library prints can get between the answers
    voice = PiperSpeech(model)
    voice.warm_up()
    for line in sys.stdin.buffer:
        try:
            request = json.loads(line)
            samples, rate = voice.samples(request['text'], request.get('scale', 1.0))
            data = wav_bytes(samples, rate) if len(samples) else b''
        except (SpeechUnavailable, ValueError, KeyError, TypeError):
            data = b''
        answers.write(json.dumps({'bytes': len(data)}).encode('ascii') + b'\n' + data)
        answers.flush()


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--worker':
        worker_main(sys.argv[2])
    else:
        sys.exit('usage: tts.py --worker MODEL.onnx')
