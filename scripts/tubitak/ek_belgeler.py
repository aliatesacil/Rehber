#!/usr/bin/env python3
"""2204-A "EK BELGELER" için tek PDF üretir (≤ 10 MB, dosya adı ≤ 25 karakter).

İçerik (rapordaki Ekler listesiyle aynı sıra):
  Ek 1  1. prototip malzeme listesi (hazır PDF)
  Ek 2  Montaj rehberi (hazır PDF; ghostscript ile küçültülür)
  Ek 3  Hesaplamalı deneylerin tohum bazında ham sonuçları (ölçüm JSON'larından üretilir)
  Ek 4  Deney A/B/C ham veri tabloları (docs/tubitak-2204a/veri/*.csv; veri satırı varsa)
  Ek 5  Konfor modeli varsayımları ve 45 bilek tablosu (wear-comfort.json'dan)
  Ek 6  Görüşme formu, gönüllü katılım ve veli onam formu şablonları (docs/tubitak-2204a/etik/)
  Ek 7  Karar günlüğü (PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md)

Kullanım:
  .tools/report-python/bin/python scripts/tubitak/ek_belgeler.py
Çıktı: release/tubitak-2204a/REHBER_ekler.pdf
"""
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rapor_docx  # noqa: E402

DOCS = ROOT / 'docs/tubitak-2204a'
REPORTS = ROOT / 'release/reports'
OUT = ROOT / 'release/tubitak-2204a/REHBER_ekler.pdf'
LIMIT = 10 * 1024 * 1024
BOM_PDF = ROOT / 'hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.pdf'
GUIDE_PDF = ROOT / 'mechanical/v82-poc-dilimlenmis/montaj-rehberi/REHBER-PoC-Birlestirme-Rehberi.pdf'


def tr(x, nd=1):
    s = f'{x:,.{nd}f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.')


def md_to_pdf(md_text, workdir, name):
    src = workdir / f'{name}.md'
    src.write_text(md_text, encoding='utf-8')
    docx = workdir / f'{name}.docx'
    rapor_docx.build(src, docx, 9, page_numbers=False)
    pdf = rapor_docx.to_pdf(docx)
    if not pdf:
        sys.exit('LibreOffice gerekli (PDF üretilemedi).')
    return pdf


def cover():
    lines = ['## EK BELGELER', '',
             '**Proje:** REHBER: Görme Engelli Bireyler İçin Kritik Bilgiyi Doğrulayarak Okuyan Giyilebilir Bileklik', '',
             'Bu dosya, proje raporunun 20 sayfa sınırına sığmayan ekleri içerir. Her ek ayrı bir sayfada başlar.', '']
    for n, t in EKLER:
        lines.append(f'- **Ek {n}.** {t}')
    return '\n'.join(lines) + '\n'


EKLER = [
    (1, '1. prototipin malzeme listesi (kalem, adet, fiyat, tarih)'),
    (2, '1. prototip kasasının montaj rehberi ve dilimleme özeti (küçültülmüş)'),
    (3, 'Hesaplamalı deneylerin tohum bazında ham sonuçları'),
    (4, 'Deney A, B ve C ham veri tabloları'),
    (5, 'Konfor modeli varsayımları ve 45 bilek sonuç tablosu'),
    (6, 'Görüşme formu, gönüllü katılım ve veli onam formu şablonları; alınan izin belgeleri (varsa)'),
    (7, 'Proje günlüğünden seçilmiş tasarım kararları'),
]


def separator(n, title, note=''):
    return f'## Ek {n}. {title}\n\n{note}\n'


