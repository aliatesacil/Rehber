"""On-server Turkish speech-to-text for the wristband push-to-talk agent (REHBER).

The wristband records 16 kHz mono 16-bit PCM while READ is held and posts it to /v1/agent
(contract: docs/architecture/TELEFONSUZ_AJAN.md §4.1). This module validates that audio and
turns it into text with faster-whisper running locally on the server.

Privacy: audio is only ever held in memory. It is never written to disk, never logged and
never sent to a third party; the decoded PCM is dropped as soon as the transcript exists.
`faster_whisper` (and its `numpy` dependency) are imported lazily so the service and its
tests run without them; the status is then `sdk_missing` and /v1/agent answers 503.
"""
import logging
import os
import re
import struct
import threading

LOG = logging.getLogger('rehber.stt')

# ONNX Runtime 1.29+ sends usage events to Microsoft by default (its Privacy.md). Off before it loads: the desk and the
# server promise that nothing leaves this computer (27 Dec 2026: DNS log of a run without a network). Children inherit it.
os.environ.setdefault('ORT_DISABLE_TELEMETRY', '1')

SAMPLE_RATE = 16000
SAMPLE_BYTES = 2
MIN_SECONDS = 0.3
MAX_SECONDS = 15.0
MIN_PCM_BYTES = int(SAMPLE_RATE * MIN_SECONDS) * SAMPLE_BYTES   # 9,600
MAX_PCM_BYTES = int(SAMPLE_RATE * MAX_SECONDS) * SAMPLE_BYTES   # 480,000
# RIFF/WAVE header plus optional LIST/fact chunks in front of the data chunk.
WAV_HEADER_ALLOWANCE = 4096
MAX_WAV_BYTES = MAX_PCM_BYTES + WAV_HEADER_ALLOWANCE

DEFAULT_ENGINE = 'whisper'
DEFAULT_MODEL = 'small'
DEVICES = ('cpu', 'cuda', 'auto')
DEFAULT_DEVICE = 'cpu'      # the container has no GPU; cuda / auto only for a server on the user's own computer
DEFAULT_THREADS = 2         # the container's CPU limit (compose.yaml)
STT_STATUSES = ('ok', 'disabled', 'sdk_missing')

_WAV_TYPES = ('audio/wav', 'audio/x-wav', 'audio/wave', 'audio/vnd.wave')

# Whisper's best-known Turkish hallucinations on silence or noise (subtitle credits learned from training
# data). A whole sentence that is one of these is dropped; a sentence that only contains such a word is kept:
# "Altyazıyı oku." and an address with ".com" in it are things the user says.
_CREDIT_RE = re.compile(
    r'(?:t[üu]rk[çc]e\s+)?altyaz[ıi](?:lar)?(?:\s*:?\s*m\.?\s?k)?|m\.\s?k'
    r'|(?:beni\s+)?izledi[ğg]iniz\s+i[çc]in(?:\s+(?:[çc]ok|hepinize|herkese))*\s+te[şs]ekk[üu]r(?:ler)?(?:\s+eder(?:im|iz))?'
    r'|(?:kanal[ıi]m(?:[ıi]za|a)\s+)?abone\s+ol(?:may[ıi]\s+unutmay[ıi]n(?:[ıi]z)?|un(?:uz)?)'
    r'|(?:bir\s+)?sonraki\s+videoda\s+g[öo]r[üu][şs]mek\s+[üu]zere(?:\s+ho[şs][çc]a\s*kal[ıi]n)?'
    r'|videoyu\s+be[ğg]enmeyi(?:\s+ve\s+abone\s+olmay[ıi])?\s+unutmay[ıi]n(?:[ıi]z)?|iyi\s+seyirler(?:\s+dilerim)?'
    r'|sesli\s+betimleme(?:\s+(?:derne[ğg]i|yap[ıi]m[ıi]))?|(?:https?://)?www\.\S+', re.I)
_SENTENCE_RE = re.compile(r'(?<=[.!?…])\s+')
# A segment the model itself marks as probable non-speech is dropped.
NO_SPEECH_PROB_MAX = 0.6
# A segment whose text compresses far better than speech does is a repetition loop ("Geri al. Geri al.
# Geri al. ..." on noise). 2.4 is Whisper's own fallback threshold; decoding here is fixed at temperature
# 0, so without this check the loop would reach the agent as a command.
COMPRESSION_RATIO_MAX = 2.4
# Quiet speech is raised until its peak is QUIET_PEAK of full scale, by at most MAX_GAIN (+20 dB), as on the desk bridge
# (scripts/hardware/stt_turkish.py). Same audio with and without it, rule written first (21-22 Dec 2026, dev seed 33, 2790
# clips, .tools/datasets/agent-eval/stt-decode33): commands reached 1170 -> 1215, wrong consequential ones 23 -> 18, SOS calls
# missed 23 -> 9; nearly all of it on recordings 30 dB down. Refused by the same rule: without_timestamps, beam 2, repetition
# penalty, no_repeat_ngram, VAD 400/200 ms, these together, 0.3 s of silence around the speech, a 100 Hz high-pass.
QUIET_PEAK = 0.25
MAX_GAIN = 10.0



