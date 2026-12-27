#!/usr/bin/env python3
"""Ekibin rapordaki beyanlarını tek dosyadan okur: docs/tubitak-2204a/veri/ekip_beyani.csv.

Dosyada her satır, rapordaki bir "ekip onayı" yer tutucusudur. Ekip yalnız "cevap" sütununu doldurur:
  boş        → hiçbir şey değişmez, yer tutucu raporda sarı kalır
  evet/hayır → "evet_olursa" / "hayir_olursa" sütununda yazan yapılır
  tam cümle  → kapsam "cümle" ise önceki cümlenin, "ek" ise yalnız yer tutucunun yerine yazılır
rapor_docx.py, rapor_denetle.py ve olcumsuz_rapor.py cevapları buradan alır; PROJE_RAPORU.md değişmez.
Bu betik cevap uydurmaz: boş satırı yalnız ekip doldurur.

Kullanım:
  python3 scripts/tubitak/ekip_beyani.py     # hangi cevaplar verildi, hangileri bekliyor
"""
import csv
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAPOR = ROOT / 'docs/tubitak-2204a/PROJE_RAPORU.md'
BEYAN = ROOT / 'docs/tubitak-2204a/veri/ekip_beyani.csv'
SUTUNLAR = ['yer', 'soru', 'cevap', 'evet_olursa', 'hayir_olursa', 'kapsam', 'yer_tutucu']
KALIR, CUMLE_SIL, TUTUCU_SIL, OLMAZ = '(cümle aynen kalır)', '(cümle silinir)', '(yer tutucu silinir)', '(olmaz: '


class BeyanHatasi(Exception):
    pass


def kucuk(s):
    return s.replace('I', 'ı').replace('İ', 'i').lower()


def tablo_oku(yol):
    """Ölçüm CSV'si, başlıkla: Excel'in BOM'u, ';' ayırıcısı ve boş satırları sonucu değiştirmez, '#' notları atlanır."""
    satirlar = [s for s in Path(yol).read_text(encoding='utf-8-sig').splitlines(keepends=True) if not s.startswith('#')]
    ayrac = ';' if satirlar and satirlar[0].count(';') > satirlar[0].count(',') else ','
    return [r for r in csv.reader(satirlar, delimiter=ayrac) if any(h.strip() for h in r)]


def oku(yol=BEYAN):
    """CSV satırları. Excel'in noktalı virgülü, BOM'u ve Windows-1254 kaydı da okunur."""
    ham = Path(yol).read_bytes()
    try:
        metin = ham.decode('utf-8-sig')
    except UnicodeDecodeError:
        metin = ham.decode('cp1254')
    ayrac = ';' if metin.split('\n', 1)[0].count(';') > metin.split('\n', 1)[0].count(',') else ','
    satirlar = list(csv.DictReader(io.StringIO(metin, newline=''), delimiter=ayrac))
    if not satirlar or [s for s in SUTUNLAR if s not in satirlar[0]]:
        raise BeyanHatasi(f'{Path(yol).name}: sütunlar şunlar olmalı: {", ".join(SUTUNLAR)}')
    out = []
    for s in satirlar:
        s = {k: ' '.join((s.get(k) or '').split()) for k in SUTUNLAR}
        if s['kapsam'] not in ('cümle', 'ek'):
            raise BeyanHatasi(f'{Path(yol).name}, "{s["yer"]}": kapsam "cümle" ya da "ek" olmalı')
        out.append(s)
    return out


def kisa_cevap(satir):
    """'evet', 'hayır' ya da None (boş cevap veya tam cümle)."""
    c = kucuk(satir['cevap']).strip(' .!')
    return {'evet': 'evet', 'hayır': 'hayır', 'hayir': 'hayır'}.get(c)


