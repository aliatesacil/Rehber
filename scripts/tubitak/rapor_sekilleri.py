#!/usr/bin/env python3
"""TÜBİTAK 2204-A raporu ve posteri için şekilleri ve sayı özetini üretir.

Girdi (hepsi bu depoda üretilmiş ölçüm çıktılarıdır, elle yazılmış sayı yoktur):
- release/reports/dual-reader-benchmark-seed{6,7,8}.json  (çift okuyucu, görülmemiş tohumlar)
- release/reports/dual-reader-benchmark-seed21.json       (yeniden üretim, varsa)
- release/reports/framing-benchmark-seed{12,13}.json      (kadraj koçu, görülmemiş tohumlar)
- release/reports/framing-benchmark-seed22.json           (yeniden üretim, varsa)
- release/reports/dual-reader-offline-seed{43,45}.json     (modelsiz yolda ikinci OCR kanalı, varsa)
- release/reports/framing-benchmark-seed44{-before,}.json  (kelime kutusu yokken "yaklaş" kuralı, varsa)
- mechanical/v84-hissedilmez/wear-comfort.json            (konfor modeli)
- mechanical/v82-poc-dilimlenmis/montaj-rehberi/img/*.webp, mechanical/v84-hissedilmez/preview/*.png (CAD)

Çıktı: docs/tubitak-2204a/sekiller/*.png ve docs/tubitak-2204a/sekiller/SAYILAR.md

Duyarlılık analizi (Şekil: çift okuyucu riski):
  Tek okuyuculu sistemde yanlış kritik değerin söylenme riski = e (modelin hata oranı).
  Çift okuyucuda iki bileşen vardır:
    (1) model yanlış, OCR bağımsız olarak doğru/başka → söylenme olasılığı p (ölçülen 10/67.500);
    (2) iki okuyucu AYNI hatayı yapar (ortak neden: bulanık rakam). En kötü durumda OCR her
        yanıldığında model de aynı biçimde yanılır; bu bileşen min(e, o) ile sınırlıdır
        (o = OCR'ın o alanda tek başına yanlış değer çıkarma oranı).
  Risk_çift(en kötü) = e·p + min(e, o).  Azalma katsayısı = e / Risk_çift.

Çalıştırma (matplotlib gerekir):
  .tools/report-python/bin/python scripts/tubitak/rapor_sekilleri.py
"""
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / 'release/reports'
OUT = ROOT / 'docs/tubitak-2204a/sekiller'

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.titlesize': 11, 'axes.labelsize': 10,
    'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 110, 'savefig.dpi': 220,
})
# Renk körü dostu (Okabe-Ito) palet
C = {'mavi': '#0072B2', 'turuncu': '#E69F00', 'yesil': '#009E73', 'kirmizi': '#D55E00',
     'mor': '#CC79A7', 'acikmavi': '#56B4E9', 'gri': '#6b6b6b', 'koyu': '#222222'}


def tr(x, nd=1):
    """Sayıyı Türkçe ondalık virgülle yaz."""
    s = f'{x:,.{nd}f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.')


def wilson(k, n, z=1.959964):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def clopper_pearson_upper(k, n, alpha=0.05):
    if k >= n:
        return 1.0

    def cdf(p):
        return sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                            + (i * math.log(p) if i else 0.0) + (n - i) * math.log1p(-p)) for i in range(k + 1))
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if cdf(mid) > alpha / 2:
            lo = mid
        else:
            hi = mid
    return hi


def load(name):
    p = REPORTS / name
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def cluster_bounds(seeds, n_wrong_per_field=10, boot=4000):
    """Etiket alanı düzeyinde (küme) sızma sınırları.

    Aynı alana yapılan yanlış okuma denemeleri aynı OCR okumasını paylaşır; bağımsız değildir.
    Sızan alanlar JSON'daki 'passes' kayıtlarından (seed, tür, doğru değer, OCR metni) gruplanır.
    """
    import random
    fields = {}
    n_fields = 0
    for s in seeds:
        d = load(f'dual-reader-benchmark-seed{s}.json')
        if not d:
            continue
        n_fields += sum(o['n'] for o in d['ocr_only'].values())
        if len(d['passes']) >= 25:
            return None  # kayıt sınırına ulaşılmış; küme hesabı eksik olur
        for p in d['passes']:
            key = (s, p['kind'], p['truth'], p['ocr'])
            fields[key] = fields.get(key, 0) + 1
    leaks = sorted(fields.values())
    counts = leaks + [0] * (n_fields - len(leaks))
    rng = random.Random(1)
    res = []
    for _ in range(boot):
        tot = 0
        for _ in range(n_fields):
            tot += counts[rng.randrange(n_fields)]
        res.append(tot / (n_fields * n_wrong_per_field))
    res.sort()
    boot_up = res[int(0.975 * boot)]
    f_up = clopper_pearson_upper(len(leaks), n_fields)
    max_frac = max(leaks) / n_wrong_per_field if leaks else 0.0
    return {'fields': n_fields, 'leaky_fields': len(leaks), 'leaks_per_field': leaks,
            'boot_upper': boot_up, 'boot_reduction': 1 / boot_up if boot_up else None,
            'field_cp_upper': f_up, 'conservative_reduction': 1 / (f_up * max_frac) if max_frac else None,
            'worst_reduction': 1 / f_up}


