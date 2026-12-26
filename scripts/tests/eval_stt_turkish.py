#!/usr/bin/env python3
"""Türkçe konuşma tanıma ölçümü: masa köprüsüne sözlü istekler doğru anlaşılıyor mu, doğru işe gidiyor mu?

Neden: Kullanıcı "Bu ilacın son kullanma tarihi ne?" der; Whisper "tarihini" yazsa da istek aynı işe (son kullanma
tarihi okuması) gitmeli. "Bu kaç liralık?" banknota, "Önümde ne var?" flaşsız sahne fotoğrafına gitmeli. Eller
serbest kipte "Rehber" demeyen başka bir konuşma hiçbir şey başlatmamalı. Bu betik istek kümesini (ISTEKLER: söz,
beklenen iş, eller serbest mi) seçilen sentetik sesle seslendirir, sonra köprünün kullandığı aynı yoldan geçirir
(stt_turkish.TurkishSTT -> bridge_tools.voice_route -> app.classify_question_intent / bridge_tools.shot_plan) ve
şunları ölçer:

  * iş doğruluğu: action + araç (read / ask / tool:money / stop / ignore ...) beklenenle aynı mı;
  * soru doğruluğu: 'ask' isteklerinde niyet (expiry, dosage, ...) ve çekim planı (text / scene ...) aynı mı;
  * kelime hata oranı (WER): duyulan yazı - söylenen yazı;
  * yanlış uyanma (başkasının konuşması işe gitti) ve kaçan uyanma ("Rehber" duyulmadı);
  * süre: söz başına tanıma süresi (ortalama, en kötü).

Koşullar (--conditions): clean; pink10 / pink5 (pembe gürültü, 10 / 5 dB SNR); room (yankı RT60 ≈0,4 sn + 15 dB
gürültü). Her ses önce 48 kHz'e çıkarılır (tarayıcı mikrofonu gibi) ve köprünün okuduğu WAV olarak verilir.

İki aşama (ses ve tanıma ayrı ortamlarda olabilir):
  synth: .tools/agent-e2e/bin/python scripts/tests/eval_stt_turkish.py synth --voice piper --out DIR
         .tools/tts-chatterbox/bin/python scripts/tests/eval_stt_turkish.py synth --voice module \\
             --module scripts/hardware/chatterbox_voice.py:factory --out DIR
         HF_HOME=.tools/tts-mms .tools/sound-ml/bin/python scripts/tests/eval_stt_turkish.py synth --voice mms --out DIR
  score: .tools/agent-e2e/bin/python scripts/tests/eval_stt_turkish.py score DIR [DIR ...] [--device cpu]
  wake-pause: .tools/agent-e2e/bin/python scripts/tests/eval_stt_turkish.py wake-pause DIR [DIR ...]
         ("Rehber." tek başına ve "Rehber." + 0,5/1/1,5 sn duraklama + istek tek söz olarak; eller serbest sayfası)
Sonuç DIR/stt-score.json. Sentetik ses insan sesinin yerini tutmaz (aksan, hız, mikrofon uzaklığı): bu ölçüm alt
sınır değil, yolun doğru kurulduğunun kanıtıdır; insan sesiyle ölçüm için aynı manifest biçiminde kayıt yeterli.
"""
import argparse
import json
import re
import sys
import time
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))