def ek3():
    out = [separator(3, 'Hesaplamalı deneylerin tohum bazında ham sonuçları',
                     'Görüntüler sentetiktir; OCR gerçek açık kaynak motorla çalıştırılmıştır; görsel dil modelinin hataları '
                     'benzetilmiştir. Tohum 1, 3, 4, 5 geliştirmede kullanılmış; raporlanan sonuçlar 6–8 ve 12–13 '
                     'tohumlarından, yeniden üretim 21 ve 22 tohumlarındandır. Asıl ölçümden sonra eklenen iki kural '
                     'kendi görülmemiş tohumlarında ölçülmüş ve en sonda ayrı verilmiştir: ikinci OCR okuması 43, 45, '
                     '47, 48, 49 ve 50; "yaklaş" kuralı 44. Kod bu tohumlar arasında değişmiştir.')]
    out.append('**Çift okuyucu, tohum bazında**\n')
    out.append('| Tohum | Görüntü | Yanlış okuma | Sese ulaşan | Doğru okuma | Söylenen doğru | OCR süresi (s) |')
    out.append('| :-: | :-: | :-: | :-: | :-: | :-: | :-: |')
    for s in (6, 7, 8, 21):
        p = REPORTS / f'dual-reader-benchmark-seed{s}.json'
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding='utf-8'))
        a = d['buckets']['all']
        out.append(f'| {s} | {d["images"]} | {a["wrong"]} | {a["wrong_spoken"]} | {a["right"]} | {a["right_spoken"]} '
                   f'| {tr(d["ocr_seconds"])} |')
    out.append('')
    out.append('**Çift okuyucu, tohum × alan (yalnız OCR yolunun yanlış değer çıkarma sayıları)**\n')
    out.append('| Tohum | Doz (yanlış/çıkarılan/toplam) | Tarih | Fiyat |')
    out.append('| :-: | :-: | :-: | :-: |')
    for s in (6, 7, 8, 21):
        p = REPORTS / f'dual-reader-benchmark-seed{s}.json'
        if not p.exists():
            continue
        o = json.loads(p.read_text(encoding='utf-8'))['ocr_only']
        cells = [f'{o[k]["wrong"]}/{o[k]["extracted"]}/{o[k]["n"]}' for k in ('dosage', 'expiry', 'price')]
        out.append(f'| {s} | ' + ' | '.join(cells) + ' |')
    out.append('')
    out.append('**Kadraj koçu, tohum × senaryo (doğru/deneme)**\n')
    sc = ['left', 'right', 'up', 'down', 'farther', 'closer', 'ok']
    names = ['Sol', 'Sağ', 'Üst', 'Alt', 'Uzaklaş', 'Yaklaş', 'Tam kadraj']
    out.append('| Tohum | ' + ' | '.join(names) + ' |')
    out.append('| :-: |' + ' :-: |' * len(sc))
    for s in (12, 13, 22):
        p = REPORTS / f'framing-benchmark-seed{s}.json'
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding='utf-8'))['scenarios']
        out.append(f'| {s} | ' + ' | '.join(f'{d[k]["correct"]}/{d[k]["n"]}' for k in sc) + ' |')
    out.append('')
    sayilar = DOCS / 'sekiller/SAYILAR.md'
    if sayilar.exists():
        txt = sayilar.read_text(encoding='utf-8')
        if '## Duyarlılık analizi' in txt:
            part = txt.split('## Duyarlılık analizi (çift okuyucu)')[1].split('\n## ')[0]
            out.append('**En kötü durum duyarlılık analizi (tam tablo)**\n')
            out.append(part.strip())
        for title in ('Modelsiz yolda ikinci OCR okuması', 'Kelime kutusu yokken'):
            for part in txt.split('\n## ')[1:]:
                if part.startswith(title):
                    head, body = part.split('\n', 1)
                    out.append(f'\n**{head.strip()}**\n')
                    out.append(body.strip())
    return '\n'.join(out) + '\n'


# 26 sütun A4'e sığmaz: ekte sonucu gösteren sütunlar basılır, tamamı CSV'de kalır.
EK4_SUTUNLAR = {'deney_a_okumalar': ('foto_id', 'deger_turu', 'altin_deger', 'isik_hedef_lx', 'aci_derece', 'yol',
                                     'okunan_deger', 'seslendirildi_mi', 'dogru_mu', 'dogrulama_durumu')}
EK4_SATIR = 200