def dual_totals(seeds):
    tot, ocr = {}, {}
    used = []
    for s in seeds:
        d = load(f'dual-reader-benchmark-seed{s}.json')
        if not d:
            continue
        used.append(s)
        for k, b in d['buckets'].items():
            t = tot.setdefault(k, {'wrong': 0, 'wrong_spoken': 0, 'right': 0, 'right_spoken': 0})
            for f in t:
                t[f] += b[f]
        for k, o in d['ocr_only'].items():
            t = ocr.setdefault(k, {'n': 0, 'extracted': 0, 'wrong': 0})
            for f in t:
                t[f] += o[f]
    return used, tot, ocr


def framing_totals(seeds):
    tot = {}
    used = []
    for s in seeds:
        d = load(f'framing-benchmark-seed{s}.json')
        if not d:
            continue
        used.append(s)
        for k, v in d['scenarios'].items():
            t = tot.setdefault(k, {'n': 0, 'correct': 0})
            t['n'] += v['n']
            t['correct'] += v['correct']
    return used, tot


def framing_errors(seeds):
    """Kesik senaryolardaki hatalar: ipucu verilmeyenler ve söylenen yanlış yönler {(senaryo, yön): adet}."""
    silent, wrong = 0, {}
    for s in seeds:
        d = load(f'framing-benchmark-seed{s}.json')
        for k in ('left', 'right', 'up', 'down', 'farther') if d else ():
            for hint, n in d['scenarios'][k]['predicted'].items():
                if hint in ('ok', 'none'):
                    silent += n
                elif hint != k:
                    wrong[k, hint] = wrong.get((k, hint), 0) + n
    return silent, wrong


def en_az_model_hatasi(okuma, guc=0.8, en_az=7):
    """Deney A'da farkı `guc` olasılıkla gösterecek en küçük model hata oranı. Okumalar bağımsız, çift okuyucu yanlışsız
    sayılır; kesin McNemar'da p < 0,025 için c = 0 iken en az 7 uyumsuz eş gerekir (DENEY_PROTOKOLLERI A.3)."""
    lo, hi = 0.0, 1.0
    for _ in range(50):
        p = (lo + hi) / 2
        olasilik = 1 - sum(math.comb(okuma, i) * p ** i * (1 - p) ** (okuma - i) for i in range(en_az))
        lo, hi = (p, hi) if olasilik < guc else (lo, p)
    return hi


KIND_TR = {'dosage': 'Doz', 'expiry': 'SKT', 'price': 'Fiyat'}


