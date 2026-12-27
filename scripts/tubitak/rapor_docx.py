#!/usr/bin/env python3
"""PROJE_RAPORU.md → 2204-A şablon biçiminde DOCX (+ LibreOffice ile PDF) ve sayfa sayısı.

Şablon kuralları: Times New Roman 12 punto, her kenarda 2,5 cm boşluk, tek satır aralığı, iki yana yaslı.
Tablolar okunabilirlik için --tablo-punto (varsayılan 10) ile yazılır.
Doldurulmamış yer tutucular (⟦…⟧) kırmızı ve sarı vurgulu yazılır; kesin sürümde hiç kalmamalıdır.

Desteklenen Markdown: ##/### başlık, paragraf, **kalın**, *eğik*, - madde, 1. numaralı madde, > alıntı,
| tablo |, ![alt](göreli/yol.png) görsel; sonuna {8cm} yazılırsa o genişlikte basılır (yoksa 13 cm; boy en çok 10 cm).
Aynı satıra yazılan görseller yan yana konur; birlikte sayfaya sığmazlarsa orantılı küçülür.
JPG fotoğraflar dik çevrilir, küçültülür ve konum gibi gizli bilgileri (EXIF) silinerek eklenir.

Kullanım (python-docx gerekir):
  .tools/report-python/bin/python scripts/tubitak/rapor_docx.py            # DOCX + PDF + sayfa sayısı
  .tools/report-python/bin/python scripts/tubitak/rapor_docx.py --no-pdf
Çıktı: release/tubitak-2204a/REHBER_rapor.docx ve .pdf (release/ git dışıdır)
Ekibin veri/ekip_beyani.csv içindeki cevapları rapora işlenir; boş cevap hiçbir şeyi değiştirmez (ekip_beyani.py).
"""
import argparse
import io
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageOps

import ekip_beyani

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'docs/tubitak-2204a/PROJE_RAPORU.md'
OUT_DIR = ROOT / 'release/tubitak-2204a'
FONT = 'Times New Roman'
TEXT_WIDTH_CM = 16.0  # A4 eksi iki yanda 2,5 cm
CHAR_CM = 0.19  # 10 punto Times New Roman'da ortalama harf genişliği (kalın başlık payıyla)
CELL_PAD_CM = 0.4  # hücrenin sol ve sağ iç boşluğu
IMAGE_WIDTH_CM, IMAGE_MAX_HEIGHT_CM = 13.0, 10.0  # {8cm} yazılmayan görsel; dik fotoğraf sayfayı doldurmasın
PHOTO_MAX_PX = 1600
IMAGE_GAP_CM = 0.25  # yan yana iki görselin arası (bir boşluk harfi ve pay)
IMAGE_RE = r'!\[[^\]]*\]\(([^)]+)\)(?:\{(\d+(?:[.,]\d+)?)\s*cm\})?'
KEEP_ROWS = 9  # bu kadar satıra kadar tablo tek sayfada tutulur; 10 satırlık Tablo 4 bölünebilir (bütün atlayınca 21. sayfa açılıyordu)


def set_font(run, size=12, bold=None, italic=None):
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def add_inline(par, text, size=12, base_bold=False, base_italic=False):
    """**kalın**, *eğik* ve ⟦yer tutucu⟧ işle."""
    tokens = re.split(r'(\*\*[^*]+\*\*|\*[^*]+\*|⟦[^⟧]*⟧)', text)
    for tok in tokens:
        if not tok:
            continue
        bold, italic, hole = base_bold, base_italic, False
        if tok.startswith('**') and tok.endswith('**'):
            tok, bold = tok[2:-2], True
        elif tok.startswith('*') and tok.endswith('*') and len(tok) > 2:
            tok, italic = tok[1:-1], True
        elif tok.startswith('⟦'):
            hole = True
        # İç içe yer tutucu (kalın içinde) için ikinci geçiş
        parts = re.split(r'(⟦[^⟧]*⟧)', tok) if not hole else [tok]
        for part in parts:
            if not part:
                continue
            run = par.add_run(part)
            set_font(run, size, bold, italic)
            if part.startswith('⟦'):
                run.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
                run.font.highlight_color = WD_COLOR_INDEX.YELLOW


def para(doc, text='', align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, bold=False, italic=False, space_after=6,
         style=None, keep_next=False):
    p = doc.add_paragraph(style=style)
    p.alignment = align
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(0)
    pf.line_spacing = 1.0
    if keep_next:
        pf.keep_with_next = True
    if text:
        add_inline(p, text, size, bold, italic)
    return p


def add_page_number(section):
    fp = section.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run()
    for tag, txt in (('begin', None), (None, 'PAGE'), ('end', None)):
        if tag:
            el = OxmlElement('w:fldChar')
            el.set(qn('w:fldCharType'), tag)
        else:
            el = OxmlElement('w:instrText')
            el.set(qn('xml:space'), 'preserve')
            el.text = txt
        run._r.append(el)
    set_font(run, 10)


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear')
    sh.set(qn('w:color'), 'auto')
    sh.set(qn('w:fill'), hex_fill)
    tcPr.append(sh)