def ek4():
    out = [separator(4, 'Deney A, B ve C ham veri tabloları')]
    veri = DOCS / 'veri'
    found = False
    for f in sorted(veri.glob('deney_[abc]*.csv')) if veri.exists() else []:
        with f.open(encoding='utf-8') as fh:
            rows = [r for r in csv.reader(fh) if r and not r[0].startswith('#')]
        if len(rows) < 2:
            continue
        found = True
        out.append(f'**{f.stem}** ({len(rows) - 1} satır)\n')
        keep = [rows[0].index(c) for c in EK4_SUTUNLAR.get(f.stem, rows[0]) if c in rows[0]]
        if len(keep) < len(rows[0]):
            out.append(f'{len(rows[0])} sütunun sonucu gösteren {len(keep)} tanesi basıldı; tam tablo ham veri dosyasındadır.\n')
        rows = [[r[j] if j < len(r) else '' for j in keep] for r in rows]
        head = rows[0]
        out.append('| ' + ' | '.join(head) + ' |')
        out.append('|' + ' --- |' * len(head))
        for r in rows[1:EK4_SATIR + 1]:
            out.append('| ' + ' | '.join(c.replace('|', '/') for c in r) + ' |')
        if len(rows) > EK4_SATIR + 1:
            out.append(f'\n(ilk {EK4_SATIR} satır gösterildi; toplam {len(rows) - 1})')
        out.append('')
    if not found:
        out.append('Başvuru tarihine kadar Deney A, B ve C ölçümü yapılmadı; bu yüzden ham veri tablosu yoktur.')
    return '\n'.join(out) + '\n'


# wear-comfort.json 'assumptions' anahtarları -> ekte basılan Türkçe ad; yeni anahtar kendi adıyla basılır
VARSAYIM = {
    'wrist_circumference_mm': 'Bilek çevresi (mm)', 'wrist_depth_to_breadth': 'Bilek derinlik/genişlik oranı',
    'wrist_depth_to_breadth_sensitivity': 'Duyarlılık için taranan derinlik/genişlik sınırları',
    'tissue_winkler_kPa_per_mm': 'Doku sertliği, Winkler modeli (kPa/mm)', 'strap_tension_N': 'Kayış gerginliği (N)',
    'walking_lateral_accel_m_s2': 'Yürürken yanal ivme (m/s²)', 'skin_strap_friction': 'Cilt–kayış sürtünme katsayısı',
    'strap_center_proximal_to_wrist_crease_mm': 'Kayış ortasının bilek çizgisine uzaklığı (mm)',
    'finger_width_clearance_mm': 'Bir parmak eni boşluk (mm)', 'finger_rule_note': 'Parmak eni kuralı',
    'pressure_limits_kPa': 'Basınç sınırları (kPa)', 'height_definition': 'Yükseklik tanımı', 'gap_definition': 'Boşluk tanımı',
    'F_P5': 'kadın %5', 'F_P50': 'kadın %50', 'M_P50': 'erkek %50', 'M_P95': 'erkek %95', 'source': 'kaynak',
    'siki': 'sıkı', 'gunluk_hedef_ortalama': 'günlük hedef, ortalama', 'kilcal_kapanma_tepe': 'kılcal kapanma, tepe',
}


def deger(v):
    if isinstance(v, dict):
        return '; '.join(f'{VARSAYIM.get(k, k)}: {deger(x)}' for k, x in v.items())
    if isinstance(v, list):
        return ' ve '.join(deger(x) for x in v)
    return str(v).replace('.', ',') if isinstance(v, float) else str(v)


def ek5():
    d = json.loads((ROOT / 'mechanical/v84-hissedilmez/wear-comfort.json').read_text(encoding='utf-8'))
    out = [separator(5, 'Konfor modeli varsayımları ve 45 bilek sonuç tablosu')]
    a = d.get('assumptions', {})
    if a:
        out.append('**Varsayımlar**\n')
        for k, v in list(a.items())[:20]:
            out.append(f'- {VARSAYIM.get(k, k)}: {deger(v)}')
        out.append('')
    out.append('**Bedenle eşleşmiş tepe basınç ve herkese tek beden (M) karşılaştırması (rahat kayış)**\n')
    out.append('| Bilek çevresi (mm) | Derinlik/genişlik | Sırt yarıçapı (mm) | Seçilen beden | Tepe (kPa) | Ortalama (kPa) | Sıkı kayış tepe (kPa) | Tek beden M tepe (kPa) |')
    out.append('| :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |')
    for r in sorted(d['size_matched']['rows'], key=lambda r: (r['wrist_mm'], r['depth_to_breadth'])):
        out.append(f'| {tr(r["wrist_mm"])} | {tr(r["depth_to_breadth"], 2)} | {tr(r["dorsal_radius_mm"])} | {r["size"]} '
                   f'| {tr(r["p_peak_kPa"], 2)} | {tr(r["p_mean_kPa"], 2)} | {tr(r["p_peak_tight_kPa"], 2)} '
                   f'| {tr(r["all_sizes_peak_kPa"]["M"], 2)} |')
    return '\n'.join(out) + '\n'