def fig_sensitivity(tot, ocr, lines):
    p_ind = tot['all']['wrong_spoken'] / tot['all']['wrong']
    es = [10 ** (x / 100) for x in range(-250, -39)]  # %0,32 … %40,7
    fig, ax = plt.subplots(figsize=(7.2, 4.3))
    ax.plot([e * 100 for e in es], [e * 100 for e in es], color=C['kirmizi'], lw=2.4,
            label='Tek okuyucu (yalnız model): risk = e')
    styles = {'dosage': ('-', C['mavi']), 'expiry': ('--', C['yesil']), 'price': ('-.', C['turuncu'])}
    for kind in ('price', 'dosage', 'expiry'):
        o = ocr[kind]['wrong'] / ocr[kind]['extracted']
        ls, col = styles[kind]
        ax.plot([e * 100 for e in es], [(e * p_ind + min(e, o)) * 100 for e in es], ls=ls, color=col, lw=1.8,
                label=f'Çift okuyucu, en kötü durum — {KIND_TR[kind]} (OCR hata %{tr(o * 100, 2)})')
    ax.plot([e * 100 for e in es], [e * p_ind * 100 for e in es], color=C['gri'], lw=1.4, ls=':',
            label='Çift okuyucu, bağımsız hata (ölçülen p = {}/{})'.format(
                tot['all']['wrong_spoken'], f"{tot['all']['wrong']:,}".replace(',', '.')))
    for e_lit, lab, y in ((0.222, 'literatür: yanlış\ntakip yanıtı %22,2', 2.0e-2), (0.346, 'literatür: metin/grafik\nokuma halüsinasyonu\n%34,6', 2.2e-4)):
        ax.axvline(e_lit * 100, color=C['gri'], lw=0.8, ls='--')
        ax.text(e_lit * 100 * 0.96, y, lab, ha='right', va='bottom', fontsize=7.2, color=C['gri'],
                bbox=dict(fc='white', ec='none', pad=0.5))
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('Görsel dil modelinin kritik değeri yanlış okuma oranı, e (%)')
    ax.set_ylabel('Yanlış kritik değerin kullanıcıya söylenme riski (%)')
    ax.set_title('Çift okuyucunun riski azaltması: bağımsız ve en kötü (tam bağımlı hata) durum')
    ax.set_xticks([0.5, 1, 2, 5, 10, 20, 40])
    ax.set_xticklabels(['0,5', '1', '2', '5', '10', '20', '40'])
    ax.set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1, 10, 40])
    ax.set_yticklabels(['0,0001', '0,001', '0,01', '0,1', '1', '10', '40'])
    ax.set_ylim(1e-4, 60)
    ax.grid(True, which='major', color='#dddddd', lw=0.6)
    ax.legend(fontsize=7.3, loc='upper left', frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / 'sekil_duyarlilik.png')
    plt.close(fig)

    lines.append('\n## Duyarlılık analizi (çift okuyucu)\n')
    lines.append(f'- Ölçülen bağımsız bileşen p = {tot["all"]["wrong_spoken"]}/{tot["all"]["wrong"]} '
                 f'= %{tr(p_ind * 100, 4)}')
    lines.append('\n| e (model hata) | Alan | OCR hata o | Risk tek okuyucu | Risk çift (en kötü) | Azalma (nokta) | '
                 'Azalma (o %95 üst sınırla) |')
    lines.append('|---|---|---|---|---|---|---|')
    for e in (0.05, 0.222, 0.346):
        for kind in ('dosage', 'expiry', 'price'):
            k, n = ocr[kind]['wrong'], ocr[kind]['extracted']
            o = k / n
            o_up = clopper_pearson_upper(k, n)
            r = e * p_ind + min(e, o)
            r_up = e * p_ind + min(e, o_up)
            lines.append(f'| %{tr(e * 100)} | {KIND_TR[kind]} | {k}/{n} = %{tr(o * 100, 2)} (üst %{tr(o_up * 100, 2)}) '
                         f'| %{tr(e * 100)} | %{tr(r * 100, 3)} | {e / r:.0f}× | {e / r_up:.0f}× |')


def fig_levels(tot, lines):
    levels = [('level0', 'Temiz'), ('level1', 'Orta'), ('level2', 'Zor\n(loş, bulanık, eğik)')]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2))
    ax = axes[0]
    xs = range(len(levels))
    vals, los, his = [], [], []
    for key, _ in levels:
        b = tot[key]
        r = b['right_spoken'] / b['right']
        lo, hi = wilson(b['right_spoken'], b['right'])
        vals.append(r * 100)
        los.append(max(0.0, r - lo) * 100)
        his.append(max(0.0, hi - r) * 100)
    ax.bar(xs, vals, color=C['yesil'], yerr=[los, his], capsize=4, width=0.6)
    for x, v in zip(xs, vals):
        ax.text(x, v - 3, f'%{tr(v)}', ha='center', va='top', color='white', fontsize=9, fontweight='bold')
    ax.set_ylim(80, 100.5)
    ax.set_xticks(list(xs))
    ax.set_xticklabels([l for _, l in levels], fontsize=8.5)
    ax.set_ylabel('Doğru değerin söylenme oranı (%)')
    ax.set_title('Bedel: doğru değeri söyleme')
    ax = axes[1]
    ws = [tot[k]['wrong_spoken'] for k, _ in levels]
    ns = [tot[k]['wrong'] for k, _ in levels]
    ax.bar(xs, ws, color=C['kirmizi'], width=0.6)
    for x, w, n in zip(xs, ws, ns):
        ax.text(x, w + 0.3, f'{w} / {n:,}'.replace(',', '.'), ha='center', va='bottom', fontsize=8.5)
    ax.set_ylim(0, max(ws) + 3)
    ax.set_xticks(list(xs))
    ax.set_xticklabels([l for _, l in levels], fontsize=8.5)
    ax.set_ylabel('Sese ulaşan yanlış değer (adet)')
    ax.set_title('Güvenlik: yanlış değerin sese ulaşması')
    fig.tight_layout()
    fig.savefig(OUT / 'sekil_zorluk.png')
    plt.close(fig)
    lines.append('\n## Görüntü zorluğuna göre çift okuyucu\n')
    lines.append('| Düzey | Doğru söylenen | Wilson %95 GA | Sese ulaşan yanlış |')
    lines.append('|---|---|---|---|')
    for (key, lab), w, n in zip(levels, ws, ns):
        b = tot[key]
        lo, hi = wilson(b['right_spoken'], b['right'])
        lines.append(f'| {lab.splitlines()[0]} | {b["right_spoken"]}/{b["right"]} = %{tr(100 * b["right_spoken"] / b["right"])} '
                     f'| %{tr(lo * 100)}–{tr(hi * 100)} | {w}/{n} |')


