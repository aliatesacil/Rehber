#!/usr/bin/env python3
"""Yapay konuşmacı bankası: "Rehber" algılayıcısının eğitimi ve sınavı için birbirinden farklı sentetik sesler.

Neden (24 Ara 2026): algılayıcı dört sentetik sesle eğitilmişti ve ikisi aynı konuşmacıydı (Piper dfki). Kaçan 17
"Rehber"in 9'u, eğitime hiç benzemeyen tek konuşmacıdaydı (MMS). Yeni ses indirilmez, kişi kaydı kullanılmaz: Piper ve
MMS'in uzun bir cümlesinin perdesi ve gırtlak boyu (formant) değiştirilir, bu örnek Chatterbox'a ses kimliği olarak
verilir, Chatterbox cümleleri o kimlikle baştan söyler. Bazı konuşmacılar doğrudan MMS/Piper + dönüşümdür.

  .tools/tts-chatterbox/bin/python scripts/tests/wake_voice_bank.py --split train --part 0/2   (GPU, iki süreç)
Çıktı: .tools/datasets/wake-word/bank/<split>/<konuşmacı>.npz (16 kHz int16 parçalar + manifest). Var olan atlanır.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for _p in ('scripts/hardware', 'services/ocr', 'scripts/tests'):
    sys.path.insert(0, str(ROOT / _p))
os.environ.setdefault('CUDA_VISIBLE_DEVICES', '0')   # eval_wake_word, imported for its sentences, would hide the GPU
BANK = ROOT / '.tools' / 'datasets' / 'wake-word' / 'bank'
RATE = 16000
REF_TEXT = ('Merhaba, bugün hava çok güzel. Sabah erkenden kalktım, kahvaltımı yaptım ve biraz yürüdüm. '
            'Akşam da eski bir arkadaşımla buluşacağım.')
# (speakers, chatterbox share): each split draws its own voices; no seed is shared
SPLITS = {'train': (160, 1000), 'dev': (6, 2000), 'blind': (10, 3000)}

LEADS = ['Rehber, {}', 'Rehber, {}', 'Rehber {}', 'Hey Rehber, {}']
ALONE = ['Rehber.', 'Rehber?', 'Hey Rehber.']
# Sounds like the start of a request but is not: first words Whisper or the detector mixed up, and ordinary talk
NEAR = ['Beyler, bunu görün.', 'Değiller.', 'Defteri getir.', 'Dersler bitti mi?', 'Her yer karanlık.', 'Cevap ver.',
        'Sehpanın üstünde.', 'Rengi güzelmiş.', 'Ekber geldi.', 'Haberleri aç.', 'Hep böyle yapıyor.', 'Rehberlik dersi var.',
        'Berbere gittim.', 'Hep beraber gidelim.', 'Recep nerede?', 'Reçel var mı?', 'Ferhat geldi mi?', 'Serdar aradı.',
        'Perdeyi kapat.', 'Seher vakti.', 'Ne haber?', 'Herhalde öyle.', 'Reyhan abla gelsin.', 'Hey, bakar mısın?',
        'Evet, evet.', 'Tekrar bakalım.', 'Rapor hazır mı?', 'Efendim?', 'Rezervasyon yaptım.', 'Biber aldım.',
        'Mermer kaygan.', 'Meğer oradaymış.', 'Neler oluyor?', 'Leblebi sever misin?', 'Rüzgâr esiyor.', 'Reklamlar başladı.']
TALK = ['Akşama ne pişirelim?', 'Çay koydum, gelin.', 'Yarın erken kalkacağız.', 'Annem seni sordu.', 'Kapıyı açık bırakma.',
        'Otobüsü kaçırdım.', 'Ödevini bitirdin mi?', 'Bu film çok uzunmuş.', 'Kediye mama ver.', 'Anahtarı bulamıyorum.',
        'Telefonun çalıyor.', 'Maç kaçta başlıyor?', 'Biraz sessiz olur musun?', 'Ekmek almayı unutma.', 'Hava kararmış.',
        'Komşular yine kavga ediyor.', 'Çok yoruldum bugün.', 'Şu kutuyu taşıyalım.', 'Sınavım iyi geçti.', 'Pencereyi kapatır mısın?']


# ------------------------------------------------------------------------------- pitch and vocal tract
def _envelope(mag, order=36):
    """Cepstrally smoothed spectral envelope of each frame (frames, bins)."""
    logm = np.log(np.maximum(mag, 1e-6))
    c = np.fft.irfft(logm, axis=1)
    c[:, order + 1:-order] = 0
    return np.exp(np.fft.rfft(c, axis=1).real)


def warp_formants(x, factor, n=1024, hop=256):
    """The spectral envelope stretched by `factor` (> 1: shorter vocal tract), pitch and timing kept."""
    x = np.concatenate([np.zeros(n), np.asarray(x, np.float64), np.zeros(n)])
    w = np.hanning(n + 1)[:-1]
    idx = np.arange(n)[None] + hop * np.arange((len(x) - n) // hop + 1)[:, None]
    X = np.fft.rfft(x[idx] * w, axis=1)
    env = _envelope(np.abs(X))
    k = np.arange(X.shape[1])
    warped = np.stack([np.interp(k / factor, k, e) for e in env])
    Y = np.fft.irfft(X * np.clip(warped / env, 0.05, 20), axis=1) * w
    out, norm = np.zeros(len(x)), np.zeros(len(x))
    for i, row in enumerate(idx):
        out[row] += Y[i]
        norm[row] += w ** 2
    return (out / np.maximum(norm, 1e-3))[n:-n]


def reshape_voice(x, sr, pitch=1.0, formant=1.0):
    """Another speaker from the same words: pitch and formants scaled independently, length kept."""
    import voice_master
    x = np.asarray(x, np.float64)
    if abs(pitch - 1) > 0.01:   # resampling moves pitch and formants together; the stretch gives the length back
        m = int(len(x) / pitch)
        x = np.interp(np.arange(m) * pitch, np.arange(len(x)), x)
        x = np.asarray(voice_master.stretch(x, sr, pitch), np.float64)
    if abs(formant / pitch - 1) > 0.01:
        x = warp_formants(x, formant / pitch)
    return x / (np.max(np.abs(x)) or 1.0) * 0.9


def speaker(split, i):
    """Speaker i of a split: where the voice comes from and how it is reshaped (deterministic)."""
    rng = np.random.default_rng([SPLITS[split][1], i])
    pitch = float(np.exp(rng.uniform(np.log(0.72), np.log(1.75))))
    # a shorter vocal tract goes with a higher voice; the rest is personal
    formant = float(np.clip(1 + 0.32 * np.log(pitch) + rng.normal(0, 0.05), 0.84, 1.24))
    base = ('piper', 'mms')[int(rng.integers(2))]
    engine = 'chatterbox' if i % 3 else base     # every third voice: the engine itself, reshaped
    return {'name': f'{split}{i:02d}', 'engine': engine, 'base': base, 'pitch': round(pitch, 3), 'formant': round(formant, 3),
            'seed': SPLITS[split][1] + i}


def lines(split, i):
    """[(text, kind)] of one speaker. kind: wake | alone | near | request | talk. dev and blind: sentences of their own."""
    import eval_wake_word as ew
    rng = np.random.default_rng([SPLITS[split][1], i, 1])

    def pick(a, k):
        return [a[int(j)] for j in rng.permutation(len(a))[:k]]
    if split == 'train':
        req, near, talk = ew.REQUESTS, sorted(set(NEAR + [h for h in ew.HARD_NEG if h.endswith(('.', '?', '!'))])), TALK
        n = (12, 3, 9, 4, 4)
    else:
        import wake_exam
        req, near, talk = wake_exam.REQUESTS[split], wake_exam.NEAR[split], wake_exam.TALK[split]
        n = (10, 2, 6, 0, 6)
    out = [(LEADS[int(rng.integers(len(LEADS)))].format(r) + ('' if r.endswith('?') else '.'), 'wake') for r in pick(req, n[0])]
    out += [(t, 'alone') for t in pick(ALONE, n[1])]
    out += [(t, 'near') for t in pick(near, n[2])]
    out += [(r[0].upper() + r[1:] + '.', 'request') for r in pick(req, n[3])]
    return out + [(t, 'talk') for t in pick(talk, n[4])]


# ------------------------------------------------------------------------------- engines
class Engines:
    def __init__(self, device='cuda'):
        os.environ.setdefault('HF_HOME', str(ROOT / '.tools' / 'tts-chatterbox' / 'hf'))
        self.device, self._cb, self._mms, self._piper = device, None, None, None

    def mms(self, text, seed, rate=1.0):
        import torch
        if self._mms is None:
            from transformers import AutoTokenizer, VitsModel
            d = sorted((ROOT / '.tools/tts-mms/hub/models--facebook--mms-tts-tur/snapshots').glob('*')) or ['facebook/mms-tts-tur']
            self._mms = (VitsModel.from_pretrained(d[0]).eval(), AutoTokenizer.from_pretrained(d[0]))
        model, tok = self._mms
        torch.manual_seed(seed)
        model.speaking_rate = rate
        with torch.inference_mode():
            return model(**tok(text, return_tensors='pt').to(model.device)).waveform[0].cpu().numpy().astype(np.float64), model.config.sampling_rate

    def piper(self, text, seed, rate=1.0):
        if not (ROOT / '.tools/agent-e2e/bin/piper').is_file():   # another computer: the python package
            return self.piper_many([text], {'length_scale': 1 / rate})[0]
        import subprocess
        import tempfile
        import wave
        with tempfile.TemporaryDirectory() as td:
            subprocess.run([str(ROOT / '.tools/agent-e2e/bin/piper'), '--model', str(ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'),
                            '--length_scale', str(round(1 / rate, 3)), '--output_file', td + '/p.wav'], input=text.encode(), check=True, capture_output=True)
            with wave.open(td + '/p.wav') as w:
                return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float64) / 32768, w.getframerate()

    def piper_many(self, texts, cfg):
        try:
            from piper_tts import PiperVoice, SynthesisConfig
        except ImportError:
            from piper import PiperVoice, SynthesisConfig
        if self._piper is None:
            self._piper = PiperVoice.load(str(ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'))
        return [(np.concatenate([c.audio_float_array for c in self._piper.synthesize(t, SynthesisConfig(**cfg))]).astype(np.float64),
                 self._piper.config.sample_rate) for t in texts]

    def mms_many(self, texts, seed, rate, noise):
        """A batch on the GPU: ~50 sentences a second."""
        import torch
        self.mms('a', 0)
        model, tok = self._mms
        model = model.to(self.device)
        torch.manual_seed(seed)
        model.speaking_rate, model.noise_scale = rate, noise
        with torch.inference_mode():
            o = model(**tok(texts, return_tensors='pt', padding=True).to(self.device))
        w, n = o.waveform.float().cpu().numpy(), o.sequence_lengths.cpu().numpy()
        return [(w[i, :int(n[i])].astype(np.float64), model.config.sampling_rate) for i in range(len(texts))]

    def chatterbox(self):
        if self._cb is None:
            import chatterbox_voice
            os.environ['REHBER_CB_CACHE'] = ''
            self._cb = chatterbox_voice.ChatterboxTurkish(device=self.device)
        return self._cb


def render(sp, texts, eng):
    """Every text in this speaker's voice -> list of 16 kHz float arrays."""
    import soundfile
    import wake_word as ww
    rng = np.random.default_rng([sp['seed'], 2])
    say = eng.piper if sp['base'] == 'piper' else eng.mms
    out = []
    if sp['engine'] == 'chatterbox':
        cb = eng.chatterbox()
        x, sr = say(REF_TEXT, sp['seed'], 1.0)
        ref = BANK / 'refs' / f"{sp['name']}.wav"
        ref.parent.mkdir(parents=True, exist_ok=True)
        soundfile.write(ref, reshape_voice(x, sr, sp['pitch'], sp['formant']), sr)
        cb.model.prepare_conditionals(str(ref), exaggeration=0.5)
        for k, t in enumerate(texts):
            cb.exaggeration, cb.cfg_weight, cb.temperature = (float(rng.uniform(0.35, 0.8)), float(rng.uniform(0.25, 0.5)),
                                                              float(rng.uniform(0.45, 0.8)))
            out.append((cb._chunk(t, False, seed=sp['seed'] * 100 + k), cb.sr))
    else:
        for k, t in enumerate(texts):
            x, sr = say(t, sp['seed'] * 100 + k, float(rng.uniform(0.85, 1.3)))
            out.append((reshape_voice(x, sr, sp['pitch'] * float(rng.uniform(0.96, 1.05)), sp['formant']), sr))
    return [ww.resample(x.astype(np.float32), sr) for x, sr in out]