# Short commands without context are where Whisper guesses wrong ("Saat kaç" -> "Sokkaç"). The
# prompt is the wristband's command vocabulary; it is text the model reads, never spoken back.
# 17 Dec 2026: adding the newer commands ("Canlı bak", "Günün özeti", "Maillerimi oku", "Takvimimde ne var?" ...) helped
# them (95 -> 128 of 192 on dev seed 31) but doubled the commands Whisper wrote into everyday non-command speech (19 ->
# 36 of 200, those phrases word for word) and gave one confident false "İmdat": not adopted
# (scripts/tests/eval_voice_commands.py PROMPTS, --set new/other/noise). Whisper keeps only the last 223 prompt tokens;
# this one is 192.
DEFAULT_BEAM = 5
COMMAND_PROMPT = (
    'Rehber bilekliğine Türkçe komutlar: Oku. Saat kaç? Bugün günlerden ne? Pil ne durumda? Sesi aç. '
    'Sesi kıs. Sessiz moda geç. Sessiz modu kapat. Daha yavaş konuş. Tekrar et. Özetle. Bu ne renk? '
    'Bu kaç lira? Son kullanma tarihi ne? Dozu ne? Gluten var mı? Önümde ne var? Karekodu oku. Işık açık mı? '
    'Işığı bul. Alarm dinle. Engel uyarısını kapat. Düşme algılamayı aç. Yaşlı profiline geç. '
    'Kurulum kipini aç. Neredeyim? İmdat! Acil yardım. Evet. Hayır. Biraz daha. Geri al. Tekrar bak. Ya bu?'
)

class AudioError(ValueError):
    """The request audio is unusable; `status` is the HTTP status (400, 413 or 415)."""
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = int(status)
        self.reason = reason


class SttUnavailable(Exception):
    """Speech recognition is not installed, disabled or failed; /v1/agent answers 503."""
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


# --- Request audio validation -------------------------------------------------------------
def _media_params(content_type):
    parts = [p.strip() for p in str(content_type or '').split(';')]
    media = parts[0].lower() if parts else ''
    params = {}
    for part in parts[1:]:
        if '=' in part:
            key, value = part.split('=', 1)
            params[key.strip().lower()] = value.strip().strip('"').lower()
    return media, params


def audio_kind(content_type):
    """'l16' for audio/L16;rate=16000;channels=1, 'wav' for a WAV media type, else None.

    RFC 2586 makes `channels` optional (default 1) but `rate` mandatory for audio/L16.
    """
    media, params = _media_params(content_type)
    if media == 'audio/l16':
        if params.get('rate') == str(SAMPLE_RATE) and params.get('channels', '1') == '1':
            return 'l16'
        return None
    if media in _WAV_TYPES:
        return 'wav'
    return None


def max_body_bytes(kind):
    return MAX_WAV_BYTES if kind == 'wav' else MAX_PCM_BYTES


def validate_pcm(pcm):
    """Raise AudioError unless `pcm` is whole s16le samples lasting 0.3-15 s."""
    if len(pcm) % SAMPLE_BYTES:
        raise AudioError(400, 'audio_format')
    if len(pcm) < MIN_PCM_BYTES:
        raise AudioError(400, 'audio_short')
    if len(pcm) > MAX_PCM_BYTES:
        raise AudioError(413, 'audio_long')
    return pcm


def decode_wav(body):
    """Return the PCM payload of a RIFF/WAVE PCM 16 kHz mono 16-bit file.

    A malformed container is a 400; a well-formed WAV in another sample format is a 415.
    """
    if len(body) < 12 or body[:4] != b'RIFF' or body[8:12] != b'WAVE':
        raise AudioError(400, 'audio_format')
    pos = 12
    fmt = None
    while pos + 8 <= len(body):
        chunk_id = body[pos:pos + 4]
        size = struct.unpack_from('<I', body, pos + 4)[0]
        start = pos + 8
        if chunk_id == b'fmt ':
            if size < 16 or start + 16 > len(body):
                raise AudioError(400, 'audio_format')
            tag, channels, rate, _byte_rate, align, bits = struct.unpack_from('<HHIIHH', body, start)
            fmt = (tag, channels, rate, align, bits)
        elif chunk_id == b'data':
            if fmt is None:
                raise AudioError(400, 'audio_format')
            if fmt != (1, 1, SAMPLE_RATE, SAMPLE_BYTES, 16):
                raise AudioError(415, 'audio_type')
            # Streaming writers put 0 or 0xFFFFFFFF as the size; take what is present.
            end = len(body) if size in (0, 0xFFFFFFFF) else start + size
            if end > len(body):
                raise AudioError(400, 'audio_format')
            return body[start:end]
        pos = start + size + (size & 1)  # chunks are word aligned
    raise AudioError(400, 'audio_format')


