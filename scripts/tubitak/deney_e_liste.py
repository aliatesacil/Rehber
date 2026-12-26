#!/usr/bin/env python3
"""Deney E deneme listesi: önceden üretilmiş, dengelenmiş takton sırası (DENEY_PROTOKOLLERI.md §E).

Protokolün istediği liste:
- her katılımcı iki blok yapar (oturarak / yürürken); katılımcıların yarısı oturarak başlar,
- her blokta her desen tam `--tekrar` kez çalınır (varsayılan 10),
- blok içinde sıra rastgeledir ve aynı desen arka arkaya en çok 2 kez gelir,
- eğitimdeki 10 denemelik geri bildirimli alıştırma ayrı listelenir ve veriye girmez.

Çıktı:
- `--out` CSV: `veri/deney_e_takton.csv` ile aynı sütunlar; `takton_yanit`, `tepki_s`, `tarih`, `kim`,
  `not` BOŞ. Deneyci yanıtları kâğıda yazar, aynı gün bu satırlara geçirir (veri/README.md).
- `--form` Markdown: her katılımcı kodu için yazdırılabilir deneyci formu.

Kişisel veri yoktur: kodlar katılım sırasına göre verilecek boş yuvalardır (`G-01`, `E-01`); kod ↔ kişi
listesi yalnız kâğıtta tutulur. Varsayılan çıktı yeri `release/deney-e/` (git dışı); dosya
`veri/deney_e_takton.csv`'nin üzerine yazılmaz. İzin ve onam olmadan deney başlamaz (protokol §E).

Örnek:
  python3 scripts/tubitak/deney_e_liste.py --gorenler 8 --engelliler 4 --tohum 2027
"""
import argparse
import csv
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SABLON = ROOT / 'docs/tubitak-2204a/veri/deney_e_takton.csv'
# Çekirdek sınıfın 5 deseni (DENEY_PROTOKOLLERI.md §E.2; firmware/haptics/TactonHaptic.h).
DESENLER = {
    'sol': '. .  (iki kısa, hızlı)',
    'sag': '.  —  (kısa, ara, uzun)',
    'dur': '—  (tek uzun)',
    'vardin': '. — .  (kısa-uzun-kısa)',
    'rotadan_cikti': '— . .  (uzun, iki kısa)',
}
# Deseni çalan tuş: RehberPocKasaTest seri komutu ve sayfadaki düğme (firmware/poc/AssemblyCheck.h coreTacton).
TUSLAR = {d: i for i, d in enumerate(DESENLER, start=1)}
DURUSLAR = ('oturarak', 'yururken')
KOD_RE = re.compile(r'^[GE]-\d{2}$')
EN_COK_ARDISIK = 2


def en_uzun_seri(dizi):
    """Aynı öğenin arka arkaya en uzun tekrarı."""
    en, seri = 0, 0
    for i, x in enumerate(dizi):
        seri = seri + 1 if i and x == dizi[i - 1] else 1
        en = max(en, seri)
    return en


def blok_sirasi(rng, desenler, tekrar):
    """Her desen tam `tekrar` kez; aynı desen arka arkaya en çok EN_COK_ARDISIK kez (kurucu + ret)."""
    for _ in range(10000):
        kalan = {d: tekrar for d in desenler}
        dizi = []
        while any(kalan.values()):
            yasak = dizi[-1] if len(dizi) >= EN_COK_ARDISIK and len(set(dizi[-EN_COK_ARDISIK:])) == 1 else None
            adaylar = [d for d, n in kalan.items() if n and d != yasak]
            if not adaylar:
                break  # yalnız yasaklı desen kaldı: baştan
            # Kalan sayıya göre ağırlık: sona tek bir desen yığılmasın.
            secim = rng.choices(adaylar, weights=[kalan[d] for d in adaylar])[0]
            dizi.append(secim)
            kalan[secim] -= 1
        if not any(kalan.values()) and en_uzun_seri(dizi) <= EN_COK_ARDISIK:
            return dizi
    raise RuntimeError('kısıtlara uyan sıra bulunamadı')


def durus_sirasi(rng, kodlar):
    """Kod -> (ilk duruş, ikinci duruş); her grupta (G/E) yarısı oturarak başlar."""
    atama = {}
    for grup in ('G', 'E'):
        grup_kodlari = [k for k in kodlar if k.startswith(grup)]
        baslangic = [DURUSLAR[i % 2] for i in range(len(grup_kodlari))]
        rng.shuffle(baslangic)
        for kod, ilk in zip(grup_kodlari, baslangic):
            atama[kod] = (ilk, DURUSLAR[1 - DURUSLAR.index(ilk)])
    return atama


