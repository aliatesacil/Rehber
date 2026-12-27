#!/usr/bin/env python3
"""Yedek rapor: hiç fiziksel ölçüm yetişmezse raporun dürüst sürümünü tek komutla üretir.

ASIL HEDEF DENEY A'DIR. Bu sürüm raporu dürüst yapar, elenme riskini kaldırmaz: tamamlanmamış proje elenir.
PROJE_RAPORU.md okunur, değiştirilmez. Değişecek cümleler OLCUM_YETISMEZSE.md'nin 1. bölümündeki tablodan alınır
(tek kaynak); bu betikte rapor cümlesi yazılı değildir. Tablodaki bir "Bul" metni raporda tam bir kez geçmiyorsa,
ölçüm verisi varsa ya da tanınmayan bir yer tutucu kalırsa betik HATA verir ve dosya üretmez.
Ekibin beyanları doldurulmaz: veri/ekip_beyani.csv'de cevabı olmayan yerler sarı kalır.

Kullanım (python-docx gerekir):
  .tools/report-python/bin/python scripts/tubitak/olcumsuz_rapor.py                        # prototip durumu: ekibin CSV cevabı
  .tools/report-python/bin/python scripts/tubitak/olcumsuz_rapor.py --prototip toplandi    # cevap boşsa; ★ satırları atlanır
  .tools/report-python/bin/python scripts/tubitak/olcumsuz_rapor.py --son                  # yüklemeden önce: boş yer hatadır
Çıktı: release/tubitak-2204a/REHBER_rapor_olcumsuz.docx ve .pdf (release/ git dışıdır)
"""
import argparse
import re
import sys
from pathlib import Path

import ekip_beyani
import rapor_denetle

ROOT = Path(__file__).resolve().parents[2]
PAKET = ROOT / 'docs/tubitak-2204a'
RAPOR = PAKET / 'PROJE_RAPORU.md'
TABLO = PAKET / 'OLCUM_YETISMEZSE.md'
FORM = PAKET / 'OZET_VE_BASVURU_FORMU.md'
VERI = PAKET / 'veri'
CIKTI = ROOT / 'release/tubitak-2204a/REHBER_rapor_olcumsuz.docx'
OLCUMLER = {'deney_a_okumalar.csv': 'Deney A', 'deney_a_punto.csv': 'Deney A (punto kartı)',
            'deney_b_tezgah.csv': 'Deney B', 'deney_c_basinc.csv': 'Deney C'}
SIL, BOLUM_SONU = '*(sil)*', '*(bölüm sonuna kadar)*'
PROTOTIP_YERI = 'Sınırlılıklar (iv): prototip'   # ekip_beyani.csv'deki satır; cevabı ★ seçimini de belirler


class OlcumsuzHatasi(Exception):
    pass


def satirlari_oku(belge):
    """1. bölümün tablosu: [(no, yıldızlı mı, yer, [bul…], [yerine…])]."""
    try:
        bolum = belge.split('\n## 1. Durum 1', 1)[1].split('\n## ', 1)[0]
    except IndexError:
        raise OlcumsuzHatasi('OLCUM_YETISMEZSE.md: "## 1. Durum 1" bölümü bulunamadı.')
    out = []
    for ln in bolum.split('\n'):
        if not ln.startswith('|') or re.match(r'\|\s*(:?-|No ve yer)', ln):
            continue
        hucre = [h.strip() for h in ln.strip().strip('|').split('|')]
        m = re.match(r'(\d+) ?(★?)\. (.+)$', hucre[0])
        if len(hucre) != 3 or not m:
            raise OlcumsuzHatasi(f'OLCUM_YETISMEZSE.md: tablo satırı okunamadı: {ln[:90]}')
        bul, yerine = (h.split('<br>') for h in hucre[1:])
        if len(bul) != len(yerine):
            raise OlcumsuzHatasi(f'{m[1]}. satır: {len(bul)} "Bul", {len(yerine)} "Yerine" var; eşit olmalı.')
        out.append((int(m[1]), bool(m[2]), m[3], [b.strip() for b in bul], [y.strip() for y in yerine]))
    nolar = [s[0] for s in out]
    if not out or nolar != list(range(1, len(out) + 1)):
        raise OlcumsuzHatasi(f'OLCUM_YETISMEZSE.md: satır numaraları 1\'den başlayıp sırayla gitmeli: {nolar}')
    return out