# (söz, beklenen iş, araç, eller serbest mi). 'ignore' = başkasının konuşması, hiçbir şey başlamamalı.
ISTEKLER = [
    ('Bunu oku.', 'read', None, False),
    ('Ne yazıyor?', 'read', None, False),
    ('Son kullanma tarihi ne?', 'ask', None, False),
    ('Bu ilacın dozu ne?', 'ask', None, False),
    ('Günde kaç tablet içmeliyim?', 'ask', None, False),
    ('Bu ne renk?', 'tool', 'color', False),
    ('Gömleğimin rengi ne?', 'tool', 'color', False),
    ('Karekodu oku.', 'tool', 'qr', False),
    ('Bu kaç liralık?', 'tool', 'money', False),
    ('Bu para kaç lira?', 'tool', 'money', False),
    ('Önümde ne var?', 'ask', None, False),
    ('Kim var?', 'who', None, False),
    ('Saat kaç?', 'ask', None, False),
    ('Bugün günlerden ne?', 'ask', None, False),
    ('Işık açık mı?', 'ask', None, False),
    ('Dur.', 'stop', None, False),
    ('Tekrar et.', 'ask', None, False),
    ('Fiyatı ne kadar?', 'ask', None, False),
    ('Hangi otobüs geliyor?', 'ask', None, False),
    ('Bu yemekte süt var mı?', 'ask', None, False),
    ('Rehber, bunu oku.', 'read', None, True),
    ('Rehber, önümde ne var?', 'ask', None, True),
    ('Rehber, bu kaç liralık?', 'tool', 'money', True),
    ('Rehber, son kullanma tarihi ne?', 'ask', None, True),
    ('Rehber, dur.', 'stop', None, True),
    ('Hey Rehber, saat kaç?', 'ask', None, True),
    ('Rehber.', 'wake', None, True),
    ('Akşam yemeğine ne yapalım?', 'ignore', None, True),
    ('Bugün hava çok güzel.', 'ignore', None, True),
    ('Telefonumu gördün mü?', 'ignore', None, True),
    ('Bunu bir oku bakalım ne yazıyor.', 'ignore', None, True),
    ('Kapıyı kim çaldı?', 'ignore', None, True),
    ('Rehber, ışık açık mı?', 'ask', None, True),
    ('Rehber, karekodu oku.', 'tool', 'qr', True),
    # "Rehber"e benzeyen sözler: uyandırmamalı
    ('Berber nerede?', 'ignore', None, True),
    ('Seher geldi mi?', 'ignore', None, True),
    ('Rehineleri bıraktılar.', 'ignore', None, True),
    ('Bir haber var mı?', 'ignore', None, True),
    ('Reçeteyi getirdin mi?', 'ignore', None, True),
    ('Herkes burada mı?', 'ignore', None, True),
]
CONDITIONS = ('clean', 'pink10', 'pink5', 'room')


def tr_words(text):
    t = text.replace('I', 'ı').replace('İ', 'i').lower()
    return re.findall(r"[\wçğıöşü]+", t)


def edit_distance(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (x != y))
    return d[len(b)]


# --------------------------------------------------------------------------------------------------- synth
def cmd_synth(args):
    sys.path.insert(0, str(ROOT / 'scripts' / 'tests'))
    import eval_tts_turkish   # its voices: piper / mms / module
    import tr_speech
    args.noise_scale = args.noise_w = None
    args.sentence_silence, args.model = 0.0, None
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    synth = eval_tts_turkish.make_voice(args)
    items = []
    for i, (said, action, tool, hands) in enumerate(ISTEKLER):
        path = out / f'{i:02d}.wav'
        t0 = time.perf_counter()
        synth(tr_speech.normalize(said), path)
        items.append({'i': i, 'said': said, 'action': action, 'tool': tool, 'hands_free': hands, 'wav': path.name,
                      'synth_s': round(time.perf_counter() - t0, 3)})
        print(f'{i:02d} {said}', flush=True)
    meta = {k: v for k, v in vars(args).items() if k != 'func'}
    (out / 'manifest.json').write_text(json.dumps({'config': meta, 'items': items}, ensure_ascii=False, indent=1),
                                       encoding='utf-8')


# --------------------------------------------------------------------------------------------------- conditions
def read_any(path):
    with wave.open(str(path), 'rb') as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype='<i2').astype(np.float32) / 32768.0
    return (x.reshape(-1, ch).mean(axis=1) if ch > 1 else x), sr


def pink(n, rng):
    f = np.fft.rfftfreq(n, 1.0)
    f[0] = f[1]
    spec = (rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f))) / np.sqrt(f)
    x = np.fft.irfft(spec, n)
    return (x / (np.std(x) + 1e-12)).astype(np.float32)