def fig_framing(tot, used, lines):
    order = [('left', 'Sol\nkesik'), ('right', 'Sağ\nkesik'), ('up', 'Üst\nkesik'), ('down', 'Alt\nkesik'),
             ('farther', 'İki yan\n(uzaklaş)'), ('closer', 'Çok küçük\n(yaklaş)'), ('ok', 'Tam kadraj\n(ipucu yok)')]
    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    xs = range(len(order))
    for x, (k, lab) in zip(xs, order):
        t = tot[k]
        r = t['correct'] / t['n']
        lo, hi = wilson(t['correct'], t['n'])
        col = C['kirmizi'] if k == 'closer' else (C['mavi'] if k != 'ok' else C['yesil'])
        ax.bar(x, r * 100, color=col, width=0.62)
        ax.errorbar(x, r * 100, yerr=[[max(0.0, r - lo) * 100], [max(0.0, hi - r) * 100]], color=C['koyu'], capsize=3, lw=1)
        inside = 80 < r * 100 < 95   # üstüne yazılırsa hedef çizgisiyle çakışır
        ax.text(x, r * 100 + (-9 if inside else 2), f'%{tr(r * 100)}', ha='center', va='bottom', fontsize=8,
                color='white' if inside else 'black')
    ax.axhline(95, color=C['gri'], ls='--', lw=0.9)
    ax.text([k for k, _ in order].index('closer'), 96, 'H2 hedefi %95', fontsize=7.5, color=C['gri'], ha='center')
    ax.set_xticks(list(xs))
    ax.set_xticklabels([l for _, l in order], fontsize=8)
    ax.set_ylim(0, 112)
    ax.set_ylabel('Doğru öneri oranı (%)')
    ax.set_title(f'Kadraj koçu: senaryoya göre doğru yön önerisi (tohum {", ".join(map(str, used))})')
    fig.tight_layout()
    fig.savefig(OUT / 'sekil_kadraj.png')
    plt.close(fig)
    cut = [k for k in ('left', 'right', 'up', 'down', 'farther')]
    kc = sum(tot[k]['correct'] for k in cut)
    nc = sum(tot[k]['n'] for k in cut)
    lo, hi = wilson(kc, nc)
    okk = tot['ok']['n'] - tot['ok']['correct']
    olo, ohi = wilson(okk, tot['ok']['n'])
    lines.append(f'\n## Kadraj koçu (tohum {", ".join(map(str, used))})\n')
    lines.append(f'- Kesik yazıda doğru yön: {kc}/{nc} = %{tr(100 * kc / nc)} (Wilson %95 GA %{tr(lo * 100)}–{tr(hi * 100)})')
    lines.append(f'- Tam kadrajda gereksiz ipucu: {okk}/{tot["ok"]["n"]} (Wilson %95 üst sınır %{tr(ohi * 100, 2)})')
    for k, lab in order:
        t = tot[k]
        lines.append(f'- {lab.replace(chr(10), " ")}: {t["correct"]}/{t["n"]} = %{tr(100 * t["correct"] / t["n"])}')
    silent, wrong = framing_errors(used)
    names = {k: lab.replace('\n', ' ') for k, lab in order}
    lines.append(f'- Kesik yazıdaki {silent + sum(wrong.values())} hata: {silent} ipucu yok, {sum(wrong.values())} yanlış yön ('
                 + '; '.join(f'{names[k]} karesinde "{names[h]}" {n}' for (k, h), n in sorted(wrong.items())) + ')')