def bul_yeri(metin, bul):
    """"Bul" metninin rapordaki yeri. "…" aynı paragrafta kalan her şey, *(bölüm sonuna kadar)* sonraki başlığa kadar."""
    sona = bul.endswith(BOLUM_SONU)
    parcalar = [re.escape(p.strip()) for p in (bul[:-len(BOLUM_SONU)] if sona else bul).strip().split('…')]
    kalip = r'(?:(?!\n\n).)*?'.join(parcalar) + (r'.*?(?=\n#{2,3} |\Z)' if sona else '')
    yerler = list(re.finditer(kalip, metin, re.S))
    if len(yerler) != 1:
        raise OlcumsuzHatasi(f'"Bul" metni raporda {len(yerler)} kez geçiyor (1 olmalı): "{bul[:90]}"')
    return yerler[0].span()


def uygula(metin, satirlar, toplandi=False):
    """Tablodaki değişiklikleri rapor metnine sırayla işler. ★ satırları yalnız prototip toplanmadıysa uygulanır."""
    for no, yildiz, yer, bul, yerine in satirlar:
        if yildiz and toplandi:
            continue
        for b, y in zip(bul, yerine):
            try:
                bas, son = bul_yeri(metin, b)
            except OlcumsuzHatasi as e:
                raise OlcumsuzHatasi(f'{no}. satır ({yer}): {e}\n        Rapor değişmiş olabilir; '
                                     'OLCUM_YETISMEZSE.md, 1. bölümdeki satırı yeni cümleye göre düzeltin.')
            if b.endswith(BOLUM_SONU):
                y += '\n'
            metin = ekip_beyani.yerine(metin, bas, son, '' if y == SIL else y)
    return metin


def olcum_var(veri=VERI):
    """Ölçüm satırı olan dosyalar. Ölçüm varken "yapılmadı" diyen sürüm yanlış olur."""
    out = []
    for ad, deney in OLCUMLER.items():
        yol = Path(veri) / ad
        satir = [ln for ln in yol.read_text(encoding='utf-8-sig').splitlines()   # '#': kör kopyanın not satırı
                 if ln.strip(' ,;"') and not ln.startswith('#')] if yol.exists() else []
        n = len(satir) - 1
        if n > 0:
            out.append(f'{deney}: {n} satır ({ad})')
    return out


def prototip_secimi(secenek, beyan):
    """(toplandı mı, seçimin kaynağı). Seçenek yoksa ekibin CSV cevabı, o da boşsa 'toplanmadı'."""
    s = next(s for s in beyan if s['yer'] == PROTOTIP_YERI)
    cevap = {'evet': True, 'hayır': False}.get(ekip_beyani.kisa_cevap(s))
    if secenek is None:
        if s['cevap'] and cevap is None:
            raise OlcumsuzHatasi(f'ekip_beyani.csv\'de "{PROTOTIP_YERI}" cevabı bir cümle; --prototip ile seçin.')
        return (cevap, 'ekip_beyani.csv') if cevap is not None else (False, 'varsayılan; ekip doğrulamalı')
    istenen = secenek == 'toplandi'
    if cevap is not None and cevap != istenen:
        raise OlcumsuzHatasi(f'--prototip {secenek} ile ekip_beyani.csv\'deki "{s["cevap"]}" cevabı çelişiyor.')
    return istenen, '--prototip'