def decode_audio(kind, body):
    """Validated s16le PCM from an L16 or WAV request body."""
    if kind == 'wav':
        return validate_pcm(decode_wav(body))
    if kind == 'l16':
        return validate_pcm(body)
    raise AudioError(415, 'audio_type')


def pcm_seconds(pcm):
    return len(pcm) / float(SAMPLE_RATE * SAMPLE_BYTES)


def clean_transcript(text):
    """Collapse whitespace; drop the sentences that are only Whisper's known silence hallucinations.

    Repeated sentences stay: agent.transcript_loop asks before a command with consequences because of them."""
    flat = ' '.join(str(text or '').split())
    return ' '.join(part for part in _SENTENCE_RE.split(flat) if not _CREDIT_RE.fullmatch(part.strip(' .,!?…"\'')))


# --- Transcriber -------------------------------------------------------------------------
def _load_sdk():
    try:
        import faster_whisper  # noqa: PLC0415 - optional dependency, imported lazily on purpose
    except ImportError:
        return None
    return faster_whisper


def _env_engine():
    value = str(os.environ.get('REHBER_STT_ENGINE', DEFAULT_ENGINE)).strip().lower()
    return value or DEFAULT_ENGINE


def _env_int(name, default, low, high):
    """An integer from the environment; empty, unreadable or out of range = the default (never a failed start)."""
    try:
        value = int(str(os.environ.get(name, '')).strip() or default)
    except ValueError:
        return default
    return value if low <= value <= high else default


def _env_device():
    value = str(os.environ.get('REHBER_WHISPER_DEVICE', '')).strip().lower()
    return value if value in DEVICES else DEFAULT_DEVICE


def _pcm_to_float32(pcm):
    import numpy  # noqa: PLC0415 - installed with faster-whisper
    return numpy.frombuffer(pcm, dtype='<i2').astype(numpy.float32) / 32768.0


def _speech_samples(pcm):
    """What Whisper gets: float32 samples without a constant offset, quiet speech raised."""
    audio = _pcm_to_float32(pcm)
    if not len(audio):
        return audio
    audio = audio - audio.mean()
    peak = float(abs(audio).max())
    return audio * min(MAX_GAIN, QUIET_PEAK / peak) if 1e-4 < peak < QUIET_PEAK else audio