# ------------------------------------------------------------------------------- the big bank (light engines)
SOUNDALIKE = ['berber', 'beraber', 'hep beraber', 'haber', 'ne haber', 'Recep', 'cevher', 'Ekber', 'rehine', 'rehin', 'seher', 'şeker',
              'defter', 'cevap', 'beyler', 'değer', 'yeter', 'leblebi', 'mermer', 'Ferhat', 'Serdar', 'perde', 'Zehra', 'reçel', 'heybe',
              'her yer', 'hep bir', 'verdi', 'eğer', 'meğer', 'neler', 'biber', 'teker', 'tekrar', 'rekor', 'reyhan', 'rezerve', 'rapor',
              'ezber', 'ejder', 'kader', 'sefer', 'zehir', 'şehir', 'nehir', 'çember', 'kemer', 'semer', 'fener', 'peder', 'deve', 'evet',
              'efendim', 'hey sen', 'hey Mehmet', 'hey Recep', 'hey berber', 'bey', 'abi', 'anne', 'hocam', 'canım', 'Ahmet', 'Ayşe']
_LETTERS = 'bcçdfgğhjklmnprsştvyz', 'aeıioöuü'


def soundalike(rng):
    """A word or a made-up word at least two sounds away from "Rehber"."""
    if rng.random() < 0.6:
        return SOUNDALIKE[int(rng.integers(len(SOUNDALIKE)))]
    w = list('rehber')
    for j in rng.permutation(6)[:int(rng.integers(2, 5))]:
        pool = _LETTERS[w[j] in 'e']
        w[j] = [c for c in pool if c != w[j]][int(rng.integers(len(pool) - (w[j] in pool)))]
    return ('hey ' if rng.random() < 0.2 else '') + ''.join(w)


