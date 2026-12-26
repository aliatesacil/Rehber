#!/usr/bin/env python3
""""Rehber" sınavı: eğitimde geçmeyen konuşmacılar ve cümleler, bütün yol (Whisper + algılayıcı + köprünün kuralı).

  .tools/agent-e2e/bin/python scripts/tests/wake_exam.py --split dev            (geliştirme; istendiği kadar)
  .tools/agent-e2e/bin/python scripts/tests/wake_exam.py --split blind          (BİR KEZ: ayarlar donduktan sonra)
Sesler: scripts/tests/wake_voice_bank.py --split dev|blind. Her söz altı koşulda: temiz, 5 dB uğultu, yankılı oda,
10 dB başka konuşma (televizyon), 5 dB çevre sesi (ESC-50 kat 5), 3-6 sn başka konuşmanın ardından. Hepsi sentetik; insan sesinin yerini tutmaz.

Ölçüt (kör koşudan önce yazıldı, 24 Ara 2026):
  uyandı     = "Rehber" denen sözde köprü yok saymadı (action != ignore)
  doğru iş   = üstelik yazının gittiği iş (action, tool) söylenen cümleninkiyle aynı
  yanlış     = "Rehber" denmeyen sözde köprü yok saymadı
Whisper yazıları önbelleğe alınır (.tools/datasets/wake-word/exam-<split>-heard.json): iki algılayıcı aynı yazıyla
karşılaştırılır.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for _p in ('scripts/hardware', 'services/ocr', 'scripts/tests'):
    sys.path.insert(0, str(ROOT / _p))
DATA = ROOT / '.tools' / 'datasets' / 'wake-word'
CONDITIONS = ('temiz', 'ugultu5', 'oda', 'tv10', 'cevre5', 'arada')   # arada: right after 3-6 s of somebody else's talk

REQUESTS = {
    'dev': ['bunu bana oku', 'elimdeki ne renk', 'bu kaç lira', 'saat kaç oldu', 'önümde kim var', 'son kullanma tarihini söyle',
            'dur', 'tekrar et', 'karekodu okur musun', 'ışık yanıyor mu', 'günde kaç kere alacağım', 'bugün günlerden ne',
            'önümde ne görüyorsun', 'bu ilacın adı ne', 'fiyatı kaç lira'],
    'blind': ['şu kâğıtta ne yazıyor', 'cebimdeki para kaç lira', 'pantolonum ne renk', 'saati söyle', 'yarın hava yağmurlu mu',
              'sus artık', 'bir daha söyle', 'karekoda bak', 'odada ışık var mı', 'karşımda kim duruyor', 'bu sütün tarihi geçmiş mi',
              'yolda engel var mı', 'etikette ne yazıyor', 'bu ilaç ne işe yarıyor', 'on dakika sonra hatırlat', 'yarın yediye alarm kur',
              'şu tabelayı oku', 'faturayı oku', 'hafta sonu hava nasıl olacak', 'pilin ne kadar kaldı', 'içinde fındık var mı', 'dur tamam',
              'bu poşette ne var', 'kapı ne tarafta', 'şu banknotu tanı', 'anneme haber ver', 'sesini biraz kıs', 'okuduğunu tekrarla'],
}
NEAR = {
    'dev': ['Beyler, buraya gelin.', 'Rehberlik öğretmeni aradı.', 'Berberden geldim.', 'Hepsi bizim.', 'Ekberi gördün mü?', 'Defterim nerede?',
            'Yeter artık.', 'Haberler kaçta?', 'Rehin kaldık.', 'Cevabı bilmiyorum.'],
    'blind': ['Beyler, yavaş olun.', 'Turist rehberi çok bilgiliydi.', 'Berber kapalıymış.', 'Beraber yürüyelim mi?', 'Recep dayı hastaymış.', 'Leyla abla nerede?',
              'Defter kitap aldım.', 'Haber bekliyoruz.', 'Ne biber ne tuz.', 'Şeker var mı evde?', 'Herkes biliyor bunu.', 'Seyhan nehri taşmış.',
              'Zehra seni soruyor.', 'Derler ki öyleymiş.', 'Yeşil perde çok hoş.', 'Zeytin ver biraz.', 'Rehavete kapılma.', 'Telefon rehberinden sildim.'],
}
TALK = {
    'dev': ['Akşam bize gelsenize.', 'Çorbaya tuz attın mı?', 'Bu saatte trafik olur.', 'Yeni komşuyu gördün mü?', 'Bilgisayar yine dondu.',
            'Kahveni şekerli mi içersin?', 'Dün gece hiç uyumadım.', 'Marketten yumurta alalım.', 'Şunu oraya koy.', 'Bak, kar yağıyor.'],
    'blind': ['Dolmuş çok kalabalıktı.', 'Ütüyü fişten çektin mi?', 'Bu hafta sonu ne yapıyoruz?', 'Dedem köyden dönmüş.', 'Bunu kim okudu?',
              'Saat kaçta geleceksin?', 'Pilav biraz tuzlu olmuş.', 'Yarın sınavım var.', 'Işığı kapatır mısın?', 'Şu tabela ne diyor sence?',
              'Kaç lira verdin buna?', 'Tekrar aradı ama açmadım.', 'Dur bir dakika.', 'Bana da okusana.', 'Çocuklar bahçede oynuyor.',
              'Musluk yine damlatıyor.', 'Hangi renk alsam bilmiyorum.', 'Otobüs gelmedi hâlâ.', 'Kim o, kapıda mı?', 'Eve varınca ara beni.'],
}


def condition(x, cond, seed, others):
    """x: 16 kHz float. others: clips of other speakers' talk (the television)."""
    import numpy as np
    import eval_wake_word as ew
    rng = np.random.default_rng([24, seed, CONDITIONS.index(cond)])
    lead = np.zeros(int(0.25 * ew.RATE), np.float32)
    x = np.concatenate([lead, x, lead])
    if cond == 'arada':
        far = np.concatenate([others[int(k)] for k in rng.integers(len(others), size=12)])[:int(rng.uniform(3, 6) * ew.RATE)]
        far = far * (np.sqrt(np.mean(x ** 2) / max(np.mean(far ** 2), 1e-9)) * 10 ** (-rng.uniform(0, 8) / 20))
        x = ew.with_snr(np.concatenate([far, x]), ew.colored(len(far) + len(x), rng, 'pink'), 20)
    elif cond == 'ugultu5':
        x = ew.with_snr(x, ew.colored(len(x), rng, 'pink'), 5)
    elif cond == 'oda':
        x = ew.reverb(x, rng, 0.5)
        x = ew.with_snr(x, ew.colored(len(x), rng, 'pink'), 15)
    elif cond == 'tv10':
        y = others[int(rng.integers(len(others)))]
        y = np.roll(np.tile(y, len(x) // len(y) + 1), int(rng.integers(len(y))))
        x = ew.with_snr(x, y, 10)
    elif cond == 'cevre5':
        global _BG
        _BG = _BG or ew.Backgrounds({5})
        x = ew.with_snr(x, _BG.segment(len(x), rng), 5)
    peak = float(np.max(np.abs(x))) or 1.0
    return (x / peak * 0.7).astype(np.float32)


_BG = None


def clips(split):
    """Every sentence in every condition, as the speech server prepares it: yields (row, 16 kHz audio)."""
    import stt_turkish as st
    import wake_voice_bank as bank
    B = bank.load(split)
    talk = {sp['name']: [x for x, _, k in c if k == 'talk'] for sp, c in B}
    for s, (sp, c) in enumerate(B):
        others = [x for n, t in talk.items() if n != sp['name'] for x in t]
        for i, (x, text, kind) in enumerate(c):
            for cond in CONDITIONS:
                yield ({'speaker': sp['name'], 'engine': sp['engine'], 'i': i, 'cond': cond, 'said': text,
                        'wake': kind in ('wake', 'alone')}, st.prepare(condition(x, cond, 1000 * s + i, others), 16000))


def heard(split, rows_audio, log=print):
    """Whisper small's text for every clip (cached: the same words for every detector compared)."""
    path = DATA / f'exam-{split}-heard.json'
    cache = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    import stt_turkish as st
    stt, t0 = None, time.time()
    for n, (r, x) in enumerate(rows_audio):
        key = f"{r['speaker']}/{r['i']}/{r['cond']}"
        if key not in cache:
            stt = stt or st.TurkishSTT(log=log)
            got = stt.transcribe(x)
            cache[key] = got['text']
            if n % 200 == 0:
                log(f'  Whisper {n}/{len(rows_audio)} ({stt.device}), {time.time() - t0:.0f} sn', flush=True)
        r['heard'] = cache[key]
    path.write_text(json.dumps(cache, ensure_ascii=False), encoding='utf-8')


class Again:
    """WakeEar's second writing (the sound after "Rehber"), by the same Whisper, cached by the sound itself."""

    def __init__(self, split, rows_audio):
        self.path, self.stt = DATA / f'exam-{split}-again.json', None
        self.cache = json.loads(self.path.read_text(encoding='utf-8')) if self.path.is_file() else {}

    def __call__(self, x):
        import stt_turkish as st
        key = hashlib.sha1(np.round(x * 32767).astype('<i2').tobytes()).hexdigest()
        if key not in self.cache:
            self.stt = self.stt or st.TurkishSTT(log=print)
            pad = np.zeros(int(st.PAD_S * st.RATE), np.float32)
            self.cache[key] = self.stt.transcribe(np.concatenate([pad, x]))['text']
        return self.cache[key]

    def save(self):
        self.path.write_text(json.dumps(self.cache, ensure_ascii=False), encoding='utf-8')


def score(rows_audio, ear):
    """ear(text, x) -> text. Marks each row: got action, woke, right job."""
    import bridge_tools as bt
    out = []
    for r, x in rows_audio:
        text = ear(r['heard'], x) if ear else r['heard']
        g = bt.voice_route(text, need_wake=True, faces=True)
        w = bt.voice_route(r['said'], need_wake=True, faces=True)
        out.append({**r, 'text': text, 'got': [g['action'], g['tool']], 'woke': g['action'] != 'ignore',
                    'job': (g['action'], g['tool']) == (w['action'], w['tool'])})
    return out


def report(name, rows):
    w, o = [r for r in rows if r['wake']], [r for r in rows if not r['wake']]
    print(f"{name:10} uyandı {sum(r['woke'] for r in w)}/{len(w)} | doğru iş {sum(r['job'] for r in w)}/{len(w)} | "
          f"yanlış uyanma {sum(r['woke'] for r in o)}/{len(o)} | "
          + ', '.join(f"{c} {sum(r['woke'] for r in w if r['cond'] == c)}/{sum(r['cond'] == c for r in w)}" for c in CONDITIONS), flush=True)


def human(folder, write, ear):
    """A person's recordings (record_voice_commands.py --set rehber) through the same path. Counts only: what was heard is
    neither printed nor saved. write(x) -> text; ear(text, x) -> text. Triples: woke, right job, woke by another sentence."""
    import csv
    import bridge_tools as bt
    import stt_turkish as st
    out = {'speakers': set(), 'called': 0, 'other': 0, 'whisper': [0, 0, 0], 'ear': [0, 0, 0]}
    with open(Path(folder) / 'manifest.csv', encoding='utf-8', newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['label'] in ('rehber', 'rehbersiz') and (Path(folder) / r['file']).is_file()]
    for r in rows:
        called = r['label'] == 'rehber'
        out['speakers'].add(r['speaker'])
        out['called' if called else 'other'] += 1
        x = st.prepare(*st.read_wav((Path(folder) / r['file']).read_bytes()))
        text = write(x)
        want = bt.voice_route(r['text'], need_wake=True, faces=True)
        for name, t in (('whisper', text), ('ear', ear(text, x))):
            got = bt.voice_route(t, need_wake=True, faces=True)
            woke = got['action'] != 'ignore'
            out[name][0 if called else 2] += woke
            out[name][1] += called and (got['action'], got['tool']) == (want['action'], want['tool'])
    return {**out, 'speakers': len(out['speakers'])}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--split', default='dev', choices=['dev', 'blind'])
    ap.add_argument('--verifier', nargs='*', default=[], help='karşılaştırılacak algılayıcı dosyaları (.npz: WakeNet ya da doğrulayıcı)')
    ap.add_argument('--human', nargs='?', const=str(ROOT / '.tools/datasets/voice-human'), help='insan kayıtları (record_voice_commands.py --set rehber): yalnız toplam')
    ap.add_argument('--show', action='store_true', help='kaçanları ve yanlış uyanmaları yaz')
    a = ap.parse_args()
    import stt_turkish as st
    st.reexec_with_cuda_libs(sys.argv[1:], script=Path(__file__).resolve())
    import wake_word as ww
    if a.human:
        stt = st.TurkishSTT(ear=st.wake_ear())
        got = human(a.human, lambda x: stt.transcribe(x)['text'], stt.ear)
        print(f"{got['speakers']} konuşmacı, {got['called']} \"Rehber\", {got['other']} başka söz")
        for name, label in (('whisper', 'yalnız yazı'), ('ear', 'yazı + ağ')):
            print(f"  {label}: uyandı {got[name][0]}/{got['called']}, doğru iş {got[name][1]}/{got['called']}, yanlış uyanma {got[name][2]}/{got['other']}")
        return
    R = list(clips(a.split))
    heard(a.split, R)
    out = {'whisper': score(R, None)}
    again = Again(a.split, R)
    for v in a.verifier or [str(p) for p in (ww.MODELS_DIR / ww.VERIFIER_FILE, ww.NET_FILE) if p.is_file()]:
        with np.load(v, allow_pickle=False) as z:
            net = 'stem_w' in z.files
        out[Path(v).stem] = score(R, st.WakeEar(ww.WakeNet.load(v), again) if net else st.WakeEar(ww.WakeWordDetector(verifier=v)))
    again.save()
    for name, rows in out.items():
        report(name, rows)
    if a.show:
        for r in rows:
            if r['wake'] != r['woke']:
                print(f"  {'KAÇTI ' if r['wake'] else 'YANLIŞ'} {r['speaker']} {r['cond']:8} {r['said']!r} yazı {r['heard']!r}")
    (DATA / f'exam-{a.split}.json').write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding='utf-8')


if __name__ == '__main__':
    main()