class WhisperTranscriber:
    """faster-whisper, Turkish, beam 5, one temperature (no sampling), with VAD; injectable model factory.

    `model_factory()` returns an object exposing `.transcribe(audio, **kwargs)` like
    `faster_whisper.WhisperModel`; by default the model named by REHBER_WHISPER_MODEL (a size
    such as `small` or a local CTranslate2 model directory) is loaded on first use or by warm_up().
    REHBER_WHISPER_DEVICE: cpu (int8, default), cuda (int8_float16) or auto; a GPU that does not work
    (no CUDA libraries, no room next to Gemma) falls back to the CPU. REHBER_WHISPER_THREADS: CPU threads.
    REHBER_WHISPER_BEAM: beam size.
    """

    def __init__(self, engine=None, model_name=None, model_factory=None, cpu_threads=None,
                 to_array=None, device=None, beam_size=None):
        self.engine = (engine or _env_engine()).strip().lower()
        self.model_name = model_name or os.environ.get('REHBER_WHISPER_MODEL', '').strip() or DEFAULT_MODEL
        self._factory = model_factory
        self._to_array = to_array or _speech_samples
        self.cpu_threads = int(cpu_threads or _env_int('REHBER_WHISPER_THREADS', DEFAULT_THREADS, 1, 32))
        self.beam_size = int(beam_size or _env_int('REHBER_WHISPER_BEAM', DEFAULT_BEAM, 1, 10))
        self.device = device or _env_device()   # as asked for; the device in use once the model is loaded
        self._model = None
        # Only for eval_voice_commands.py, which compares prompts and decoder settings on the same audio.
        self.prompt = None   # None = COMMAND_PROMPT
        self.decode = {}     # extra or changed faster-whisper options
        self._load_lock = threading.Lock()
        # Two CPUs in the container: one transcription at a time keeps OCR responsive.
        self._run_lock = threading.Lock()

    def status(self):
        if self.engine != 'whisper':
            return 'disabled'
        if self._factory is None and _load_sdk() is None:
            return 'sdk_missing'
        return 'ok'

    def _default_factory(self):
        sdk = _load_sdk()
        if sdk is None:
            raise SttUnavailable('sdk_missing')
        if self.device != 'cpu':
            try:
                model = self._open(sdk, 'cuda', 'int8_float16')
                self._exercise(model)   # missing cuBLAS or a full GPU only shows when something is decoded
                self.device = 'cuda'
                return model
            except Exception as error:  # noqa: BLE001 - slower on the CPU beats no speech recognition
                LOG.warning('whisper: GPU not usable (%s), using the CPU', type(error).__name__)
        self.device = 'cpu'
        return self._open(sdk, 'cpu', 'int8')

    def _open(self, sdk, device, compute_type):
        """The model from disk; the network is asked (and the model downloaded) only when it is not there. By name alone
        faster-whisper asks Hugging Face at every start, even with the model in the cache."""
        options = {'device': device, 'compute_type': compute_type, 'cpu_threads': self.cpu_threads, 'num_workers': 1}
        try:
            return sdk.WhisperModel(self.model_name, local_files_only=True, **options)
        except FileNotFoundError:   # huggingface_hub LocalEntryNotFoundError
            return sdk.WhisperModel(self.model_name, **options)

    def _options(self):
        """Deterministic decoding (one temperature, no sampling fallback): the same press gives the same command.
        The wristband's own vocabulary as the initial prompt biases short, context-free commands toward words it
        understands (measured: scripts/tests/e2e_telefonsuz.py)."""
        return dict(language='tr', beam_size=self.beam_size, temperature=0.0, vad_filter=True,
                    condition_on_previous_text=False, initial_prompt=self.prompt or COMMAND_PROMPT) | self.decode

    def _exercise(self, model):
        """Decode one second of a faint tone: the first run loads the VAD and allocates (GPU: also compiles)."""
        audio = self._to_array(b'\x40\x00\xc0\xff' * (SAMPLE_RATE // 2))   # -54 dBFS
        for vad in (True, False):   # VAD drops this sound, so only the run without it reaches Whisper
            segments, _info = model.transcribe(audio, **(self._options() | {'vad_filter': vad, 'max_new_tokens': 8}))
            for _segment in segments:
                pass

    def warm_up(self):
        """Load the model and decode once, so that the first spoken request does not wait for it (app.create_app,
        background thread). True when ready; never raises: a failure is reported by the first request."""
        try:
            if self.status() != 'ok':
                return False
            model = self._get_model()
            with self._run_lock:
                self._exercise(model)
            return True
        except Exception as error:  # noqa: BLE001
            LOG.warning('whisper warm-up failed: %s', type(error).__name__)
            return False

    def _get_model(self):
        with self._load_lock:
            if self._model is None:
                factory = self._factory or self._default_factory
                try:
                    self._model = factory()
                except SttUnavailable:
                    raise
                except Exception as error:  # noqa: BLE001 - e.g. model download blocked
                    raise SttUnavailable('model_load') from error
            return self._model

    def transcribe(self, pcm):
        """Blocking; returns the cleaned transcript ('' when nothing was understood)."""
        return self.transcribe_detail(pcm)['text']

    def transcribe_detail(self, pcm):
        """{'text': cleaned transcript, 'logprob': the lowest average log-probability of the kept
        segments (Whisper's own confidence; None when nothing was kept)}. Never the audio."""
        status = self.status()
        if status != 'ok':
            raise SttUnavailable(status)
        model = self._get_model()
        try:
            audio = self._to_array(pcm)
        except ImportError as error:
            raise SttUnavailable('sdk_missing') from error
        with self._run_lock:
            try:
                segments, _info = model.transcribe(audio, **self._options())
                texts, logprobs = [], []
                for segment in segments:  # a generator: decoding happens while iterating
                    no_speech = getattr(segment, 'no_speech_prob', 0.0)
                    if isinstance(no_speech, (int, float)) and no_speech > NO_SPEECH_PROB_MAX:
                        continue
                    ratio = getattr(segment, 'compression_ratio', 0.0)
                    if isinstance(ratio, (int, float)) and ratio > COMPRESSION_RATIO_MAX:
                        continue
                    texts.append(str(getattr(segment, 'text', '') or ''))
                    logprob = getattr(segment, 'avg_logprob', None)
                    if isinstance(logprob, (int, float)) and not isinstance(logprob, bool):
                        logprobs.append(float(logprob))
            except Exception as error:  # noqa: BLE001 - never a crash, never a transcript leak
                raise SttUnavailable('error') from error
        text = clean_transcript(' '.join(texts))
        return {'text': text, 'logprob': min(logprobs) if text and logprobs else None}