def mass_text(rng, sentences, requests):
    """(text, kind). The same endings follow "Rehber" and the words that only sound like it: the ending tells nothing."""
    k = rng.random()
    rest = requests[int(rng.integers(len(requests)))] if rng.random() < 0.5 else sentences[int(rng.integers(len(sentences)))]
    end = ('.', '.', '?', '!')[int(rng.integers(4))]
    if k < 0.36:
        return LEADS[int(rng.integers(len(LEADS)))].format(rest[0].lower() + rest[1:]) + end, 'wake'
    if k < 0.46:
        return ALONE[int(rng.integers(len(ALONE)))], 'alone'
    if k < 0.72:
        w = soundalike(rng)
        w = w[0].upper() + w[1:]
        return (w + end if rng.random() < 0.25 else f"{w}{(',', ',', '')[int(rng.integers(3))]} {rest[0].lower() + rest[1:]}{end}"), 'near'
    return rest[0].upper() + rest[1:] + end, 'talk'


def _reshape_job(job):
    import wake_word as ww
    x, sr, pitch, formant = job
    y = ww.resample(reshape_voice(x, sr, pitch, formant).astype(np.float32), sr)
    a = np.flatnonzero(np.abs(y) > 0.02)        # trimmed: the word starts the clip
    return np.round(y[max(0, a[0] - 480):a[-1] + 1600] * 32767).astype('<i2') if len(a) else np.zeros(1600, '<i2')


