#!/usr/bin/env python3
"""rapor_docx.py tablo düzeni: sütun genişliği içeriğe göre, başlık satırı yinelenir, satır sayfada bölünmez.

python-docx yalnız .tools/report-python içindedir; başka yorumlayıcıda testler atlanır:
  .tools/report-python/bin/python -m unittest tests/tubitak/test_rapor_docx.py
"""
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/tubitak'))

try:
    from docx import Document
    from docx.oxml.ns import qn
    import numpy as np
    from PIL import Image
    import rapor_docx
except ImportError:  # python-docx yok
    rapor_docx = None

CIZELGE = ['| İş paketi | Başarı ölçütü | Tem | Ağu | Eyl | Eki | Kas | Ara | Oca |',
           '| :--- | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: |',
           '| 1. Problem tanımı, literatür ve rakip incelemesi | Gereksinim tablosu | ✓ | ✓ | | | | ✓ | |',
           '| 9. İzin başvuruları; görüşme ve kullanıcı denemesi hazırlığı | İzin belgeleri | | | | | | ● | ● |']


@unittest.skipIf(rapor_docx is None, 'python-docx yok')
class TableLayoutTest(unittest.TestCase):
    def table(self, rows):
        doc = Document()
        rapor_docx.add_table(doc, rows, 10)
        return doc.tables[0]

    def test_text_columns_are_wider_than_tick_columns(self):
        w = [c.width.cm for c in self.table(CIZELGE).columns]
        self.assertGreater(w[0], 4 * w[2])
        self.assertGreater(w[1], 2 * w[2])
        self.assertAlmostEqual(w[2], w[8], places=1)

    def test_table_fills_the_text_width_exactly(self):
        for rows in (CIZELGE, ['| Ölçü | Sonuç |', '| :--- | :--- |', '| Kütle / boyut | 1 |']):
            w = [c.width.cm for c in self.table(rows).columns]
            self.assertAlmostEqual(sum(w), rapor_docx.TEXT_WIDTH_CM, places=1)

    def test_longest_word_fits_its_column(self):
        w = rapor_docx.column_widths(['Ölçüt', 'A'], [['kullanılmadığında', 'uzun ' * 60]], 10)
        self.assertGreaterEqual(w[0], len('kullanılmadığında') * rapor_docx.CHAR_CM)

    def test_short_bold_header_is_not_broken(self):
        w = [c.width.cm for c in self.table(CIZELGE).columns]
        self.assertGreaterEqual(w[2], 1.1)  # "Tem" kalın, 10 punto + hücre boşluğu

    def test_bold_header_word_gets_extra_room(self):
        w = rapor_docx.column_widths(['Tohum', 'A'], [['6', 'uzun ' * 60]], 9)
        self.assertGreaterEqual(w[0], 1.4)  # 9 puntoda "Tohum" 1,26 cm sütunda bölünüyordu

    def test_short_table_stays_on_one_page(self):
        rows = self.table(CIZELGE).rows
        keep = [r.cells[0].paragraphs[0].paragraph_format.keep_with_next for r in rows]
        self.assertEqual(keep, [True, True, None])

    def test_long_table_may_continue_on_the_next_page(self):
        rows = self.table(CIZELGE[:2] + CIZELGE[2:3] * (rapor_docx.KEEP_ROWS + 1)).rows
        self.assertIsNone(rows[1].cells[0].paragraphs[0].paragraph_format.keep_with_next)

    def test_header_repeats_and_rows_do_not_split(self):
        rows = self.table(CIZELGE).rows
        self.assertIsNotNone(rows[0]._tr.trPr.find(qn('w:tblHeader')))
        self.assertTrue(rows[0].cells[0].paragraphs[0].paragraph_format.keep_with_next)
        for row in rows:
            self.assertIsNotNone(row._tr.trPr.find(qn('w:cantSplit')))



