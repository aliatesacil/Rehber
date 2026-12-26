#!/usr/bin/env python3
"""Yerel Türkçe konuşma tanıma: masa köprüsünün kulağı (faster-whisper, Whisper small).

Köprü sayfası mikrofondan bir sözü yakalar (konuşma başlayınca açılır, susunca kapanır), WAV olarak köprüye
gönderir; köprü bu sunucuya sorar, gelen yazıdan isteği anlar (bridge_tools.voice_route), isteğe uygun kareyi
çeker ve cevabı sesli verir. Ses diske yazılmaz, ağa çıkmaz; yalnız bu dizüstünde yazıya çevrilir.

Çalışma ortamı: faster-whisper kurulu bir Python (.tools/agent-e2e, faster-whisper 1.1.1, ctranslate2 4.9). Köprü
onu --stt auto ile kendisi başlatır; elle:
  .tools/agent-e2e/bin/python scripts/hardware/stt_turkish.py --serve 8097
  .tools/agent-e2e/bin/python scripts/hardware/stt_turkish.py --file soru.wav [--device cpu]
POST /stt (gövde: WAV, 16-bit PCM ya da 32-bit kayan noktalı, her örnekleme hızı) -> JSON
  {"ok": true, "text": "Bu ne renk?", "reason": "ok", "ms": 85, ...}; GET /health -> {"ok": true, "device": ...}.
Yalnız 127.0.0.1'de dinler; tarayıcı kaynaklı (Origin başlıklı) istekleri reddeder.

Model: Systran/faster-whisper-small, .tools/whisper-models (464 MB, ses ölçümünde de kullanılan). 11 Ara 2026
ölçümü (Piper dfki sesiyle 6 komut, RTX 3070 dizüstü / i7-11800H): GPU (int8_float16) söz başına 0,07-0,13 sn,
işlemci (int8, 8 iş parçacığı) ≈1 sn. Alan sözcükleriyle (PROMPT) "Rehber" ve "Saat kaç?" doğru, onsuz "Pehber",
"Sokkaç". Ayrıntılı ölçüm: scripts/tests/eval_stt_turkish.py.
--model large-v3 (18 Ara 2026, aynı 640 istek, işlemci int8): kelime hatası %22,1 -> %10,2, doğru iş 578 -> 600, kaçan
uyanma 43 -> 23/144, yanlış uyanma 0 -> 1/176 ("Berber nerede?" -> "Rehber nerede?"). Ama GPU'da en çok 2,4 GB tutuyor;
Gemma e4b'nin yanında yalnız 2,2 GB boş kalıyor, yani sığmıyor. İşlemcide söz başına 5,2 sn (small GPU'da 0,13 sn).
Varsayılan small kaldı; ayrıntı .tools/datasets/agent-eval/stt-large/.
GPU: ctranslate2 CUDA 12 cuBLAS + cuDNN 9 ister. Sistemde yoksa .tools/tts-chatterbox ortamındaki nvidia
kitaplıkları kullanılır (süreç LD_LIBRARY_PATH ile kendini yeniden başlatır); GPU'da 1 GB'tan az boş bellek varsa ya
da yükleme olmazsa işlemciye düşer. Whisper small GPU'da ≈0,6 GB tutar.
Whisper sessizlikte ya da gürültüde Türkçe altyazı kalıpları uydurur ("Altyazı M.K.", "İzlediğiniz için
teşekkürler"): bunlar, konuşma olasılığı düşük sözler ve başlangıç cümlesinin geri yankısı reddedilir (judge()).
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import threading
import time
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services' / 'ocr'), str(ROOT / 'scripts' / 'hardware')]   # stt; bridge_tools, wake_word
from stt import clean_transcript   # noqa: E402  the server's subtitle filter (no dependencies)

MODELS = ROOT / '.tools' / 'whisper-models'
RATE = 16000
PAD_S = 0.3            # Whisper misses a first word that starts at sample 0 ("Bunu oku" -> "Munoz oku")
MAX_AUDIO_S = 15.0     # a spoken request; longer audio is cut (the page stops at 10 s)
MAX_BODY = 4 * 1024 * 1024
MIN_FREE_VRAM_MB = 1000
# A large model needs more: large-v3 int8_float16 beam 5 peaked at 2364 MB on the RTX 3070 (18 Dec 2026, 40 requests;
# small 572 MB). warm_up() decodes, so a model that does not fit falls back to the CPU at start; but Gemma may still be
# loading then: auto stays on the CPU unless this much is free. Next to Gemma e4b (4,8 GB) and the desktop, 2,2 of 8 GB
# were free: large-v3 does not fit there.
LARGE_FREE_VRAM_MB = 2800
QUIET_PEAK = 0.25      # quieter speech is raised towards this peak (at most MAX_GAIN)
MAX_GAIN = 10.0        # +20 dB

# Domain words as Whisper's initial prompt: the wake word and the requests the bridge understands. Without it the
# wake word came back as "Pehber"/"Fehber" and "Saat kaç?" as "Sokkaç." (11 Dec 2026, Piper dfki commands).
# eval_stt_turkish.py (640 requests, 4 synthetic voices x 4 rooms): this prompt vs the first one (one "Rehber", no
# "Tekrar et"): right job 579 = 579, question 204/226 vs 193/219, missed wake 42 vs 48/144, false wake 0 = 0/176.
# faster-whisper hotwords="Rehber" woke on 2 of 176 other sentences in noise: not used.
PROMPT = ('Rehber, bunu oku. Rehber, dur. Son kullanma tarihi ne? Dozu ne? Bu ne renk? Bu kaç liralık? '
          'Karekodu oku. Önümde ne var? Kim var? Saat kaç? Tekrar et. Işık açık mı? Bugün günlerden ne?')
HOTWORDS = None
_PROMPT_SENTENCES = [s.strip(' .?,').lower() for s in re.split(r'[.?]', PROMPT) if len(s.strip(' .?,')) > 4]


# ---------------------------------------------------------------- audio
def read_wav(data):
    """WAV baytları -> (mono float32 [-1, 1], örnekleme hızı). 16-bit PCM ve 32-bit kayan noktalı (biçim 3)."""
    if len(data) < 44 or data[:4] != b'RIFF' or data[8:12] != b'WAVE':
        raise ValueError('WAV değil')
    fmt, pos, pcm = None, 12, None
    while pos + 8 <= len(data):
        cid, size = data[pos:pos + 4], int.from_bytes(data[pos + 4:pos + 8], 'little')
        body = data[pos + 8:pos + 8 + size]
        if cid == b'fmt ' and len(body) >= 16:
            fmt = (int.from_bytes(body[0:2], 'little'), int.from_bytes(body[2:4], 'little'),
                   int.from_bytes(body[4:8], 'little'), int.from_bytes(body[14:16], 'little'))
        elif cid == b'data':
            pcm = body
            break
        pos += 8 + size + (size & 1)
    if fmt is None or pcm is None:
        raise ValueError('WAV başlığı eksik')
    tag, ch, sr, bits = fmt
    if tag == 0xFFFE and bits in (16, 32):   # WAVE_FORMAT_EXTENSIBLE: 16 bits are PCM, 32 bits float (the page's)
        tag = 1 if bits == 16 else 3
    if tag == 1 and bits == 16:
        x = np.frombuffer(pcm[:len(pcm) // 2 * 2], dtype='<i2').astype(np.float32) / 32768.0
    elif tag == 3 and bits == 32:
        x = np.frombuffer(pcm[:len(pcm) // 4 * 4], dtype='<f4').astype(np.float32)
    else:
        raise ValueError(f'desteklenmeyen WAV biçimi (biçim {tag}, {bits} bit)')
    if ch < 1 or sr < 4000 or sr > 192000:
        raise ValueError('WAV kanal ya da örnekleme hızı geçersiz')
    if ch > 1:
        x = x[:len(x) // ch * ch].reshape(-1, ch).mean(axis=1)
    return np.nan_to_num(x), sr


def resample(x, sr, target=RATE):
    """Pencereli sinc alçak geçiren + doğrusal ara değer (numpy). 48 / 44,1 kHz mikrofon -> 16 kHz."""
    x = np.asarray(x, dtype=np.float32)
    if sr == target or len(x) == 0:
        return x
    if sr > target:   # anti-alias: cut at 0.45 x target (7.2 kHz for 16 kHz)
        fc = 0.45 * target / sr
        n = np.arange(-64, 65)
        h = 2 * fc * np.sinc(2 * fc * n) * np.hamming(len(n))
        x = np.convolve(x, (h / h.sum()).astype(np.float32), mode='same')
    m = int(round(len(x) * target / sr))
    t = np.arange(m, dtype=np.float64) * (sr / target)
    return np.interp(t, np.arange(len(x)), x).astype(np.float32)


def prepare(x, sr):
    """Whisper girdisi: 16 kHz, doğru akım yok, sessiz konuşma yükseltilmiş, başta ve sonda PAD_S sessizlik."""
    x = resample(x, sr)[:int(MAX_AUDIO_S * RATE)]
    if len(x):
        x = x - float(np.mean(x))
        peak = float(np.max(np.abs(x)))
        if 1e-4 < peak < QUIET_PEAK:
            x = x * min(MAX_GAIN, QUIET_PEAK / peak)
    pad = np.zeros(int(PAD_S * RATE), dtype=np.float32)
    return np.concatenate([pad, x.astype(np.float32), pad])


# ---------------------------------------------------------------- what Whisper said
def collapse_repeats(text):
    """Gürültüde Whisper aynı cümleyi döngüyle yazar ("Bu ne? Bu ne? Bu ne?"): art arda aynı cümleler bire iner."""
    out = []
    for sent in re.split(r'(?<=[.?!])\s+', text):
        if sent and (not out or sent.lower() != out[-1].lower()):
            out.append(sent)
    return ' '.join(out)


def judge(text, avg_logprob=None, no_speech_prob=None):
    """(ok, reason): 'empty' | 'noise' | 'hallucination' | 'prompt_echo' | 'ok'."""
    t = ' '.join((text or '').split())
    if not re.search(r'\w', t):
        return False, 'empty'
    if not clean_transcript(t):   # only subtitle credits (its YouTube training data); "Altyazıyı oku." is a request
        return False, 'hallucination'
    low = t.lower()
    if sum(1 for s in _PROMPT_SENTENCES if s in low) >= 3:   # the prompt read back, not a request
        return False, 'prompt_echo'
    # Whisper's own skip rule (no_speech_threshold 0.6, log_prob_threshold -1.0), on the whole request
    if no_speech_prob is not None and avg_logprob is not None and no_speech_prob > 0.6 and avg_logprob < -1.0:
        return False, 'noise'
    if avg_logprob is not None and avg_logprob < -1.4:
        return False, 'noise'
    return True, 'ok'


# ---------------------------------------------------------------- GPU libraries
def cuda_lib_dirs():
    """cuBLAS / cuDNN / CUDA runtime dizinleri: REHBER_CUDA_LIBS, yoksa .tools/tts-chatterbox içindeki nvidia paketleri."""
    env = os.environ.get('REHBER_CUDA_LIBS')
    if env:
        return [d for d in env.split(os.pathsep) if d and Path(d).is_dir()]
    out = []
    for site in sorted((ROOT / '.tools' / 'tts-chatterbox' / 'lib').glob('python3*/site-packages/nvidia')):
        for pkg in ('cublas', 'cudnn', 'cuda_runtime'):
            d = site / pkg / 'lib'
            if d.is_dir():
                out.append(str(d))
    return out


def min_free_vram_mb(model):
    """--device auto'nun GPU'yu seçmesi için gereken boş bellek (MB): large modellerde LARGE_FREE_VRAM_MB."""
    return LARGE_FREE_VRAM_MB if 'large' in Path(str(model)).name.lower() else MIN_FREE_VRAM_MB


def free_vram_mb():
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'],
                           capture_output=True, text=True, timeout=5)
        return min(int(v) for v in r.stdout.split()) if r.returncode == 0 and r.stdout.split() else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def reexec_with_cuda_libs(argv, script=None):
    """ctranslate2 kitaplıkları dlopen ile süreç başında okunan LD_LIBRARY_PATH'te arar: gerekiyorsa yeniden başla.
    script: yeniden başlatılacak betik (varsayılan bu dosya; ölçüm betiği kendini verir)."""
    dirs = cuda_lib_dirs()
    have = os.environ.get('LD_LIBRARY_PATH', '').split(os.pathsep)
    if not dirs or all(d in have for d in dirs) or os.environ.get('REHBER_STT_REEXEC'):
        return
    env = dict(os.environ, REHBER_STT_REEXEC='1',
               LD_LIBRARY_PATH=os.pathsep.join(dirs + [p for p in have if p]))
    os.execve(sys.executable, [sys.executable, str(script or Path(__file__).resolve())] + list(argv), env)


# ---------------------------------------------------------------- the recogniser
class TurkishSTT:
    """faster-whisper sarmalayıcısı. __call__(wav_bytes) ya da transcribe(16 kHz float32) -> sözlük."""

    def __init__(self, model='small', device='auto', compute_type=None, threads=8, beam_size=5, log=print,
                 prompt=None, hotwords=HOTWORDS, ear=None):
        self.ear = ear   # WakeEar: puts a miswritten "Rehber" right
        if ear is not None and ear.again is None:
            ear.again = lambda x: self.transcribe(np.concatenate([np.zeros(int(PAD_S * RATE), np.float32), x]))['text']
        os.environ.setdefault('HF_HOME', str(MODELS))
        from faster_whisper import WhisperModel   # only in the STT environment
        self.model_name, self.beam_size, self.lock = model, beam_size, threading.Lock()
        self.prompt, self.hotwords = (PROMPT if prompt is None else prompt) or None, hotwords or None
        tried = []
        if device == 'auto':
            free, need = free_vram_mb(), min_free_vram_mb(model)
            device = 'cuda' if free is not None and free >= need else 'cpu'
            if device == 'cpu' and free is not None:
                tried.append(f'GPU boş bellek {free} MB < {need} MB')
        for dev in ([device, 'cpu'] if device == 'cuda' else [device]):
            ct = compute_type or ('int8_float16' if dev == 'cuda' else 'int8')
            try:
                self.model = WhisperModel(model, device=dev, compute_type=ct, cpu_threads=threads,
                                          download_root=None, local_files_only=True)
                self.device, self.compute_type = dev, ct
                self.warm_up()   # first decode allocates (GPU: also compiles); not the user's wait
                break
            except Exception as e:   # noqa: BLE001  (no CUDA libraries, out of memory: the CPU still works)
                tried.append(f'{dev}: {type(e).__name__}: {str(e)[:120]}')
        else:
            raise RuntimeError('Whisper yüklenemedi: ' + '; '.join(tried))
        self.notes = tried
        if tried:
            log('stt: ' + '; '.join(tried))

    def warm_up(self):
        """Yarım saniyelik kısık tonu bir kez çözdürür. VAD kapalı: açıkken konuşma olmayan sesi Whisper'a varmadan atar,
        GPU'nun ilk çözme gecikmesi ilk gerçek isteğe kalırdı (18 Ara ölçümü: 439-579 ms). Hata çağırana çıkar."""
        x = 0.002 * np.sin(2 * np.pi * 300 * np.arange(RATE // 2) / RATE, dtype=np.float32)
        with self.lock:
            for vad in (True, False):   # açık olan yalnız VAD modelini yükler
                segs, _ = self.model.transcribe(
                    x, language='tr', beam_size=self.beam_size, temperature=0.0, condition_on_previous_text=False,
                    without_timestamps=True, initial_prompt=self.prompt, hotwords=self.hotwords, vad_filter=vad,
                    max_new_tokens=8)
                list(segs)

    def transcribe(self, x16k):
        t0 = time.perf_counter()
        with self.lock:
            segs, info = self.model.transcribe(
                x16k, language='tr', task='transcribe', beam_size=self.beam_size, temperature=[0.0, 0.2, 0.4],
                condition_on_previous_text=False, without_timestamps=True, initial_prompt=self.prompt,
                hotwords=self.hotwords,
                vad_filter=True, vad_parameters={'min_silence_duration_ms': 500, 'speech_pad_ms': 200},
                no_speech_threshold=0.6, log_prob_threshold=-1.0, compression_ratio_threshold=2.4)
            segs = list(segs)
        raw = ' '.join(' '.join(s.text.split()) for s in segs).strip()
        text = collapse_repeats(clean_transcript(raw) or raw)
        lp = float(np.mean([s.avg_logprob for s in segs])) if segs else None
        ns = float(max(s.no_speech_prob for s in segs)) if segs else None
        ok, reason = judge(text, lp, ns)
        return {'ok': ok, 'text': text if ok else '', 'raw': text, 'reason': reason,
                'ms': round((time.perf_counter() - t0) * 1000, 1), 'audio_s': round(len(x16k) / RATE, 2),
                'speech_s': round(float(getattr(info, 'duration_after_vad', 0.0) or 0.0), 2),
                'avg_logprob': None if lp is None else round(lp, 3),
                'no_speech_prob': None if ns is None else round(ns, 3),
                'model': self.model_name, 'device': getattr(self, 'device', None)}

    def __call__(self, wav_bytes):
        x, sr = read_wav(wav_bytes)
        x = prepare(x, sr)
        got = self.transcribe(x)
        if self.ear:
            text = self.ear(got['text'], x)
            if text and not got['ok']:
                got.update(ok=True, reason='ok')
            got['text'] = text
        return got


# ---------------------------------------------------------------- "Rehber" heard in the sound, not in the text
class WakeEar:
    """Whisper kısa "Rehber"i sık başka söze çevirir ("Tekrar, bunu oku"). Küçük algılayıcı (wake_word.py) sözün başında
    "Rehber" duyduysa ve geri kalanı bileğin bildiği bir istekse yazının ilk sözü "Rehber" olur; yoksa yazı aynen kalır.

    24 Ara 2026, kör ölçüm (wake_exam.py, 10 yeni sentetik konuşmacı, 6 koşul): uyanma 427 -> 698/720, doğru iş 396 -> 599;
    başka 720 sözde yanlış uyanma 14 -> 36 (çoğu "Defter kitap aldım" gibi benzer sözler). İnsan sesiyle ölçülmedi.

    Televizyon ya da başkası konuşurken söylenen "Rehber, saat kaç?" cümlenin ortasında kalır: algılayıcı çok eminse söz
    oradan kesilir, geri kalanı yeniden yazdırılır."""
    LATEST_S = 2.5   # up to here the word is the start of the sentence; later it must be certain and have a request

    def __init__(self, detector, again=None):
        self.detector = detector
        self.sure = getattr(detector, 'sure', None)   # from here on the sound alone wakes, whatever was written
        self.word_end = getattr(detector, 'word_end_s', 0.2)   # the best score comes this long after the word
        self.again = again                            # 16 kHz sound -> text (the same Whisper), for the rest alone
        import bridge_tools   # the bridge's own rules decide what a request is
        self.rules = bridge_tools

    def _request(self, text):
        b = self.rules
        r = b.voice_route(text, faces=True)
        if r['action'] != 'ask':
            return r['action'] in ('stop', 'read', 'who', 'tool')
        q = b._fold(re.sub(r"[^\w\s']+", ' ', text))
        return bool(b._SCENE_RE.search(q) or b._CRITICAL_GUARD.search(q) or b._MONEY_GUARD.search(q)
                    or b.try_instant_answer(text, luma=100, last_answer='x'))

    def _wakes(self, text):
        return self.rules.voice_route(text, need_wake=True, faces=True)['action'] != 'ignore'

    def _same_question(self, own, text):
        """A question that both writings end with ("... kaç kere alacağım?"): understood, though no command of the wrist."""
        a, b = ([w for w in re.split(r'\W+', self.rules._fold(t)) if w] for t in (own, text))
        return own.rstrip().endswith('?') and len(a) > 1 and a[-2:] == b[-2:]

    def _called_later(self, text):
        """"Yeni komşuyu gördün mü? Rehber, dur." -> "Rehber, dur.": the name written at the start of a later sentence."""
        parts = re.split(r'(?<=[.!?…])\s+', text)
        return next((t for t in (' '.join(parts[k:]) for k in range(1, len(parts))) if self._wakes(t)), None)

    def __call__(self, text, x16k):
        if text and self._wakes(text):
            return text              # the network has never heard a person: it adds calls, it takes none away
        first, _, rest = text.strip().partition(' ')
        if self.rules._fold(first).startswith('rehber'):   # "Rehberlik dersi": the sound starts the same, the text knows
            return text
        known = bool(text) and (self._request(rest) if rest else not self._request(text))   # "Tekrar.": a request by itself
        if not known and self.sure is None:
            return text
        words = self.rules._fold(re.sub(r'[^\w\s]+', ' ', text)).split()
        try:
            hit = self.detector.detect(x16k)
            certain = self.sure is not None and hit['score'] >= self.sure
            tail = self._called_later(text) if hit['wake'] else None
            if tail:
                return tail
            if not hit['wake'] or hit['at_s'] is None or (hit['at_s'] > self.LATEST_S and not certain):
                return text
            later = [k for k, w in enumerate(words) if k and w.startswith('rehber')]
            if any(words[k] != 'rehber' for k in later):             # "okulda rehberlik dersi vardı"
                return text
            own = None
            if certain and self.again:
                own = self.again(x16k[int(max(0.0, hit['at_s'] - self.word_end) * RATE):])
                if own and self._wakes(own):
                    return own
                if own and (self._request(own) or self._same_question(own, text)):
                    return f'Rehber, {own}'
            if hit['at_s'] > self.LATEST_S or any(k > 1 for k in later):           # the name in the middle of other talk: only with a request, or last
                return 'Rehber.' if own == '' else text
            if known:
                return f'Rehber, {rest}' if rest else 'Rehber.'
            if not certain:
                return text
        except Exception:   # noqa: BLE001  (an extra: the text stands without it)
            return text
        return 'Rehber.'   # called, but not understood: awake and listening beats silence


def wake_ear(log=print):
    """WakeEar ya da None (algılayıcı yoksa: konuşma tanıma onsuz sürer)."""
    try:
        import wake_word
        det = wake_word.detector()
        return WakeEar(det) if det else None
    except Exception as e:   # noqa: BLE001
        log(f'uyandırma sözü algılayıcısı açılmadı: {type(e).__name__}: {str(e)[:120]}')
        return None


# ---------------------------------------------------------------- local server
def make_server(port, stt):
    """127.0.0.1:port üzerinde HTTP sunucusu (port 0: boş bir port). stt: __call__(wav) -> sözlük, model_name, ..."""
    import http.server

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass   # requests (and what was said) are not logged

        def _json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == '/health':
                self._json({'ok': True, 'model': stt.model_name, 'device': stt.device,
                            'compute_type': stt.compute_type, 'notes': stt.notes})
            else:
                self.send_error(404)

        def do_POST(self):
            if self.headers.get('Origin'):   # a web page in the browser: the bridge is the only client
                self.send_error(403)
                return
            if self.path != '/stt':
                self.send_error(404)
                return
            n = int(self.headers.get('Content-Length') or 0)
            if n <= 0 or n > MAX_BODY:
                self._json({'ok': False, 'error': 'ses boş ya da çok büyük'}, code=413 if n else 400)
                return
            try:
                self._json(stt(self.rfile.read(n)))
            except ValueError as e:
                self._json({'ok': False, 'error': str(e)}, code=400)

    return http.server.ThreadingHTTPServer(('127.0.0.1', port), Handler)


def serve(port, stt):
    httpd = make_server(port, stt)
    print(f'konuşma tanıma: http://127.0.0.1:{port}/ (Whisper {stt.model_name}, {stt.device}, {stt.compute_type})',
          flush=True)
    httpd.serve_forever()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--serve', type=int, metavar='PORT', help='yerel konuşma tanıma sunucusu (127.0.0.1)')
    ap.add_argument('--file', nargs='+', help='WAV dosyalarını yazıya çevir (JSON satırları)')
    ap.add_argument('--model', default='small', help='Whisper modeli (varsayılan small, .tools/whisper-models)')
    ap.add_argument('--device', choices=('auto', 'cuda', 'cpu'), default='auto')
    ap.add_argument('--threads', type=int, default=8, help='işlemcide iş parçacığı')
    a = ap.parse_args(argv)
    if not a.serve and not a.file:
        ap.error('--serve ya da --file')
    if a.device != 'cpu':
        reexec_with_cuda_libs(argv)
    stt = TurkishSTT(a.model, device=a.device, threads=a.threads, ear=wake_ear())
    if a.file:
        for f in a.file:
            print(json.dumps({'file': f, **stt(Path(f).read_bytes())}, ensure_ascii=False), flush=True)
    if a.serve:
        serve(a.serve, stt)


if __name__ == '__main__':
    main()