def fig_comfort(lines):
    d = json.loads((ROOT / 'mechanical/v84-hissedilmez/wear-comfort.json').read_text(encoding='utf-8'))
    rows = d['size_matched']['rows']
    rows = sorted(rows, key=lambda r: (r['wrist_mm'], r['dorsal_radius_mm']))
    matched = [r['p_peak_kPa'] for r in rows]
    single = [r['all_sizes_peak_kPa']['M'] for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    xs = list(range(1, len(rows) + 1))
    ax.scatter(xs, single, s=22, color=C['turuncu'], marker='o', label=f'Herkese tek beden (M): {sum(p <= 4.3 for p in single)}/{len(rows)} bilek eşik altında')
    ax.scatter(xs, matched, s=24, color=C['mavi'], marker='s', label=f'Eğriliğe göre beden: {sum(p <= 4.3 for p in matched)}/{len(rows)} bilek eşik altında')
    for x, a, b in zip(xs, single, matched):
        ax.plot([x, x], [a, b], color='#cccccc', lw=0.8, zorder=0)
    ax.axhline(4.3, color=C['kirmizi'], ls='--', lw=1.2, label='Rahat kayış eşiği 4,3 kPa (32 mmHg)')
    ax.set_xlabel('Model bilek no (9 bilek çevresi × 5 kesit biçimi; çevreye göre sıralı)')
    ax.set_ylabel('Tepe temas basıncı (kPa)')
    ax.set_title('Konfor modeli: bilek eğriliğine göre beden, tepe basıncını düşürüyor (model)')
    ax.legend(fontsize=8, frameon=False, loc='upper left', ncol=1)
    ax.set_ylim(0, max(single) + 3.2)
    fig.tight_layout()
    fig.savefig(OUT / 'sekil_konfor.png')
    plt.close(fig)
    lines.append('\n## Konfor modeli (45 yetişkin bileği)\n')
    lines.append(f'- Bedenle eşleşmiş: {sum(p <= 4.3 for p in matched)}/{len(rows)} ≤ 4,3 kPa; en kötü {tr(max(matched), 2)} kPa; '
                 f'en iyi {tr(min(matched), 2)} kPa')
    lines.append(f'- Tek beden M: {sum(p <= 4.3 for p in single)}/{len(rows)} ≤ 4,3 kPa; en kötü {tr(max(single), 2)} kPa')
    tight = [r['p_peak_tight_kPa'] for r in rows]
    stiff = d['fragile_skin']
    lines.append('- Tek beden başka seçilseydi eşik altında kalan: ' + ', '.join(
        f'{s} {sum(r["all_sizes_peak_kPa"][s] <= 4.3 for r in rows)}' for s in d['size_matched']['sizes']) + f' (/{len(rows)})')
    lines.append(f'- Duyarlılık, bedenle eşleşmiş: doku {tr(stiff["tissue_winkler_kPa_per_mm"], 0)} kPa/mm ve kayış 1,5 N → '
                 f'{stiff["rahat_1_5N"]["within_peak_limit"]}/{len(rows)} (en kötü {tr(stiff["rahat_1_5N"]["worst_peak_kPa"], 2)} kPa); '
                 f'aynı doku, kayış 1,0 N → {stiff["gevsek_1_0N"]["within_peak_limit"]}/{len(rows)} '
                 f'(en kötü {tr(stiff["gevsek_1_0N"]["worst_peak_kPa"], 2)} kPa); doku 15 kPa/mm, sıkı kayış 3,0 N → '
                 f'{sum(p <= 4.3 for p in tight)}/{len(rows)} (en kötü {tr(max(tight), 2)} kPa)')
    dz = d['designs']
    for key in ('v82_poc', 'v83_normal', 'v84_M'):
        if key in dz:
            m = dz[key]
            peaks = [w['rahat']['p_peak_kPa'] for w in m['by_wrist'].values() if 'rahat' in w]
            lines.append(f'- {m["name"]}: kütle {tr(m["mass_g"])} g; tepe basınç (rahat) {tr(min(peaks), 2)}–{tr(max(peaks), 2)} kPa')


def box(ax, x, y, w, h, text, fc, ec=C['koyu'], fs=8.4, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.06', fc=fc, ec=ec, lw=1.1))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs,
            fontweight='bold' if bold else 'normal', wrap=True)


def arrow(ax, x1, y1, x2, y2, text='', fs=7.4, color=C['koyu'], rad=0.0, tx=None, ty=None):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=11, lw=1.1, color=color,
                                 connectionstyle=f'arc3,rad={rad}'))
    if text:
        ax.text(tx if tx is not None else (x1 + x2) / 2, ty if ty is not None else (y1 + y2) / 2, text,
                fontsize=fs, ha='center', va='center', color=color,
                bbox=dict(fc='white', ec='none', pad=0.6))