def alistirma(rng, desenler, n=10):
    """Geri bildirimli alıştırma (veriye girmez): desenler olabildiğince eşit, kısıtlı sıra."""
    tekrar = max(1, -(-n // len(desenler)))
    return blok_sirasi(rng, desenler, tekrar)[:n]


def liste_uret(kodlar, tohum, tekrar=10, desenler=tuple(DESENLER)):
    """[(satır sözlüğü)] ve {kod: alıştırma listesi}. Aynı tohum aynı listeyi verir."""
    for kod in kodlar:
        if not KOD_RE.match(kod):
            raise ValueError(f'katılımcı kodu G-01 / E-01 biçiminde olmalı (isim yazılmaz): {kod!r}')
    if len(set(kodlar)) != len(kodlar):
        raise ValueError('aynı katılımcı kodu iki kez verilmiş')
    if len(desenler) < 2 or len(set(desenler)) != len(desenler):
        raise ValueError('en az iki farklı desen gerekir')
    rng = random.Random(tohum)
    duruslar = durus_sirasi(rng, kodlar)
    satirlar, alistirmalar = [], {}
    for kod in kodlar:
        alistirmalar[kod] = alistirma(rng, desenler)
        for blok_no, durus in enumerate(duruslar[kod], start=1):
            for deneme_no, desen in enumerate(blok_sirasi(rng, desenler, tekrar), start=1):
                satirlar.append({'katilimci_kodu': kod, 'durus': durus, 'blok_sirasi': blok_no,
                                 'deneme_no': deneme_no, 'takton_gercek': desen})
    return satirlar, alistirmalar


def sablon_sutunlari():
    with SABLON.open(encoding='utf-8') as f:
        return next(csv.reader(f))


def csv_yaz(yol, satirlar):
    sutunlar = sablon_sutunlari()
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=sutunlar)
        w.writeheader()
        for s in satirlar:
            w.writerow({k: s.get(k, '') for k in sutunlar})


def form_yaz(yol, satirlar, alistirmalar, tohum, desenler):
    out = [f'# Deney E deneyci formu (tohum {tohum})', '',
           '> İzin belgesi ve imzalı onam olmadan başlamayın. Doğru/yanlış geri bildirimi yalnız alıştırmada verilir.',
           '> Yanıt sütununa katılımcının söylediği desen adı yazılır; yanıt yoksa boş bırakılır.', '',
           '## Desenler', '']
    out += [f'- **{TUSLAR.get(d, "?")}** · `{d}`: {DESENLER.get(d, "")}' for d in desenler]
    for kod, alis in alistirmalar.items():
        out += ['', f'## {kod}', '', '**Eğitim:** her desen adıyla 3 kez. **Alıştırma (veriye girmez):** '
                + ', '.join(alis)]
        for blok in (1, 2):
            bloktaki = [s for s in satirlar if s['katilimci_kodu'] == kod and s['blok_sirasi'] == blok]
            out += ['', f'### Blok {blok}: {bloktaki[0]["durus"]}', '', '| # | Tuş | Çalınan | Yanıt | Tepki (s) |',
                    '|---:|---:|---|---|---|']
            out += [f'| {s["deneme_no"]} | {TUSLAR.get(s["takton_gercek"], "?")} | {s["takton_gercek"]} |  |  |'
                    for s in bloktaki]
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text('\n'.join(out) + '\n', encoding='utf-8')


def kodlar_olustur(gorenler, engelliler, ek):
    kodlar = [f'G-{i:02d}' for i in range(1, gorenler + 1)] + [f'E-{i:02d}' for i in range(1, engelliler + 1)]
    return kodlar + [k for k in ek if k not in kodlar]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--gorenler', type=int, default=0, help='G-01 … G-NN yuva sayısı')
    p.add_argument('--engelliler', type=int, default=0, help='E-01 … E-NN yuva sayısı')
    p.add_argument('--kod', nargs='*', default=[], help='ek katılımcı kodları (G-13, E-05 …)')
    p.add_argument('--tekrar', type=int, default=10, help='blokta desen başına tekrar (protokol: 10)')
    p.add_argument('--desenler', default=','.join(DESENLER),
                   help='virgüllü desen adları (protokol: ön denemede 45 dk aşılırsa 4 desene inilir)')
    p.add_argument('--tohum', type=int, required=True, help='rastgele sıra tohumu (rapora yazılır)')
    p.add_argument('--out', default=str(ROOT / 'release/deney-e/deneme_listesi.csv'))
    p.add_argument('--form', default=str(ROOT / 'release/deney-e/deneyci_formu.md'))
    a = p.parse_args(argv)
    kodlar = kodlar_olustur(a.gorenler, a.engelliler, a.kod)
    if not kodlar:
        p.error('en az bir katılımcı yuvası gerekir (--gorenler / --engelliler / --kod)')
    desenler = tuple(d.strip() for d in a.desenler.split(',') if d.strip())
    out = Path(a.out)
    if out.resolve() == SABLON.resolve():
        p.error('veri/deney_e_takton.csv şablonunun üzerine yazılmaz; liste release/deney-e/ altına gider')
    try:
        satirlar, alistirmalar = liste_uret(kodlar, a.tohum, a.tekrar, desenler)
    except ValueError as e:
        p.error(str(e))
    csv_yaz(out, satirlar)
    form_yaz(Path(a.form), satirlar, alistirmalar, a.tohum, desenler)
    print(f'{len(kodlar)} katılımcı yuvası, {len(satirlar)} deneme -> {out}; form -> {a.form}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
