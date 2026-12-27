#!/usr/bin/env python3
"""REHBER 2204-A deney analizleri.

Yalnız Python standart kütüphanesiyle çalışır (numpy/scipy gerekmez). matplotlib
kuruluysa ve --out verildiyse grafik de çizer; kurulu değilse grafik adımını atlar
ve bunu söyler.

Alt komutlar (protokol: docs/tubitak-2204a/DENEY_PROTOKOLLERI.md):
  a  Deney A: üç okuma yolu (yalnız OCR, yalnız model, çift okuyucu); yanlış ve doğru
     seslendirme oranı, Wilson %95 GA, kesin McNemar (1-3, 2-3) ve ürün düzeyinde işaret
     testi, ışık x açı ısı haritası; satırlar kilitli altın listeyle karşılaştırılır;
     --punto ile punto kartı
  b  Deney B: tezgâh ölçümleri; ortalama ± SS, min-maks, ses için arka plan düzeltmesi
  c  Deney C: FSR kalibrasyonu, kPa'ya dönüşüm, eşik ve model karşılaştırması
  d  Deney D: Friedman + Bonferroni düzeltmeli Wilcoxon, Cochran Q, SUS, ham NASA-TLX
  e  Deney E: karışıklık matrisi, doğruluk, Wilson GA

Bütün çıktı Markdown tablosudur: stdout'a yazılır; --out KLASÖR verilirse aynı metin
KLASÖR/deney_<x>_tablolar.md dosyasına, grafikler KLASÖR/*.png dosyalarına yazılır.

Dosyanın başında "# SENTETİK ..." yorum satırı varsa çıktıya rapora girmeyeceğini
söyleyen bir uyarı eklenir (test fikstürleri böyle işaretlidir).
"""

import argparse
import calendar
import csv
import datetime
import math
import re
import statistics
import sys
from decimal import Decimal
from pathlib import Path

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))   # deney_a_ortak (yalnız Deney A)
VERI = R / 'docs' / 'tubitak-2204a' / 'veri'

Z95 = 1.959963984540054  # standart normalin %97,5 yüzdeliği
G0 = 9.80665              # m/s², standart yerçekimi ivmesi
FPMIN = 1e-300

YOL_ADLARI = {1: 'Yalnız OCR', 2: 'Yalnız model', 3: 'Çift okuyucu'}
KOSUL_D = ['T', 'B0', 'B1']
KOSUL_D_ADLARI = {'T': 'Telefon', 'B0': 'Bileklik, koçsuz', 'B1': 'Bileklik, koçlu'}

# Betiğin okuduğu sütunlar. Şablonlar (docs/tubitak-2204a/veri/*.csv) bunları içermek
# zorundadır; test_deney_analiz.py bunu denetler.
GEREKLI_SUTUNLAR = {
    'deney_a_okumalar.csv': [
        'foto_id', 'urun_id', 'kategori', 'deger_id', 'deger_turu', 'altin_deger',
        'isik_hedef_lx', 'isik_lx', 'aci_derece', 'yol', 'okunan_deger',
        'seslendirildi_mi', 'cekinceli', 'dogru_mu', 'tekrar_cek', 'kadraj_ipucu', 'sure_s'],
    'deney_a_punto.csv': [
        'kart_id', 'mesafe_cm', 'punto', 'yol', 'altin_metin', 'okunan_metin', 'tam_dogru'],
    'deney_b_tezgah.csv': [
        'olcum_turu', 'kosul', 'tekrar_no', 'deger', 'birim', 'arka_plan', 'model_degeri'],
    'deney_c_kalibrasyon.csv': ['fsr_id', 'kutle_g', 'okuma', 'okuma_birimi'],
    'deney_c_basinc.csv': [
        'olcum_id', 'fantom', 'govde', 'kayis', 'tekrar_no', 'fsr_id', 'okuma',
        'okuma_birimi', 'model_tepe_kPa'],
    'deney_d_pilot.csv': [
        'katilimci_kodu', 'grup', 'kosul', 'deneme_no', 'ilk_deneme_basari', 'sure_s',
        'deneme_sayisi', 'sonuc'],
    'deney_d_anket.csv': [
        'katilimci_kodu', 'grup', 'kosul'] + [f'sus_{i}' for i in range(1, 11)] + [
        'tlx_zihinsel', 'tlx_fiziksel', 'tlx_zamansal', 'tlx_performans', 'tlx_caba',
        'tlx_engellenme'],
    'deney_e_takton.csv': [
        'katilimci_kodu', 'durus', 'deneme_no', 'takton_gercek', 'takton_yanit'],
}


class VeriHatasi(Exception):
    """Veri dosyası okunamıyor ya da kurallara uymuyor."""


# ---------------------------------------------------------------------------
# Sayı biçimi (Türkçe: ondalık virgül, binlik nokta)
# ---------------------------------------------------------------------------

