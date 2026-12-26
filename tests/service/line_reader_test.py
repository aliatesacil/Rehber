"""Critical-line reader (line_reader.py): an independent network contradicts a number both Tesseract channels misread."""
import os
import sys
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/ocr'))

import line_reader  # noqa: E402
from line_reader import (  # noqa: E402
    LineReader,
    contradicts,
    unrotated_box,
    upright_words,
    value_line_box,
    value_line_image,
)

MODEL = ROOT / '.tools/ocr-models/ch_PP-OCRv4_rec_infer.onnx'


def word(left, top, width, height, text, conf=95.0):
    return (left, top, width, height, conf, text)


class ContradictsTest(unittest.TestCase):
    def test_shared_tesseract_misread_is_contradicted(self):
        # benchmark_dual_reader.py seed 46, image 780: both Tesseract channels read 2,9 for 2,5
        self.assertTrue(contradicts('dosage', '2,9 mg', ' 2,5 mg kapsul ', 0.958))

    def test_same_value_never_contradicts(self):
        for kind, value, line in (
                ('dosage', '2,5 mg', '2.5 mg kapsul'), ('dosage', '500 mg', '500mg film tablet'),
                ('price', '410,69 TL', 'FIYAT:410.69TL'), ('price', '1.250,00 TL', 'FIYAT: 1250,00 TL'),
                ('price', '1250 TL', '1.250 TL'), ('expiry', '08/2028', 'SKT:08/2028'),
                ('expiry', '08/2028', 'SKT: 8/2028'), ('expiry', '31.10.2027', 'SonTuketimTarihi:31.10.2027'),
                ('expiry', '10/2027', 'SKT 31.10.2027')):
            self.assertFalse(contradicts(kind, value, line, 0.99), (kind, value, line))

    def test_low_confidence_or_empty_line_says_nothing(self):
        self.assertFalse(contradicts('dosage', '2,9 mg', '2,5 mg', 0.89))
        self.assertFalse(contradicts('dosage', '2,9 mg', '', 0.99))
        self.assertFalse(contradicts('dosage', '2,9 mg', None, 0.99))

    def test_other_numbers_on_the_line_are_not_a_contradiction(self):
        self.assertFalse(contradicts('dosage', '20 mg', 'UT: 08/2026', 1.0))
        self.assertFalse(contradicts('dosage', '20 mg', '8699672635252', 1.0))
        self.assertFalse(contradicts('price', '390,90 TL', 'Birim fiyat 781.80 TL/kg', 0.99))
        self.assertFalse(contradicts('dosage', '500 mg', '500 mg / 5 ml', 0.99))   # the same unit decides, not "5 ml"
        self.assertFalse(contradicts('expiry', '08/2028', 'UT 02/2025 SKT 08/2028', 0.99))

    def test_a_lost_separator_in_either_direction(self):
        # Tesseract lost the comma, the line shows it: ten times the dose
        self.assertTrue(contradicts('dosage', '25 mg', '2,5 mg tablet', 0.95))
        self.assertTrue(contradicts('price', '3345 TL', 'FIYAT:33,45TL', 0.95))
        # the line reader itself often loses marks ("1210.2027"): same digits, no mark = no evidence
        self.assertFalse(contradicts('dosage', '2,5 mg', '25 mg tablet', 0.95))
        self.assertFalse(contradicts('expiry', '12.10.2027', 'SonTuketimTarhi:1210.2027', 0.95))
        self.assertFalse(contradicts('expiry', '31.10.2027', 'nTuketimTarihi:31.102027', 0.95))

    def test_a_leading_zero_is_never_a_thousands_group(self):
        self.assertTrue(contradicts('dosage', '125 mg', '0.125 mg tablet', 0.95))
        self.assertFalse(contradicts('dosage', '0,125 mg', '0.125 mg tablet', 0.95))
        self.assertFalse(contradicts('dosage', '0,125 mg', '0125 mg tablet', 0.95))   # the reader lost the mark

    def test_wrong_year_or_month_is_contradicted(self):
        self.assertTrue(contradicts('expiry', '24.11.2097', 'nTiketimTarili 24.11.2027', 0.95))
        self.assertTrue(contradicts('expiry', '1/2027', 'SKT:11/2027', 0.95))

    def test_unknown_kind_or_unreadable_value(self):
        self.assertFalse(contradicts('allergen', 'süt', 'sut 5 mg', 0.99))
        self.assertFalse(contradicts('dosage', '', '5 mg', 0.99))