def fig_system():
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.2)
    ax.axis('off')
    box(ax, 0.2, 4.6, 2.6, 1.3, 'Kullanıcı\n2 tuş (OKU / DUR)\ntitreşim + ses', '#fde9c7', bold=False)
    box(ax, 3.6, 3.9, 3.0, 2.1, 'Bileklik (1. prototip)\nkamera + mikrodenetleyici\ndönen kamera tamburu\nivmeölçer, titreşim motoru\nhoparlör, 400 mAh pil', '#d7e9f7')
    box(ax, 7.4, 4.6, 2.4, 1.3, 'Eşlikçi telefon uygulaması\nçevrimdışı OCR\nayar, acil kişi', '#e5f3e0')
    box(ax, 3.3, 0.35, 3.6, 2.4, 'Okuma sunucusu\n1) ön kontrol (karanlık, bulanık, parmak)\n2) açık kaynak OCR (Türkçe)\n3) akıllı öncelik: doz, SKT, fiyat\n4) kadraj koçu (yön ipucu)\n5) Türkçe ses (MP3)', '#f1f1f1')
    box(ax, 7.5, 0.6, 2.3, 1.9, 'Yerel görsel\ndil modeli\n(aynı bilgisayarda)\n→ ÇİFT OKUYUCU\ndoğrulaması', '#f6dde9')
    arrow(ax, 2.8, 5.25, 3.6, 5.25, 'basış', tx=3.2, ty=5.5)
    arrow(ax, 3.6, 4.55, 2.8, 4.85, 'titreşim / ses', tx=3.0, ty=4.35)
    arrow(ax, 6.6, 5.25, 7.4, 5.25, 'BLE', tx=7.0, ty=5.5)
    arrow(ax, 4.6, 3.9, 4.6, 2.75, 'fotoğraf (JPEG)\nWi-Fi + HTTPS', tx=3.85, ty=3.3)
    arrow(ax, 5.6, 2.75, 5.6, 3.9, 'ses + yön ipucu', tx=6.45, ty=3.3)
    arrow(ax, 6.9, 1.9, 7.5, 1.9, '', rad=0.0)
    arrow(ax, 7.5, 1.2, 6.9, 1.2, '', rad=0.0)
    ax.text(7.2, 2.25, 'kare', fontsize=7.2, ha='center')
    ax.text(7.2, 0.85, 'cevap', fontsize=7.2, ha='center')
    ax.text(5.0, 6.12, 'REHBER sistem mimarisi (1. prototip)', ha='center', fontsize=11, fontweight='bold')
    fig.tight_layout()
    fig.savefig(OUT / 'sekil_sistem.png')
    plt.close(fig)


def fig_dual_flow():
    fig, ax = plt.subplots(figsize=(7.4, 3.0))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4)
    ax.axis('off')
    box(ax, 0.1, 1.4, 1.7, 1.2, 'Fotoğraf\n(ilaç kutusu)', '#fde9c7')
    box(ax, 2.4, 2.5, 2.3, 1.1, 'Okuyucu 1:\ngörsel dil modeli (yerel)\n"Doz: 200 mg"', '#f6dde9', fs=7.8)
    box(ax, 2.4, 0.4, 2.3, 1.1, 'Okuyucu 2:\nklasik OCR (yerel)\n"Doz: 500 mg"', '#d7e9f7', fs=7.8)
    box(ax, 5.3, 1.4, 1.8, 1.2, 'Karşılaştır\n(birim ve biçim\nnormalize)', '#f1f1f1', fs=8)
    box(ax, 7.6, 2.55, 2.3, 1.05, 'AYNI → söyle\n"Doz 500 miligram."', '#dff0d8', fs=8)
    box(ax, 7.6, 0.4, 2.3, 1.05, 'FARKLI / yok → SUS\n"Doz bilgisini doğrulayamadım,\nbu yüzden söylemiyorum."\n+ yeniden çekim ipucu', '#f8d7d0', fs=6.9)
    arrow(ax, 1.8, 2.2, 2.4, 3.0)
    arrow(ax, 1.8, 1.8, 2.4, 1.0)
    arrow(ax, 4.7, 3.0, 5.3, 2.3)
    arrow(ax, 4.7, 1.0, 5.3, 1.7)
    arrow(ax, 7.1, 2.3, 7.6, 3.0)
    arrow(ax, 7.1, 1.7, 7.6, 1.0)
    ax.text(5.0, 3.85, 'Çift okuyucu: iki ayrı okuma uyuşmadan kritik sayı söylenmez', ha='center',
            fontsize=10, fontweight='bold')
    fig.tight_layout()
    fig.savefig(OUT / 'sekil_cift_okuyucu.png')
    plt.close(fig)


