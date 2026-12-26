#!/usr/bin/env python3
"""Doğal Türkçe ses: Chatterbox Multilingual (Resemble AI, MIT) için yerel ses sunucusu ve adaptör.

Piper'ın tek Türkçe sesi (dfki) belirsiz ve tekdüze; Chatterbox çok dilli, Türkçe destekli ve çok daha doğal.
Ama PyTorch + CUDA ister ve ayrı bir Python ortamında durur (.tools/tts-chatterbox). Bu yüzden iki kullanım:

1. Sunucu (masa köprüsü bunu kullanır; köprü torch'suz ortamda çalışır):
     .tools/tts-chatterbox/bin/python scripts/hardware/chatterbox_voice.py --serve 8096
   POST /tts {"text": "...", "slow": false, "rate_wpm": 165} -> audio/wav (24 kHz, son işlemeli). GET /health ->
   {"ok": true}. POST /tts/stream {"texts": ["1. cümle", ...]} -> her cümle hazır olur olmaz: 4 bayt uzunluk
   (little-endian) + WAV; sondaki 0 uzunluk "hepsi geldi" demektir (köprü ilk cümleyi çalarken gerisi üretilir).
   rate_wpm (kullanıcının profili): modelin hız ayarı yok, ses perdesi bozulmadan uzatılır (voice_master.stretch).
   Yalnız 127.0.0.1'de dinler. Köprü --voice chatterbox ile bağlanır, sunucu yoksa Piper'a düşer.
2. Adaptör (ölçüm ve ses paketi üretimi aynı ortamda):
     scripts/tests/eval_tts_turkish.py synth --voice module --module scripts/hardware/chatterbox_voice.py:factory
     scripts/firmware/poc_prompt_clips.py --wav-voice scripts/hardware/chatterbox_voice.py:factory

Metin önce Türkçe söylenişe çevrilir (services/ocr/tr_speech.py), cümlelere bölünüp tek tek üretilir (uzun girdide
model sürüklenmesin), aralarına kısa sessizlik konur, sonra ses son işlemeden geçer (voice_master.py).
Ses kimliği (11 Ara 2026 ölçümü, scripts/tests/eval_tts_turkish.py, 40 cümle, Whisper geri dinleme):
modelin varsayılan konuşmacısı İngilizce ve Türkçeyi aksanlı okuyor ("Mart" -> "March", "mililitre" -> "minit çek";
kelime hatası %16,4, kritik öbek 21/33). Kısa bir Türkçe örnekle (REF_DEFAULT: Piper dfki sesinin 10 sn'lik bir
cümlesi, kişi kaydı değil) %6,5-9,2, kritik 25-30/33. Varsayılan ayar sıcaklık 0,5 / cfg 0,3 (kritik 30/33, ağır ve
tane tane). Örnek yoksa üretmek için: --make-ref. Başka bir sesle (--ref) yalnız rızası alınmış bir kayıt kullanın.
Hız (RTX 3070 dizüstü, fp32): RTF ≈0,54 (cümle başına ≈2-3 sn), GPU belleği ≈3,5 GB; CPU'da RTF ≈4.
Model dosyaları HF_HOME altına iner (varsayılan .tools/tts-chatterbox/hf, ≈3 GB).
"""
import argparse
import collections
import hashlib
import json
import os
import re
import struct
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
os.environ.setdefault('HF_HOME', str(ROOT / '.tools' / 'tts-chatterbox' / 'hf'))
import tr_speech  # noqa: E402
import voice_master  # noqa: E402

REF_DEFAULT = ROOT / '.tools' / 'tts-chatterbox' / 'ref-tr.wav'
REF_TEXT = ('Merhaba, ben Rehber. Gözünün göremediğini sana söylerim: ilacın son kullanma tarihini, paranın '
            'değerini ve önündeki yolu. Yavaş ve açık konuşurum.')
CUES_DIR = ROOT / '.tools' / 'tts-chatterbox' / 'cues'   # pre-rendered waiting cues (<name>.wav), read by the bridge
SENTENCE_GAP_S = 0.18
MAX_CHUNK = 220   # characters per generation; longer sentences are split at commas


def split_sentences(text):
    """Speakable chunks: sentences, and long sentences at commas/semicolons."""
    parts = [p.strip() for p in re.split(r'(?<=[.!?])\s+', text) if p.strip()]
    out = []
    for p in parts:
        while len(p) > MAX_CHUNK:
            cut = max(p.rfind(',', 0, MAX_CHUNK), p.rfind(';', 0, MAX_CHUNK), p.rfind(' ', 0, MAX_CHUNK))
            cut = cut if cut > 40 else MAX_CHUNK
            out.append(p[:cut + 1].strip())
            p = p[cut + 1:].strip()
        if p:
            out.append(p)
    return out


BASE_WPM = 165.0   # the speed the model speaks at (bridge_tools.piper_length_scale's 1.0)


