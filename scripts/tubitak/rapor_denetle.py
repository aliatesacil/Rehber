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
- Ekler listesi ile metindeki "Ek N" atıfları; okul adı, e-posta ve verilen kişi adları (--ad).
- PDF verilirse: sayfa sayısı ≤ 20, dosya ≤ 10 MB ve adı ≤ 25 karakter, yazar üstverisi, yazı tipi ve **PDF'in bu
  metinden üretilip üretilmediği** (eski PDF).
- Asıl raporda: özet, anahtar kelimeler ve proje adı başvuru formuyla aynı mı; --son ile EK BELGELER PDF'i güncel mi.

Kullanım:
  python3 scripts/tubitak/rapor_denetle.py                 # taslak denetimi
  python3 scripts/tubitak/rapor_denetle.py --son --ad "Ad Soyad" --ad "Okul Adı"   # yüklemeden önce; adlar kaydedilmez
  python3 scripts/tubitak/rapor_denetle.py --pdf rapor.pdf # PDF'i de denetle (--son vermezseniz de üretilen PDF'i bulur)
Çıkış kodu: hata varsa 1, yoksa 0.
Asıl rapor denetlenirken ekibin veri/ekip_beyani.csv içindeki cevapları işlenmiş metin okunur (rapor_docx.py gibi).
"""
import argparse
import getpass
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

import ekip_beyani

ROOT = Path(__file__).resolve().parents[2]
PAKET = ROOT / 'docs/tubitak-2204a'
DEFAULT = PAKET / 'PROJE_RAPORU.md'
FORM = PAKET / 'OZET_VE_BASVURU_FORMU.md'
PDF = ROOT / 'release/tubitak-2204a/REHBER_rapor.pdf'
EKLER_PDF = ROOT / 'release/tubitak-2204a/REHBER_ekler.pdf'
AZAMI_BAYT, AZAMI_AD = 10 * 1024 * 1024, 25   # çağrı 4.2.5
PDF_YAZARI = ('', 'Proje ekibi')   # rapor_docx.py'nin yazdığı; başka değer Word'deki kullanıcı adıdır
OKUL = r'(?:[A-ZÇĞİÖŞÜ][\wçğıöşü]+ )+(?:Lisesi|Koleji|Ortaokulu)\b'
E_POSTA = r'[\w.+-]+@[\w-]+\.[\w.]+'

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


def duz(s):
    """Yalnız harf ve rakam: satır sonu, tire, tırnak ve biçim farkları karşılaştırmayı bozmasın."""
    return ''.join(c for c in ekip_beyani.kucuk(unicodedata.normalize('NFKC', s)) if c.isalnum())


def arac(*komut):
    """Poppler aracının çıktısı; araç yoksa None."""
    yol = shutil.which(komut[0])
    return subprocess.run([yol, *map(str, komut[1:])], capture_output=True, text=True, errors='replace').stdout if yol else None


def pdf_duz(pdf):
    """PDF metni, sayfa numaraları atılmış ve düzleştirilmiş."""
    ham = arac('pdftotext', pdf, '-')
    return None if ham is None else duz(''.join(re.sub(r'\n\s*\d+\s*$', '\n', s) for s in ham.split('\f')))


def parcalar(text):
    """Raporun PDF'e basılan paragrafları ve tablo hücreleri."""
    out = []
    for ln in text.split('\n'):
        s = ln.strip()
        if s.startswith('![') or re.match(r'\|[\s:|-]+$', s):
            continue
        out += [p.strip() for p in s.strip('|').split('|')] if s.startswith('|') else [re.sub(r'^(?:#+|>|[-*]) ', '', s)]
    return out


def pdfte_olmayan(text, metin):
    return [p for p in parcalar(text) if duz(p) not in metin]