INFLECTED = ['Rehberlik', 'Rehberlik öğretmeni', 'Rehberlik dersi', 'Rehberlik servisi', 'Rehberi', 'Rehberin', 'Rehberde', 'Rehberden', 'Rehbere',
             'Rehberler', 'Rehberimiz', 'Rehberime', 'Rehbersiz', 'Rehber öğretmen', 'Rehber öğretmenimiz', 'Rehber köpek', 'Rehberlikten', 'Rehberliğe']


def inflected_text(rng, sentences):
    """The word with an ending: somebody talking about a guide, not to the watch."""
    rest = sentences[int(rng.integers(len(sentences)))]
    w = INFLECTED[int(rng.integers(len(INFLECTED)))]
    return (w + '.' if rng.random() < 0.1 else f'{w} {rest[0].lower() + rest[1:]}.'), 'inflected'


def mass(part, shards, per_shard, sentences, jobs, only='', what='mass'):
    """Many sentences, each with its own pitch and vocal tract: bank/<what>/<shard>.npz. what: mass (training), talk (plain
    speech never trained on), inflected (training: "rehberlik", "rehberi" ... do not wake)."""
    seed = {'mass': 5000, 'talk': 6000, 'inflected': 7000}[what]
    import eval_wake_word as ew
    from concurrent.futures import ProcessPoolExecutor
    eng, (k, n) = Engines(), part
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for s in range(k, shards, n):
            path = BANK / what / f'{s:03d}.npz'
            if path.is_file():
                continue
            t0, rng, jobs_, lines_ = time.time(), np.random.default_rng([seed, s]), [], []
            engine = 'piper' if s % 5 < 2 else 'mms'
            if only not in ('', engine):
                continue
            for b in range(0, per_shard, 32):
                few = range(min(32, per_shard - b))
                texts = [(sentences[int(rng.integers(len(sentences)))], 'talk') if what == 'talk' else
                         inflected_text(rng, sentences) if what == 'inflected' else mass_text(rng, sentences, ew.REQUESTS) for _ in few]
                if engine == 'mms':
                    out = eng.mms_many([t for t, _ in texts], int(rng.integers(1 << 30)), float(rng.uniform(0.8, 1.4)), float(rng.uniform(0.4, 0.95)))
                else:
                    out = [eng.piper_many([t], {'length_scale': float(rng.uniform(0.7, 1.3)), 'noise_scale': float(rng.uniform(0.3, 0.95)),
                                                'noise_w_scale': float(rng.uniform(0.3, 1.0))})[0] for t, _ in texts]
                for (x, sr), (t, kind) in zip(out, texts):
                    pitch = float(np.exp(rng.uniform(np.log(0.68), np.log(1.85))))
                    jobs_.append((x, sr, pitch, float(np.clip(1 + 0.32 * np.log(pitch) + rng.normal(0, 0.06), 0.82, 1.27))))
                    lines_.append((t, kind))
            clips = list(pool.map(_reshape_job, jobs_, chunksize=8))
            save(path, {'name': f'mass{s:03d}', 'engine': engine}, lines_, [c.astype(np.float32) / 32767 for c in clips])
            print(f'mass {s}: {engine}, {len(clips)} söz, {sum(map(len, clips)) / RATE / 60:.0f} dk, {time.time() - t0:.0f} sn', flush=True)