def at_rate(wav, rate_wpm):
    """The same speech at the listener's speed: 140 (yaşlı) is 18 % longer, 220 (uzman) 25 % shorter."""
    try:
        rate = float(rate_wpm or BASE_WPM)
    except (TypeError, ValueError):
        return wav
    factor = BASE_WPM / min(300.0, max(90.0, rate))
    if abs(factor - 1.0) < 0.02:
        return wav
    x, sr = voice_master.read_wav(wav)
    return voice_master.write_wav(voice_master.stretch(x, sr, factor), sr)


class ChatterboxTurkish:
    """voice(text, slow=False) -> mastered WAV bytes."""

    def __init__(self, device=None, ref=None, exaggeration=0.5, cfg_weight=0.3, temperature=0.5, seed=11,
                 t3_bf16=True):
        import torch
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        self.torch = torch
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = ChatterboxMultilingualTTS.from_pretrained(device=self.device)
        self.sr = self.model.sr
        # bf16 text-to-token model: GPU weights 3.3 -> 2.3 GB at the same speed. The vocoder (s3gen) stays fp32:
        # in bf16 it produced garbage and a shape error (11 Dec 2026); fp16 autocast hit a CUDA assert.
        self.t3_bf16 = bool(t3_bf16) and self.device == 'cuda'
        if self.t3_bf16:
            self.model.t3.to(dtype=torch.bfloat16)
            torch.cuda.empty_cache()
        if ref is None and REF_DEFAULT.is_file():
            ref = REF_DEFAULT
        self.ref = str(ref) if ref else None
        if self.ref:
            self.model.prepare_conditionals(self.ref, exaggeration=exaggeration)
        self.exaggeration, self.cfg_weight, self.temperature, self.seed = exaggeration, cfg_weight, temperature, seed
        self.lock = threading.Lock()   # one generation at a time on the GPU
        self.cache = collections.OrderedDict()
        # Disk cache: waiting cues, help texts and repeated answers are generated once, then served instantly.
        cache_dir = os.environ.get('REHBER_CB_CACHE', str(ROOT / '.tools' / 'tts-chatterbox' / 'cache'))
        self.cache_dir = Path(cache_dir) if cache_dir else None
        ref_id = hashlib.sha1(Path(self.ref).read_bytes()).hexdigest()[:12] if self.ref else 'default'
        self.settings_id = f'{ref_id}-{exaggeration}-{cfg_weight}-{temperature}-{seed}-v1' + ('-t3bf16' if self.t3_bf16 else '')

    def _chunk(self, text, slow, seed=None):
        torch = self.torch
        torch.manual_seed(self.seed if seed is None else seed)   # same sentence -> same voice every time (cacheable, testable)
        amp = torch.autocast('cuda', dtype=torch.bfloat16) if self.t3_bf16 else torch.autocast('cuda', enabled=False)
        with torch.inference_mode(), amp:
            wav = self.model.generate(text, language_id='tr', exaggeration=self.exaggeration,
                                      cfg_weight=min(self.cfg_weight, 0.15) if slow else self.cfg_weight,
                                      temperature=self.temperature)
        return wav.squeeze(0).float().cpu().numpy().astype('float64')

    def stream(self, texts, slow=False, rate_wpm=None):
        """One mastered WAV per text, each as soon as it is made (same caches as a single call)."""
        for text in texts:
            yield self(text, slow=slow, rate_wpm=rate_wpm)

    def __call__(self, text, slow=False, rate_wpm=None, seed=None):
        """seed: another sampling seed for one sentence the default seed renders badly (poc_prompt_clips --reseed)."""
        return at_rate(self._speech(text, slow, seed), rate_wpm)

    def _speech(self, text, slow, seed):
        import numpy as np
        spoken = tr_speech.normalize(text) or text
        key = (spoken, bool(slow), seed)
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        disk = None
        if self.cache_dir is not None:
            tag = '' if seed is None else f'|seed={seed}'
            digest = hashlib.sha1(f'{self.settings_id}|{int(bool(slow))}|{spoken}{tag}'.encode('utf-8')).hexdigest()
            disk = self.cache_dir / f'{digest}.wav'
            if disk.is_file():
                out = disk.read_bytes()
                self.cache[key] = out
                return out
        gap = np.zeros(int(SENTENCE_GAP_S * self.sr))
        pieces = []
        with self.lock:
            for chunk in split_sentences(spoken):
                pieces += [self._chunk(chunk, slow, seed), gap]
        audio = np.concatenate(pieces[:-1]) if pieces else np.zeros(0)
        out = voice_master.write_wav(voice_master.master(audio, self.sr), self.sr)
        self.cache[key] = out
        if disk is not None:
            try:
                disk.parent.mkdir(parents=True, exist_ok=True)
                tmp = disk.with_suffix('.tmp')
                tmp.write_bytes(out)
                tmp.replace(disk)
            except OSError:
                pass
        while len(self.cache) > 64:
            self.cache.popitem(last=False)
        return out