@unittest.skipIf(rapor_docx is None, 'python-docx yok')
class ReferenceIndentTest(unittest.TestCase):
    def test_only_the_reference_list_gets_an_apa_hanging_indent(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / 'r.md', Path(tmp) / 'r.docx'
            src.write_text('## Öneriler\n\nMetin.\n\n## Kaynaklar\n\nYazar, A. (2020). *Ad*.\n\n## Ekler\n\nEk metni.\n',
                           encoding='utf-8')
            rapor_docx.build(src, out, 10)
            fmt = {p.text: p.paragraph_format for p in Document(out).paragraphs}
        ref = fmt['Yazar, A. (2020). Ad.']
        self.assertAlmostEqual(ref.left_indent.cm, 1.27, places=2)
        self.assertAlmostEqual(ref.first_line_indent.cm, -1.27, places=2)
        for other in ('Metin.', 'Ek metni.', 'Kaynaklar'):
            self.assertIsNone(fmt[other].first_line_indent)


@unittest.skipIf(rapor_docx is None, 'python-docx yok')
class PageBreakTest(unittest.TestCase):
    def test_rule_starts_the_next_heading_on_a_new_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / 'r.md', Path(tmp) / 'r.docx'
            src.write_text('## Bir\n\nMetin.\n\n---\n\n## İki\n\n## Üç\n', encoding='utf-8')
            rapor_docx.build(src, out, 10)
            pages = {p.text: p.paragraph_format.page_break_before for p in rapor_docx.Document(str(out)).paragraphs}
        self.assertEqual([k for k, v in pages.items() if v], ['İki'])
        self.assertNotIn('---', pages)

    def test_no_empty_line_is_left_between_a_table_and_the_page_break(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / 'r.md', Path(tmp) / 'r.docx'
            src.write_text('## Bir\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n---\n\n## İki\n', encoding='utf-8')
            rapor_docx.build(src, out, 10)
            texts = [p.text for p in rapor_docx.Document(str(out)).paragraphs]
        self.assertEqual(texts, ['Bir', 'İki'])


@unittest.skipIf(rapor_docx is None, 'python-docx yok')
class DocumentInfoTest(unittest.TestCase):
    def test_file_info_has_the_title_but_no_tool_or_person_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / 'r.md', Path(tmp) / 'r.docx'
            src.write_text('**Proje Adı (Başlığı):** ÖRNEK: Bir Ad\n\n## Amaç\n\nMetin.\n', encoding='utf-8')
            rapor_docx.build(src, out, 10)
            info = Document(out).core_properties
        self.assertEqual((info.author, info.last_modified_by, info.comments), ('Proje ekibi', '', ''))
        self.assertEqual(info.title, 'ÖRNEK: Bir Ad')


@unittest.skipIf(rapor_docx is None, 'python-docx yok')
class ImageTest(unittest.TestCase):
    """The report must stay within 20 pages once the photo and the charts are in."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)

    def shape(self, markdown):
        src = self.dir / 'r.md'
        src.write_text('## Bulgular\n\n' + markdown + '\n', encoding='utf-8')
        rapor_docx.build(src, self.dir / 'r.docx', 10)
        self.doc = Document(self.dir / 'r.docx')
        shape = self.doc.inline_shapes[0]
        return round(shape.width.cm, 1), round(shape.height.cm, 1)

    def test_width_can_be_set_in_the_text(self):
        Image.new('RGB', (690, 630)).save(self.dir / 'c.png')
        self.assertEqual(self.shape('![Grafik](c.png){8cm}'), (8.0, 7.3))
        self.assertNotIn('8cm', ' '.join(p.text for p in self.doc.paragraphs))

    def test_default_width_stays_13_cm(self):
        Image.new('RGB', (1628, 1232)).save(self.dir / 'c.png')
        self.assertEqual(self.shape('![Şekil](c.png)'), (13.0, 9.8))

    def test_tall_image_is_limited_to_10_cm(self):
        Image.new('RGB', (1200, 1600)).save(self.dir / 'c.png')
        self.assertEqual(self.shape('![Foto](c.png)'), (7.5, 10.0))

    def test_phone_photo_is_upright_small_and_without_location(self):
        exif = Image.Exif()
        exif[0x0112] = 6                                    # stored lying down, to be shown turned 90 degrees
        exif[0x010F] = 'GIZLI-TELEFON'
        exif.get_ifd(0x8825)[1] = 'N'                       # GPS block
        Image.new('RGB', (4000, 3000), (90, 120, 60)).save(self.dir / 'foto.jpg', exif=exif)
        self.assertEqual(self.shape('![Foto](foto.jpg)'), (7.5, 10.0))
        blob = next(r.target_part.blob for r in self.doc.part.rels.values() if 'image' in r.reltype)
        inside = Image.open(io.BytesIO(blob))
        self.assertEqual(dict(inside.getexif()), {})
        self.assertNotIn(b'GIZLI-TELEFON', blob)
        self.assertLessEqual(max(inside.size), 1600)
        self.assertGreater(inside.height, inside.width)

    def test_two_images_on_one_line_stand_side_by_side(self):
        Image.new('RGB', (1628, 1232)).save(self.dir / 'a.png')
        Image.new('RGB', (1200, 1600)).save(self.dir / 'b.png')
        self.shape('![Çizim](a.png){9.5cm} ![Foto](b.png){5.5cm}')
        self.assertEqual([round(x.width.cm, 1) for x in self.doc.inline_shapes], [9.5, 5.5])
        holders = [p for p in self.doc.paragraphs if p._p.findall('.//' + qn('w:drawing'))]
        self.assertEqual(len(holders), 1)

    @unittest.skipUnless(shutil.which('soffice') and shutil.which('pdftoppm'), 'LibreOffice ya da pdftoppm yok')
    def test_side_by_side_images_share_the_same_rows_on_the_page(self):
        Image.new('RGB', (1000, 760), (255, 0, 0)).save(self.dir / 'a.png')
        Image.new('RGB', (900, 1200), (0, 0, 255)).save(self.dir / 'b.png')
        for markdown in ('![A](a.png){10cm} ![B](b.png){5.5cm}', '![A](a.png) ![B](b.png)'):
            self.shape(markdown)
            pdf = rapor_docx.to_pdf(self.dir / 'r.docx')
            subprocess.run(['pdftoppm', '-r', '30', '-png', '-singlefile', str(pdf), str(self.dir / 'page')], check=True)
            page = np.asarray(Image.open(self.dir / 'page.png').convert('RGB')).astype(int)
            red = (page[..., 0] > 200) & (page[..., 1] < 60) & (page[..., 2] < 60)
            blue = (page[..., 2] > 200) & (page[..., 1] < 60) & (page[..., 0] < 60)
            self.assertTrue(red.any() and blue.any())
            self.assertGreater((red.any(axis=1) & blue.any(axis=1)).sum(), 30, markdown)

    def test_side_by_side_images_never_wrap(self):
        Image.new('RGB', (1000, 500)).save(self.dir / 'a.png')
        self.shape('![A](a.png) ![B](a.png)')
        widths = [x.width.cm for x in self.doc.inline_shapes]
        self.assertAlmostEqual(widths[0], widths[1], places=2)
        self.assertLessEqual(sum(widths) + 0.2, rapor_docx.TEXT_WIDTH_CM)
        self.assertGreater(sum(widths), 15.0)

    def test_unreadable_photo_says_what_to_do(self):
        (self.dir / 'foto.heic').write_bytes(b'\x00\x00\x00 ftypheic')
        with self.assertRaisesRegex(SystemExit, 'JPG'):
            self.shape('![Foto](foto.heic)')


@unittest.skipIf(rapor_docx is None, 'python-docx yok')
class KadrajHatalariTest(unittest.TestCase):
    """Rapordaki 115 kadraj hatasının dağılımı ham sonuçtan çıkmalı."""

    def test_rapor_ham_sonucla_ayni(self):
        import rapor_sekilleri
        self.assertEqual(rapor_sekilleri.framing_errors((12, 13)), (64, {('farther', 'left'): 44, ('farther', 'right'): 7}))
        rapor = (ROOT / 'docs/tubitak-2204a/PROJE_RAPORU.md').read_text(encoding='utf-8')
        self.assertIn("115 hatanın 64'ünde hiç ipucu verilmedi", rapor)
        self.assertIn('44 kez sol, 7 kez sağ', rapor)


@unittest.skipIf(rapor_docx is None, 'python-docx yok')
class DeneyAGucuTest(unittest.TestCase):
    """Deney A'nın neyi gösteremeyeceği raporda da, 120/180 fotoğraflık hazır metinde de hesapla aynı olmalı."""

    def test_metinler_hesapla_ayni(self):
        import rapor_sekilleri
        belge = ROOT / 'docs/tubitak-2204a'
        rapor = (belge / 'PROJE_RAPORU.md').read_text(encoding='utf-8')
        yedek = (belge / 'OLCUM_YETISMEZSE.md').read_text(encoding='utf-8')
        for metin, okuma, oran, ust in ((rapor, 495, '2', '0,6'), (yedek, 220, '4', '1,4'), (yedek, 330, '3', '0,9')):
            self.assertEqual(f'{100 * rapor_sekilleri.en_az_model_hatasi(okuma):.0f}', oran)
            self.assertEqual(f'{300 / okuma:.1f}'.replace('.', ','), ust)
            self.assertIn(f"yaklaşık %{oran}'", metin)
            self.assertIn(f'yaklaşık %{ust}', metin)


if __name__ == '__main__':
    unittest.main()