def dosya_denetle(pdf, adlar=()):
    """Yüklenecek PDF'in adı, boyutu ve kimlik sızıntısı: hata listesi."""
    pdf, errors = Path(pdf), []
    if len(pdf.name) > AZAMI_AD:
        errors.append(f'{pdf.name}: dosya adı {len(pdf.name)} karakter (en çok {AZAMI_AD}).')
    if pdf.stat().st_size > AZAMI_BAYT:
        errors.append(f'{pdf.name}: {pdf.stat().st_size / 1024 / 1024:.1f} MB (en çok 10 MB).')
    bilgi = arac('pdfinfo', pdf) or ''
    yazar = re.search(r'^Author:[ \t]*(.*)$', bilgi, re.M)
    if yazar and yazar[1].strip() not in PDF_YAZARI:
        errors.append(f'{pdf.name}: PDF üstverisinde yazar "{yazar[1].strip()}"; kişi adı kalmamalı '
                      '(Word: Dosya > Bilgi > Belgeyi Denetle).')
    ustveri = bilgi + (arac('pdfinfo', '-meta', pdf) or '')
    if re.search(r'/home/|/Users/|[A-Z]:\\', ustveri):
        errors.append(f'{pdf.name}: PDF üstverisinde bilgisayardaki dosya yolu var.')
    metin = (pdf_duz(pdf) or '') + duz(ustveri)
    errors += [f'{pdf.name}: içinde "{ad}" geçiyor.' for ad in adlar if duz(ad) and duz(ad) in metin]
    return errors


def pdf_denetle(text, pdf, son=False, adlar=()):
    """(hatalar, uyarılar, bilgiler): sayfa sayısı, dosya kuralları, yazı tipi, PDF ile metnin aynılığı."""
    if not Path(pdf).exists():
        return [f'PDF bulunamadı: {pdf}'], [], []
    bilgi = arac('pdfinfo', pdf)
    if bilgi is None:
        return [], ['pdfinfo yok; PDF denetlenemedi.'], []
    errors, warns, infos = dosya_denetle(pdf, adlar), [], []
    pm = re.search(r'Pages:\s+(\d+)', bilgi)
    sayfa = int(pm.group(1)) if pm else -1
    (errors if not 2 <= sayfa <= 20 else infos).append(f'PDF sayfa sayısı {sayfa} (2–20).')
    metin = pdf_duz(pdf)
    if metin is not None:
        eksik = pdfte_olmayan(text, metin)
        if eksik:
            (errors if son else warns).append(f'PDF bu metinden üretilmemiş (eski olabilir): {len(eksik)} parça PDF\'te yok '
                                              f'(ör. "{eksik[0][:70]}"). Yeniden üretin.')
        fazla = len(metin) - sum(len(duz(p)) for p in parcalar(text))
        if fazla > 200:   # sayfada yinelenen tablo başlıkları bunun altında kalır
            warns.append(f'PDF\'te raporda olmayan yaklaşık {fazla} harf var; silinen bir paragraf PDF\'te kalmış olabilir.')
        if son and 'doldur' in metin:
            errors.append('PDF\'te doldurulmamış yer ("DOLDUR") var.')
    fontlar = arac('pdffonts', pdf) or ''
    if son and not re.search(r'Times ?New ?Roman', fontlar):
        warns.append('PDF\'te Times New Roman yok (LibreOffice benzerini koyar). DOCX\'i Word\'de açıp PDF kaydedin, '
                     'sonra bu denetimi o PDF ile yineleyin.')
    return errors, warns, infos


def form_denetle(text, form):
    """Başvuru formundaki özet, anahtar kelimeler ve proje adı rapordakiyle aynı mı: fark listesi."""
    oz = dict(split_sections(text)[1]).get('Özet', '')
    ozet, _, kelimeler = oz.partition('**Anahtar Kelimeler:**')
    ad = re.search(r'\*\*Proje Adı \(Başlığı\):\*\*\s*(.+)', text)
    bolum = {b.split('.')[0]: g for b, g in split_sections(form)[1]}
    alinti = re.search(r'^> (.+)$', bolum.get('2', '').split('\n### ')[0], re.M)
    fark = []
    if not alinti or ' '.join(alinti[1].split()) != ' '.join(ozet.split()):
        fark.append('Özet, başvuru formundaki özetten farklı.')
    satir = next((s for s in bolum.get('3', '').split('\n') if ';' in s), '')
    if [duz(k) for k in satir.split(';')] != [duz(k) for k in kelimeler.split(',')]:
        fark.append('Anahtar kelimeler başvuru formundakinden farklı.')
    if ad and duz(ad[1]) not in duz(bolum.get('1', '')):
        fark.append('Proje adı başvuru formundakinden farklı.')
    return fark