def factory():
    """For eval_tts_turkish.py --voice module and poc_prompt_clips.py --wav-voice (settings from the environment)."""
    env = os.environ.get
    return ChatterboxTurkish(ref=env('REHBER_VOICE_REF') or None,
                             exaggeration=float(env('REHBER_CB_EXAG', '0.5')),
                             cfg_weight=float(env('REHBER_CB_CFG', '0.3')),
                             temperature=float(env('REHBER_CB_TEMP', '0.5')),
                             seed=int(env('REHBER_CB_SEED', '11')),
                             t3_bf16=env('REHBER_CB_T3_BF16', '1') == '1')


def serve(port, voice, ready=None):
    import http.server

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):   # quiet
            pass

        def _send(self, code, body, ctype):
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == '/health':
                self._send(200, json.dumps({'ok': True, 'device': voice.device, 'sr': voice.sr}).encode(),
                           'application/json')
            else:
                self._send(404, b'', 'text/plain')

        def do_POST(self):
            if self.path not in ('/tts', '/tts/stream'):
                return self._send(404, b'', 'text/plain')
            try:
                n = int(self.headers.get('Content-Length', '0'))
                if n > 16384:
                    return self._send(413, b'', 'text/plain')
                body = json.loads(self.rfile.read(n) or b'{}')
                texts = [str(t).strip() for t in ((body.get('texts') or []) if self.path == '/tts/stream' else [body.get('text', '')])]
                if not texts or not all(texts) or sum(map(len, texts)) > 2000:
                    return self._send(400, b'', 'text/plain')
                how = {'slow': bool(body.get('slow')), 'rate_wpm': body.get('rate_wpm')}
                if self.path == '/tts':
                    return self._send(200, voice(texts[0], **how), 'audio/wav')
                parts = voice.stream(texts, **how)
                first = next(parts)           # a failure before the first sound is still a plain 500
            except Exception as e:   # noqa: BLE001
                return self._send(500, f'{type(e).__name__}: {e}'.encode(), 'text/plain')
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.end_headers()
            try:
                self._part(first)
                for wav in parts:
                    self._part(wav)
                self._part(b'')
            except OSError:
                pass                          # the listener stopped (Durdur): the other sentences are not made
            except Exception as e:   # noqa: BLE001  (no closing 0: the bridge says the missing sentences with Piper)
                print(f'ses akışı yarıda kaldı: {type(e).__name__}', file=sys.stderr, flush=True)

        def _part(self, wav):
            self.wfile.write(struct.pack('<I', len(wav)) + wav)
            self.wfile.flush()

    httpd = http.server.ThreadingHTTPServer(('127.0.0.1', port), Handler)
    print(f'chatterbox ses sunucusu: http://127.0.0.1:{httpd.server_port}/ ({voice.device})', flush=True)
    if ready is not None:
        ready(httpd)
    httpd.serve_forever()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--serve', type=int, metavar='PORT', help='yerel ses sunucusu (127.0.0.1)')
    ap.add_argument('--say', help='tek cümle üret (--out WAV)')
    ap.add_argument('--out', default='chatterbox.wav')
    ap.add_argument('--ref', help='ses kimliği için kısa Türkçe kayıt (rızalı)')
    ap.add_argument('--device', default=None)
    ap.add_argument('--make-ref', action='store_true', help=f'Türkçe ses örneğini Piper dfki ile üret: {REF_DEFAULT}')
    ap.add_argument('--cues', action='store_true',
                    help=f'köprünün bekleme sözlerini önceden üret: {CUES_DIR}/<ad>.wav (canlı ses Piper olsa da kullanılır)')
    args = ap.parse_args()
    if args.make_ref:
        import subprocess  # noqa: PLC0415
        REF_DEFAULT.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(ROOT / '.tools/agent-e2e/bin/piper'), '--model',
                        str(ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'), '--noise_scale', '0.45',
                        '--noise_w', '0.6', '--length_scale', '1.05', '--sentence_silence', '0.2',
                        '--output_file', str(REF_DEFAULT)], input=REF_TEXT.encode('utf-8'), check=True)
        print(REF_DEFAULT)
        return
    voice = ChatterboxTurkish(device=args.device, ref=args.ref or os.environ.get('REHBER_VOICE_REF'))
    if args.cues:
        sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
        import bridge_tools  # noqa: PLC0415
        CUES_DIR.mkdir(parents=True, exist_ok=True)
        for name, text in bridge_tools.WAIT_CUES.items():
            (CUES_DIR / f'{name}.wav').write_bytes(voice(text))
            print(f'{name}: {text}')
        return
    if args.serve:
        voice('Hazırım.')   # warm-up: the first generation compiles kernels
        serve(args.serve, voice)
    elif args.say:
        Path(args.out).write_bytes(voice(args.say))
        print(args.out)
    else:
        ap.print_help()


if __name__ == '__main__':
    main()