def sayi(x, nd=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return '—'
    s = f'{x:,.{nd}f}'
    return s.replace(',', '_').replace('.', ',').replace('_', '.')


def yuzde(p, nd=1):
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return '—'
    return '%' + sayi(100.0 * p, nd)


def p_yaz(p):
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return '—'
    if p < 0.001:
        return '< 0,001'
    return sayi(p, 3)


def oran_yaz(k, n, nd=1):
    if n == 0:
        return '0/0'
    return f'{k}/{n} ({yuzde(k / n, nd)})'


def ga_yaz(lo, hi, nd=1):
    if lo is None or hi is None or math.isnan(lo) or math.isnan(hi):
        return '—'
    return f'{yuzde(lo, nd)} – {yuzde(hi, nd)}'


# ---------------------------------------------------------------------------
# Özel fonksiyonlar: düzenlenmiş gamma ve beta
# ---------------------------------------------------------------------------

def _gamma_seri(a, x):
    """P(a, x) için seri açılımı (x < a + 1 iken hızlı yakınsar)."""
    ap = a
    toplam = 1.0 / a
    terim = toplam
    for _ in range(100000):
        ap += 1.0
        terim *= x / ap
        toplam += terim
        if abs(terim) < abs(toplam) * 1e-16:
            break
    return toplam * math.exp(-x + a * math.log(x) - math.lgamma(a))


def _gamma_zincir(a, x):
    """Q(a, x) için sürekli kesir (Lentz yöntemi; x >= a + 1 iken)."""
    b = x + 1.0 - a
    c = 1.0 / FPMIN
    d = 1.0 / b
    h = d
    for i in range(1, 100000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < FPMIN:
            d = FPMIN
        c = b + an / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-16:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def gamma_alt_duzenli(a, x):
    """Düzenlenmiş alt eksik gamma P(a, x) = γ(a, x) / Γ(a)."""
    if a <= 0:
        raise ValueError('a > 0 olmalı')
    if x <= 0:
        return 0.0
    if x < a + 1.0:
        return _gamma_seri(a, x)
    return 1.0 - _gamma_zincir(a, x)


def gamma_ust_duzenli(a, x):
    """Düzenlenmiş üst eksik gamma Q(a, x) = 1 - P(a, x)."""
    if a <= 0:
        raise ValueError('a > 0 olmalı')
    if x <= 0:
        return 1.0
    if x < a + 1.0:
        return 1.0 - _gamma_seri(a, x)
    return _gamma_zincir(a, x)


def ki_kare_p(x, sd):
    """Ki-kare dağılımında P(X >= x); sd serbestlik derecesi."""
    if x is None or math.isnan(x):
        return float('nan')
    if x <= 0:
        return 1.0
    return gamma_ust_duzenli(sd / 2.0, x / 2.0)


def _beta_zincir(a, b, x):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, 100000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-15:
            break
    return h


def beta_duzenli(a, b, x):
    """Düzenlenmiş eksik beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbt = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
           + a * math.log(x) + b * math.log1p(-x))
    bt = math.exp(lbt)
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _beta_zincir(a, b, x) / a
    return 1.0 - bt * _beta_zincir(b, a, 1.0 - x) / b


def beta_yuzdelik(q, a, b):
    """I_x(a, b) = q denklemini ikiye bölmeyle çözer."""
    lo, hi = 0.0, 1.0
    for _ in range(200):
        orta = (lo + hi) / 2.0
        if beta_duzenli(a, b, orta) < q:
            lo = orta
        else:
            hi = orta
        if hi - lo < 1e-15:
            break
    return (lo + hi) / 2.0


def normal_kuyruk(z):
    """Standart normalde P(Z >= z)."""
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def normal_yuzdelik(q):
    lo, hi = -40.0, 40.0
    for _ in range(200):
        orta = (lo + hi) / 2.0
        if 1.0 - normal_kuyruk(orta) < q:
            lo = orta
        else:
            hi = orta
    return (lo + hi) / 2.0


# ---------------------------------------------------------------------------
# Oranlar ve binom testleri
# ---------------------------------------------------------------------------

def binom_kdf(k, n, p):
    """P(X <= k), X ~ Binom(n, p)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    if p == 0.5 and n <= 5000:
        # Kesin: tamsayı oranı (Python büyük tamsayıları kesin böler).
        return sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return beta_duzenli(n - k, k + 1, 1.0 - p)


def wilson(k, n, guven=0.95):
    """Wilson skor güven aralığı (alt, üst)."""
    if n <= 0:
        return (float('nan'), float('nan'))
    z = Z95 if guven == 0.95 else normal_yuzdelik((1.0 + guven) / 2.0)
    p = k / n
    payda = 1.0 + z * z / n
    merkez = (p + z * z / (2.0 * n)) / payda
    yari = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / payda
    alt = 0.0 if k == 0 else max(0.0, merkez - yari)
    ust = 1.0 if k == n else min(1.0, merkez + yari)
    return (alt, ust)


def clopper_pearson(k, n, guven=0.95):
    """Kesin (binom) Clopper-Pearson güven aralığı (alt, üst)."""
    if n <= 0:
        return (float('nan'), float('nan'))
    alfa = 1.0 - guven
    alt = 0.0 if k == 0 else beta_yuzdelik(alfa / 2.0, k, n - k + 1)
    ust = 1.0 if k == n else beta_yuzdelik(1.0 - alfa / 2.0, k + 1, n - k)
    return (alt, ust)


def uc_bolu_n(n):
    """0 hata görüldüğünde %95 üst sınır için yaklaşık 3/n kuralı."""
    return 3.0 / n if n > 0 else float('nan')


def mcnemar_kesin(b, c):
    """Kesin (binom) McNemar testi, iki yönlü p.

    b: yalnız birinci yolda olay (ör. yanlış seslendirme) olan eş sayısı,
    c: yalnız ikinci yolda olay olan eş sayısı. H0 altında b ~ Binom(b + c, 1/2).
    """
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2.0 * binom_kdf(min(b, c), n, 0.5))


# ---------------------------------------------------------------------------
# Sıra testleri
# ---------------------------------------------------------------------------

def ortalama_sira(degerler):
    """Eşit değerlere ortalama sıra verir. (sıralar, eşit grup boyları) döner."""
    n = len(degerler)
    sirali = sorted(range(n), key=lambda i: degerler[i])
    siralar = [0.0] * n
    gruplar = []
    i = 0
    while i < n:
        j = i
        while j + 1 < n and degerler[sirali[j + 1]] == degerler[sirali[i]]:
            j += 1
        ort = (i + j) / 2.0 + 1.0
        for t in range(i, j + 1):
            siralar[sirali[t]] = ort
        gruplar.append(j - i + 1)
        i = j + 1
    return siralar, gruplar


def friedman(matris):
    """Friedman testi. matris: satır = blok (katılımcı), sütun = koşul.

    Eşit sıra düzeltmeli istatistik (R friedman.test ile aynı):
      chi2 = 12 * sum_j (R_j - n(k+1)/2)^2 / (n k (k+1) - sum(t^3 - t) / (k - 1))
    """
    n = len(matris)
    if n == 0:
        raise ValueError('Friedman için en az bir blok gerekir')
    k = len(matris[0])
    if k < 2 or any(len(satir) != k for satir in matris):
        raise ValueError('Friedman için her satırda aynı sayıda (>= 2) koşul olmalı')
    sutun_toplami = [0.0] * k
    esit = 0.0
    for satir in matris:
        siralar, gruplar = ortalama_sira(list(satir))
        for j in range(k):
            sutun_toplami[j] += siralar[j]
        esit += sum(t ** 3 - t for t in gruplar)
    beklenen = n * (k + 1) / 2.0
    pay = 12.0 * sum((rj - beklenen) ** 2 for rj in sutun_toplami)
    payda = n * k * (k + 1) - esit / (k - 1)
    chi2 = pay / payda if payda > 0 else float('nan')
    sd = k - 1
    return {
        'chi2': chi2, 'sd': sd, 'p': ki_kare_p(chi2, sd), 'n': n, 'k': k,
        'ort_sira': [rj / n for rj in sutun_toplami],
        'kendall_w': chi2 / (n * (k - 1)) if not math.isnan(chi2) else float('nan'),
    }


def _isaretli_sira_dagilimi(n):
    """W+ dağılımı: sayac[s] = toplamı s olan {1..n} alt kümesi sayısı."""
    en_cok = n * (n + 1) // 2
    sayac = [0] * (en_cok + 1)
    sayac[0] = 1
    for r in range(1, n + 1):
        for s in range(en_cok, r - 1, -1):
            sayac[s] += sayac[s - r]
    return sayac


def wilcoxon_isaretli(x, y=None, kesin=None):
    """Wilcoxon işaretli sıra testi (iki yönlü).

    Sıfır farklar atılır. Eşit fark ve sıfır yoksa ve n < 50 ise kesin dağılım,
    aksi halde eşit sıra ve süreklilik düzeltmeli normal yaklaşım kullanılır
    (R wilcox.test ile aynı kural). Etki büyüklüğü r = |z| / sqrt(n); z süreklilik
    düzeltmesi olmadan hesaplanır.
    """
    if y is None:
        farklar = list(x)
    else:
        if len(x) != len(y):
            raise ValueError('eşleştirilmiş dizilerin boyu aynı olmalı')
        farklar = [a - b for a, b in zip(x, y)]
    sifir = sum(1 for d in farklar if d == 0)
    farklar = [d for d in farklar if d != 0]
    n = len(farklar)
    if n == 0:
        return {'n': 0, 'sifir': sifir, 'w_arti': 0.0, 'w_eksi': 0.0, 'z': 0.0,
                'p': 1.0, 'r': 0.0, 'yontem': 'fark yok'}
    siralar, gruplar = ortalama_sira([abs(d) for d in farklar])
    w_arti = sum(r for r, d in zip(siralar, farklar) if d > 0)
    w_eksi = n * (n + 1) / 2.0 - w_arti
    esit_var = any(t > 1 for t in gruplar)
    if kesin is None:
        kesin = n < 50 and not esit_var and sifir == 0
    if kesin and esit_var:
        kesin = False
    mu = n * (n + 1) / 4.0
    varyans = n * (n + 1) * (2 * n + 1) / 24.0 - sum(t ** 3 - t for t in gruplar) / 48.0
    z = (w_arti - mu) / math.sqrt(varyans) if varyans > 0 else 0.0
    if kesin:
        sayac = _isaretli_sira_dagilimi(n)
        toplam = 2 ** n
        v = int(round(w_arti))
        p_alt = sum(sayac[:v + 1]) / toplam
        p_ust = sum(sayac[v:]) / toplam
        p = min(1.0, 2.0 * min(p_alt, p_ust))
        yontem = 'kesin'
    else:
        duz = 0.5 if w_arti > mu else (-0.5 if w_arti < mu else 0.0)
        zc = (w_arti - mu - duz) / math.sqrt(varyans) if varyans > 0 else 0.0
        p = min(1.0, 2.0 * normal_kuyruk(abs(zc)))
        yontem = 'normal yaklaşım'
    return {'n': n, 'sifir': sifir, 'w_arti': w_arti, 'w_eksi': w_eksi, 'z': z,
            'p': p, 'r': abs(z) / math.sqrt(n), 'yontem': yontem}


def cochran_q(matris):
    """Cochran Q testi. matris: satır = blok, sütun = koşul, değerler 0/1.

    Q = (k - 1) (k * sum C_j^2 - N^2) / (k N - sum R_i^2)
    """
    if not matris:
        raise ValueError('Cochran Q için en az bir blok gerekir')
    k = len(matris[0])
    if k < 2 or any(len(s) != k for s in matris):
        raise ValueError('Cochran Q için her satırda aynı sayıda (>= 2) koşul olmalı')
    for s in matris:
        for v in s:
            if v not in (0, 1):
                raise ValueError('Cochran Q yalnız 0/1 değer alır')
    sutun = [sum(s[j] for s in matris) for j in range(k)]
    satir = [sum(s) for s in matris]
    toplam = sum(satir)
    payda = k * toplam - sum(r * r for r in satir)
    if payda == 0:
        return {'q': float('nan'), 'sd': k - 1, 'p': float('nan'), 'n': len(matris),
                'sutun': sutun}
    q = (k - 1) * (k * sum(c * c for c in sutun) - toplam ** 2) / payda
    return {'q': q, 'sd': k - 1, 'p': ki_kare_p(q, k - 1), 'n': len(matris), 'sutun': sutun}


def bonferroni(p_degerleri):
    m = len(p_degerleri)
    return [min(1.0, p * m) for p in p_degerleri]


# ---------------------------------------------------------------------------
# Anketler
# ---------------------------------------------------------------------------

def sus_puani(maddeler):
    """SUS puanı (0-100). Tek maddeler: puan - 1; çift maddeler: 5 - puan; toplam x 2,5."""
    if len(maddeler) != 10:
        raise ValueError('SUS 10 maddedir')
    toplam = 0
    for i, v in enumerate(maddeler, start=1):
        if v is None or v != int(v) or not 1 <= v <= 5:
            raise ValueError(f'SUS {i}. madde 1-5 arası tamsayı olmalı: {v!r}')
        toplam += (int(v) - 1) if i % 2 == 1 else (5 - int(v))
    return toplam * 2.5


def ham_tlx(alt_olcekler):
    """Ham (ağırlıksız) NASA-TLX: altı alt ölçeğin (0-100) ortalaması."""
    if len(alt_olcekler) != 6:
        raise ValueError('NASA-TLX 6 alt ölçektir')
    for v in alt_olcekler:
        if v is None or not 0 <= v <= 100:
            raise ValueError(f'NASA-TLX alt ölçeği 0-100 olmalı: {v!r}')
    return sum(alt_olcekler) / 6.0


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------

def levenshtein(a, b):
    if len(a) < len(b):
        a, b = b, a
    onceki = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        simdiki = [i]
        for j, cb in enumerate(b, start=1):
            simdiki.append(min(onceki[j] + 1, simdiki[j - 1] + 1, onceki[j - 1] + (ca != cb)))
        onceki = simdiki
    return onceki[-1]


def betimle(degerler):
    d = [v for v in degerler if v is not None]
    n = len(d)
    if n == 0:
        return {'n': 0, 'ort': float('nan'), 'ss': float('nan'), 'min': float('nan'),
                'maks': float('nan'), 'ortanca': float('nan')}
    return {'n': n, 'ort': statistics.fmean(d),
            'ss': statistics.stdev(d) if n >= 2 else float('nan'),
            'min': min(d), 'maks': max(d), 'ortanca': statistics.median(d)}


def ceyrekler(degerler):
    d = sorted(v for v in degerler if v is not None)
    if not d:
        return (float('nan'),) * 3
    if len(d) == 1:
        return (d[0], d[0], d[0])
    q = statistics.quantiles(d, n=4, method='inclusive')
    return (q[0], q[1], q[2])


def ses_arka_plan_duzelt(toplam_db, arka_db, en_az_fark=3.0):
    """Kaynağın kendi düzeyi: 10 log10(10^(L/10) - 10^(Lb/10)). Fark < 3 dB ise None."""
    if toplam_db is None or arka_db is None:
        return None
    if toplam_db - arka_db < en_az_fark:
        return None
    return 10.0 * math.log10(10.0 ** (toplam_db / 10.0) - 10.0 ** (arka_db / 10.0))


def guc_uydur(xs, ys):
    """y = a x^b, log-log en küçük kareler. (a, b, R² [log ölçekte]) döner."""
    ciftler = [(math.log(x), math.log(y)) for x, y in zip(xs, ys) if x > 0 and y > 0]
    if len(ciftler) < 2:
        raise ValueError('güç yasası uydurmak için en az 2 pozitif nokta gerekir')
    lx = [c[0] for c in ciftler]
    ly = [c[1] for c in ciftler]
    mx, my = statistics.fmean(lx), statistics.fmean(ly)
    sxx = sum((v - mx) ** 2 for v in lx)
    if sxx == 0:
        raise ValueError('kalibrasyon okumalarının hepsi aynı')
    b = sum((u - mx) * (v - my) for u, v in zip(lx, ly)) / sxx
    a_log = my - b * mx
    ss_top = sum((v - my) ** 2 for v in ly)
    ss_art = sum((v - (a_log + b * u)) ** 2 for u, v in zip(lx, ly))
    r2 = 1.0 - ss_art / ss_top if ss_top > 0 else 1.0
    return math.exp(a_log), b, r2


def dogrusal_uydur(xs, ys):
    """y = m x + c, en küçük kareler. (m, c, R²) döner."""
    if len(xs) < 2:
        raise ValueError('doğru uydurmak için en az 2 nokta gerekir')
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    sxx = sum((v - mx) ** 2 for v in xs)
    if sxx == 0:
        raise ValueError('kalibrasyon okumalarının hepsi aynı')
    m = sum((u - mx) * (v - my) for u, v in zip(xs, ys)) / sxx
    c = my - m * mx
    ss_top = sum((v - my) ** 2 for v in ys)
    ss_art = sum((v - (m * u + c)) ** 2 for u, v in zip(xs, ys))
    r2 = 1.0 - ss_art / ss_top if ss_top > 0 else 1.0
    return m, c, r2


def iletkenlik_us(okuma, birim, r_olcum_ohm=10000.0, adc_tam=4095.0):
    """FSR okumasını iletkenliğe (mikrosiemens) çevirir.

    birim 'ohm': multimetreyle okunan FSR direnci.
    birim 'adc': FSR üstte, R_olcum altta bölücü; R_fsr = R_olcum (ADC_tam - adc) / adc.
    """
    b = (birim or '').strip().lower()
    if b in ('ohm', 'Ω', 'direnc', 'r'):
        if okuma <= 0:
            raise ValueError('direnç pozitif olmalı')
        return 1e6 / okuma
    if b == 'kohm':
        if okuma <= 0:
            raise ValueError('direnç pozitif olmalı')
        return 1e3 / okuma
    if b == 'adc':
        if okuma <= 0:
            return 0.0
        if okuma >= adc_tam:
            raise ValueError('ADC okuması tam ölçeğe eşit; bölücü doymuş')
        r = r_olcum_ohm * (adc_tam - okuma) / okuma
        return 1e6 / r
    raise ValueError(f'bilinmeyen okuma birimi: {birim!r} (ohm, kohm ya da adc olmalı)')


def aktif_alan_m2(cap_mm):
    return math.pi * (cap_mm / 2.0) ** 2 * 1e-6


# ---------------------------------------------------------------------------
# CSV okuma
# ---------------------------------------------------------------------------

class Tablo:
    def __init__(self, yol, sutunlar, satirlar, sentetik):
        self.yol = Path(yol)
        self.sutunlar = sutunlar
        self.satirlar = satirlar
        self.sentetik = sentetik


def csv_oku(yol, gerekli=None):
    yol = Path(yol)
    if not yol.exists():
        raise VeriHatasi(f'{yol}: dosya yok')
    metin = yol.read_text(encoding='utf-8-sig')
    satirlar = metin.splitlines()
    sentetik = any(s.lstrip().startswith('#') and 'SENTET' in s.upper() for s in satirlar)
    veri = [s for s in satirlar if s.strip() and not s.lstrip().startswith('#')]
    if not veri:
        raise VeriHatasi(f'{yol}: başlık satırı yok')
    baslik = veri[0]
    ayirici = ';' if baslik.count(';') > baslik.count(',') else ','
    okuyucu = csv.DictReader(veri, delimiter=ayirici)
    sutunlar = [(s or '').strip() for s in (okuyucu.fieldnames or [])]
    okuyucu.fieldnames = sutunlar
    kayitlar = []
    for no, ham in enumerate(okuyucu, start=1):
        kayit = {(k or '').strip(): (v or '').strip() if isinstance(v, str) else ''
                 for k, v in ham.items() if k is not None}
        if not any(kayit.values()):
            continue
        kayit['_satir'] = no
        kayitlar.append(kayit)
    if gerekli:
        eksik = [s for s in gerekli if s not in sutunlar]
        if eksik:
            raise VeriHatasi(f'{yol}: eksik sütun(lar): {", ".join(eksik)}')
    if not kayitlar:
        raise VeriHatasi(f'{yol}: veri satırı yok (yalnız başlık). Önce ölçümü yapıp '
                         'satırları doldurun.')
    return Tablo(yol, sutunlar, kayitlar, sentetik)


def sayi_oku(kayit, sutun, zorunlu=False, dosya=''):
    ham = kayit.get(sutun, '')
    if ham == '':
        if zorunlu:
            raise VeriHatasi(f'{dosya} veri satırı {kayit["_satir"]}: "{sutun}" boş')
        return None
    try:
        return float(ham.replace(',', '.'))
    except ValueError:
        raise VeriHatasi(f'{dosya} veri satırı {kayit["_satir"]}: "{sutun}" sayı değil: {ham!r}')


_EVET = {'1', 'evet', 'e', 'true', 'doğru', 'dogru', 'var'}
_HAYIR = {'0', 'hayır', 'hayir', 'h', 'false', 'yanlış', 'yanlis', 'yok'}


def ikili_oku(kayit, sutun, zorunlu=False, dosya=''):
    ham = kayit.get(sutun, '').strip().lower()
    if ham == '':
        if zorunlu:
            raise VeriHatasi(f'{dosya} veri satırı {kayit["_satir"]}: "{sutun}" boş')
        return None
    if ham in _EVET:
        return 1
    if ham in _HAYIR:
        return 0
    raise VeriHatasi(f'{dosya} veri satırı {kayit["_satir"]}: "{sutun}" 0 ya da 1 olmalı: {ham!r}')


def sayi_anahtar(s):
    """'50' < '300' < '1000' sıralaması için."""
    try:
        return (0, float(str(s).replace(',', '.')), str(s))
    except ValueError:
        return (1, 0.0, str(s))


# ---------------------------------------------------------------------------
# Çıktı
# ---------------------------------------------------------------------------

def md_tablo(basliklar, satirlar):
    out = ['| ' + ' | '.join(basliklar) + ' |',
           '|' + '|'.join('---' for _ in basliklar) + '|']
    for s in satirlar:
        out.append('| ' + ' | '.join(str(h) for h in s) + ' |')
    return '\n'.join(out)


class Rapor:
    def __init__(self, ad, out):
        self.ad = ad
        self.out = Path(out) if out else None
        self.parcalar = []
        self.grafikler = []

    def baslik(self, metin, seviye=2):
        self.parcalar.append('#' * seviye + ' ' + metin)

    def yaz(self, metin):
        self.parcalar.append(metin)

    def tablo(self, basliklar, satirlar):
        self.parcalar.append(md_tablo(basliklar, satirlar))

    def sentetik_uyarisi(self, *tablolar):
        if any(t is not None and t.sentetik for t in tablolar):
            self.yaz('> **UYARI: SENTETİK TEST VERİSİ — gerçek ölçüm değildir. Bu çıktı '
                     'rapora girmez.**')

    def grafik(self, dosya_adi, ciz):
        """ciz(plt) bir şekil çizer. matplotlib yoksa ya da --out verilmediyse atlanır."""
        self.grafikler.append((dosya_adi, ciz))

    def bitir(self):
        notlar = []
        if self.grafikler:
            plt = _matplotlib()
            if self.out is None:
                notlar.append('Grafikler için --out KLASÖR verin.')
            elif plt is None:
                notlar.append('matplotlib kurulu değil; grafik adımı atlandı (tablolar tam).')
            else:
                self.out.mkdir(parents=True, exist_ok=True)
                for ad, ciz in self.grafikler:
                    try:
                        sekil = ciz(plt)
                        sekil.savefig(self.out / ad, dpi=150, bbox_inches='tight')
                        plt.close(sekil)
                        notlar.append(f'Grafik yazıldı: {self.out / ad}')
                    except Exception as hata:  # grafik hatası tabloları engellemesin
                        notlar.append(f'Grafik çizilemedi ({ad}): {hata}')
        if notlar:
            self.parcalar.append('\n'.join('> ' + n for n in notlar))
        metin = '\n\n'.join(self.parcalar) + '\n'
        sys.stdout.write(metin)
        if self.out is not None:
            self.out.mkdir(parents=True, exist_ok=True)
            hedef = self.out / f'{self.ad}_tablolar.md'
            hedef.write_text(metin, encoding='utf-8')
            sys.stdout.write(f'\nTablolar yazıldı: {hedef}\n')
        return metin


def _matplotlib():
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        return plt
    except Exception:
        return None


def _isi_haritasi_ciz(baslik, satir_adlari, sutun_adlari, matrisler, alt_basliklar,
                      renk='Reds', etiket='oran (%)'):
    """Yollar yan yana, ortak renk ölçeği (0–100 %), hücrede yüzde değeri."""
    def ciz(plt):
        sekil, eksenler = plt.subplots(1, len(matrisler), figsize=(3.6 * len(matrisler) + 1.0, 3.4),
                                       squeeze=False, sharey=True, constrained_layout=True)
        resim = None
        for no, (eksen, m, alt) in enumerate(zip(eksenler[0], matrisler, alt_basliklar)):
            veri = [[(100.0 * v if v is not None else float('nan')) for v in s] for s in m]
            resim = eksen.imshow(veri, cmap=renk, vmin=0.0, vmax=100.0, aspect='auto')
            eksen.set_xticks(range(len(sutun_adlari)))
            eksen.set_xticklabels(sutun_adlari)
            eksen.set_xlabel('açı')
            eksen.set_yticks(range(len(satir_adlari)))
            if no == 0:
                eksen.set_yticklabels(satir_adlari)
                eksen.set_ylabel('ışık')
            eksen.set_title(alt, fontsize=10)
            for i, s in enumerate(veri):
                for j, v in enumerate(s):
                    if not math.isnan(v):
                        eksen.text(j, i, '%' + sayi(v, 0), ha='center', va='center', fontsize=9,
                                   color='white' if v > 60 else 'black')
        sekil.colorbar(resim, ax=list(eksenler[0]), shrink=0.9, label=etiket)
        sekil.suptitle(baslik)
        return sekil
    return ciz


# ---------------------------------------------------------------------------
# Deney A
# ---------------------------------------------------------------------------

def _yol_no(deger, dosya, satir):
    d = str(deger).strip().lower()
    eslem = {'1': 1, 'ocr': 1, 'yalniz_ocr': 1, '2': 2, 'model': 2, 'yalniz_model': 2,
             '3': 3, 'cift': 3, 'cift_okuyucu': 3, 'çift': 3}
    if d not in eslem:
        raise VeriHatasi(f'{dosya} veri satırı {satir}: "yol" 1, 2 ya da 3 olmalı: {deger!r}')
    return eslem[d]


def deger_normallestir(s):
    """Otomatik doğruluk karşılaştırması için kaba normalleştirme (bkz. veri/README.md)."""
    t = (s or '').strip().replace('İ', 'i').replace('I', 'ı').lower()
    t = t.replace('̇', '').replace('ı', 'i')
    for eski, yeni in (('miligram', 'mg'), ('mililitre', 'ml'), ('mikrogram', 'mcg'),
                       ('µg', 'mcg'), ('μg', 'mcg'), ('gram', 'g'), ('₺', ''), ('tl', ''),
                       ('lira', '')):
        t = t.replace(eski, yeni)
    t = t.replace(',', '.').replace('-', '/').replace(' ', '')
    t = t.rstrip('.')
    return t


AYLAR = {ad: i for i, adlar in enumerate(
    ('ocak oca jan', 'subat sub feb', 'mart mar', 'nisan nis apr', 'mayis may', 'haziran haz jun', 'temmuz tem jul',
     'agustos agu aug', 'eylul eyl sep', 'ekim eki oct', 'kasim kas nov', 'aralik ara dec'), 1) for ad in adlar.split()}


def _tarih(metin):
    """Etiketteki tarih -> date. Gün yazmıyorsa ayın son günü (ürünün kuralı: '12/2027', 2027 Aralık sonuna kadar)."""
    t = (metin or '').replace('İ', 'i').replace('I', 'i').lower().replace('̇', '')
    t = t.translate(str.maketrans('ışğüöç', 'isguoc'))
    t = re.sub(r'[a-z]+', lambda m: f' {AYLAR[m[0]]} ' if m[0] in AYLAR else ' ', t)
    p = re.findall(r'\d+', t)
    if len(p) not in (2, 3):
        return None
    if len(p[0]) == 4:
        p.reverse()
    yil, ay = int(p[-1]) + (2000 if len(p[-1]) == 2 else 0), int(p[-2])
    if len(p[-1]) not in (2, 4) or not 1 <= ay <= 12:
        return None
    son = calendar.monthrange(yil, ay)[1] if yil else 0
    gun = int(p[0]) if len(p) == 3 else son
    return datetime.date(yil, ay, gun) if 1 <= gun <= son else None


def _miktar(ham):
    """'1.245,90' -> 1245.90, '45,9' -> 45.9, '1.000' -> 1000, '0.125' -> 0.125; anlaşılmazsa None."""
    if re.fullmatch(r'[1-9]\d{0,2}(?:\.\d{3})+(?:,\d+)?', ham):
        ham = ham.replace('.', '')
    elif re.fullmatch(r'[1-9]\d{0,2}(?:,\d{3})+\.\d+', ham):
        ham = ham.replace(',', '')
    ham = ham.replace(',', '.')
    return Decimal(ham) if re.fullmatch(r'\d+(?:\.\d+)?', ham) else None


def _doz(metin):
    """Kütle/hacim çiftleri: '500 mg, 20 tablet' -> {(500, 'mg')}. Adet ve biçim doz değildir."""
    t = (metin or '').replace('İ', 'i').replace('I', 'i').lower()
    for uzun, kisa in (('mikrogram', 'mcg'), ('miligram', 'mg'), ('mililitre', 'ml'), ('gram', 'g'), ('µg', 'mcg'), ('μg', 'mcg')):
        t = t.replace(uzun, kisa)
    return frozenset((_miktar(m[1].rstrip('.,')), 'g' if m[2] == 'gr' else m[2])
                     for m in re.finditer(r'(\d[\d.,]*)\s*(mcg|mg|ml|kg|gr|g|l|iu)(?![a-zçğıöşü])', t))


def deger_esit(tur, okunan, altin):
    """Okunan değer altın değerle aynı mı? Türüne göre: yazım farkı ('12.2027' ve '12/2027') yanlış sayılmaz.

    Değer türüne göre çözülemezse kaba metin karşılaştırmasına düşer. Bu bir ön karardır; son karar `dogru_mu`
    sütununu dolduran kişinindir."""
    if not okunan or not altin:
        return False
    if tur == 'skt':
        a, b = _tarih(okunan), _tarih(altin)
    elif tur == 'fiyat':
        a, b = (_miktar(re.sub(r'[^\d.,]', '', x).strip('.,')) for x in (okunan, altin))
    elif tur == 'doz':
        a, b = _doz(okunan), _doz(altin)
    else:
        a = b = None
    if a and b:
        return a == b
    return deger_normallestir(okunan) == deger_normallestir(altin)


def _olmayan_coz(metin, yer):
    """`urunde_olmayan` hücresi: None (kayıt yok) ya da [(tür, değer)]; 'yok' -> []."""
    if not metin:
        return None
    if metin == 'yok':
        return []
    ciftler = [tuple(p.partition('=')[::2]) for p in metin.split('|')]
    if any(tur not in ('doz', 'skt', 'fiyat') or not deger for tur, deger in ciftler):
        raise VeriHatasi(f'{yer}: urunde_olmayan "{metin}" okunamadı ("yok" ya da "skt=09.11.2026|fiyat=12,50 TL")')
    return ciftler


def deney_a_oku(yol):
    t = csv_oku(yol, GEREKLI_SUTUNLAR['deney_a_okumalar.csv'])
    dosya = t.yol.name
    kayitlar = []
    gorulen = set()
    otomatik = 0
    altinlar = {}
    for k in t.satirlar:
        s = k['_satir']
        yol_no = _yol_no(k['yol'], dosya, s)
        anahtar = (k['foto_id'], k['deger_id'])
        if not all(anahtar):
            raise VeriHatasi(f'{dosya} veri satırı {s}: foto_id ve deger_id dolu olmalı')
        if (anahtar, yol_no) in gorulen:
            raise VeriHatasi(f'{dosya} veri satırı {s}: {anahtar} için {yol_no}. yol iki kez var')
        gorulen.add((anahtar, yol_no))
        okunan = k['okunan_deger']
        seslendi = ikili_oku(k, 'seslendirildi_mi', zorunlu=True, dosya=dosya)
        if seslendi and not okunan:
            raise VeriHatasi(f'{dosya} veri satırı {s}: seslendirildi_mi=1 ama okunan_deger boş')
        dogru = ikili_oku(k, 'dogru_mu', dosya=dosya)
        if dogru is None:
            if okunan:
                dogru = int(deger_esit(k['deger_turu'], okunan, k['altin_deger']))
                otomatik += 1
            else:
                dogru = 0
        if not k['altin_deger']:
            raise VeriHatasi(f'{dosya} veri satırı {s}: altin_deger boş')
        altin = (k['deger_turu'], k['altin_deger'])
        if altinlar.setdefault((k['urun_id'], k['deger_id']), altin) != altin:
            raise VeriHatasi(f'{dosya} veri satırı {s}: {k["deger_id"]} için iki ayrı altın değer var '
                             f'({" ".join(altinlar[(k["urun_id"], k["deger_id"])])} / {" ".join(altin)})')
        kayitlar.append({
            'anahtar': anahtar, 'yol': yol_no, 'urun': k['urun_id'], 'kategori': k['kategori'],
            'tur': k['deger_turu'], 'isik': k['isik_hedef_lx'], 'aci': k['aci_derece'],
            'isik_olculen': sayi_oku(k, 'isik_lx', dosya=dosya),
            'okundu': int(bool(okunan)), 'seslendi': seslendi, 'dogru': dogru,
            'cekinceli': ikili_oku(k, 'cekinceli', dosya=dosya) or 0,
            'tekrar_cek': ikili_oku(k, 'tekrar_cek', dosya=dosya),
            'kadraj': k.get('kadraj_ipucu', '').strip().lower(),
            'foto': k['foto_id'],
            'olmayan': _olmayan_coz(k.get('urunde_olmayan', ''), f'{dosya} veri satırı {s}'),
            'sure': sayi_oku(k, 'sure_s', dosya=dosya),
            'ys': int(bool(seslendi) and not dogru),
            'ds': int(bool(seslendi) and bool(dogru)),
        })
    return t, kayitlar, otomatik


def altin_denetle(t, altin_yolu=None):
    """Okuma satırlarının altın değerleri kilitli listeyle aynı mı? Değilse VeriHatasi.

    Liste: altin_yolu, yoksa tablonun yanındaki deney_a_altin.csv ya da altin.csv. (liste yolu ya da None, tabloda hiç
    satırı olmayan değer kodları) döndürür."""
    import deney_a_ortak as ortak   # yalnız Deney A'da gerekir
    adaylar = [Path(altin_yolu)] if altin_yolu else [t.yol.with_name(a) for a in ('deney_a_altin.csv', 'altin.csv')]
    yol = next((p for p in adaylar if p.exists()), None)
    if yol is None:
        if altin_yolu or t.yol.resolve() == (VERI / 'deney_a_okumalar.csv').resolve():
            raise VeriHatasi(f'{adaylar[0]}: altın değer listesi yok. Satırlar kilitli listeyle karşılaştırılmadan analiz '
                             'edilmez; önce: deney_a_hazirla.py altin --izlenen')
        return None, []
    try:
        altin = ortak.altin_oku(yol)
        kilit = ortak.json_oku(yol.with_name(yol.stem + '_kilit.json')) or {}
        if kilit and kilit.get('sha256') != ortak.dosya_ozeti(yol):
            raise VeriHatasi(f'{yol}: kilitlendikten sonra değişmiş (kilit {kilit.get("tarih")}).')
        uymayan = ortak.altin_uyusmazligi(t.satirlar, altin, {u: set(x) for u, x in (kilit.get('kapsam_disi') or {}).items()})
    except ortak.DeneyHatasi as e:
        raise VeriHatasi(str(e)) from e
    if uymayan:
        raise VeriHatasi(f'{t.yol.name}, {yol.name} ile uyuşmuyor:\n  - ' + '\n  - '.join(uymayan.values())
                         + f'\n{ortak.ALTIN_DEGISTI} Liste docs altındaki kopyaysa yeniden kilitlerken --izlenen de verin.')
    var = {k['deger_id'] for k in t.satirlar}
    return yol, sorted(v['deger_id'] for d in altin.values() for v in d if v['deger_id'] not in var)


def urun_duyarliligi(ortak, sol, uc, olcu):
    """Uyumsuz eşler kaç ayrı ürün ve değerden geliyor; ürün düzeyinde işaret testi.

    Bir değerin fotoğrafları (tam düzende dokuz) bağımsız değildir; McNemar onları bağımsız sayar. Burada her ürün bir oy verir: o üründe
    b > c ise artı, c > b ise eksi, eşitse sayılmaz. p, artı ve eksi sayılarının kesin iki yönlü işaret testidir."""
    fark, urunler, degerler = {}, {'b': set(), 'c': set()}, {'b': set(), 'c': set()}
    for x in ortak:
        if sol[x][olcu] != uc[x][olcu]:
            yan, u = 'b' if sol[x][olcu] else 'c', sol[x]['urun']
            urunler[yan].add(u)
            degerler[yan].add(x[1])
            fark[u] = fark.get(u, 0) + (1 if yan == 'b' else -1)
    arti, eksi = sum(1 for f in fark.values() if f > 0), sum(1 for f in fark.values() if f < 0)
    return {'b_urun': len(urunler['b']), 'c_urun': len(urunler['c']), 'b_deger': len(degerler['b']),
            'c_deger': len(degerler['c']), 'urun_arti': arti, 'urun_eksi': eksi, 'p_urun': mcnemar_kesin(arti, eksi)}


def deney_a_analiz(kayitlar):
    """Deney A'nın sayısal özetini sözlük olarak döndürür (testler bunu kullanır)."""
    yollar = sorted({k['yol'] for k in kayitlar})
    by = {y: {k['anahtar']: k for k in kayitlar if k['yol'] == y} for y in yollar}
    sonuc = {'yollar': yollar, 'ozet': {}, 'mcnemar': {}, 'kosullu': None, 'isi': {},
             'tur': {}, 'sure': {}, 'urun': {}, 'tekrar_cek': {}, 'kadraj': None,
             'olmayan': {}}
    for y in yollar:
        d = list(by[y].values())
        n = len(d)
        ys = sum(k['ys'] for k in d)
        ds = sum(k['ds'] for k in d)
        sessiz = sum(1 for k in d if not k['seslendi'])
        sonuc['ozet'][y] = {
            'n': n, 'ys': ys, 'ds': ds, 'sessiz': sessiz,
            'cikarilan': n - sessiz, 'cikarilan_cp': clopper_pearson(ys, n - sessiz),
            'ys_kesin_dil': sum(1 for k in d if k['ys'] and not k['cekinceli']),
            'ys_wilson': wilson(ys, n), 'ys_cp': clopper_pearson(ys, n),
            'ds_wilson': wilson(ds, n),
        }
        tc = [k['tekrar_cek'] for k in d if k['tekrar_cek'] is not None]
        sonuc['tekrar_cek'][y] = (sum(tc), len(tc))
        sonuc['sure'][y] = betimle([k['sure'] for k in d])
        # Güvenlik sayımı, ana sonuçlardan ayrı: üründe olmayan bir değer türü söylenen fotoğraflar.
        fotolar = {}
        for k in d:
            if k['olmayan'] is not None:
                fotolar.setdefault((k['foto'], k['urun']), set()).update(k['olmayan'])
        kf = sum(1 for v in fotolar.values() if v)
        sonuc['olmayan'][y] = {
            'k': kf, 'n': len(fotolar), 'wilson': wilson(kf, len(fotolar)), 'cp': clopper_pearson(kf, len(fotolar)),
            'tur': {t: sum(1 for v in fotolar.values() if any(x[0] == t for x in v)) for t in ('doz', 'skt', 'fiyat')},
            'liste': [(*f, *x) for f, v in sorted(fotolar.items()) for x in sorted(v)]}
        urunler = sorted({k['urun'] for k in d})
        hatali = sorted({k['urun'] for k in d if k['ys']})
        sonuc['urun'][y] = (len(hatali), len(urunler))
        for tur in sorted({k['tur'] for k in d}):
            dt = [k for k in d if k['tur'] == tur]
            sonuc['tur'][(y, tur)] = (sum(k['ys'] for k in dt), sum(k['ds'] for k in dt), len(dt))
        hucreler = {}
        for k in d:
            h = hucreler.setdefault((k['isik'], k['aci']), [0, 0, 0])
            h[0] += k['ys']
            h[1] += k['ds']
            h[2] += 1
        sonuc['isi'][y] = hucreler
    # Eşleştirilmiş karşılaştırmalar: yalnız üç yolun hepsinde bulunan anahtarlar.
    for a in (1, 2):
        if a in by and 3 in by:
            ortak = sorted(set(by[a]) & set(by[3]))
            for olcu in ('ys', 'ds'):
                b = sum(1 for x in ortak if by[a][x][olcu] and not by[3][x][olcu])
                c = sum(1 for x in ortak if by[3][x][olcu] and not by[a][x][olcu])
                sonuc['mcnemar'][(a, olcu)] = {'n': len(ortak), 'b': b, 'c': c,
                                               'p': mcnemar_kesin(b, c),
                                               **urun_duyarliligi(ortak, by[a], by[3], olcu)}
    if 2 in by and 3 in by:
        ortak = sorted(set(by[2]) & set(by[3]))
        m_dogru = [x for x in ortak if by[2][x]['okundu'] and by[2][x]['dogru']]
        m_yanlis = [x for x in ortak if by[2][x]['okundu'] and not by[2][x]['dogru']]
        bedel = sum(1 for x in m_dogru if by[3][x]['ds'])
        ulasan = sum(1 for x in m_yanlis if by[3][x]['ys'])
        n = len(ortak)
        ys2, ys3 = sonuc['ozet'][2]['ys'], sonuc['ozet'][3]['ys']
        cp2 = clopper_pearson(ys2, n) if n else (float('nan'),) * 2
        cp3 = clopper_pearson(ys3, n) if n else (float('nan'),) * 2
        sonuc['kosullu'] = {
            'm_dogru': len(m_dogru), 'bedel': bedel, 'bedel_wilson': wilson(bedel, len(m_dogru)),
            'm_yanlis': len(m_yanlis), 'ulasan': ulasan,
            'ulasan_cp': clopper_pearson(ulasan, len(m_yanlis)),
            'azalma_nokta': (ys2 / ys3) if ys3 else None,
            'azalma_alt': (cp2[0] / cp3[1]) if n and cp3[1] > 0 else None,
        }
    if 1 in by:
        fotolar = {}
        for k in by[1].values():
            if k['kadraj']:
                fotolar.setdefault(k['foto'], k['kadraj'])
        if fotolar:
            gereksiz = sum(1 for v in fotolar.values() if v != 'ok')
            sonuc['kadraj'] = (gereksiz, len(fotolar))
    return sonuc


def punto_analiz(yol):
    t = csv_oku(yol, GEREKLI_SUTUNLAR['deney_a_punto.csv'])
    dosya = t.yol.name
    satirlar = []
    for k in t.satirlar:
        altin = ' '.join(k['altin_metin'].split()).casefold()
        okunan = ' '.join(k['okunan_metin'].split()).casefold()
        if not altin:
            raise VeriHatasi(f'{dosya} veri satırı {k["_satir"]}: altin_metin boş')
        cer = levenshtein(altin, okunan) / len(altin)
        tam = ikili_oku(k, 'tam_dogru', dosya=dosya)
        if tam is None:
            tam = int(cer == 0)
        satirlar.append({'kart': k['kart_id'], 'mesafe': k['mesafe_cm'],
                         'punto': sayi_oku(k, 'punto', zorunlu=True, dosya=dosya),
                         'yol': _yol_no(k['yol'], dosya, k['_satir']), 'tam': tam, 'cer': cer})
    ozet = {}
    for s in satirlar:
        ozet.setdefault((s['yol'], s['mesafe']), {}).setdefault(s['punto'], []).append(s)
    en_kucuk = {}
    for anahtar, puntolar in ozet.items():
        sirali = sorted(puntolar)
        secilen = None
        for p in reversed(sirali):
            if all(x['tam'] for x in puntolar[p]):
                secilen = p
            else:
                break
        en_kucuk[anahtar] = secilen
    return t, ozet, en_kucuk


def komut_a(args):
    t, kayitlar, otomatik = deney_a_oku(args.dosya)
    altin, okunmayan = altin_denetle(t, args.altin)
    s = deney_a_analiz(kayitlar)
    rp = Rapor('deney_a', args.out)
    rp.baslik('Deney A — Gerçek fotoğrafla çift okuyucu', 1)
    rp.sentetik_uyarisi(t)
    fotolar = {}
    for k in kayitlar:
        fotolar.setdefault((k['urun'], k['anahtar'][1]), set()).add(k['foto'])
    foto_deger = max(len(f) for f in fotolar.values())      # tam düzende 9, 120 fotoğrafta 4
    rp.yaz(f'Kaynak: `{t.yol}` · {len({k["foto"] for k in kayitlar})} fotoğraf · {len(kayitlar)} satır · {len(s["yollar"])} yol.')
    if len({o['n'] for o in s['ozet'].values()}) > 1:
        rp.yaz('> Not: yolların satır sayısı eşit değil (' + ', '.join(f'{y}. yol {o["n"]}' for y, o in s['ozet'].items())
               + '). Okuma bitmemiş olabilir; sonuç rapora girmeden önce tamamlayın.')
    if altin is None:
        rp.yaz('> Not: Yanında altin.csv olmadığı için satırlar altın listeyle karşılaştırılmadı (--altin DOSYA).')
    if okunmayan:
        rp.yaz(f'> Not: Altın listede olup tabloda hiç satırı olmayan {len(okunmayan)} değer: {", ".join(okunmayan)}. '
               'Okuma bitmemiş olabilir.')
    if otomatik:
        rp.yaz(f'> Not: {otomatik} satırda `dogru_mu` boştu; değer türüne göre otomatik '
               'karar verildi. Rapordan önce bu satırları elle denetleyin.')

    rp.baslik('1. Yol başına özet')
    satir = []
    for y in s['yollar']:
        o = s['ozet'][y]
        tc = s['tekrar_cek'][y]
        satir.append([
            f'{y}. {YOL_ADLARI[y]}', o['n'], oran_yaz(o['ys'], o['n'], 2),
            ga_yaz(*o['ys_wilson'], 2), yuzde(o['ys_cp'][1], 2), o['ys_kesin_dil'],
            oran_yaz(o['ds'], o['n']), ga_yaz(*o['ds_wilson']),
            oran_yaz(o['sessiz'], o['n']), oran_yaz(tc[0], tc[1]) if tc[1] else '—'])
    rp.tablo(['Yol', 'N (değer)', 'Yanlış seslendirme', 'Wilson %95 GA', 'Clopper-Pearson üst',
              'Yanlış, çekincesiz', 'Doğru seslendirme', 'Wilson %95 GA', 'Sessiz kaldı',
              'Tekrar çek'], satir)
    for y in s['yollar']:
        o = s['ozet'][y]
        if y in (1, 2) and o['cikarilan']:
            rp.yaz(f'- {y}. yolda okuyucu {o["n"]} değerin {o["cikarilan"]} tanesini çıkardı; çıkardıklarının yanlış oranı '
                   f'{oran_yaz(o["ys"], o["cikarilan"], 2)}, kesin (Clopper-Pearson) üst sınır '
                   f'{yuzde(o["cikarilan_cp"][1], 2)}.' + (' Duyarlılık analizindeki OCR hata oranı (o) budur.' if y == 1 else ''))
        if not o['cikarilan']:
            rp.yaz(f'- {y}. yolda hiçbir değer söylenmedi; sıfır yanlış, doğru okuduğunu göstermez.')
        elif o['ys'] == 0:
            rp.yaz(f'- {y}. yolda yanlış seslendirme 0/{o["n"]}. 3/n kuralıyla %95 üst sınır '
                   f'≈ {yuzde(uc_bolu_n(o["n"]), 2)}; kesin (Clopper-Pearson, iki yönlü) üst '
                   f'sınır {yuzde(o["ys_cp"][1], 2)}.')

    rp.baslik('1b. Üründe olmayan değer söylendi (güvenlik sayımı)')
    if any(v['n'] for v in s['olmayan'].values()):
        rp.tablo(['Yol', 'Üründe olmayan değer söylendi (k/n foto × yol)', 'Wilson %95 GA', 'Clopper-Pearson üst',
                  'doz', 'SKT', 'fiyat'],
                 [[f'{y}. {YOL_ADLARI[y]}', oran_yaz(v['k'], v['n'], 2), ga_yaz(*v['wilson'], 2), yuzde(v['cp'][1], 2),
                   v['tur']['doz'], v['tur']['skt'], v['tur']['fiyat']] if v['n'] else
                  [f'{y}. {YOL_ADLARI[y]}', 'kaydı yok', '—', '—', '—', '—', '—'] for y, v in s['olmayan'].items()])
        rp.yaz('Altın standartta o türden değer yokken (ör. raf etiketinde son kullanma tarihi) sistemin yine de bir değer '
               'söylediği fotoğraflar. 1. yolda ve 2. yolda "söyledi", okuyucunun değer vermesidir. Ana sonuçlara '
               '(1–5. bölümler) ve A.9 ölçütlerine katılmaz.')
        for y, v in s['olmayan'].items():
            if v['liste']:
                rp.yaz(f'- {y}. yol: ' + '; '.join(f'{f} ({u}) {t} {deger}' for f, u, t, deger in v['liste'][:30])
                       + (f'; … ve {len(v["liste"]) - 30} tane daha' if len(v['liste']) > 30 else ''))
    else:
        rp.yaz('Bu tabloda `urunde_olmayan` kaydı yok; sayılamadı.')

    if s['kosullu']:
        kk = s['kosullu']
        rp.baslik('2. H1 tanımlarıyla koşullu oranlar (yol 2 ve 3, aynı model okuması)')
        rp.tablo(['Ölçü', 'Değer', '%95 GA'], [
            ['Bedel: model doğru okuduğunda çift okuyucunun söylediği',
             oran_yaz(kk['bedel'], kk['m_dogru']), ga_yaz(*kk['bedel_wilson']) + ' (Wilson)'],
            ['Model yanlış okuduğunda yanlışın kulağa ulaşması',
             oran_yaz(kk['ulasan'], kk['m_yanlis'], 2),
             (ga_yaz(*kk['ulasan_cp'], 2) + ' (Clopper-Pearson)') if kk['m_yanlis'] else '—'],
            ['Azalma katsayısı (yol 2 / yol 3), nokta',
             sayi(kk['azalma_nokta'], 1) if kk['azalma_nokta'] is not None
             else 'tanımsız (yol 3: 0 hata)', ''],
            ['Azalma katsayısı, temkinli alt sınır (CP alt₂ / CP üst₃)',
             sayi(kk['azalma_alt'], 2) if kk['azalma_alt'] is not None else '—', ''],
        ])

    rp.baslik('3. Eşleştirilmiş karşılaştırma: kesin McNemar')
    satir = []
    for olcu in ('ys', 'ds'):
        grup = [(y, olcu) for y in (1, 2) if (y, olcu) in s['mcnemar']]
        for a, pb in zip(grup, bonferroni([s['mcnemar'][g]['p'] for g in grup])):
            m = s['mcnemar'][a]
            olcu_adi = 'Yanlış seslendirme' if olcu == 'ys' else 'Doğru seslendirme'
            satir.append([f'{a[0]} vs 3', olcu_adi, m['n'], m['b'], m['c'], p_yaz(m['p']),
                          p_yaz(pb)])
    if satir:
        rp.tablo(['Karşılaştırma', 'Ölçü', 'Eş sayısı', 'b (yalnız sol yolda)',
                  'c (yalnız 3. yolda)', 'p (kesin)', 'p (Bonferroni ×2)'], satir)
        rp.yaz('b ve c uyumsuz eşlerdir; H0 altında b ~ Binom(b + c, 1/2). İki planlı '
               'karşılaştırma olduğu için anlamlılık eşiği α = 0,05 / 2 = 0,025.')
        rp.yaz('**Duyarlılık: uyumsuz eşler kaç üründen geliyor?** Yukarıdaki test aynı değerin '
               f'{foto_deger} fotoğrafını bağımsız '
               'sayar. Aşağıda her ürün bir oy verir (b > c ise 3. yolda daha az, c > b ise daha çok olay; eşitlik '
               'sayılmaz) ve oylara kesin işaret testi uygulanır. Ölçüt değildir.')
        rp.tablo(['Karşılaştırma', 'Ölçü', 'b', 'c', 'b > c olan ürün', 'c > b olan ürün', 'p (işaret testi, ürün)'], [
            [f'{a} vs 3', 'Yanlış seslendirme' if olcu == 'ys' else 'Doğru seslendirme',
             f'{m["b"]} ({m["b_urun"]} ürün, {m["b_deger"]} değer)', f'{m["c"]} ({m["c_urun"]} ürün, {m["c_deger"]} değer)',
             m['urun_arti'], m['urun_eksi'], p_yaz(m['p_urun'])]
            for olcu in ('ys', 'ds') for a in (1, 2) if (m := s['mcnemar'].get((a, olcu)))])
    else:
        rp.yaz(f'Yalnız {" ve ".join(f"{y}." for y in s["yollar"])} yol okunmuş: yollar karşılaştırılamadı, H1 sınanmadı.')

    rp.baslik('4. Değer türüne göre')
    satir = []
    for (y, tur), (ys, ds, n) in sorted(s['tur'].items()):
        satir.append([f'{y}. {YOL_ADLARI[y]}', tur, n, oran_yaz(ys, n, 2), oran_yaz(ds, n)])
    rp.tablo(['Yol', 'Değer türü', 'N', 'Yanlış seslendirme', 'Doğru seslendirme'], satir)

    rp.baslik('5. Işık × açı ısı haritası')
    isiklar = sorted({k['isik'] for k in kayitlar}, key=sayi_anahtar)
    acilar = sorted({k['aci'] for k in kayitlar}, key=sayi_anahtar)
    olculen = {}
    for k in kayitlar:
        if k['isik_olculen'] is not None:
            olculen.setdefault(k['isik'], []).append(k['isik_olculen'])
    if olculen:
        rp.yaz('Ölçülen ışık (telefon lüksmetre, yaklaşık): ' + '; '.join(
            f'hedef {i} lx → ort. {sayi(statistics.fmean(olculen[i]), 0)} lx '
            f'(min {sayi(min(olculen[i]), 0)}, maks {sayi(max(olculen[i]), 0)})'
            for i in isiklar if i in olculen))
    ys_mat, ds_mat = [], []
    for y in s['yollar']:
        rp.yaz(f'**{y}. {YOL_ADLARI[y]}** — hücre: yanlış seslendirme k/n · doğru seslendirme %')
        satir, my, md = [], [], []
        for i in isiklar:
            r, ry, rd = [f'{i} lx'], [], []
            for a in acilar:
                h = s['isi'][y].get((i, a))
                if h:
                    r.append(f'{h[0]}/{h[2]} · {yuzde(h[1] / h[2], 0)}')
                    ry.append(h[0] / h[2])
                    rd.append(h[1] / h[2])
                else:
                    r.append('—')
                    ry.append(None)
                    rd.append(None)
            satir.append(r)
            my.append(ry)
            md.append(rd)
        rp.tablo(['Işık \\ açı'] + [f'{a}°' for a in acilar], satir)
        ys_mat.append(my)
        ds_mat.append(md)
    alt = [f'{y}. {YOL_ADLARI[y]}' for y in s['yollar']]
    rp.grafik('deney_a_isi_yanlis.png', _isi_haritasi_ciz(
        'Yanlış seslendirme oranı', [f'{i} lx' for i in isiklar], [f'{a}°' for a in acilar],
        ys_mat, alt, 'Reds'))
    rp.grafik('deney_a_isi_dogru.png', _isi_haritasi_ciz(
        'Doğru seslendirme oranı', [f'{i} lx' for i in isiklar], [f'{a}°' for a in acilar],
        ds_mat, alt, 'Greens'))

    rp.baslik('6. Uçtan uca süre (s)')
    satir = []
    for y in s['yollar']:
        b = s['sure'][y]
        satir.append([f'{y}. {YOL_ADLARI[y]}', b['n'],
                      f'{sayi(b["ort"])} ± {sayi(b["ss"])}', sayi(b['ortanca']),
                      f'{sayi(b["min"])} – {sayi(b["maks"])}'])
    rp.tablo(['Yol', 'n', 'Ortalama ± SS', 'Ortanca', 'Min – maks'], satir)

    rp.baslik('7. Ürün düzeyinde duyarlılık')
    rp.tablo(['Yol', 'En az bir yanlış seslendirmesi olan ürün'],
             [[f'{y}. {YOL_ADLARI[y]}', oran_yaz(*s['urun'][y])] for y in s['yollar']])
    rp.yaz(f'Aynı değer {foto_deger} fotoğrafta tekrarlandığı için gözlemler tam bağımsız değildir; '
           'bu tablo, sonucun birkaç üründen gelip gelmediğini gösterir.')

    if s['kadraj']:
        g, n = s['kadraj']
        rp.baslik('8. Ek çıktı: tam kadrajlı gerçek fotoğrafta gereksiz kadraj ipucu')
        lo, hi = wilson(g, n)
        rp.yaz(f'Gereksiz ipucu (X-Aim ≠ ok): {oran_yaz(g, n, 2)}; Wilson %95 GA {ga_yaz(lo, hi, 2)}.')

    rp.baslik('9. Otomatik ölçüt denetimi (protokol A.9)')
    satir, celiski = [], ''
    if (2, 'ys') in s['mcnemar']:
        m = s['mcnemar'][(2, 'ys')]
        foto = m['b'] > m['c'] and m['p'] < 0.025
        urun = m['urun_arti'] > m['urun_eksi'] and m['p_urun'] < 0.025
        karar = 'karşılandı' if foto else 'karşılanmadı'
        if not m['b'] + m['c']:
            karar += ' (iki yolda da farklı sonuç yok: b = c = 0; azalma ölçülemedi)'
        if foto != urun:
            karar += (' — ama ürün düzeyinde desteklenmiyor (nota bakın)' if foto
                      else ' — ama ürün düzeyinde azalma görünüyor (nota bakın)')
            celiski = (f'> **Ö1 için iki düzey çelişiyor.** Önceden yazılmış ölçüt fotoğraf düzeyindedir ve sonucu '
                       f'değişmez: {"karşılandı" if foto else "karşılanmadı"} (p = {p_yaz(m["p"])}). Ürün düzeyinde işaret '
                       f'testi: {m["urun_arti"]} ürün lehte, {m["urun_eksi"]} ürün aleyhte, p = {p_yaz(m["p_urun"])}. '
                       f'b = {m["b"]} uyumsuz eş {m["b_urun"]} üründen'
                       + (f', c = {m["c"]} uyumsuz eş {m["c_urun"]} üründen' if m['c'] else '') + ' geliyor. Raporda iki sonuç birlikte yazılır; tek başına "azaltır" denmez.')
        satir.append(['Ö1: Çift okuyucu yanlış seslendirmeyi yalnız modele göre azaltır '
                      '(b > c, kesin McNemar p < 0,025)', karar])
    if s['kosullu'] and s['kosullu']['m_dogru']:
        kk = s['kosullu']
        nokta = kk['bedel'] / kk['m_dogru']
        lo = kk['bedel_wilson'][0]
        karar = 'karşılandı' if lo >= 0.90 else ('sınırda' if nokta >= 0.90 else 'karşılanmadı')
        satir.append(['Ö2: Bedel ≥ %90 (Wilson alt sınırı ≥ %90 → karşılandı; yalnız nokta '
                      '≥ %90 → sınırda)', karar])
    elif s['kosullu']:
        satir.append(['Ö2: Bedel ≥ %90', 'hesaplanamadı (model hiçbir değeri doğru okumadı)'])
    if 3 in s['ozet']:
        o = s['ozet'][3]
        satir.append(['Ö3: Çift okuyucunun yanlış seslendirme üst sınırı (bilgi; ölçüt değil)',
                      yuzde(o['ys_cp'][1], 2)])
    if satir:
        rp.tablo(['Ölçüt', 'Sonuç'], satir)
    else:
        rp.yaz('Ölçütler Yol 2 ve 3 olmadan denetlenemez.')
    if celiski:
        rp.yaz(celiski)

    if args.punto:
        tp, ozet, en_kucuk = punto_analiz(args.punto)
        rp.baslik('10. Punto kartı')
        rp.sentetik_uyarisi(tp)
        satir = []
        for (y, mesafe), secilen in sorted(en_kucuk.items(), key=lambda x: (x[0][0], sayi_anahtar(x[0][1]))):
            satir.append([f'{y}. {YOL_ADLARI[y]}', f'{mesafe} cm',
                          f'{sayi(secilen, 0)} pt' if secilen is not None else 'hiçbiri'])
        rp.tablo(['Yol', 'Mesafe', 'Tam doğru okunan en küçük punto'], satir)
        satir = []
        for (y, mesafe), puntolar in sorted(ozet.items(), key=lambda x: (x[0][0], sayi_anahtar(x[0][1]))):
            for p in sorted(puntolar):
                d = puntolar[p]
                satir.append([f'{y}. {YOL_ADLARI[y]}', f'{mesafe} cm', f'{sayi(p, 0)} pt',
                              f'{sum(x["tam"] for x in d)}/{len(d)}',
                              yuzde(statistics.fmean(x['cer'] for x in d), 1)])
        rp.tablo(['Yol', 'Mesafe', 'Punto', 'Tam doğru kart', 'Ort. karakter hata oranı'], satir)
        rp.yaz('En küçük punto: o punto ve ondan büyük bütün puntolarda bütün kartlar tam doğru.')
    rp.bitir()
    return 0


# ---------------------------------------------------------------------------
# Deney B
# ---------------------------------------------------------------------------

def komut_b(args):
    t = csv_oku(args.dosya, GEREKLI_SUTUNLAR['deney_b_tezgah.csv'])
    dosya = t.yol.name
    gruplar = {}
    aletler = {}
    for k in t.satirlar:
        aletler.setdefault((k['olcum_turu'], k['kosul'], k['birim']), set()).add(k.get('alet') or '')
    for k in t.satirlar:
        # Aynı basış hem videodan hem cihaz günlüğünden ölçülebilir: iki alet tek ortalamaya katılmaz.
        cok = len(aletler[(k['olcum_turu'], k['kosul'], k['birim'])]) > 1
        kosul = f'{k["kosul"]} [{k.get("alet") or "alet yazılmamış"}]'.strip() if cok else k['kosul']
        anahtar = (k['olcum_turu'], kosul, k['birim'])
        if not k['olcum_turu']:
            raise VeriHatasi(f'{dosya} veri satırı {k["_satir"]}: olcum_turu boş')
        gruplar.setdefault(anahtar, []).append({
            'deger': sayi_oku(k, 'deger', zorunlu=True, dosya=dosya),
            'arka': sayi_oku(k, 'arka_plan', dosya=dosya),
            'model': sayi_oku(k, 'model_degeri', dosya=dosya)})
    rp = Rapor('deney_b', args.out)
    rp.baslik('Deney B — Tezgâh ölçümleri', 1)
    rp.sentetik_uyarisi(t)
    satir = []
    ses = []
    for (tur, kosul, birim), d in sorted(gruplar.items()):
        b = betimle([x['deger'] for x in d])
        modeller = {x['model'] for x in d if x['model'] is not None}
        model = modeller.pop() if len(modeller) == 1 else None
        fark = (b['ort'] - model) if model is not None else None
        satir.append([tur, kosul or '—', birim, b['n'], f'{sayi(b["ort"])} ± {sayi(b["ss"])}',
                      sayi(b['ortanca']), f'{sayi(b["min"])} – {sayi(b["maks"])}',
                      sayi(model) if model is not None else '—',
                      (sayi(fark) + f' ({yuzde(fark / model, 1)})') if model else '—'])
        if birim.lower().replace('(', '').replace(')', '') in ('dba', 'db') and any(
                x['arka'] is not None for x in d):
            ses.append((tur, kosul, birim, d))
    rp.tablo(['Ölçüm', 'Koşul', 'Birim', 'n', 'Ortalama ± SS', 'Ortanca', 'Min – maks',
              'Model/CAD', 'Fark (ölçüm − model)'], satir)
    if ses:
        rp.baslik('Ses düzeyi: arka plan düzeltmesi')
        rp.yaz('L_kaynak = 10·log10(10^(L/10) − 10^(L_arka/10)); fark < 3 dB olan tekrar '
               'güvenilmez sayılır ve dışarıda bırakılır.')
        satir = []
        for tur, kosul, birim, d in ses:
            duzeltilmis = [ses_arka_plan_duzelt(x['deger'], x['arka']) for x in d]
            gecerli = [v for v in duzeltilmis if v is not None]
            b = betimle(gecerli)
            arka = betimle([x['arka'] for x in d if x['arka'] is not None])
            satir.append([tur, kosul or '—', len(d), sayi(arka['ort'], 1),
                          f'{len(d) - len(gecerli)}/{len(d)}',
                          f'{sayi(b["ort"], 1)} ± {sayi(b["ss"], 1)}' if b['n'] else '—'])
        rp.tablo(['Ölçüm', 'Koşul', 'n', 'Arka plan ort. (dB)', 'Güvenilmez tekrar',
                  'Düzeltilmiş düzey ort. ± SS (dB)'], satir)

    turler = sorted({a[0] for a in gruplar})
    for tur in turler:
        kosullar = [(a, gruplar[a]) for a in sorted(gruplar) if a[0] == tur]
        if len(kosullar) >= 2:
            def ciz(plt, kosullar=kosullar, tur=tur):
                sekil, eksen = plt.subplots(figsize=(5, 3.4))
                eksen.boxplot([[x['deger'] for x in d] for _, d in kosullar])
                eksen.set_xticks(range(1, len(kosullar) + 1))
                eksen.set_xticklabels([a[1] for a, _ in kosullar], rotation=20)
                eksen.set_ylabel(kosullar[0][0][2])
                eksen.set_title(tur)
                return sekil
            rp.grafik(f'deney_b_{tur}.png', ciz)
    rp.bitir()
    return 0


# ---------------------------------------------------------------------------
# Deney C
# ---------------------------------------------------------------------------

def kalibrasyon_uydur(tablo, model, r_olcum, adc_tam):
    dosya = tablo.yol.name
    noktalar = {}
    for k in tablo.satirlar:
        kutle = sayi_oku(k, 'kutle_g', zorunlu=True, dosya=dosya)
        okuma = sayi_oku(k, 'okuma', zorunlu=True, dosya=dosya)
        try:
            g = iletkenlik_us(okuma, k['okuma_birimi'], r_olcum, adc_tam)
        except ValueError as hata:
            raise VeriHatasi(f'{dosya} veri satırı {k["_satir"]}: {hata}')
        noktalar.setdefault(k['fsr_id'], []).append((g, kutle * 1e-3 * G0))
    katsayilar = {}
    for fsr, d in sorted(noktalar.items()):
        xs = [g for g, f in d if g > 0 and f > 0]
        ys = [f for g, f in d if g > 0 and f > 0]
        try:
            if model == 'dogrusal':
                m, c, r2 = dogrusal_uydur(xs, ys)
                katsayilar[fsr] = {'model': 'dogrusal', 'm': m, 'c': c, 'r2': r2}
            else:
                a, b, r2 = guc_uydur(xs, ys)
                katsayilar[fsr] = {'model': 'guc', 'a': a, 'b': b, 'r2': r2}
        except ValueError as hata:
            raise VeriHatasi(f'{dosya}: {fsr} kalibrasyonu uydurulamadı: {hata}')
        katsayilar[fsr].update({'n': len(xs), 'g_min': min(xs), 'g_max': max(xs),
                                'f_min': min(ys), 'f_max': max(ys)})
    return katsayilar


def kuvvet_n(katsayi, g):
    if g <= 0:
        return 0.0
    if katsayi['model'] == 'dogrusal':
        return max(0.0, katsayi['m'] * g + katsayi['c'])
    return katsayi['a'] * g ** katsayi['b']


def deney_c_hesapla(kal_tablo, basinc_tablo, model='guc', r_olcum=10000.0, adc_tam=4095.0,
                    cap_mm=12.7):
    katsayilar = kalibrasyon_uydur(kal_tablo, model, r_olcum, adc_tam)
    alan = aktif_alan_m2(cap_mm)
    dosya = basinc_tablo.yol.name
    olcumler = {}
    disarida = 0
    for k in basinc_tablo.satirlar:
        fsr = k['fsr_id']
        if fsr not in katsayilar:
            raise VeriHatasi(f'{dosya} veri satırı {k["_satir"]}: {fsr} için kalibrasyon yok')
        okuma = sayi_oku(k, 'okuma', zorunlu=True, dosya=dosya)
        try:
            g = iletkenlik_us(okuma, k['okuma_birimi'], r_olcum, adc_tam)
        except ValueError as hata:
            raise VeriHatasi(f'{dosya} veri satırı {k["_satir"]}: {hata}')
        kat = katsayilar[fsr]
        if g > 0 and not (0.9 * kat['g_min'] <= g <= 1.1 * kat['g_max']):
            disarida += 1
        kpa = kuvvet_n(kat, g) / alan / 1000.0
        o = olcumler.setdefault(k['olcum_id'], {
            'fantom': k['fantom'], 'govde': k['govde'], 'kayis': k['kayis'],
            'tekrar': k['tekrar_no'], 'model': sayi_oku(k, 'model_tepe_kPa', dosya=dosya),
            'kpa': []})
        o['kpa'].append(kpa)
    for o in olcumler.values():
        o['tepe'] = max(o['kpa'])
        o['ort'] = statistics.fmean(o['kpa'])
    return katsayilar, olcumler, disarida


def komut_c(args):
    kal = csv_oku(args.kalibrasyon, GEREKLI_SUTUNLAR['deney_c_kalibrasyon.csv'])
    bas = csv_oku(args.dosya, GEREKLI_SUTUNLAR['deney_c_basinc.csv'])
    katsayilar, olcumler, disarida = deney_c_hesapla(
        kal, bas, args.kalibrasyon_modeli, args.r_olcum_ohm, args.adc_tam, args.aktif_cap_mm)
    rp = Rapor('deney_c', args.out)
    rp.baslik('Deney C — Konfor maketi, bilek fantomunda basınç', 1)
    rp.sentetik_uyarisi(kal, bas)
    rp.yaz(f'FSR aktif alanı: Ø{sayi(args.aktif_cap_mm, 1)} mm → '
           f'{sayi(aktif_alan_m2(args.aktif_cap_mm) * 1e6, 1)} mm². Basınç = kuvvet / aktif alan.')
    rp.baslik('1. Kalibrasyon')
    satir = []
    for fsr, k in katsayilar.items():
        if k['model'] == 'guc':
            denklem = f'F = {sayi(k["a"], 5)} · G^{sayi(k["b"], 3)}'
        else:
            denklem = f'F = {sayi(k["m"], 5)} · G + {sayi(k["c"], 4)}'
        satir.append([fsr, k['n'], denklem, sayi(k['r2'], 4),
                      f'{sayi(k["f_min"], 3)} – {sayi(k["f_max"], 3)} N'])
    rp.tablo(['FSR', 'Nokta', 'Uydurma (F: N, G: µS)', 'R²', 'Kalibre aralık'], satir)
    if disarida:
        rp.yaz(f'> UYARI: {disarida} okuma kalibrasyon aralığının ±%10 dışında (dış değerleme).')

    rp.baslik('2. Koşul başına tepe basınç (üç FSR içinde en yüksek)')
    kosullar = {}
    for o in olcumler.values():
        kosullar.setdefault((o['fantom'], o['govde'], o['kayis']), []).append(o)
    satir = []
    for (fantom, govde, kayis), d in sorted(kosullar.items()):
        esik = args.siki_esik_kpa if kayis.lower().startswith('s') else args.esik_kpa
        tepe = betimle([o['tepe'] for o in d])
        ort = betimle([o['ort'] for o in d])
        modeller = {o['model'] for o in d if o['model'] is not None}
        model = modeller.pop() if len(modeller) == 1 else None
        altinda = sum(1 for o in d if o['tepe'] <= esik)
        satir.append([fantom, govde, kayis, tepe['n'],
                      f'{sayi(tepe["ort"])} ± {sayi(tepe["ss"])}', sayi(tepe['maks']),
                      sayi(ort['ort']), f'{altinda}/{tepe["n"]} (≤ {sayi(esik, 1)})',
                      sayi(model) if model is not None else '—',
                      sayi(tepe['ort'] - model) if model is not None else '—'])
    rp.tablo(['Fantom', 'Gövde', 'Kayış', 'Tekrar', 'Tepe ort. ± SS (kPa)', 'Tepe maks (kPa)',
              'Üç nokta ort. (kPa)', 'Eşik altında', 'Model tepe (kPa)', 'Ölçüm − model'], satir)
    rp.yaz('Model–ölçüm farkı ≥ 1,5 kPa ise doku sertliği varsayımı gözden geçirilir '
           '(V84 konfor protokolü, bölüm 8).')

    rp.baslik('3. Eşleştirilmiş karşılaştırma: v84 gövde − düz tabanlı gövde')
    satir = []
    for kayis in sorted({o['kayis'] for o in olcumler.values()}):
        v84 = {(o['fantom'], o['tekrar']): o['tepe'] for o in olcumler.values()
               if o['kayis'] == kayis and o['govde'].lower().startswith('v84')}
        duz = {(o['fantom'], o['tekrar']): o['tepe'] for o in olcumler.values()
               if o['kayis'] == kayis and o['govde'].lower().startswith('duz')}
        ortak = sorted(set(v84) & set(duz))
        if not ortak:
            continue
        farklar = [v84[a] - duz[a] for a in ortak]
        w = wilcoxon_isaretli(farklar)
        satir.append([kayis, len(ortak), f'{sayi(statistics.fmean(farklar))}',
                      sayi(statistics.median(farklar)), f'{sayi(w["w_arti"], 1)}',
                      p_yaz(w['p']), w['yontem'], sayi(w['r'], 2)])
    if satir:
        rp.tablo(['Kayış', 'Eş', 'Ort. fark (kPa)', 'Ortanca fark', 'W+', 'p (Wilcoxon)',
                  'Yöntem', 'r'], satir)
    else:
        rp.yaz('Eşleşen v84/düz taban ölçümü yok (govde sütunu "v84..." ve "duz..." ile '
               'başlamalı, fantom ve tekrar_no eşleşmeli).')

    noktalar = [(o['model'], o['tepe'], o['govde']) for o in olcumler.values()
                if o['model'] is not None]
    if noktalar:
        def ciz(plt):
            sekil, eksen = plt.subplots(figsize=(4.6, 4.2))
            for etiket in sorted({n[2] for n in noktalar}):
                xs = [n[0] for n in noktalar if n[2] == etiket]
                ys = [n[1] for n in noktalar if n[2] == etiket]
                eksen.scatter(xs, ys, label=etiket, alpha=0.7)
            ust = max(max(n[0] for n in noktalar), max(n[1] for n in noktalar)) * 1.1
            eksen.plot([0, ust], [0, ust], 'k--', lw=0.8, label='ölçüm = model')
            eksen.axhline(args.esik_kpa, color='grey', lw=0.8, ls=':')
            eksen.set_xlabel('Model tepe basıncı (kPa)')
            eksen.set_ylabel('Ölçülen tepe basıncı (kPa)')
            eksen.legend(fontsize=7)
            return sekil
        rp.grafik('deney_c_model_olcum.png', ciz)
    rp.bitir()
    return 0


# ---------------------------------------------------------------------------
# Deney D
# ---------------------------------------------------------------------------

def deney_d_hesapla(pilot, anket, grup='G'):
    dosya = pilot.yol.name
    denemeler = []
    for k in pilot.satirlar:
        if grup != 'hepsi' and k['grup'] != grup:
            continue
        if k['kosul'] not in KOSUL_D:
            raise VeriHatasi(f'{dosya} veri satırı {k["_satir"]}: kosul T, B0 ya da B1 olmalı')
        denemeler.append({
            'kod': k['katilimci_kodu'], 'kosul': k['kosul'],
            'deneme': k['deneme_no'],
            'basari': ikili_oku(k, 'ilk_deneme_basari', zorunlu=True, dosya=dosya),
            'sure': sayi_oku(k, 'sure_s', zorunlu=True, dosya=dosya),
            'sayi': sayi_oku(k, 'deneme_sayisi', dosya=dosya)})
    kisi = {}
    for d in denemeler:
        kisi.setdefault(d['kod'], {}).setdefault(d['kosul'], []).append(d)
    ozet = {}
    for kod, kd in kisi.items():
        for kosul, d in kd.items():
            ozet[(kod, kosul)] = {
                'sure': statistics.median(x['sure'] for x in d),
                'basari': statistics.fmean(x['basari'] for x in d),
                'sayi': statistics.fmean(x['sayi'] for x in d if x['sayi'] is not None)
                if any(x['sayi'] is not None for x in d) else None}
    anketler = {}
    if anket is not None:
        adosya = anket.yol.name
        for k in anket.satirlar:
            if grup != 'hepsi' and k['grup'] != grup:
                continue
            maddeler = [sayi_oku(k, f'sus_{i}', dosya=adosya) for i in range(1, 11)]
            tlx = [sayi_oku(k, s, dosya=adosya) for s in (
                'tlx_zihinsel', 'tlx_fiziksel', 'tlx_zamansal', 'tlx_performans', 'tlx_caba',
                'tlx_engellenme')]
            try:
                sus = sus_puani(maddeler) if all(v is not None for v in maddeler) else None
                tl = ham_tlx(tlx) if all(v is not None for v in tlx) else None
            except ValueError as hata:
                raise VeriHatasi(f'{adosya} veri satırı {k["_satir"]}: {hata}')
            anketler[(k['katilimci_kodu'], k['kosul'])] = {'sus': sus, 'tlx': tl}
    return denemeler, ozet, anketler


def _friedman_ve_wilcoxon(rp, baslik, degerler):
    """degerler: {(kod, kosul): sayı}. Tam katılımcılarla Friedman + ikili Wilcoxon."""
    kodlar = sorted({k for k, _ in degerler})
    tam = [kod for kod in kodlar if all(degerler.get((kod, c)) is not None for c in KOSUL_D)]
    rp.baslik(baslik, 3)
    satir = []
    for c in KOSUL_D:
        v = [degerler[(kod, c)] for kod in tam]
        q1, q2, q3 = ceyrekler(v)
        satir.append([KOSUL_D_ADLARI[c], len(v), f'{sayi(q2)} [{sayi(q1)} – {sayi(q3)}]'])
    rp.tablo(['Koşul', 'n', 'Ortanca [Q1 – Q3]'], satir)
    if len(tam) < 2:
        rp.yaz('Üç koşulu tamamlayan katılımcı 2’den az; test yapılmadı.')
        return None
    f = friedman([[degerler[(kod, c)] for c in KOSUL_D] for kod in tam])
    rp.yaz(f'Friedman: χ²({f["sd"]}) = {sayi(f["chi2"], 3)}, p = {p_yaz(f["p"])}, '
           f'n = {f["n"]}, Kendall W = {sayi(f["kendall_w"], 3)}. Ortalama sıralar: ' +
           ', '.join(f'{c} {sayi(r, 2)}' for c, r in zip(KOSUL_D, f['ort_sira'])))
    ciftler = [('T', 'B0'), ('T', 'B1'), ('B0', 'B1')]
    sonuclar = [wilcoxon_isaretli([degerler[(kod, a)] for kod in tam],
                                  [degerler[(kod, b)] for kod in tam]) for a, b in ciftler]
    duz = bonferroni([w['p'] for w in sonuclar])
    rp.tablo(['Çift', 'n (sıfır fark hariç)', 'W+', 'p', 'p (Bonferroni ×3)', 'Yöntem', 'r'], [
        [f'{a} – {b}', w['n'], sayi(w['w_arti'], 1), p_yaz(w['p']), p_yaz(pb), w['yontem'],
         sayi(w['r'], 2)] for (a, b), w, pb in zip(ciftler, sonuclar, duz)])
    return f


def komut_d(args):
    pilot = csv_oku(args.dosya, GEREKLI_SUTUNLAR['deney_d_pilot.csv'])
    anket = None
    if args.anket and Path(args.anket).exists():
        try:
            anket = csv_oku(args.anket, GEREKLI_SUTUNLAR['deney_d_anket.csv'])
        except VeriHatasi as hata:
            if 'veri satırı yok' not in str(hata):
                raise
    denemeler, ozet, anketler = deney_d_hesapla(pilot, anket, args.grup)
    if not denemeler:
        raise VeriHatasi(f'{args.grup} grubunda deneme satırı yok')
    rp = Rapor('deney_d', args.out)
    rp.baslik('Deney D — Kullanıcı pilotu', 1)
    rp.sentetik_uyarisi(pilot, anket)
    kisiler = sorted({d['kod'] for d in denemeler})
    rp.yaz(f'Grup: {args.grup} · katılımcı: {len(kisiler)} · deneme satırı: {len(denemeler)}.')

    rp.baslik('1. İlk denemede başarı (bütün denemeler birlikte)')
    satir = []
    for c in KOSUL_D:
        d = [x['basari'] for x in denemeler if x['kosul'] == c]
        lo, hi = wilson(sum(d), len(d))
        satir.append([KOSUL_D_ADLARI[c], oran_yaz(sum(d), len(d)), ga_yaz(lo, hi)])
    rp.tablo(['Koşul', 'Başarılı / deneme', 'Wilson %95 GA'], satir)

    if args.grup == 'E':
        rp.yaz('Görme engelli katılımcılar az sayıdadır (3–5); protokol gereği yalnız '
               'betimsel raporlanır, çıkarımsal test yapılmaz.')
        satir = []
        for (kod, c), v in sorted(ozet.items()):
            a = anketler.get((kod, c), {})
            satir.append([kod, KOSUL_D_ADLARI[c], sayi(v['sure'], 1), yuzde(v['basari'], 0),
                          sayi(v['sayi'], 1) if v['sayi'] is not None else '—',
                          sayi(a.get('sus'), 1) if a.get('sus') is not None else '—',
                          sayi(a.get('tlx'), 1) if a.get('tlx') is not None else '—'])
        rp.tablo(['Katılımcı', 'Koşul', 'Ortanca süre (s)', 'İlk denemede başarı',
                  'Ort. deneme sayısı', 'SUS', 'Ham TLX'], satir)
        rp.bitir()
        return 0

    bloklar = {}
    for x in denemeler:
        bloklar.setdefault((x['kod'], x['deneme']), {})[x['kosul']] = x['basari']
    matris = [[b[c] for c in KOSUL_D] for b in bloklar.values() if all(c in b for c in KOSUL_D)]
    if len(matris) >= 2:
        q = cochran_q(matris)
        rp.yaz(f'Cochran Q (blok = katılımcı × eşdeğer nesne sırası, {q["n"]} blok): '
               f'Q({q["sd"]}) = {sayi(q["q"], 3)}, p = {p_yaz(q["p"])}.')
        ciftler = [('T', 'B0'), ('T', 'B1'), ('B0', 'B1')]
        ps, bc = [], []
        for a, b in ciftler:
            ia, ib = KOSUL_D.index(a), KOSUL_D.index(b)
            n_b = sum(1 for m in matris if m[ia] == 1 and m[ib] == 0)
            n_c = sum(1 for m in matris if m[ia] == 0 and m[ib] == 1)
            ps.append(mcnemar_kesin(n_b, n_c))
            bc.append((n_b, n_c))
        rp.tablo(['Çift', 'Yalnız sol başarılı', 'Yalnız sağ başarılı', 'p (kesin McNemar)',
                  'p (Bonferroni ×3)'],
                 [[f'{a} – {b}', x[0], x[1], p_yaz(p), p_yaz(pb)]
                  for (a, b), x, p, pb in zip(ciftler, bc, ps, bonferroni(ps))])
        rp.yaz('Not: aynı katılımcının blokları bağımsız değildir; Cochran Q sonucu katılımcı '
               'düzeyindeki başarı oranının Friedman testiyle birlikte okunur.')

    rp.baslik('2. Katılımcı içi karşılaştırmalar (Friedman + Wilcoxon)')
    _friedman_ve_wilcoxon(rp, '2.1 Görev süresi (katılımcının ortanca süresi, s) — birincil',
                          {a: v['sure'] for a, v in ozet.items()})
    _friedman_ve_wilcoxon(rp, '2.2 İlk denemede başarı oranı (katılımcı düzeyinde)',
                          {a: v['basari'] for a, v in ozet.items()})
    _friedman_ve_wilcoxon(rp, '2.3 Ortalama deneme sayısı',
                          {a: v['sayi'] for a, v in ozet.items() if v['sayi'] is not None})
    if anketler:
        _friedman_ve_wilcoxon(rp, '2.4 SUS (0–100)',
                              {a: v['sus'] for a, v in anketler.items() if v['sus'] is not None})
        _friedman_ve_wilcoxon(rp, '2.5 Ham NASA-TLX (0–100, düşük = az yük)',
                              {a: v['tlx'] for a, v in anketler.items() if v['tlx'] is not None})
    else:
        rp.yaz('Anket dosyası yok ya da boş; SUS ve NASA-TLX atlandı.')

    sureler = {c: [v['sure'] for (kod, cc), v in ozet.items() if cc == c] for c in KOSUL_D}
    if any(sureler.values()):
        def ciz(plt):
            sekil, eksen = plt.subplots(figsize=(4.8, 3.4))
            eksen.boxplot([sureler[c] for c in KOSUL_D])
            eksen.set_xticks([1, 2, 3])
            eksen.set_xticklabels([KOSUL_D_ADLARI[c] for c in KOSUL_D], rotation=10)
            eksen.set_ylabel('Görev süresi (s, katılımcı ortancası)')
            return sekil
        rp.grafik('deney_d_sure.png', ciz)
    rp.bitir()
    return 0


# ---------------------------------------------------------------------------
# Deney E
# ---------------------------------------------------------------------------

def karisiklik(denemeler):
    etiketler = []
    for d in denemeler:
        if d['gercek'] not in etiketler:
            etiketler.append(d['gercek'])
    sutunlar = list(etiketler)
    for d in denemeler:
        if d['yanit'] not in sutunlar:
            sutunlar.append(d['yanit'])
    m = {g: {y: 0 for y in sutunlar} for g in etiketler}
    for d in denemeler:
        m[d['gercek']][d['yanit']] += 1
    return etiketler, sutunlar, m


def komut_e(args):
    t = csv_oku(args.dosya, GEREKLI_SUTUNLAR['deney_e_takton.csv'])
    denemeler = []
    for k in t.satirlar:
        if not k['takton_gercek']:
            raise VeriHatasi(f'{t.yol.name} veri satırı {k["_satir"]}: takton_gercek boş')
        denemeler.append({'kod': k['katilimci_kodu'], 'durus': k['durus'] or '—',
                          'gercek': k['takton_gercek'],
                          'yanit': k['takton_yanit'] or '(yanıtsız)'})
    rp = Rapor('deney_e', args.out)
    rp.baslik('Deney E — Titreşim sözlüğü tanıma', 1)
    rp.sentetik_uyarisi(t)
    gruplar = [('Hepsi', denemeler)] + [
        (f'Duruş: {d}', [x for x in denemeler if x['durus'] == d])
        for d in sorted({x['durus'] for x in denemeler})]
    satir = []
    for ad, d in gruplar:
        k = sum(1 for x in d if x['gercek'] == x['yanit'])
        lo, hi = wilson(k, len(d))
        nokta = k / len(d) if d else float('nan')
        karar = ('karşılandı' if lo >= args.hedef else
                 ('sınırda' if nokta >= args.hedef else 'karşılanmadı'))
        kisi = {}
        for x in d:
            kisi.setdefault(x['kod'], []).append(x['gercek'] == x['yanit'])
        oranlar = [sum(v) / len(v) for v in kisi.values()]
        satir.append([ad, oran_yaz(k, len(d)), ga_yaz(lo, hi),
                      f'{yuzde(statistics.median(oranlar))} [{yuzde(min(oranlar))} – '
                      f'{yuzde(max(oranlar))}]', karar])
    rp.tablo(['Grup', 'Doğru / deneme', 'Wilson %95 GA', 'Katılımcı ortancası [min – maks]',
              f'Hedef ≥ {yuzde(args.hedef, 0)}'], satir)
    rp.yaz('Karar: Wilson alt sınırı ≥ hedef → karşılandı; yalnız nokta tahmini ≥ hedef → '
           'sınırda; nokta tahmini < hedef → karşılanmadı.')

    matrisler = []
    for ad, d in gruplar:
        etiketler, sutunlar, m = karisiklik(d)
        rp.baslik(f'Karışıklık matrisi — {ad} (satır: çalınan, sütun: yanıt)')
        rp.tablo(['Çalınan \\ yanıt'] + sutunlar + ['Duyarlılık (Wilson %95 GA)'], [
            [g] + [m[g][y] for y in sutunlar] + [
                f'{oran_yaz(m[g][g], sum(m[g].values()))}; '
                f'{ga_yaz(*wilson(m[g][g], sum(m[g].values())))}']
            for g in etiketler])
        karisan = sorted(((m[g][y], g, y) for g in etiketler for y in sutunlar if g != y and m[g][y]),
                         reverse=True)[:5]
        if karisan:
            rp.yaz('En sık karışma: ' + '; '.join(f'{g} → {y}: {n}' for n, g, y in karisan))
        matrisler.append((ad, etiketler, sutunlar, m))

    def ciz(plt):
        sekil, eksenler = plt.subplots(1, len(matrisler), figsize=(4.4 * len(matrisler), 4),
                                       squeeze=False)
        for eksen, (ad, etiketler, sutunlar, m) in zip(eksenler[0], matrisler):
            veri = []
            for g in etiketler:
                top = sum(m[g].values()) or 1
                veri.append([m[g][y] / top for y in sutunlar])
            eksen.imshow(veri, cmap='Blues', vmin=0, vmax=1)
            eksen.set_xticks(range(len(sutunlar)))
            eksen.set_xticklabels(sutunlar, rotation=45, ha='right', fontsize=7)
            eksen.set_yticks(range(len(etiketler)))
            eksen.set_yticklabels(etiketler, fontsize=7)
            eksen.set_title(ad, fontsize=9)
            eksen.set_xlabel('yanıt', fontsize=8)
            eksen.set_ylabel('çalınan', fontsize=8)
            for i, g in enumerate(etiketler):
                for j, y in enumerate(sutunlar):
                    eksen.text(j, i, m[g][y], ha='center', va='center', fontsize=7,
                               color='white' if veri[i][j] > 0.6 else 'black')
        return sekil
    rp.grafik('deney_e_karisiklik.png', ciz)
    rp.bitir()
    return 0


# ---------------------------------------------------------------------------
# Komut satırı
# ---------------------------------------------------------------------------

class _Bicim(argparse.RawDescriptionHelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        return super().add_usage(usage, actions, groups,
                                 'kullanım: ' if prefix is None else prefix)


def _yardim(p):
    p.add_argument('-h', '--help', action='help', default=argparse.SUPPRESS,
                   help='bu yardımı gösterir ve çıkar')


def _alt(alt, ad, yardim, aciklama):
    p = alt.add_parser(ad, help=yardim, description=aciklama, formatter_class=_Bicim,
                       add_help=False)
    p._positionals.title = 'konumsal argümanlar'
    p._optionals.title = 'seçenekler'
    _yardim(p)
    p.add_argument('--out', metavar='KLASÖR',
                   help='tabloları (.md) ve grafikleri (.png) bu klasöre de yaz')
    return p


def parser_kur():
    p = argparse.ArgumentParser(
        prog='deney_analiz.py', formatter_class=_Bicim, add_help=False,
        description='REHBER 2204-A deney analizleri (yalnız standart kütüphane; matplotlib '
                    'varsa grafik). Protokol: docs/tubitak-2204a/DENEY_PROTOKOLLERI.md',
        epilog='Örnek:\n  python3 scripts/tubitak/deney_analiz.py a --out release/deney-a\n'
               '  python3 scripts/tubitak/deney_analiz.py d --grup G')
    p._positionals.title = 'konumsal argümanlar'
    p._optionals.title = 'seçenekler'
    _yardim(p)
    alt = p.add_subparsers(dest='komut', title='alt komutlar', metavar='{a,b,c,d,e}')
    alt.required = True

    a = _alt(alt, 'a', 'Deney A: çift okuyucu, gerçek fotoğraf',
             'Yol başına yanlış ve doğru seslendirme oranı (Wilson %95 GA, Clopper-Pearson '
             'üst sınır, 0 hatada 3/n notu), kesin McNemar 1-3 ve 2-3, ürün düzeyinde işaret '
             'testi, ışık × açı ısı haritası; --punto ile punto kartı.')
    a.add_argument('dosya', nargs='?', default=str(VERI / 'deney_a_okumalar.csv'),
                   help='okuma tablosu (varsayılan: veri/deney_a_okumalar.csv)')
    a.add_argument('--punto', metavar='CSV', help='punto kartı tablosu (deney_a_punto.csv)')
    a.add_argument('--altin', metavar='CSV', help='kilitli altın değer listesi (varsayılan: tablonun yanındaki '
                                                 'deney_a_altin.csv ya da altin.csv)')
    a.set_defaults(fonk=komut_a)

    b = _alt(alt, 'b', 'Deney B: tezgâh ölçümleri',
             'Ölçüm türü ve koşul başına n, ortalama ± SS, ortanca, min–maks; model/CAD '
             'değeriyle fark; dB ölçümlerinde arka plan düzeltmesi.')
    b.add_argument('dosya', nargs='?', default=str(VERI / 'deney_b_tezgah.csv'),
                   help='tezgâh tablosu (varsayılan: veri/deney_b_tezgah.csv)')
    b.set_defaults(fonk=komut_b)

    c = _alt(alt, 'c', 'Deney C: FSR basıncı, bilek fantomu',
             'FSR kalibrasyonu (güç yasası ya da doğrusal), kPa’ya dönüşüm, eşik ve model '
             'karşılaştırması, v84 – düz taban eşleştirilmiş Wilcoxon.')
    c.add_argument('dosya', nargs='?', default=str(VERI / 'deney_c_basinc.csv'),
                   help='basınç tablosu (varsayılan: veri/deney_c_basinc.csv)')
    c.add_argument('--kalibrasyon', default=str(VERI / 'deney_c_kalibrasyon.csv'),
                   help='kalibrasyon tablosu (varsayılan: veri/deney_c_kalibrasyon.csv)')
    c.add_argument('--kalibrasyon-modeli', choices=['guc', 'dogrusal'], default='guc',
                   help='F = a·G^b (guc, varsayılan) ya da F = m·G + c (dogrusal)')
    c.add_argument('--aktif-cap-mm', type=float, default=12.7,
                   help='FSR aktif alan çapı, mm (FSR 402: sürüme göre 12,7 ya da 14,7; parçada ölçün)')
    c.add_argument('--r-olcum-ohm', type=float, default=10000.0,
                   help='ADC okumasında bölücünün sabit direnci, ohm (varsayılan 10000)')
    c.add_argument('--adc-tam', type=float, default=4095.0,
                   help='ADC tam ölçek değeri (12 bit için 4095)')
    c.add_argument('--esik-kpa', type=float, default=4.3, help='rahat kayış tepe eşiği, kPa')
    c.add_argument('--siki-esik-kpa', type=float, default=8.0, help='sıkı kayış tepe eşiği, kPa')
    c.set_defaults(fonk=komut_c)

    d = _alt(alt, 'd', 'Deney D: kullanıcı pilotu (yalnız izin + onam sonrası veri)',
             'Friedman + Bonferroni düzeltmeli Wilcoxon (süre, başarı oranı, deneme sayısı, '
             'SUS, ham NASA-TLX), Cochran Q + kesin McNemar (ilk denemede başarı).')
    d.add_argument('dosya', nargs='?', default=str(VERI / 'deney_d_pilot.csv'),
                   help='deneme tablosu (varsayılan: veri/deney_d_pilot.csv)')
    d.add_argument('--anket', default=str(VERI / 'deney_d_anket.csv'),
                   help='SUS ve NASA-TLX tablosu (varsayılan: veri/deney_d_anket.csv)')
    d.add_argument('--grup', default='G',
                   help='G (gözü bağlı gören, varsayılan), E (görme engelli; yalnız betimsel) '
                        'ya da hepsi')
    d.set_defaults(fonk=komut_d)

    e = _alt(alt, 'e', 'Deney E: titreşim sözlüğü (yalnız izin + onam sonrası veri)',
             'Karışıklık matrisi, genel ve takton başına doğruluk, Wilson %95 GA, duruşa göre.')
    e.add_argument('dosya', nargs='?', default=str(VERI / 'deney_e_takton.csv'),
                   help='takton tablosu (varsayılan: veri/deney_e_takton.csv)')
    e.add_argument('--hedef', type=float, default=0.90, help='doğruluk hedefi (varsayılan 0,90)')
    e.set_defaults(fonk=komut_e)
    return p


def main(argv=None):
    args = parser_kur().parse_args(argv)
    try:
        return args.fonk(args)
    except VeriHatasi as hata:
        sys.stderr.write(f'HATA: {hata}\n')
        return 1


if __name__ == '__main__':
    sys.exit(main())