def column_widths(header, body, size):
    """Sütun genişlikleri (cm): önce en uzun sözcük sığar, kalan yer metin uzunluğuna göre paylaşılır."""
    char = CHAR_CM * size / 10
    least, wish = [], []
    for j, head in enumerate(header):
        cells = [head] + [r[j] for r in body if j < len(r)]
        cells = [re.sub(r'\*+', '', c) for c in cells]
        words = [len(w) for c in cells[1:] for w in c.split()] + [len(w) + 1 for w in cells[0].split()]  # başlık kalın
        least.append(max([4] + words) * char + CELL_PAD_CM)
        wish.append(max(least[-1], min(60, max(len(c) for c in cells)) * char + CELL_PAD_CM))
    if sum(wish) <= TEXT_WIDTH_CM or sum(least) >= TEXT_WIDTH_CM:
        base = wish if sum(wish) <= TEXT_WIDTH_CM else least
        return [w * TEXT_WIDTH_CM / sum(base) for w in base]
    share = (TEXT_WIDTH_CM - sum(least)) / (sum(wish) - sum(least))
    return [lo + (hi - lo) * share for lo, hi in zip(least, wish)]


def row_flag(row, tag):
    row._tr.get_or_add_trPr().append(OxmlElement(tag))


def add_table(doc, rows, size):
    header = [c.strip() for c in rows[0].strip().strip('|').split('|')]
    aligns = [c.strip() for c in rows[1].strip().strip('|').split('|')]
    body = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows[2:]]
    t = doc.add_table(rows=1 + len(body), cols=len(header))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_inline(c.paragraphs[0], h, size, base_bold=True)
        shade(c, 'E7EEF5')
    for i, r in enumerate(body, start=1):
        for j in range(len(header)):
            c = t.rows[i].cells[j]
            txt = r[j] if j < len(r) else ''
            a = aligns[j] if j < len(aligns) else ''
            c.paragraphs[0].alignment = (WD_ALIGN_PARAGRAPH.CENTER if a.startswith(':') and a.endswith(':')
                                         else WD_ALIGN_PARAGRAPH.LEFT)
            add_inline(c.paragraphs[0], txt, size)
    t.autofit = False
    widths = column_widths(header, body, size)
    for j, w in enumerate(widths):
        t.columns[j].width = Cm(w)
    # Başlık satırı her sayfada yinelenir ve sayfa sonunda yalnız kalmaz; satırlar ve kısa tablolar bölünmez.
    for row in t.rows:
        row_flag(row, 'w:cantSplit')
    row_flag(t.rows[0], 'w:tblHeader')
    for row in t.rows[:-1] if len(body) <= KEEP_ROWS else t.rows[:1]:
        for c in row.cells:
            c.paragraphs[0].paragraph_format.keep_with_next = True
    for row in t.rows:
        for j, c in enumerate(row.cells):
            c.width = Cm(widths[j])
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
    gap = doc.add_paragraph().paragraph_format   # tablo altı boşluk: boş 12 punto satır yerine 8 punto
    gap.space_after, gap.line_spacing = Pt(2), Pt(6)


def load_image(path, width_cm):
    """(eklenecek dosya, genişlik cm). Fotoğraf dik çevrilir, küçültülür, EXIF'i (konum, telefon) atılır."""
    try:
        im = Image.open(path)
        im.load()
    except OSError:
        raise SystemExit(f'Görsel okunamadı: {path}. Telefon HEIC kaydettiyse fotoğrafı JPG olarak kaydedin.')
    source = str(path)
    if im.format in ('JPEG', 'MPO'):
        im = ImageOps.exif_transpose(im).convert('RGB')
        im.thumbnail((PHOTO_MAX_PX, PHOTO_MAX_PX))
        clean = Image.new('RGB', im.size)
        clean.paste(im)
        source = io.BytesIO()
        clean.save(source, 'JPEG', quality=88)
        source.seek(0)
    return source, min(width_cm, IMAGE_MAX_HEIGHT_CM * im.width / im.height)