class TurnedFrameTest(unittest.TestCase):
    """The boxes are in the coordinates of the (scaled, turned) image Tesseract read; the crop is cut from the photo."""

    PHOTO = (900, 600)
    LINE = (200, 400, 500, 440)      # where "SKT: 08/2028" stands in the photo

    def photo(self):
        image = Image.new('RGB', self.PHOTO, (240, 240, 240))
        draw = ImageDraw.Draw(image)
        draw.rectangle(self.LINE, fill=(10, 10, 10))
        draw.rectangle((self.LINE[0], self.LINE[1], self.LINE[0] + 40, self.LINE[3]), fill=(250, 0, 0))   # its start
        return image

    def test_box_goes_back_to_the_unturned_image(self):
        w, h = 60, 40
        for angle in (0, 90, 180, 270):
            page = Image.new('L', (w, h), 0)
            ImageDraw.Draw(page).rectangle((10, 5, 29, 12), fill=255)      # box (10, 5, 30, 13)
            turned = page.rotate(angle, expand=True)
            self.assertEqual(unrotated_box(turned.getbbox(), (w, h), angle), (10, 5, 30, 13), angle)

    def test_the_line_is_cut_upright_from_the_photo_at_every_angle_and_scale(self):
        # The photo holds the page turned by `angle` away from upright; Tesseract read a half-size copy turned back.
        for angle in (0, 90, 180, 270):
            for scale in (1.0, 0.5):
                with self.subTest(angle=angle, scale=scale):
                    upright = self.photo()
                    photo = upright.rotate(-angle, expand=True)
                    size = (round(upright.width * scale), round(upright.height * scale))
                    left, top, right, bottom = (round(v * scale) for v in self.LINE)
                    middle = (left + right) // 2
                    words = [word(left, top, middle - left - 4, bottom - top, 'SKT:'),
                             word(middle, top, right - middle, bottom - top, '08/2028')]
                    line = value_line_image(photo, {'words': words, 'size': size, 'angle': angle}, '08/2028')
                    self.assertGreater(line.width, 4 * line.height)
                    self.assertAlmostEqual(line.width, 340, delta=6)       # 300 + half a line height on both sides
                    r, g, _b = line.getpixel((40, line.height // 2))       # the red start is on the left: not mirrored
                    self.assertGreater(r, 200)
                    self.assertLess(g, 60)

    def test_nothing_to_cut(self):
        layout = {'words': [word(10, 10, 50, 20, 'PAROL')], 'size': (450, 300), 'angle': 0}
        self.assertIsNone(value_line_image(self.photo(), layout, '08/2028'))   # the value is not in a box
        for missing in (None, {}, {**layout, 'words': []}):
            self.assertIsNone(value_line_image(self.photo(), missing, '08/2028'))
        self.assertIsNone(value_line_image(None, layout, 'PAROL'))

    def test_text_running_downwards_gets_upright_boxes(self):
        # Tesseract reads a page turned clockwise by itself; its boxes are then tall and thin.
        upright = [word(20, 30, 90, 20, 'Fiyat'), word(120, 30, 40, 20, '89,50'), word(20, 70, 90, 20, 'Değişim')]
        turned = [(300 - t - h, left, h, w, c, text) for left, t, w, h, c, text in upright]      # 400 x 300 page
        self.assertEqual(upright_words(turned, (300, 400)), (upright, (400, 300), 90))
        self.assertEqual(upright_words(upright, (400, 300)), (upright, (400, 300), 0))
        self.assertEqual(upright_words([], (400, 300)), ([], (400, 300), 0))
        self.assertEqual(upright_words([word(5, 5, 8, 20, '1')], (400, 300))[2], 0)     # one digit is always tall


class ValueLineBoxTest(unittest.TestCase):
    WORDS = [word(40, 40, 200, 40, 'PARODEX'), word(40, 100, 50, 40, '2,9'), word(100, 102, 60, 36, 'mg'),
             word(170, 100, 130, 40, 'kapsül'), word(40, 160, 220, 40, 'SKT:'), word(270, 160, 150, 40, '08/2028')]

    def test_box_covers_the_whole_line_with_margin(self):
        box = value_line_box(self.WORDS, '2,9 mg', (600, 300))
        self.assertLessEqual(box[0], 40)
        self.assertGreaterEqual(box[2], 300)
        self.assertGreater(box[1], 60)      # not the line above
        self.assertLess(box[3], 165)        # not the line below
        self.assertEqual(value_line_box(self.WORDS, '08/2028', (600, 300))[0] <= 40, True)

    def test_box_stays_inside_the_frame_and_missing_value_is_none(self):
        box = value_line_box([word(0, 0, 590, 290, '500'), word(0, 0, 5, 290, 'mg')], '500 mg', (600, 300))
        self.assertTrue(0 <= box[0] < box[2] <= 600 and 0 <= box[1] < box[3] <= 300)
        self.assertIsNone(value_line_box(self.WORDS, '750 mg', (600, 300)))
        self.assertIsNone(value_line_box([], '750 mg', (600, 300)))
        self.assertIsNone(value_line_box(self.WORDS, '', (600, 300)))


class ReaderTest(unittest.TestCase):
    def test_missing_model_or_runtime_is_unavailable_not_an_error(self):
        reader = LineReader('/yok/model.onnx')
        self.assertFalse(reader.available())
        self.assertEqual(reader.read(Image.new('RGB', (100, 30))), ('', 0.0))

    def test_a_crashing_session_reads_nothing(self):
        def boom(_batch):
            raise RuntimeError('onnx')
        reader = LineReader('/yok/model.onnx', infer=boom, characters=['5'])
        self.assertTrue(reader.available())
        self.assertEqual(reader.read(Image.new('RGB', (100, 30))), ('', 0.0))

    def test_ctc_decoding_and_input_shape(self):
        import numpy
        seen = []

        def infer(batch):
            seen.append(batch.shape)
            # classes: blank, '2', ',', '5', ' '
            steps = [0, 1, 1, 0, 2, 3, 3, 0, 3]
            out = numpy.full((1, len(steps), 5), 0.01, dtype=numpy.float32)
            for i, k in enumerate(steps):
                out[0, i, k] = 0.9
            return out
        text, conf = LineReader('', infer=infer, characters=['2', ',', '5']).read(Image.new('L', (300, 40), 255))
        self.assertEqual(text, '2,55')      # repeats collapse, a blank between them keeps both
        self.assertAlmostEqual(conf, 0.9, places=5)
        self.assertEqual(seen[0][:3], (1, 3, 48))

    def test_degenerate_images(self):
        import numpy
        reader = LineReader('', infer=lambda b: numpy.zeros((1, 1, 2), dtype=numpy.float32), characters=['1'])
        for size in ((1, 1), (2, 400), (6000, 10)):
            self.assertEqual(reader.read(Image.new('RGB', size))[0], '')

    @unittest.skipUnless(MODEL.is_file() and line_reader.runtime_available(), 'onnxruntime or the model is missing')
    def test_real_model_reads_numbers(self):
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 36)
        reader = LineReader(str(MODEL))
        for text in ('2,5 mg', 'SKT: 08/2028', '410,69 TL'):
            image = Image.new('RGB', (int(font.getlength(text)) + 40, 60), 'white')
            ImageDraw.Draw(image).text((20, 8), text, font=font, fill='black')
            got, conf = reader.read(image)
            self.assertEqual(got.replace(' ', '').replace('.', ','), text.replace(' ', '').replace('.', ','))
            self.assertGreater(conf, 0.9)


class EnvTest(unittest.TestCase):
    def test_default_reader_follows_the_environment(self):
        old = os.environ.get('REHBER_LINE_MODEL')
        try:
            os.environ['REHBER_LINE_MODEL'] = '/yok/x.onnx'
            self.assertFalse(line_reader.from_env().available())
            os.environ['REHBER_LINE_MODEL'] = ''
            self.assertFalse(line_reader.from_env().available())
        finally:
            if old is None:
                os.environ.pop('REHBER_LINE_MODEL', None)
            else:
                os.environ['REHBER_LINE_MODEL'] = old


if __name__ == '__main__':
    unittest.main()