def with_snr(x, noise, snr_db):
    p_sig = float(np.mean(x[np.abs(x) > 0.02 * np.max(np.abs(x))] ** 2)) if np.any(x) else 1e-9
    gain = np.sqrt(p_sig / (10 ** (snr_db / 10)))
    return x + gain * noise[:len(x)]


def room(x, sr, rng, rt60=0.4):
    n = int(rt60 * sr)
    t = np.arange(n) / sr
    ir = rng.standard_normal(n) * np.exp(-6.91 * t / rt60)
    ir[0] = 1.0
    ir /= np.sqrt(np.sum(ir ** 2))
    return np.convolve(x, ir.astype(np.float32))[:len(x) + n // 2].astype(np.float32)


def condition(x, sr, cond, seed):
    rng = np.random.default_rng(seed)
    lead = np.zeros(int(0.25 * sr), dtype=np.float32)   # the page keeps 0,4 s before speech; some room tone
    x = np.concatenate([lead, x, lead])
    if cond == 'pink10':
        x = with_snr(x, pink(len(x), rng), 10)
    elif cond == 'pink5':
        x = with_snr(x, pink(len(x), rng), 5)
    elif cond == 'room':
        x = room(x, sr, rng)
        x = with_snr(x, pink(len(x), rng), 15)
    peak = float(np.max(np.abs(x))) or 1.0
    return (x / peak * 0.7).astype(np.float32)


def as_browser_wav(x, sr):
    """48 kHz 16-bit mono WAV, as the page sends it (its AudioContext runs at the sound card's rate)."""
    import io
    t = np.arange(int(len(x) * 48000 / sr)) * (sr / 48000)
    y = np.interp(t, np.arange(len(x)), x)
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
    return buf.getvalue()


# --------------------------------------------------------------------------------------------------- score
def judge_row(it, heard, app, bridge_tools):
    """Bir isteğin duyulan yazısı: köprünün yolundan geçince doğru işe mi gidiyor?"""
    route = bridge_tools.voice_route(heard, need_wake=it['hands_free'], faces=True)
    gold = bridge_tools.voice_route(it['said'], need_wake=it['hands_free'], faces=True)
    ok_ask = None
    if it['action'] == 'ask' and route['action'] == 'ask':   # same intent, same photo, same instant answer
        gi = app.classify_question_intent(gold['question'])
        hi = app.classify_question_intent(route['question'])
        gp = bridge_tools.shot_plan('ask', intent=gi, question=gold['question'])['name']
        hp = bridge_tools.shot_plan('ask', intent=hi, question=route['question'])['name']
        instant_g = bridge_tools.try_instant_answer(gold['question'], luma=100.0)
        instant_h = bridge_tools.try_instant_answer(route['question'], luma=100.0)
        ok_ask = (gi, gp, bool(instant_g)) == (hi, hp, bool(instant_h)) and \
            (not instant_g or instant_g['intent'] == instant_h['intent'])
    ref, hyp = tr_words(it['said']), tr_words(heard)
    return {'i': it['i'], 'said': it['said'], 'heard': heard, 'want': [it['action'], it['tool']],
            'got': [route['action'], route['tool']],
            'route_ok': (route['action'], route['tool']) == (it['action'], it['tool']), 'ask_ok': ok_ask,
            'word_errors': edit_distance(ref, hyp), 'words': len(ref)}


def summarize(rows, items):
    others = [r for r in rows if r['want'][0] == 'ignore']
    wakes = [r for r, it in zip(rows, items) if it['hands_free'] and it['action'] != 'ignore']
    asks = [r for r in rows if r['ask_ok'] is not None]
    ms = [r['ms'] for r in rows if r.get('ms') is not None] or [0.0]
    return {'route_ok': sum(r['route_ok'] for r in rows), 'n': len(rows),
            'ask_ok': sum(bool(r['ask_ok']) for r in asks), 'asks': len(asks),
            'wer': round(sum(r['word_errors'] for r in rows) / max(1, sum(r['words'] for r in rows)), 4),
            'false_wake': sum(not r['route_ok'] for r in others), 'others': len(others),
            'missed_wake': sum(r['got'][0] == 'ignore' for r in wakes), 'wakes': len(wakes),
            'ms_mean': round(float(np.mean(ms)), 1), 'ms_max': round(float(np.max(ms)), 1), 'rows': rows}


def report(name, cond, c, show_errors):
    print(f"{name:28s} {cond:7s} iş {c['route_ok']}/{c['n']}  soru {c['ask_ok']}/{c['asks']}  "
          f"WER {c['wer'] * 100:4.1f}%  yanlış uyanma {c['false_wake']}/{c['others']}  "
          f"kaçan uyanma {c['missed_wake']}/{c['wakes']}  {c['ms_mean']:.0f} ms (en çok {c['ms_max']:.0f})", flush=True)
    if show_errors:
        for r in c['rows']:
            if not r['route_ok'] or r['ask_ok'] is False:
                print(f"   {r['i']:02d} {r['said']!r} -> {r['heard']!r} ({r.get('reason')}) "
                      f"istenen {r['want']} bulunan {r['got']}", flush=True)


def cmd_score(args):
    import app
    import bridge_tools
    import stt_turkish
    stt = stt_turkish.TurkishSTT(args.whisper, device=args.device, threads=args.threads,
                                 prompt=args.prompt if args.prompt is not None else stt_turkish.PROMPT,
                                 hotwords=args.hotwords)
    print(f'Whisper {args.whisper} ({stt.device}, {stt.compute_type})', flush=True)
    for d in args.dirs:
        d = Path(d)
        man = json.loads((d / 'manifest.json').read_text(encoding='utf-8'))
        res = {'config': man['config'], 'stt': {'model': args.whisper, 'device': stt.device, 'prompt': stt.prompt,
                                                'hotwords': stt.hotwords}, 'conditions': {}}
        for cond in args.conditions:
            rows = []
            for it in man['items']:
                x, sr = read_any(d / it['wav'])
                got = stt(as_browser_wav(condition(x, sr, cond, seed=it['i']), sr))
                rows.append({**judge_row(it, got['text'], app, bridge_tools), 'reason': got['reason'], 'ms': got['ms']})
            res['conditions'][cond] = summarize(rows, man['items'])
            report(d.name, cond, res['conditions'][cond], args.show_errors)
        (d / f'stt-score{args.tag}.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')


def cmd_rescore(args):
    """Whisper'sız: kayıtlı yazıları (stt-score<tag>.json) bugünkü yönlendirme kurallarıyla yeniden puanla."""
    import app
    import bridge_tools
    total = {}
    for d in args.dirs:
        d = Path(d)
        man = json.loads((d / 'manifest.json').read_text(encoding='utf-8'))
        items = {it['i']: it for it in man['items']}
        old = json.loads((d / f'stt-score{args.tag}.json').read_text(encoding='utf-8'))
        for cond, c in old['conditions'].items():
            rows = [{**judge_row(items[r['i']], r['heard'], app, bridge_tools), 'reason': r.get('reason'),
                     'ms': r.get('ms')} for r in c['rows'] if r['i'] in items]
            s = summarize(rows, [items[r['i']] for r in rows])
            report(d.name, cond, s, args.show_errors)
            t = total.setdefault(cond, [])
            t.append(s)
    for cond, ss in list(total.items()) + [('hepsi', [s for v in total.values() for s in v])]:
        keys = ('route_ok', 'n', 'ask_ok', 'asks', 'false_wake', 'others', 'missed_wake', 'wakes')
        a = {k: sum(s[k] for s in ss) for k in keys}
        wer = sum(s['wer'] * s['n'] for s in ss) / max(1, a['n'])
        print(f"TOPLAM {cond:7s} iş {a['route_ok']}/{a['n']}  soru {a['ask_ok']}/{a['asks']}  WER {wer * 100:4.1f}%  "
              f"yanlış uyanma {a['false_wake']}/{a['others']}  kaçan uyanma {a['missed_wake']}/{a['wakes']}", flush=True)


# --------------------------------------------------------------------------------------------------- wake-pause
# Eller serbest kipte insanlar çoğu zaman "Rehber" deyip durur, sonra isteği söyler. Sayfa (bridge_page.html) eskiden
# 0,8 sn sessizlikte sözü bitirirdi: "Rehber" tek başına Whisper'a giderdi. 16 Ara 2026'dan beri kısa bir ilk sözden
# sonra 1,8 sn bekler (VAD.wakeHangMs), "Rehber … saat kaç?" tek söz olur. Bu ölçüm ikisini karşılaştırır.
WAKE_PAUSE_REQUESTS = ('Saat kaç?', 'Bunu oku.', 'Önümde ne var?', 'Dur.', 'Bu ne renk?', 'Işık açık mı?')


def trim(x, sr, below_db=30.0):
    """Sesin başındaki ve sonundaki sessizlik (en gür 20 ms çerçeveden below_db aşağısı) kesilir: duraklama ölçülü olsun."""
    fr = max(1, int(0.02 * sr))
    n = len(x) // fr
    if n == 0:
        return x
    db = 10 * np.log10(np.mean(x[:n * fr].reshape(n, fr) ** 2, axis=1) + 1e-12)
    loud = np.where(db > db.max() - below_db)[0]
    return x[loud[0] * fr:(loud[-1] + 1) * fr]


def cmd_wake_pause(args):
    """Eller serbest: "Rehber." tek başına (eski sayfa) ve "Rehber." + duraklama + istek tek söz olarak (yeni sayfa)."""
    import bridge_tools
    import stt_turkish
    stt = stt_turkish.TurkishSTT(args.whisper, device=args.device, threads=args.threads)
    print(f'Whisper {args.whisper} ({stt.device}, {stt.compute_type})', flush=True)
    want = {s: (a, t) for s, a, t, hands in ISTEKLER if not hands}
    tot = {'lone': [0, 0], **{p: [0, 0, 0] for p in args.pauses}}
    res = {'config': {'pauses': args.pauses, 'requests': WAKE_PAUSE_REQUESTS, 'conditions': args.conditions},
           'rows': []}
    for d in map(Path, args.dirs):
        man = json.loads((d / 'manifest.json').read_text(encoding='utf-8'))
        by = {it['said']: it for it in man['items']}
        rx, sr = read_any(d / by['Rehber.']['wav'])
        rx = trim(rx, sr)
        for cond in args.conditions:
            got = stt(as_browser_wav(condition(rx, sr, cond, seed=by['Rehber.']['i']), sr))
            woke = bridge_tools.voice_route(got['text'], need_wake=True)['action'] != 'ignore'
            tot['lone'][0] += woke
            tot['lone'][1] += 1
            res['rows'].append({'voice': d.name, 'cond': cond, 'pause': None, 'said': 'Rehber.', 'heard': got['text'],
                                'woke': woke})
            line = [f'{d.name:16s} {cond:7s} yalnız "Rehber." {"uyandı" if woke else "kaçtı "}']
            for pause in args.pauses:
                w = r = 0
                for k, q in enumerate(WAKE_PAUSE_REQUESTS):
                    qx, qsr = read_any(d / by[q]['wav'])
                    if qsr != sr:
                        raise SystemExit(f'{d.name}: {q} {qsr} Hz, Rehber {sr} Hz')
                    x = np.concatenate([rx, np.zeros(int(pause * sr), dtype=np.float32), trim(qx, sr)])
                    got = stt(as_browser_wav(condition(x, sr, cond, seed=200 + k), sr))
                    rt = bridge_tools.voice_route(got['text'], need_wake=True, faces=True)
                    woke = rt['action'] != 'ignore'
                    right = woke and (rt['action'], rt['tool']) == want[q]
                    w += woke
                    r += right
                    res['rows'].append({'voice': d.name, 'cond': cond, 'pause': pause, 'said': 'Rehber. ' + q,
                                        'heard': got['text'], 'woke': woke, 'right_job': right})
                tot[pause][0] += w
                tot[pause][1] += r
                tot[pause][2] += len(WAKE_PAUSE_REQUESTS)
                line.append(f'{pause:.1f} sn: uyandı {w}/{len(WAKE_PAUSE_REQUESTS)} doğru iş {r}')
            print('  '.join(line), flush=True)
    print(f"TOPLAM yalnız \"Rehber.\" uyandı {tot['lone'][0]}/{tot['lone'][1]}", flush=True)
    for p in args.pauses:
        print(f'TOPLAM "Rehber." + {p:.1f} sn + istek: uyandı {tot[p][0]}/{tot[p][2]}  doğru iş {tot[p][1]}/{tot[p][2]}',
              flush=True)
    res['total'] = {str(k): v for k, v in tot.items()}
    out = Path(args.out) if args.out else Path(args.dirs[0]).parent / 'stt-wake-pause.json'
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'sonuç: {out}', flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('synth')
    s.add_argument('--voice', default='piper', choices=['piper', 'mms', 'module'])
    s.add_argument('--module', help='path.py:factory for --voice module')
    s.add_argument('--length-scale', type=float, default=1.0)
    s.add_argument('--out', required=True)
    s.set_defaults(func=cmd_synth)
    c = sub.add_parser('score')
    c.add_argument('dirs', nargs='+')
    c.add_argument('--whisper', default='small')
    c.add_argument('--device', default='auto', choices=['auto', 'cuda', 'cpu'])
    c.add_argument('--threads', type=int, default=8)
    c.add_argument('--conditions', nargs='+', default=list(CONDITIONS), choices=CONDITIONS)
    c.add_argument('--show-errors', action='store_true')
    c.add_argument('--prompt', help='Whisper başlangıç cümlesi (deney; varsayılan stt_turkish.PROMPT, "" = yok)')
    c.add_argument('--hotwords', default=None, help='faster-whisper hotwords (deney)')
    c.add_argument('--tag', default='', help='sonuç dosyası eki: stt-score<tag>.json')
    c.set_defaults(func=cmd_score)
    r = sub.add_parser('rescore', help='kayıtlı yazıları bugünkü yönlendirme kurallarıyla yeniden puanla (Whisper yok)')
    r.add_argument('dirs', nargs='+')
    r.add_argument('--tag', default='', help='okunacak sonuç: stt-score<tag>.json (--tag=-x biçiminde)')
    r.add_argument('--show-errors', action='store_true')
    r.set_defaults(func=cmd_rescore)
    w = sub.add_parser('wake-pause', help='eller serbest: "Rehber" tek başına mı, duraklama + istekle tek söz mü')
    w.add_argument('dirs', nargs='+')
    w.add_argument('--whisper', default='small')
    w.add_argument('--device', default='auto', choices=['auto', 'cuda', 'cpu'])
    w.add_argument('--threads', type=int, default=8)
    w.add_argument('--conditions', nargs='+', default=list(CONDITIONS), choices=CONDITIONS)
    w.add_argument('--pauses', nargs='+', type=float, default=[0.5, 1.0, 1.5],
                   help='"Rehber" ile istek arasındaki sessizlik, sn (sayfa 1,8 sn\'ye dek bekler)')
    w.add_argument('--out', help='sonuç JSON (varsayılan: ilk dizinin yanında stt-wake-pause.json)')
    w.set_defaults(func=cmd_wake_pause)
    args = ap.parse_args()
    if args.cmd in ('score', 'wake-pause') and args.device != 'cpu':
        import stt_turkish
        stt_turkish.reexec_with_cuda_libs(sys.argv[1:], script=Path(__file__).resolve())
    args.func(args)


if __name__ == '__main__':
    main()