def save(path, sp, texts, clips):
    a = [np.round(np.clip(x / (np.max(np.abs(x)) or 1) * 0.9, -1, 1) * 32767).astype('<i2') for x in clips]
    man = {'speaker': sp, 'lines': [{'text': t, 'kind': k} for t, k in texts]}
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_suffix('.tmp'), 'wb') as f:
        np.savez_compressed(f, audio=np.concatenate(a), offsets=np.cumsum([0] + [len(x) for x in a]),
                            manifest=np.array(json.dumps(man, ensure_ascii=False)))
    path.with_suffix('.tmp').replace(path)


def load(split):
    """[(speaker dict, [(audio float32 16 kHz, text, kind)])] of a split."""
    out = []
    for p in sorted((BANK / split).glob('*.npz')):
        with np.load(p, allow_pickle=False) as z:
            man, a, o = json.loads(str(z['manifest'])), z['audio'], z['offsets']
            out.append((man['speaker'], [(a[o[i]:o[i + 1]].astype(np.float32) / 32768, r['text'], r['kind'])
                                         for i, r in enumerate(man['lines'])]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--split', default='train', choices=list(SPLITS))
    ap.add_argument('--part', default='0/1', help='k/n: her n konuşmacıdan k. (iki süreç aynı anda)')
    ap.add_argument('--mass', type=int, default=0, help='bu kadar parça (her biri 512 söz) toplu üret')
    ap.add_argument('--sentences', help='--mass: gündelik cümleler (JSON listesi)')
    ap.add_argument('--what', default='mass', choices=['mass', 'talk', 'inflected'], help='--mass: eğitim | gündelik söz (saat başına yanlış uyanma) | ekli "rehberlik"')
    ap.add_argument('--jobs', type=int, default=6)
    ap.add_argument('--only', default='', choices=['', 'piper', 'mms'], help='--mass: yalnız bu üretici (Piper ve MMS ayrı Python ortamlarında)')
    ap.add_argument('--limit', type=int, default=None)
    ap.add_argument('--engine', default='', choices=['', 'chatterbox', 'direct'], help='yalnız GPU isteyenler ya da istemeyenler')
    a = ap.parse_args()
    k, n = map(int, a.part.split('/'))
    if a.mass:
        return mass((k, n), a.mass, 512, json.loads(Path(a.sentences).read_text(encoding='utf-8')), a.jobs, a.only, a.what)
    eng = Engines()
    todo = [i for i in range(SPLITS[a.split][0]) if a.engine in ('', 'chatterbox' if i % 3 else 'direct')]
    todo = [i for j, i in enumerate(todo) if j % n == k][:a.limit]
    for i in todo:
        sp = speaker(a.split, i)
        path = BANK / a.split / f"{sp['name']}.npz"
        if path.is_file():
            continue
        t0, texts = time.time(), lines(a.split, i)
        clips = render(sp, [t for t, _ in texts], eng)
        save(path, sp, texts, clips)
        print(f"{sp['name']} {sp['engine']}/{sp['base']} perde {sp['pitch']} gırtlak {sp['formant']}: {len(clips)} söz, "
              f"{sum(map(len, clips)) / RATE:.0f} sn ses, {time.time() - t0:.0f} sn", flush=True)


if __name__ == '__main__':
    main()