def ekler_denetle(pdf=EKLER_PDF, paket=PAKET):
    """EK BELGELER PDF'i günlükle ve ölçüm tablolarıyla aynı mı: hata listesi."""
    metin = pdf_duz(pdf) if Path(pdf).exists() else None
    if not metin:
        return [f'EK BELGELER okunamadı: {pdf}. ek_belgeler.py ile üretin.']
    gunluk = (paket / 'PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md').read_text(encoding='utf-8').split('## 2. Karar günlüğü')[-1]
    eksik = pdfte_olmayan('\n'.join(s for s in gunluk.split('\n') if s.startswith('|') and '⟦' not in s), metin)
    out = [f'günlükte olup PDF\'te olmayan {len(eksik)} hücre (ör. "{eksik[0][:60]}")'] if eksik else []
    for f in sorted((paket / 'veri').glob('deney_[abc]*.csv')):
        n = len(ekip_beyani.tablo_oku(f)) - 1
        if n > 0 and duz(f'{f.stem} ({n} satır)') not in metin:
            out.append(f'{f.name} dosyasındaki {n} satır PDF\'te yok')
    return [f'EK BELGELER eski: {s}. ek_belgeler.py ile yeniden üretin.' for s in out]


def denetle(text, son=False, pdf=None, adlar=()):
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
            (errors if son else warns).append(f'Metin içi atıf kaynakçada eşleşmedi: {sur} ({yr})')
        used_refs.update(hits)
    for i, (a, y) in enumerate(ref_keys):
        if i not in used_refs:
            (errors if son else warns).append(f'Kaynakçadaki girdi metinde anılmamış olabilir: {a.strip()[:60]} ({y})')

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

    # Ekler: listelenen her ek metinde anılmalı, anılan her ek listede olmalı (rehber s. 72–73).
    liste = [int(x) for x in re.findall(r'\*\*Ek (\d+)\.\*\*', body.get('Ekler', ''))]
    anilan = [int(x) for x in re.findall(r'\bEk (\d+)', '\n'.join(v for k, v in secs if k not in (SECTIONS[0], 'Kaynaklar', 'Ekler')))]
    if liste != list(range(1, len(liste) + 1)):
        errors.append(f'Ekler listesi sıralı değil: {liste}')
    for k in sorted(set(anilan) - set(liste)):
        errors.append(f'Ek {k} metinde anılıyor ama Ekler listesinde yok.')
    for k in sorted(set(liste) - set(anilan)):
        (errors if son else warns).append(f'Ek {k} metinde anılmıyor.')
    if list(dict.fromkeys(anilan)) != sorted(set(anilan)):
        warns.append(f'Ekler metinde sırayla anılmıyor: {list(dict.fromkeys(anilan))}')

    govde = '\n'.join([head] + [v for k, v in secs if k != 'Kaynaklar'])
    for mm in re.finditer(f'{OKUL}|{E_POSTA}', govde):
        errors.append(f'Kimlik bilgisi: "{mm.group(0)}"')
    for ad in adlar:
        if duz(ad) and duz(ad) in duz(text):
            errors.append(f'Metinde "{ad}" geçiyor; raporda kişi ve okul adı yazılmaz.')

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
        for hedef, gelen in zip((errors, warns, infos), pdf_denetle(text, pdf, son, adlar)):
            hedef += gelen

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
    ap.add_argument('--pdf', help='yüklenecek PDF; asıl raporda --son ile verilmezse üretilen PDF denetlenir')
    ap.add_argument('--ad', action='append', default=[], metavar='AD', help='raporda geçmemesi gereken kişi ya da okul adı '
                    '(birkaç kez yazılabilir; kaydedilmez)')
    args = ap.parse_args()
    rapor = Path(args.rapor)
    asil = rapor.resolve() == DEFAULT
    adlar = args.ad + [getpass.getuser()]
    try:
        text = ekip_beyani.rapor_metni(rapor, ekip_beyani.BEYAN if asil else None)
    except ekip_beyani.BeyanHatasi as e:
        print(f'HATA    {e}')
        return 1
    pdf = args.pdf or (PDF if asil and args.son else None)
    errors, warns, infos = denetle(text, args.son, pdf, adlar)
    if asil:
        (errors if args.son else warns).extend(form_denetle(text, FORM.read_text(encoding='utf-8')))
    if asil and args.son:
        errors += ekler_denetle() + (dosya_denetle(EKLER_PDF, adlar) if EKLER_PDF.exists() else [])
        if not args.ad:
            warns.append('Kişi ve okul adları aranmadı: --ad "Ad Soyad" --ad "Okul Adı" ile yeniden koşun.')
    elif args.son and not pdf:
        warns.append('PDF verilmedi; sayfa sayısı ve PDF denetlenmedi.')
    return yaz(errors, warns, infos, args.son)


if __name__ == '__main__':
    sys.exit(main())