def karar(satir):
    """Dolu cevabın raporda yapacağı iş: (neyin yerine: 'cümle' ya da 'tutucu', yazılacak metin)."""
    c, kisa = satir['cevap'], kisa_cevap(satir)
    yer = 'cümle' if satir['kapsam'] == 'cümle' else 'tutucu'
    if kisa:
        sonuc = satir['evet_olursa' if kisa == 'evet' else 'hayir_olursa']
        if sonuc.startswith(OLMAZ) or not sonuc:
            raise BeyanHatasi(f'"{satir["yer"]}" için "{kisa}" yetmez: {sonuc[len(OLMAZ):].rstrip(")") or "tam cümle yazın"}.')
        if sonuc in (KALIR, TUTUCU_SIL):
            return 'tutucu', ''
        if sonuc == CUMLE_SIL:
            return 'cümle', ''
        return yer, sonuc
    if re.search(r'[⟦⟧|`*]', c) or not re.search(r'[.!?]$', c) or len(c.split()) < 3 \
            or re.match(r'(evet|hayır)\b', kucuk(c)):
        raise BeyanHatasi(f'"{satir["yer"]}": cevap "evet", "hayır" ya da noktayla biten tam bir cümle olmalı '
                          f'(yıldız, dik çizgi ve ⟦⟧ olmadan). Yazılan: "{c[:60]}"')
    return yer, c


def yerine(metin, bas, son, yeni):
    """metin[bas:son] yerine yeni; boş kalırsa çift boşluk bırakmaz."""
    sol, sag = metin[:bas], metin[son:]
    if not yeni:
        sol = sol.rstrip(' ')
        if sol.endswith('\n') or not sol:
            sag = sag.lstrip(' ')
    return sol + yeni + sag


def cumle_basi(metin, i):
    """i'deki yer tutucudan önceki cümlenin başladığı yer (aynı paragrafta)."""
    sol = metin[metin.rfind('\n', 0, i) + 1:i].rstrip()
    govde = sol.rstrip('.!?')
    sinir = max([govde.rfind(k) + len(k) for k in ('. ', '! ', '? ', '⟧ ', ':** ') if k in govde] or [0])
    return metin.rfind('\n', 0, i) + 1 + sinir


def uygula(metin, satirlar):
    """Dolu cevapları rapor metnine işler. Boş cevaplar metni hiç değiştirmez."""
    isler = []
    for s in satirlar:
        if not s['cevap']:
            continue
        tutucu = f'⟦{s["yer_tutucu"]}⟧'
        if metin.count(tutucu) != 1:
            raise BeyanHatasi(f'"{s["yer"]}" cevaplanmış, ama yer tutucusu raporda {metin.count(tutucu)} kez geçiyor. '
                              'Raporu elle değiştirdiyseniz bu satırın cevabını silin.')
        isler.append((metin.index(tutucu), len(tutucu), *karar(s)))
    for i, n, kapsam, yeni in sorted(isler, reverse=True):   # sondan başa: önceki yer tutucular cümle sınırıdır
        metin = yerine(metin, cumle_basi(metin, i) if kapsam == 'cümle' else i, i + n, yeni)
    return metin


def bekleyen(metin, satirlar):
    """Metinde hâlâ duran ekip yer tutucularının satırları."""
    return [s for s in satirlar if f'⟦{s["yer_tutucu"]}⟧' in metin]


def rapor_metni(rapor=RAPOR, beyan=BEYAN):
    """Raporun, ekibin cevapları işlenmiş metni."""
    metin = Path(rapor).read_text(encoding='utf-8')
    return uygula(metin, oku(beyan)) if beyan and Path(beyan).exists() else metin


def main():
    try:
        satirlar = oku()
        metin = uygula(RAPOR.read_text(encoding='utf-8'), satirlar)
    except BeyanHatasi as e:
        print(f'HATA    {e}')
        return 1
    kalan = bekleyen(metin, satirlar)
    for s in satirlar:
        print('BEKLİYOR' if s in kalan else 'tamam   ', f'{s["yer"]}: {s["soru"]}')
    print(f'\n{len(satirlar) - len(kalan)} cevap işlendi, {len(kalan)} cevap ekipten bekleniyor ({BEYAN.relative_to(ROOT)}).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