def fig_prototypes():
    from PIL import Image
    panels = [
        (ROOT / 'mechanical/v82-poc-dilimlenmis/montaj-rehberi/img/exploded.webp', '(a) 1. prototip kasası, patlatılmış görünüm'),
        (ROOT / 'mechanical/v84-hissedilmez/preview/on_wrist.png', '(b) 2. kuşak giyilebilir gövde bilekte (model)'),
        (ROOT / 'mechanical/v84-hissedilmez/preview/beden_taragi.png', '(c) Görmeden beden seçimi: beden tarağı'),
        (ROOT / 'mechanical/v84-hissedilmez/preview/privacy_closed.png', '(d) Dokunsal mahremiyet kapağı kapalı'),
    ]
    panels = [(p, t) for p, t in panels if p.exists()]
    if not panels:
        return
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 5.6))
    for ax, (p, title) in zip(axes.flat, panels):
        img = Image.open(p).convert('RGB')
        ax.imshow(img)
        ax.set_title(title, fontsize=8.6)
        ax.axis('off')
    for ax in list(axes.flat)[len(panels):]:
        ax.axis('off')
    fig.suptitle('Bilgisayar destekli tasarım (CAD) görünümleri — fotoğraf değildir', fontsize=9.5, color=C['gri'])
    fig.tight_layout()
    fig.savefig(OUT / 'sekil_prototipler.png')
    plt.close(fig)


