#!/usr/bin/env python3
"""2204-A proje raporu biçim denetimi (yalnız Python standart kütüphanesi).

Denetlenenler (kaynak: 2204-A 2027 Proje Rehberi, Çağrı Duyurusu ve Proje Yazım Şablonu):
- Proje adı en fazla 15 kelime.
- Özet 150–250 kelime; anahtar kelime en fazla 5.
- Şablondaki bölüm sırası (Yapay Zeka Araçları Kullanım Beyanı → … → Ekler).
- Kimlik bilgisi, dosya yolu, kod biçimi (`…`), unutulmuş iç not kalmamış olması.
- Başlık ve özette marka/ürün adı geçmemesi.
- Metin içi atıfların kaynakçada, kaynakçadaki girdilerin metinde bulunması.
- Kaynakçada "vd." kullanılmaması (APA 7'de 20 yazara kadar hepsi yazılır).
- Tablo ve şekillerin sıralı numaralanması ve metinde anılması.
- Doldurulmamış yer tutucular (⟦DOLDUR …⟧) ve "sonra güncellenecek" notları: taslakta uyarı, --son ile hata.
- PDF verilirse sayfa sayısı ≤ 20.

Kullanım:
  python3 scripts/tubitak/rapor_denetle.py                 # taslak denetimi
  python3 scripts/tubitak/rapor_denetle.py --son           # yüklemeden önce: yer tutucu kalmamalı
  python3 scripts/tubitak/rapor_denetle.py --pdf rapor.pdf # sayfa sayısını da denetle
Çıkış kodu: hata varsa 1, yoksa 0.
Asıl rapor denetlenirken ekibin veri/ekip_beyani.csv içindeki cevapları işlenmiş metin okunur (rapor_docx.py gibi).
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

import ekip_beyani

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'docs/tubitak-2204a/PROJE_RAPORU.md'

SECTIONS = ['Yapay Zeka Araçları Kullanım Beyanı', 'Özet', 'Amaç', 'Giriş', 'Yöntem', 'Proje İş-Zaman Çizelgesi',
            'Bulgular', 'Sonuç ve Tartışma', 'Öneriler', 'Kaynaklar', 'Ekler']
# Başlık ve özette geçmemesi gereken ticari ad/ürün/marka örnekleri (genişletilebilir).
BRANDS = ['ESP32', 'Espressif', 'Android', 'Google', 'Tesseract', 'Claude', 'Anthropic', 'OpenAI', 'GPT', 'Gemini',
          'OrCam', 'Envision', 'Seeing AI', 'Lookout', 'Be My', 'WeWALK', 'Arduino', 'Raspberry', 'Samsung', 'Apple',
          'iPhone', 'PrusaSlicer', 'OpenSCAD', 'Robotistan', 'Direnc', 'Trendyol']
FORBIDDEN = [
    (r'`', 'kod biçimi (ters tırnak) — PDF\'te anlamsız, jüri depo görmez'),
    (r'\b(?:docs|scripts|firmware|hardware|mechanical|services|apps|release|tests)/', 'depo dosya yolu'),
    (r'\.(?:md|py|json|scad|stl|csv)\b', 'dosya uzantısı / dosya adı'),
    (r'\[(?:Öğrenci|Okul|Danışman)[^\]]*\]', 'kimlik yer tutucusu'),
    (r'(?i)uyum notu|sayfa sınırı notu', 'unutulmuş iç not'),
    (r'\bv\d{2}\b', 'iç sürüm kodu (vNN) — "1. prototip" gibi yazın'),
]


def words(s):
    s = re.sub(r'⟦[^⟧]*⟧', ' ', s)
    s = re.sub(r'[*_#>|]', ' ', s)
    return [w for w in s.split() if re.search(r'\w', w)]


def split_sections(text):
    """'## Başlık' düzeyindeki bölümleri sırayla döndür."""
    parts = re.split(r'^## +(.+?)\s*$', text, flags=re.M)
    head = parts[0]
    secs = [(parts[i].strip(), parts[i + 1]) for i in range(1, len(parts), 2)]
    return head, secs


MONTHS = {'Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım',
          'Aralık'}


def citations_in(text):
    """Metin içi atıflardan (yazar metni, yıl) çiftleri.

    Parantez içi atıflar "(Yazar vd., 2020; Yazar ve Yazar, 2019)" ve anlatı atıfları "Yazar vd. (2020)" aranır.
    "Tam Ad [KISALTMA]" ile tanıtılan kurum kısaltmaları tam ada çevrilir.
    """
    abbr = {m.group(2): m.group(1).strip() for m in re.finditer(r'([A-ZÇĞİÖŞÜ][^()\[\]]{3,90}?) \[([A-ZÇĞİÖŞÜ]{2,})\]', text)}
    found = set()
    for group in re.findall(r'\(([^()]*\d{4}[^()]*)\)', text):
        for part in group.split(';'):
            m = re.match(r'\s*(.+?),?\s+(\d{4})\s*$', part)
            if not m:
                continue
            author = re.sub(r'\s*\[[^\]]*\]', '', m.group(1)).strip().rstrip(',')
            if not re.match(r'[A-ZÇĞİÖŞÜ]', author) or author.split()[0] in MONTHS or re.search(r'\d', author):
                if not author.startswith('GBD'):
                    continue
            found.add((abbr.get(author, author), m.group(2)))
    for m in re.finditer(r"([A-ZÇĞİÖŞÜ][\wçğıöşü'’\-]+(?: vd\.| ve [A-ZÇĞİÖŞÜ][\wçğıöşü\-]+)?) \((\d{4})\)", text):
        if m.group(1).split()[0] not in MONTHS:
            found.add((m.group(1), m.group(2)))
    return found


def denetle(text, son=False, pdf=None):
    """(hatalar, uyarılar, bilgiler)"""
    errors, warns, infos = [], [], []

    head, secs = split_sections(text)
    m = re.search(r'\*\*Proje Adı \(Başlığı\):\*\*\s*(.+)', head)
    title = m.group(1).strip() if m else ''
    if not title:
        errors.append('Proje adı bulunamadı ("**Proje Adı (Başlığı):** …" satırı).')
    else:
        n = len(words(title))
        (errors if n > 15 else infos).append(f'Proje adı {n} kelime (en çok 15).')
    for lab in ('Proje Ana Alanı', 'Proje Tematik Alanı'):
        if f'**{lab}:**' not in head:
            errors.append(f'"{lab}" satırı yok.')

    names = [s for s, _ in secs]
    pos = [names.index(s) if s in names else -1 for s in SECTIONS]
    for s, p in zip(SECTIONS, pos):
        if p < 0:
            errors.append(f'Zorunlu bölüm eksik: "{s}"')
    present = [p for p in pos if p >= 0]
    if present != sorted(present):
        errors.append('Bölüm sırası şablondan farklı: ' + ' → '.join(names))
    extra = [s for s in names if s not in SECTIONS]
    if extra:
        warns.append('Şablonda olmayan ana bölüm(ler): ' + ', '.join(extra))
    body = dict(secs)

    oz = body.get('Özet', '')
    oz_text = oz.split('**Anahtar Kelimeler')[0]
    n = len(words(oz_text))
    if '⟦' in oz_text:
        warns.append(f'Özette doldurulmamış yer tutucu var; şu anki uzunluk {n} kelime (tutucu hariç).')
    if not 150 <= n <= 250:
        errors.append(f'Özet {n} kelime; 150–250 olmalı.')
    else:
        infos.append(f'Özet {n} kelime (150–250).')
    km = re.search(r'\*\*Anahtar Kelimeler:\*\*\s*(.+)', oz)
    if not km:
        errors.append('Anahtar kelimeler bulunamadı.')
    else:
        kws = [k.strip() for k in re.split(r'[,;]', km.group(1)) if k.strip()]
        (errors if len(kws) > 5 else infos).append(f'Anahtar kelime sayısı {len(kws)} (en çok 5).')
    for b in BRANDS:
        if re.search(r'\b' + re.escape(b) + r'\b', title + ' ' + oz_text, re.I):
            errors.append(f'Başlık/özette marka veya ürün adı: "{b}"')

    for pat, why in FORBIDDEN:
        for mm in re.finditer(pat, text):
            line = text.count('\n', 0, mm.start()) + 1
            # Kaynakçadaki URL'ler dosya yolu sayılmaz.
            ctx = text[text.rfind('\n', 0, mm.start()) + 1: text.find('\n', mm.end())]
            if 'http' in ctx:
                continue
            errors.append(f'{line}. satır: {why}: "{mm.group(0)}"')

    refs = body.get('Kaynaklar', '')
    entries = [e.strip() for e in re.split(r'\n\s*\n', refs) if e.strip()]
    for e in entries:
        head_part = e.split('(')[0]
        if re.search(r'\bvd\.|et al\.', head_part):
            errors.append(f'Kaynakçada "vd./et al." (APA 7: bütün yazarları yazın): {e[:70]}…')
        if not re.search(r'\(\d{4}', e):
            warns.append(f'Kaynakta yıl bulunamadı: {e[:70]}…')
    ref_keys = []
    for e in entries:
        ym = re.search(r'\((\d{4})', e)
        ref_keys.append((e[:ym.start()] if ym else e, ym.group(1) if ym else ''))
    body_text = '\n'.join(v for k, v in secs if k not in ('Kaynaklar',))
    cited = citations_in(body_text)
    used_refs = set()
    for sur, yr in sorted(cited):
        base = re.sub(r'\s+vd\.$', '', sur)
        cands = {base, base.split(' ve ')[0]}
        hits = [i for i, (a, y) in enumerate(ref_keys) if y == yr and any(a.startswith(c) for c in cands)]
        if not hits:
            warns.append(f'Metin içi atıf kaynakçada eşleşmedi: {sur} ({yr})')
        used_refs.update(hits)
    for i, (a, y) in enumerate(ref_keys):
        if i not in used_refs:
            warns.append(f'Kaynakçadaki girdi metinde anılmamış olabilir: {a.strip()[:60]} ({y})')

    for kind in ('Tablo', 'Şekil'):
        nums = [int(x) for x in re.findall(r'\*\*' + kind + r' (\d+)\.\*\*', text)]
        if nums != list(range(1, len(nums) + 1)):
            errors.append(f'{kind} numaraları sıralı değil: {nums}')
        for k in nums:
            refs_k = len(re.findall(kind + r' ' + str(k) + r'(?!\d)', text))
            if refs_k < 2:  # başlığın kendisi + en az bir atıf
                warns.append(f'{kind} {k} metinde anılmıyor.')
        for k in sorted({int(x) for x in re.findall(kind + r' (\d+)', text)} - set(nums)):
            errors.append(f'{kind} {k} metinde anılıyor ama raporda yok.')
        infos.append(f'{kind} sayısı: {len(nums)}')

    # "Kullanılan aletler:" gibi, arkasındaki liste silinmiş cümle: iki noktadan sonra başlık, nokta ya da dosya sonu gelir.
    satirlar = [s.strip() for s in text.split('\n')]
    for i, s in enumerate(satirlar):
        sonraki = next((x for x in satirlar[i + 1:] if x), '#')
        if re.search(r':\s*\.$', s) or (s.rstrip('* ').endswith(':') and sonraki.startswith('#')):
            errors.append(f'{i + 1}. satır yarım kalmış; iki noktadan sonra bir şey yok: "…{s[-60:]}"')

    postponed = re.findall(r'(?i)sonra güncellenecek\w*|sonraki sürüm\w* verilecek\w*', text)
    if postponed:
        (errors if son else warns).append(
            f'Ertelenmiş not: {len(postponed)} yer (ör. "{postponed[0]}"); yüklenen sürümde kalmamalı.')
    holes = re.findall(r'⟦[^⟧]*⟧', text)
    if holes:
        (errors if son else warns).append(f'Doldurulmamış yer tutucu: {len(holes)} adet (ör. {holes[0][:60]}…)')

    if pdf:
        pdfinfo = shutil.which('pdfinfo')
        if not pdfinfo:
            warns.append('pdfinfo yok; sayfa sayısı denetlenemedi.')
        else:
            out = subprocess.run([pdfinfo, str(pdf)], capture_output=True, text=True).stdout
            pm = re.search(r'Pages:\s+(\d+)', out)
            pages = int(pm.group(1)) if pm else -1
            (errors if not 2 <= pages <= 20 else infos).append(f'PDF sayfa sayısı {pages} (2–20).')

    infos.append(f'Metin uzunluğu ≈ {len(words(re.sub(r"!\[.*?\]\(.*?\)", "", text)))} kelime')
    return errors, warns, infos


def yaz(errors, warns, infos, son=False):
    for s in infos:
        print('BİLGİ  ', s)
    for s in warns:
        print('UYARI  ', s)
    for s in errors:
        print('HATA   ', s)
    print(f'\nSonuç: {len(errors)} hata, {len(warns)} uyarı' + (' (kesin denetim)' if son else ' (taslak denetimi)'))
    return 1 if errors else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('rapor', nargs='?', default=str(DEFAULT))
    ap.add_argument('--son', action='store_true', help='yükleme öncesi kesin denetim (yer tutucu = hata)')
    ap.add_argument('--pdf', help='üretilmiş PDF; sayfa sayısı denetlenir')
    args = ap.parse_args()
    rapor = Path(args.rapor)
    try:
        text = ekip_beyani.rapor_metni(rapor, ekip_beyani.BEYAN if rapor.resolve() == DEFAULT else None)
    except ekip_beyani.BeyanHatasi as e:
        print(f'HATA    {e}')
        return 1
    return yaz(*denetle(text, args.son, args.pdf), args.son)


if __name__ == '__main__':
    sys.exit(main())