def olcumsuz_metin(rapor, belge, beyan, toplandi=False):
    """Ölçümsüz raporun metni ve ekipte kalan yerler."""
    # ★ satırı "toplanmamıştır" cümlesini zaten yazar; ekibin "hayır"ı burada yalnız sarı yeri kapatır.
    beyan = [{**s, 'hayir_olursa': ekip_beyani.TUTUCU_SIL} if s['yer'] == PROTOTIP_YERI else s for s in beyan]
    metin = ekip_beyani.uygula(uygula(rapor, satirlari_oku(belge), toplandi), beyan)
    kalan = ekip_beyani.bekleyen(metin, beyan)
    yabanci = [h for h in re.findall(r'⟦[^⟧]*⟧', metin) if h[1:-1] not in {s['yer_tutucu'] for s in beyan}]
    if yabanci:
        raise OlcumsuzHatasi(f'Ekip beyanı olmayan {len(yabanci)} yer tutucu kaldı (ör. {yabanci[0][:80]}). '
                             'OLCUM_YETISMEZSE.md, 1. bölüme bir satır ekleyin.')
    return metin, kalan


def ozet(metin):
    return metin.split('\n## Özet', 1)[1].split('**Anahtar Kelimeler', 1)[0].strip()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--prototip', choices=['toplanmadi', 'toplandi'], help='varsayılan: ekip_beyani.csv\'deki cevap')
    ap.add_argument('--son', action='store_true', help='yükleme öncesi kesin denetim: ekipte kalan yer de hatadır')
    ap.add_argument('--out', type=Path, default=CIKTI)
    args = ap.parse_args(argv)
    try:
        if args.out.exists() and args.out.resolve() != CIKTI:
            raise OlcumsuzHatasi(f'{args.out} zaten var; üstüne yazılmadı.')
        olculen = olcum_var()
        if olculen:
            raise OlcumsuzHatasi('Ölçüm verisi var; bu sürüm "yapılmadı" der ve yanlış olur:\n        '
                                 + '\n        '.join(olculen) + '\n        OLCUM_YETISMEZSE.md, 2. bölüme (Durum 2) bakın.')
        beyan = ekip_beyani.oku()
        toplandi, kaynak = prototip_secimi(args.prototip, beyan)
        metin, kalan = olcumsuz_metin(RAPOR.read_text(encoding='utf-8'), TABLO.read_text(encoding='utf-8'), beyan, toplandi)
        if '\n> ' + ozet(metin) + '\n' not in FORM.read_text(encoding='utf-8'):
            raise OlcumsuzHatasi('Başvuru formundaki ölçümsüz özet (OZET_VE_BASVURU_FORMU.md, 2a) bu raporun özetiyle '
                                 f'aynı değil. Doğrusu:\n\n> {ozet(metin)}\n')
    except (OlcumsuzHatasi, ekip_beyani.BeyanHatasi) as e:
        print(f'HATA    {e}\n\nYeni dosya üretilmedi.'
              + (f' Klasördeki {args.out.name} ESKİDİR, yüklemeyin.' if args.out.exists() else ''))
        return 1
    import rapor_docx   # python-docx yalnız .tools/report-python içindedir; metin işlemleri onsuz da çalışır
    rapor_docx.build(RAPOR, args.out, 10, md=metin)
    pdf = rapor_docx.to_pdf(args.out)
    kod = rapor_denetle.yaz(*rapor_denetle.denetle(metin, args.son, pdf), args.son)
    print(f'\nDOCX: {args.out}\nPDF:  {pdf}')
    print(f'1. prototip: {"toplandı" if toplandi else "TOPLANMADI"} ({kaynak}).')
    print(f'Ekipte kalan yer: {len(kalan)}' + (' (sarı); cevaplar docs/tubitak-2204a/veri/ekip_beyani.csv dosyasına yazılır:'
                                               if kalan else ''))
    for s in kalan:
        print(f'  - {s["yer"]}: {s["soru"]}')
    print('\nBu bir YEDEKTİR. Elenme riskini kaldırmaz: tamamlanmamış proje elenir. Asıl hedef Deney A\'dır.')
    return kod


if __name__ == '__main__':
    sys.exit(main())