def later_improvements(lines):
    """Asıl H1/H2 ölçümünden sonra eklenen iki kuralın, kendi görülmemiş tohumlarındaki sonuçları (ayrı raporlanır)."""
    runs = [(s, load(f'dual-reader-offline-seed{s}.json')) for s in (43, 45, 47, 48, 49, 50)]
    runs = [(s, d) for s, d in runs if d]
    if runs:
        lines.append('\n## Modelsiz yolda ikinci OCR okuması (asıl ölçümden sonra; her tohum bir kez, o günkü donmuş kodla)\n')
    later = [0, 0, 0, 0]
    for s, d in runs:
        o = d['ocr_only'].values()
        wrong, leaked = sum(k['wrong'] for k in o), sum(k['wrong_spoken_offline'] for k in o)
        right, held = sum(k['extracted'] - k['wrong'] for k in o), sum(k['right_withheld_offline'] for k in o)
        lines.append(f'- Tohum {s} ({tr(d["images"], 0)} görüntü): tek okumanın {wrong} yanlış değerinden {leaked} tanesi '
                     f'denetimi geçti; söylenmeyen doğru değer {held}/{tr(right, 0)} = %{tr(100 * held / right, 2)}')
        later = [a + b for a, b in zip(later, (wrong, leaked, right, held))]
    if len(runs) > 1:
        wrong, leaked, right, held = later
        lines.append(f'- Hepsi birlikte ({len(runs)} tohum; kod tohumlar arasında değişti): {leaked}/{wrong} yanlış geçti; '
                     f'söylenmeyen doğru değer {held}/{tr(right, 0)} = %{tr(100 * held / right, 2)}')
    if runs:   # the same runs' other path: the simulated vision-language model checked against OCR
        both = [d['buckets']['all'] for _, d in runs]
        lines.append(f'- Aynı koşularda görsel modelli (benzetilmiş) çift okuyucu: {sum(b["wrong_spoken"] for b in both)}/'
                     f'{tr(sum(b["wrong"] for b in both), 0)} yanlış geçti; doğru söylenen '
                     f'%{tr(100 * sum(b["right_spoken"] for b in both) / sum(b["right"] for b in both))}')
    before, after = load('framing-benchmark-seed44-before.json'), load('framing-benchmark-seed44.json')
    if before and after:
        lines.append('\n## Kelime kutusu yokken "yaklaş" kuralı (asıl ölçümden sonra; görülmemiş tohum 44, aynı kareler)\n')
        for name, d in (('Kuralsız', before), ('Kurallı', after)):
            sc = d['scenarios']
            cut = [sc[k] for k in ('left', 'right', 'up', 'down', 'farther')]
            kc, nc = sum(c['correct'] for c in cut), sum(c['n'] for c in cut)
            false_closer = round(d['notext_false_closer_rate'] * sc['notext']['n'])
            lines.append(f'- {name}: yaklaş {sc["closer"]["correct"]}/{sc["closer"]["n"]} = '
                         f'%{tr(100 * sc["closer"]["correct"] / sc["closer"]["n"])}; yazısız karede yanlış yaklaş '
                         f'{false_closer}/{sc["notext"]["n"]}; kesik yazıda doğru yön {kc}/{nc} = %{tr(100 * kc / nc)}')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lines = ['# Rapor sayıları (otomatik üretildi — `scripts/tubitak/rapor_sekilleri.py`)\n',
             'Bu dosyadaki sayılar ölçüm JSON dosyalarından hesaplanır. Rapordaki sayılar bununla aynı olmalıdır.']
    used, tot, ocr = dual_totals((6, 7, 8))
    lines.append(f'\n## Çift okuyucu (görülmemiş tohumlar {used})\n')
    a = tot['all']
    up = clopper_pearson_upper(a['wrong_spoken'], a['wrong'])
    lines.append(f'- Sese ulaşan yanlış: {a["wrong_spoken"]}/{a["wrong"]} = %{tr(100 * a["wrong_spoken"] / a["wrong"], 4)}; '
                 f'%95 CP üst %{tr(up * 100, 4)} → bağımsızlıkla ≥ {tr(1 / up, 0)}×')
    lines.append(f'- Doğru söylenen: {a["right_spoken"]}/{a["right"]} = %{tr(100 * a["right_spoken"] / a["right"])}')
    for k in ('dosage', 'expiry', 'price'):
        b = tot[k]
        o = ocr[k]
        lines.append(f'- {KIND_TR[k]}: yanlış sese {b["wrong_spoken"]}/{b["wrong"]}; doğru söylenen '
                     f'%{tr(100 * b["right_spoken"] / b["right"])}; yalnız OCR yanlış {o["wrong"]}/{o["extracted"]} '
                     f'(%{tr(100 * o["wrong"] / o["extracted"], 2)}), değer çıkarma {o["extracted"]}/{o["n"]}')
    cb = cluster_bounds((6, 7, 8))
    if cb:
        lines.append(f'- Küme (etiket alanı) düzeyi: sızan alan {cb["leaky_fields"]}/{cb["fields"]} '
                     f'(alan başına sızma {", ".join(map(str, cb["leaks_per_field"]))} / 10 deneme); önyükleme %97,5 üst sınırı '
                     f'%{tr(cb["boot_upper"] * 100, 4)} → ≥ {tr(cb["boot_reduction"], 0)}×; tutucu küme sınırı '
                     f'(alan CP üst × en büyük alan içi oran) → ≥ {tr(cb["conservative_reduction"], 0)}×; en tutucu '
                     f'(sızan alanda her deneme sızar) → ≥ {tr(cb["worst_reduction"], 0)}×')
    rep_used, rep, rep_ocr = dual_totals((21,))
    if rep_used:
        r = rep['all']
        lines.append(f'\n### Yeniden üretim (tohum {rep_used})\n')
        lines.append(f'- Sese ulaşan yanlış: {r["wrong_spoken"]}/{r["wrong"]}; doğru söylenen '
                     f'{r["right_spoken"]}/{r["right"]} = %{tr(100 * r["right_spoken"] / r["right"])}')
        for k in ('dosage', 'expiry', 'price'):
            o = rep_ocr[k]
            lines.append(f'- {KIND_TR[k]} yalnız OCR yanlış: {o["wrong"]}/{o["extracted"]}')
    fig_sensitivity(tot, ocr, lines)
    fig_levels(tot, lines)
    fused, ftot = framing_totals((12, 13))
    fig_framing(ftot, fused, lines)
    rused, rtot = framing_totals((22,))
    if rused:
        cut = ('left', 'right', 'up', 'down', 'farther')
        kc = sum(rtot[k]['correct'] for k in cut)
        nc = sum(rtot[k]['n'] for k in cut)
        lines.append(f'\n### Kadraj koçu yeniden üretim (tohum {rused})\n')
        lines.append(f'- Kesik yazıda doğru yön: {kc}/{nc} = %{tr(100 * kc / nc)}; tam kadrajda gereksiz ipucu '
                     f'{rtot["ok"]["n"] - rtot["ok"]["correct"]}/{rtot["ok"]["n"]}; yaklaş '
                     f'{rtot["closer"]["correct"]}/{rtot["closer"]["n"]}')
    later_improvements(lines)
    fig_comfort(lines)
    fig_system()
    fig_dual_flow()
    fig_prototypes()
    lines.append("\n## Deney A'nın gücü (hesap; ölçüm değil)\n")
    for foto, okuma in ((270, 495), (180, 330), (120, 220)):
        lines.append(f'- {foto} fotoğraf, en çok {okuma} okuma: fark %80 olasılıkla ancak modelin yanlış oranı en az '
                     f'%{tr(100 * en_az_model_hatasi(okuma), 2)} ise gösterilir; 0 yanlışta üst sınır (3/n) %{tr(300 / okuma, 2)}')
    (OUT / 'SAYILAR.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))
    print(f'\nŞekiller: {OUT}')


if __name__ == '__main__':
    main()