def build(src, out_docx, table_pt, page_numbers=True, md=None):
    """src'yi (ya da verilirse md metnini; görseller yine src'nin klasöründen) DOCX olarak yazar."""
    if md is None:
        md = src.read_text(encoding='utf-8')
    doc = Document()
    info = doc.core_properties   # dosya bilgisinde ad, okul ya da araç adı kalmasın
    info.author, info.last_modified_by, info.comments, info.language = 'Proje ekibi', '', '', 'tr-TR'
    name = re.search(r'\*\*Proje Adı \(Başlığı\):\*\* (.+)', md)
    info.title = name.group(1).strip() if name else src.stem
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    for side in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'):
        setattr(sec, side, Cm(2.5))
    st = doc.styles['Normal']
    st.font.name = FONT
    st.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
    st.font.size = Pt(12)
    if page_numbers:
        add_page_number(sec)

    lines = md.split('\n')
    i = 0
    section, new_page = '', False
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s == '---':   # sonraki başlık yeni sayfada başlar (formların imza bölümleri)
            new_page = True
            last = doc.paragraphs[-1] if doc.paragraphs else None
            if last is not None and not last.text and last._p.getnext() is doc.element.body.sectPr:
                last._p.getparent().remove(last._p)   # tablo sonrası boşluk dolu sayfadan taşıp boş sayfa açmasın
            i += 1
            continue
        if s.startswith('## '):
            title = s[3:].strip()
            section = title
            p = para(doc, title, align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True, space_after=6, keep_next=True)
            p.paragraph_format.page_break_before, new_page = new_page, False
            i += 1
            continue
        if s.startswith('### '):
            para(doc, s[4:].strip(), align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True, italic=False, space_after=4,
                 keep_next=True)
            i += 1
            continue
        if s.startswith('|'):
            block = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                block.append(lines[i])
                i += 1
            add_table(doc, block, table_pt)
            continue
        if re.fullmatch(rf'{IMAGE_RE}(?:\s+{IMAGE_RE})*', s):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_after = Pt(2)
            loaded = []
            for name, width in re.findall(IMAGE_RE, s):
                img = (src.parent / name).resolve()
                if img.exists():
                    loaded.append(load_image(img, float(width.replace(',', '.')) if width else IMAGE_WIDTH_CM))
                else:
                    add_inline(p, f'⟦görsel bulunamadı: {name}⟧')
            room = TEXT_WIDTH_CM - IMAGE_GAP_CM * (len(loaded) - 1)
            scale = min(1, room / sum(w for _, w in loaded)) if loaded else 1
            for n, (source, width) in enumerate(loaded):
                if n:
                    p.add_run(' ')
                shape = p.add_run().add_picture(source, width=Cm(width * scale))
                for side in ('distT', 'distB', 'distL', 'distR'):   # yazılmazsa LibreOffice 0,32 cm ekler, ikinci görsel alta kayar
                    shape._inline.set(side, '0')
            i += 1
            continue
        if s.startswith('> '):
            p = para(doc, s[2:], italic=True)
            p.paragraph_format.left_indent = Cm(1.0)
            p.paragraph_format.right_indent = Cm(1.0)
            p.paragraph_format.page_break_before, new_page = new_page, False
            i += 1
            continue
        mb = re.match(r'[-*] (.+)', s)
        mn = re.match(r'(\d+)\. (.+)', s)
        if mb or mn:
            p = para(doc, '', space_after=3)
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.5)
            add_inline(p, ('• ' if mb else f'{mn.group(1)}. ') + (mb.group(1) if mb else mn.group(2)))
            i += 1
            continue
        # Normal paragraf: ardışık satırları birleştir
        buf = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r'(#{2,3} |\||!\[|> |[-*] |\d+\. )', lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        text = ' '.join(buf)
        is_caption = re.match(r'\*\*(Tablo|Şekil) \d+\.\*\*', text)
        p = para(doc, text, space_after=8 if is_caption else 6,
                 keep_next=bool(is_caption and text.startswith('**Tablo')))
        if section == 'Kaynaklar':   # APA 7: asılı girinti, 1,27 cm
            p.paragraph_format.left_indent = Cm(1.27)
            p.paragraph_format.first_line_indent = Cm(-1.27)
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_docx)


def to_pdf(docx_path):
    soffice = shutil.which('soffice') or shutil.which('libreoffice')
    if not soffice:
        print('LibreOffice bulunamadı; PDF üretilmedi.')
        return None
    subprocess.run([soffice, '--headless', '--convert-to', 'pdf', '--outdir', str(docx_path.parent), str(docx_path)],
                   check=True, capture_output=True)
    pdf = docx_path.with_suffix('.pdf')
    return pdf if pdf.exists() else None


def pages(pdf):
    if not shutil.which('pdfinfo'):
        return None
    out = subprocess.run(['pdfinfo', str(pdf)], capture_output=True, text=True).stdout
    m = re.search(r'Pages:\s+(\d+)', out)
    return int(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--src', default=str(SRC))
    ap.add_argument('--out', default=str(OUT_DIR / 'REHBER_rapor.docx'))
    ap.add_argument('--tablo-punto', type=float, default=10)
    ap.add_argument('--no-pdf', action='store_true')
    args = ap.parse_args()
    out = Path(args.out)
    src = Path(args.src)
    try:
        md = ekip_beyani.rapor_metni(src) if src.resolve() == SRC else None
    except ekip_beyani.BeyanHatasi as e:
        print(f'HATA: {e}')
        return 1
    build(src, out, args.tablo_punto, md=md)
    print(f'DOCX: {out}')
    if not args.no_pdf:
        pdf = to_pdf(out)
        if pdf:
            n = pages(pdf)
            print(f'PDF: {pdf} — {n} sayfa' + ('' if n is None or n <= 20 else '  ⚠ 20 SAYFA SINIRI AŞILDI'))
            if n and n > 20:
                return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