def blank_fields(text):
    """Formun doldurulacak yeri ekte boş alan gibi görünür: ⟦DOLDUR: tarih⟧ -> [……… (tarih)]; koşullu cümle yalnız köşeli parantez alır."""
    def field(m):
        todo, note = m[1] or not m[2], m[2].strip()
        return f'[……… ({note})]' if todo and note else '[………]' if todo else f'[{note}]'
    return re.sub(r'⟦(DOLDUR)?:?([^⟧]*)⟧', field, text)


def ek6():
    out = [separator(6, 'Görüşme formu, gönüllü katılım ve veli onam formu şablonları',
                     'Şablonlardır; izin alındıktan sonra doldurulur. Alınan izin belgeleri bu ekin sonuna eklenir.')]
    for name in ('GORUSME_FORMU.md', 'GONULLU_KATILIM_FORMU.md', 'VELI_ONAM_FORMU.md'):
        p = DOCS / 'etik' / name
        if p.exists():
            body = re.sub(r'\[([^\]\n]+)\]\([^)\n]+\)', r'\1', p.read_text(encoding='utf-8'))   # bağlantı basılı kâğıtta işe yaramaz
            body = re.sub(r'\n(?=\*\*[^*\n]+:\*\*)', '\n\n', blank_fields(body))   # "**Yürütenler:**" kendi satırında kalsın
            body = '\n'.join(('## ' + ln[2:]) if ln.startswith('# ') else ln for ln in body.split('\n'))
            if len(out) > 1:
                out.append('---\n')   # her form yeni sayfada
            out.append(body)
            out.append('')
    return '\n'.join(out) + '\n'


def ek7():
    p = DOCS / 'PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md'
    txt = p.read_text(encoding='utf-8')
    part = txt.split('## 2. Karar günlüğü')[1] if '## 2. Karar günlüğü' in txt else txt
    rows = part.split('\n')[1:]
    empty = [ln for ln in rows if ln.startswith('|') and '⟦' in ln]
    if empty:
        print(f'UYARI: günlükte doldurulmamış {len(empty)} satır var; Ek 7\'ye konmadı.')
    part = '\n'.join(ln for ln in rows if ln not in empty)
    return separator(7, 'Proje günlüğünden seçilmiş tasarım kararları') + part + '\n'


def gs_shrink(src, dst):
    gs = shutil.which('gs')
    if not gs:
        shutil.copy(src, dst)
        return dst
    subprocess.run([gs, '-q', '-dNOPAUSE', '-dBATCH', '-dSAFER', '-sDEVICE=pdfwrite', '-dCompatibilityLevel=1.5',
                    '-dPDFSETTINGS=/ebook', '-dColorImageResolution=110', '-dGrayImageResolution=110',
                    f'-sOutputFile={dst}', str(src)], check=True)
    return dst


def main():
    if not shutil.which('pdfunite'):
        sys.exit('pdfunite (poppler-utils) gerekli.')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='rehber-ek-') as tmp:
        w = Path(tmp)
        parts = [md_to_pdf(cover(), w, 'kapak'),
                 md_to_pdf(separator(1, EKLER[0][1]), w, 'ek1')]
        if BOM_PDF.exists():
            parts.append(BOM_PDF)
        parts.append(md_to_pdf(separator(2, EKLER[1][1]), w, 'ek2'))
        if GUIDE_PDF.exists():
            parts.append(gs_shrink(GUIDE_PDF, w / 'montaj_kucuk.pdf'))
        parts.append(md_to_pdf(ek3(), w, 'ek3'))
        parts.append(md_to_pdf(ek4(), w, 'ek4'))
        parts.append(md_to_pdf(ek5(), w, 'ek5'))
        parts.append(md_to_pdf(ek6(), w, 'ek6'))
        parts.append(md_to_pdf(ek7(), w, 'ek7'))
        subprocess.run(['pdfunite', *map(str, parts), str(OUT)], check=True)
    size = OUT.stat().st_size
    pages = rapor_docx.pages(OUT)
    ok = size <= LIMIT and len(OUT.name) <= 25
    print(f'{OUT} — {pages} sayfa, {size / 1024 / 1024:.2f} MB, ad {len(OUT.name)} karakter '
          + ('✓' if ok else '⚠ SINIR AŞILDI (≤ 10 MB, ad ≤ 25 karakter)'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
