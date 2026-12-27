"""Kareden taşan sayı söylenmez (services/ocr/cut_frame.py). Tesseract ve Gemma sahte; kutular elle yazıldı."""
import contextlib
import datetime
import io
import os
import secrets
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services/ocr'), str(ROOT / 'tests/service')]
import ollama_fakes  # noqa: E402,F401  (model tiers off unless set)
import app  # noqa: E402
import cut_frame  # noqa: E402
import service  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

SIZE = (1600, 1200)
LEFT = 'Yazının solu kadraj dışında'
RIGHT = 'Yazının sağı kadraj dışında'
STEADY = app.retake_hint('hold_steady', 'yetiskin')


def row(top, height, *pieces):
    """[(left, text)] -> the words of one line; a letter is 0.6 of its height wide."""
    return [(left, top, int(0.6 * height * len(text)), height, 95.0, text) for left, text in pieces]


def meta(*rows, size=SIZE, angle=0, **more):
    return {'layout': {'words': [w for words in rows for w in words], 'size': size, 'angle': angle}, **more}


class BoxTest(unittest.TestCase):
    def test_a_number_at_the_side_may_be_a_piece_of_a_longer_one(self):
        """148,75 TL -> 48,75 TL; the label's other lines stand in the middle."""
        there = meta(row(100, 60, (500, 'PEYNİR')), row(400, 100, (2, '48,75'), (330, 'TL')))
        self.assertTrue(cut_frame.is_cut('48,75 TL', there))
        self.assertEqual(cut_frame.without_cut('PEYNİR\n48,75 TL', there).split(), ['PEYNİR', 'TL'])

    def test_a_number_in_the_middle_stays(self):
        there = meta(row(100, 60, (2, 'PEYNİR')), row(400, 100, (500, '48,75'), (830, 'TL')))
        self.assertFalse(cut_frame.is_cut('48,75 TL', there))
        self.assertEqual(cut_frame.without_cut('48,75 TL', there), '48,75 TL')

    def test_the_same_number_away_from_the_edge_is_enough(self):
        there = meta(row(100, 100, (2, '48,75')), row(400, 100, (500, '48,75')))
        self.assertFalse(cut_frame.is_cut('48,75 TL', there))

    def test_a_short_number_elsewhere_is_another_number(self):
        """"250 mg" cut to "50 mg" beside "50 film tablet": that 50 says nothing about the dose."""
        for value, other in (('50 mg', 'film'), ('20 mg', 'tablet'), ('50 TL', 'gram')):
            number, unit = value.split()
            there = meta(row(100, 100, (3, number), (150, unit)), row(400, 60, (500, number), (640, other)))
            self.assertTrue(cut_frame.is_cut(value, there), value)
            self.assertNotIn(number, cut_frame.without_cut(f'{value}\n{number} {other}', there))

    def test_what_is_left_of_a_half_digit(self):
        """It is read as nothing (a gap of a digit's width) or as a stray mark."""
        self.assertTrue(cut_frame.is_cut('8,75 TL', meta(row(400, 100, (70, '8,75')))))
        self.assertTrue(cut_frame.is_cut('8,75 TL', meta(row(400, 100, (0, '|'), (75, '8,75')))))
        self.assertFalse(cut_frame.is_cut('8,75 TL', meta(row(400, 100, (0, 'FİYAT'), (330, '8,75')))))

    def test_a_date_and_a_number_in_pieces(self):
        there = meta(row(400, 100, (2, '5.03.'), (320, '2027')))
        for said in ('05.03.2027', '5.03.2027'):
            self.assertTrue(cut_frame.is_cut(said, there), said)
        self.assertTrue(cut_frame.is_cut('15.03.2020', meta(row(400, 100, (1100, '15.03'), (1475, '20')))))

    def test_a_date_printed_with_spaces(self):
        """15 - 03 - 2027 -> "5 - 03 - 2027"."""
        there = meta(row(400, 60, (400, 'SKT:')), row(600, 100, (2, '5'), (110, '-'), (210, '03'), (370, '-'), (470, '2027')))
        for said in ('5 - 03 - 2027', '5-03-2027', '05.03.2027'):
            self.assertTrue(cut_frame.is_cut(said, there), said)

    def test_a_number_ends_with_its_line(self):
        there = meta(row(100, 100, (1415, '95,')), row(400, 100, (400, '2.'), (600, 'Nohut')))
        self.assertEqual(cut_frame.without_cut('Fasulye 95,\n2. Nohut 85,00', there).splitlines(), ['Fasulye  ,', '2. Nohut 85,00'])

    def test_a_unit_that_goes_on_outside(self):
        """297,50 TL/kg -> 297,50 TL is not the price of the thing."""
        self.assertTrue(cut_frame.is_cut('297,50 TL', meta(row(400, 100, (1090, '297,50'), (1475, 'TL')))))
        self.assertFalse(cut_frame.is_cut('297,50 TL', meta(row(400, 100, (890, '297,50'), (1275, 'TL')))))

    def test_a_price_whose_name_starts_outside(self):
        """"Kilogram fiyatı 297,50 TL" -> "yatı 297,50 TL": the price of a kilo was told as the price of the thing."""
        self.assertTrue(cut_frame.is_cut('297,50 TL', meta(row(400, 60, (0, 'yatı'), (170, '297,50'), (410, 'TL')))))
        self.assertTrue(cut_frame.is_cut('297,50 TL', meta(row(400, 60, (0, 'yatı'), (170, '297,50TL')))))
        self.assertTrue(cut_frame.is_cut('297,50 TL', meta(row(400, 60, (0, 'yatı'), (170, '₺297,50')))))
        for whole in (meta(row(400, 60, (0, 'YNİR')), row(600, 100, (500, '297,50'), (900, 'TL'))),      # another line
                      meta(row(400, 60, (90, 'Fiyatı'), (330, '297,50'), (570, 'TL')))):      # its name is whole
            self.assertFalse(cut_frame.is_cut('297,50 TL', whole))
        for left in ('T', 'g', 'fiyatı'):      # "ESKİ FİYA(T)", "K(g) fiyatı": one letter is enough
            self.assertTrue(cut_frame.is_cut('749,90 TL', meta(row(400, 60, (0, left), (300, '749,90'), (560, 'TL')))), left)
        self.assertFalse(cut_frame.is_cut('500 mg', meta(row(400, 60, (0, 'NEME'), (170, 'İLACI'), (380, '500'), (520, 'mg')))))

    def test_a_medicine_dose(self):
        self.assertTrue(cut_frame.is_cut('50 mg', meta(row(400, 100, (3, '50'), (150, 'mg')))))
        self.assertTrue(cut_frame.is_cut('50 mg, Günde 2 kez', meta(row(400, 100, (3, '50mg')), row(600, 50, (500, 'Günde'), (700, '2')))))

    def test_a_lone_digit_elsewhere_is_no_evidence(self):
        """The "5" of a list at the edge says nothing about 5,75."""
        self.assertFalse(cut_frame.is_cut('5,75 TL', meta(row(100, 50, (2, '5')), row(400, 100, (500, '5,75')))))
        self.assertFalse(cut_frame.is_cut('15,75 TL', meta(row(100, 50, (2, '5')), row(400, 100, (500, '1S,75')))))

    def test_the_photo_decides_when_the_number_only_stands_near_the_edge(self):
        words = row(400, 100, (80, '48,75'))
        page = Image.new('RGB', SIZE, 'white')
        ImageDraw.Draw(page).rectangle((90, 410, 370, 490), fill='black')
        ImageDraw.Draw(page).rectangle((130, 420, 330, 480), fill='white')
        layout = meta(words)['layout']
        self.assertEqual(cut_frame.cut_words(layout, page), [])
        ImageDraw.Draw(page).rectangle((0, 430, 25, 470), fill='black')      # a piece of a digit
        self.assertEqual([side for _, side in cut_frame.cut_words(layout, page)], ['left'])
        self.assertEqual(len(cut_frame.cut_words(layout)), 1)                # without the photo: careful

    def test_a_label_on_a_dark_table_is_not_cut(self):
        """The strip between the number and the edge of the photo is the table, not print."""
        page = Image.new('RGB', SIZE, (40, 30, 25))
        draw = ImageDraw.Draw(page)
        draw.rectangle((40, 200, 1500, 900), fill='white')
        draw.rectangle((90, 410, 370, 490), fill='black')
        draw.rectangle((130, 420, 330, 480), fill='white')
        layout = meta(row(400, 100, (80, '48,75')))['layout']
        self.assertEqual(cut_frame.cut_words(layout, page), [])
        draw.rectangle((0, 200, 60, 900), fill='white')
        draw.rectangle((0, 400, 14, 500), fill='black')      # the stem of a "1": as dark, but no higher than the number
        self.assertEqual([side for _, side in cut_frame.cut_words(layout, page)], ['left'])

    def test_a_finger_beside_a_number_may_cover_a_digit(self):
        """It reaches from the edge of the photo to the number, at its height only: "(3)7,5 mg" (27 Dec 2026)."""
        def cut(covered, number=(500, 400, 300, 100), paper=235, print_=25, finger=150, box=None):
            photo = Image.new('L', SIZE, paper)
            draw = ImageDraw.Draw(photo)
            for x in range(0, SIZE[0], 3):      # paper is never one grey
                draw.line((x, 0, x, SIZE[1]), fill=paper + 4)
            draw.polygon(covered, fill=finger) if len(covered) > 4 else draw.rectangle(covered, fill=finger)
            if box:
                draw.rectangle(box, outline=print_, width=6)
            left, top, w, h = number
            for x in range(left, left + w, 40):      # the strokes of the digits
                draw.rectangle((x, top, x + 14, top + h), fill=print_)
            return [side for _, side in cut_frame.cut_words(meta([(*number, 95.0, '7,5')])['layout'], photo.convert('RGB'))]
        self.assertEqual(cut((0, 330, 485, 570)), ['finger'])
        self.assertEqual(cut((815, 330, 1600, 570)), ['finger'])
        self.assertEqual(cut((0, 330, 485, 1200)), ['finger'])                             # it comes from below
        self.assertEqual(cut((0, 330, 485, 570), paper=30, print_=235), ['finger'])      # light print on a dark label
        self.assertEqual(cut((0, 330, 485, 570), finger=60), ['finger'])                  # a dark finger or a glove
        self.assertEqual(cut((0, 330, 430, 570)), [])         # beside the number, not on it
        self.assertEqual(cut((870, 330, 1600, 570)), [])
        self.assertEqual(cut((300, 330, 485, 570)), [])       # a colour block of the label: the paper goes on behind it
        self.assertEqual(cut((0, 0, 485, 1200)), [])          # a table along the label, straight or tilted by 7 degrees
        self.assertEqual(cut((0, 0, 440, 0, 588, 1200, 0, 1200), number=(510, 400, 300, 100)), [])
        self.assertEqual(cut((0, 0, 0, 0), box=(480, 380, 820, 520)), [])      # a frame drawn around the price

    def test_a_covered_number_asks_to_move_the_finger(self):
        words = row(400, 100, (500, '7,5')) + row(600, 60, (500, 'tablet'))
        there = {'layout': {'words': words, 'size': SIZE, 'angle': 0}, 'cut': [(words[0], 'finger')]}
        self.assertTrue(cut_frame.is_cut('7,5 mg', there))
        said = cut_frame.guard('Doz 7,5 mg.', there, 'yetiskin')
        self.assertNotIn('7,5', said)
        self.assertIn(cut_frame.FINGER, said)
        there['cut'].append((words[1], 'left'))      # a cut number too: the way to turn is said
        self.assertIn(LEFT, cut_frame.way(there, 'yetiskin'))

    def test_the_total_of_a_receipt_is_on_its_own_line(self):
        """Tesseract reads the names and the amounts of a wide receipt as two columns: "TOPLAM" is followed by the first
        amount, and both passes say "Tutar 12,50 TL" for a receipt of 392,60 (27 Dec 2026)."""
        def layout(*total):
            return meta(row(100, 40, (200, 'EKMEK'), (900, '12,50')), row(200, 40, (200, 'SÜT'), (900, '38,90')), row(300, 40, *total))['layout']
        receipt = layout((200, 'TOPLAM'), (900, '392,60'))
        self.assertTrue(cut_frame.not_the_total('12,50 TL', receipt))
        self.assertFalse(cut_frame.not_the_total('392,60 TL', receipt))
        self.assertTrue(cut_frame.not_the_total('12,50 TL', layout((200, 'TOPLAM'), (900, '392,'), (1000, '60'))))
        self.assertFalse(cut_frame.not_the_total('392,60 TL', layout((200, 'GENEL'), (400, 'TOPLAM:'), (900, '*392,60'), (1100, 'TL'))))
        def tilted(value, *total):      # 4 degrees: the amount of a row stands 50 px higher than its name
            rows = [w for n, amount in enumerate(('12,50', '38,90', '94,75')) for w in row(50 + 90 * n, 40, (900, amount))]
            return cut_frame.not_the_total(value, meta(rows, row(370, 40, (200, 'TOPLAM')), *total)['layout'])
        self.assertTrue(tilted('12,50 TL', row(320, 40, (900, '392,60'))))
        self.assertFalse(tilted('392,60 TL', row(320, 40, (900, '392,60'))))
        self.assertFalse(tilted('392,60 TL', row(460, 60, (200, '392,60'))))      # a till's screen: the amount below the word
        self.assertTrue(cut_frame.not_the_total('12,50 TL', layout((200, 'TOPLAM'))))      # the total itself was not read
        self.assertFalse(tilted('7,77 TL'))                                       # not found on the page: nothing to go by
        for other in (((200, 'Toplam'), (420, 'yağ'), (900, '3,50'), (1050, 'g')), ((200, 'KDV'), (900, '3,61')),
                      ((200, 'TOPLAM'), (420, 'KDV'), (900, '3,61'))):
            self.assertFalse(cut_frame.not_the_total('12,50 TL', layout(*other)), other)
        self.assertFalse(cut_frame.not_the_total('12,50 TL', None))

    def test_nothing_to_judge_by(self):
        for there in (None, {}, {'layout': None}, meta()):
            self.assertFalse(cut_frame.is_cut('48,75 TL', there))
            self.assertEqual(cut_frame.without_cut('48,75 TL', there), '48,75 TL')
            self.assertEqual(cut_frame.with_way('Cevap.', there, 'yetiskin'), 'Cevap.')
        self.assertIsNone(cut_frame.without_cut(None, meta(row(400, 100, (2, '48,75')))))      # the second reading failed


class GuardTest(unittest.TestCase):
    """The last look at what is said: whatever way the number came in."""
    there = meta(row(400, 100, (3, '50'), (150, 'mg')), row(600, 50, (500, '20'), (600, 'tablet')))

    def test_a_number_in_the_sentence(self):
        said = cut_frame.guard('Etikette yazan: 50 mg. İçinde 20 tablet var.', self.there, 'yetiskin')
        self.assertNotIn('50', said)
        self.assertIn('20 tablet', said)
        self.assertIn('Bazı sayıları doğrulayamadım', said)
        self.assertIn(LEFT, said)

    def test_a_number_in_words(self):
        for said in ('Bu elli miligram.', 'Fiyatı elli lira.', 'Tarihi sekiz nokta yirmi yirmi sekiz.', 'Bir buçuk litre süt.'):
            got = cut_frame.withhold(said, self.there)
            self.assertIn(app.WITHHELD, got, said)
            self.assertNotRegex(got, 'elli|sekiz|yirmi|buçuk')
        for said in ('İçinde yirmi tablet var.', 'Bir kutu ve bir bardak görünüyor.'):
            self.assertEqual(cut_frame.withhold(said, self.there), said)

    def test_a_cut_number_in_words_without_a_unit(self):
        """Real Gemma, 27 Dec 2026: "12 yaş" -> "İki yaş ve üzeri için", door 128 -> "yirmi sekiz", 19:30 -> "dokuz otuzda"."""
        def cut(text):
            return meta(row(400, 100, (3, text)))
        for text, said in (('2', 'İki yaş ve üzeri için.'), ('28', 'Daire numarası yirmi sekiz.'), ('28', 'Yirmisekizinci daire.'),
                           ('9:30', 'Otobüs saat dokuz otuzda kalkıyor.'), ('9:30', 'Saat dokuz buçukta.'),
                           ('5.03.2027', 'Beş Mart iki bin yirmi yedi.'), ('5.03.2027', '5 Mart 2027.'), ('4.03.2027', 'Mart ayının dördünde.')):
            got = cut_frame.withhold(said, cut(text))
            self.assertIn(app.WITHHELD, got, said)
            self.assertNotRegex(got.lower(), 'iki|yirmi|sekiz|dokuz|otuz|buçuk|beş|dörd|5|2027')
        for text, said in (('28', 'Masada iki kutu var.'), ('9:30', 'Bir otobüs, yanında üç kişi.'), ('5.03.2027', 'Günde 3 kez.'),
                           ('1', 'Bir kutu görünüyor.'), ('2', 'İkili koltuk, yedirilen kedi.'), ('28', 'Daire kapısı, zili solda.')):
            self.assertEqual(cut_frame.withhold(said, cut(text)), said)

    def test_only_numbers_the_other_reading_has(self):
        self.assertEqual(cut_frame.withhold('20 tablet, 15.03.2027', self.there, 'SKT 15.03.2027 20 tablet'), '20 tablet, 15.03.2027')
        self.assertEqual(cut_frame.withhold('20 tablet, 15.03.2027', self.there, '20 tablet'), f'20 tablet, {app.WITHHELD}')

    def test_a_whole_frame_is_left_alone(self):
        whole = meta(row(400, 100, (500, '50'), (700, 'mg')))
        for said in ('Etikette yazan: 50 mg.', 'Bu elli miligram.', ''):
            self.assertEqual(cut_frame.guard(said, whole, 'yetiskin', ''), said)


class WayTest(unittest.TestCase):
    def test_it_takes_the_place_of_hold_it_steady(self):
        there = meta(row(400, 100, (2, '48,75')))
        said = cut_frame.with_way(f'Fiyatı doğrulayamadım. {STEADY}', there, 'yetiskin')
        self.assertIn(LEFT, said)
        self.assertNotIn(STEADY, said)
        self.assertEqual(cut_frame.with_way(said, there, 'yetiskin'), said)      # once

    def test_every_side_in_the_direction_of_the_photo(self):
        def aim(left, top, angle, size=SIZE):
            hint = cut_frame.way(meta(row(top, 100, (left, '48,75')), angle=angle, size=size), 'yetiskin')
            return next(side for side, text in app._FRAMING_HINTS['yetiskin'].items() if text == hint)
        self.assertEqual([aim(2, 500, 0), aim(1290, 500, 0), aim(600, 5, 0), aim(600, 1095, 0)], ['left', 'right', 'up', 'down'])
        self.assertEqual([aim(2, 500, 180), aim(1290, 500, 180)], ['right', 'left'])      # the label is held upside down
        # turned a quarter to be read: PIL's rotate(90) takes the photo's top to the left
        self.assertEqual([aim(2, 800, 90, (1200, 1600)), aim(2, 800, 270, (1200, 1600))], ['up', 'down'])

    def test_the_side_that_was_cut_not_the_nearest_one(self):
        """"148,75 TL/kg" cut on the right: the price stands nearer to the left edge."""
        there = meta(row(400, 100, (60, '148,75'), (480, 'TL')), size=(640, 1200))
        photo = Image.new('RGB', (640, 1200), 'white')
        self.assertEqual([side for _, side in cut_frame.cut_words(there['layout'], photo)], ['right'])
        self.assertIn(RIGHT, cut_frame.way({**there, 'cut': cut_frame.cut_words(there['layout'], photo)}, 'yetiskin'))
        both = meta(row(400, 100, (2, '48,75')), row(700, 100, (1290, '48,75')))
        self.assertIn('sığmıyor', cut_frame.way(both, 'yetiskin'))

    def test_the_framing_coach_has_the_first_word(self):
        there = meta(row(400, 100, (2, '48,75')), framing={'aim': 'farther'})
        self.assertIn('sığmıyor', cut_frame.way(there, 'yetiskin'))


class ReadingTest(unittest.TestCase):
    """The whole reading of app.Engine; both Tesseract passes see the same words, as in a cut photo."""

    def engine(self, rows, installed=True, **options):
        words = [w for words in rows for w in words]
        text = '\n'.join(' '.join(w[5] for w in words) for words in rows)
        engine = app.Engine(offline_check=True, **options)

        def tesseract(image, root, name, with_words=False, **kwargs):
            return (text, words) if with_words else text
        engine._run_tesseract = tesseract
        engine.line_reader.available = lambda: False
        return cut_frame.install_engine(engine) if installed else engine

    def ask(self, engine, question=''):
        photo = io.BytesIO()
        Image.radial_gradient('L').resize(SIZE).convert('RGB').save(photo, 'JPEG')
        return engine.ask(photo.getvalue(), question=question, read_mode='smart', cloud_consent=False,
                          today=datetime.date(2026, 12, 27))

    PRICE = (row(100, 60, (400, 'SÜZME'), (650, 'PEYNİR'), (950, '500'), (1080, 'g')), row(300, 150, (2, '48,75'), (500, 'TL')),
             row(600, 50, (400, 'Üretim'), (650, 'yeri:'), (850, 'Bursa')))

    def test_the_price_is_not_said_and_the_way_is(self):
        for question in ('', 'Fiyatı ne kadar?'):
            with self.subTest(question):
                self.assertIn('48,75', self.ask(self.engine(self.PRICE, installed=False), question)['answer'])      # as it was
                got = self.ask(self.engine(self.PRICE), question)
                self.assertNotIn('48,75', got['answer'])
                self.assertIn(LEFT, got['answer'])
                self.assertNotIn(STEADY, got['answer'])
                self.assertNotEqual(got['offline_check'], 'agree')
                self.assertNotIn('48,75', got['first_sentence'])
                self.assertNotIn('48,75', got.get('full_text') or '')
        self.assertIn('500 g', self.ask(self.engine(self.PRICE))['answer'])      # what is whole is still said

    def test_a_whole_label_is_read_as_before(self):
        whole = (row(100, 60, (400, 'SÜZME'), (650, 'PEYNİR')), row(300, 100, (500, '148,75'), (900, 'TL')))
        for question in ('', 'Fiyatı ne kadar?'):
            with self.subTest(question):
                got, before = (self.ask(self.engine(whole, installed=on), question) for on in (True, False))
                self.assertIn('148,75', got['answer'])
                self.assertEqual({k: v for k, v in got.items() if k != 'timing_ms'}, {k: v for k, v in before.items() if k != 'timing_ms'})

    def test_a_receipt_read_in_columns(self):
        rows = [row(100, 40, (200, 'EKMEK')), row(200, 40, (200, 'SÜT')), row(300, 40, (200, 'TOPLAM')),
                row(100, 40, (900, '12,50')), row(200, 40, (900, '38,90')), row(300, 40, (900, '392,60'))]
        for question in ('', 'Fiyatı ne kadar?', 'Toplam ne kadar?'):
            with self.subTest(question):
                self.assertIn('12,50 TL', self.ask(self.engine(rows, installed=False), question)['answer'])      # as it was
                got = self.ask(self.engine(rows), question)['answer']
                self.assertNotRegex(got, r'12,50 TL|TOPLAM\W+12,50')

    def test_the_same_photo_asked_twice(self):
        engine = self.engine(self.PRICE, enable_cache=True)
        for question in ('', 'Fiyatı ne kadar?', ''):
            self.assertNotIn('48,75', self.ask(engine, question)['answer'])

    def test_gemma_and_tesseract_agree_on_a_cut_price(self):
        class Describer:
            deadline_s = 5.0

            def status(self):
                return 'ok'

            def submit(self, *args, **kwargs):
                return object()

            def wait(self, future, timeout_s):
                return {'speech': 'Bir peynir etiketi, fiyatı 48,75 TL.', 'hazards': [], 'visible_text': 'SÜZME PEYNİR 48,75 TL',
                        'critical_values': [{'kind': 'price', 'value': '48,75 TL'}], 'confidence': 'high', 'retake_advice': 'none'}
        said = []
        for installed in (False, True):
            engine = self.engine(self.PRICE, installed)
            engine.scene = Describer()
            photo = io.BytesIO()
            Image.radial_gradient('L').resize(SIZE).convert('RGB').save(photo, 'JPEG')
            said.append(engine.describe(photo.getvalue(), cloud_consent=True)['answer'])
        self.assertIn('48,75', said[0])
        self.assertNotIn('48,75', said[1])
        self.assertIn(LEFT, said[1])
        self.assertNotIn('48,75', engine.last_read_confirmed)                   # "tekrar et" does not bring it back

    def describe_prices(self, prices, installed=True, profile='yetiskin', rows=None, speech='Bir raf etiketi.', more=()):
        class Describer:
            deadline_s = 5.0

            def status(self):
                return 'ok'

            def submit(self, *args, **kwargs):
                return object()

            def wait(self, future, timeout_s):
                return {'speech': speech, 'hazards': [], 'visible_text': ' '.join(prices),
                        'critical_values': [*({'kind': 'price', 'value': p} for p in prices), *more],
                        'confidence': 'high', 'retake_advice': 'none'}
        engine = self.engine(rows or (row(100, 60, (400, 'PEYNİR')), row(300, 100, (400, 'Fiyat:'), (780, '189,90'), (1160, 'TL')),
                                      row(600, 50, (400, 'Birim'), (560, 'fiyat'), (720, '316,50'), (920, 'TL/kg'))), installed)
        engine.scene = Describer()
        photo = io.BytesIO()
        Image.radial_gradient('L').resize(SIZE).convert('RGB').save(photo, 'JPEG')
        return engine.describe(photo.getvalue(), cloud_consent=True, profile=profile)['answer']

    def test_a_shelf_label_with_a_unit_price(self):
        """The price is verified, the amount per kilo is not: "Fiyat 189,90 TL. Fiyat iki okumada farklı çıktı; doğrulayamadım.
        Biraz yaklaştırıp tekrar dene." was said of almost every shelf label (27 Dec 2026)."""
        both, again = ['189,90 TL', '316,50 TL'], app.retake_hint('hold_steady', 'yetiskin')
        before = self.describe_prices(both, installed=False)
        self.assertIn('189,90 TL', before)
        self.assertIn('Fiyat iki okumada farklı çıktı', before)
        self.assertIn(again, before)
        after = self.describe_prices(both)
        self.assertIn('189,90 TL', after)
        self.assertNotIn('316,50', after)
        self.assertTrue(after.endswith(cut_frame.OTHER_AMOUNT['yetiskin']), after)
        self.assertNotIn('farklı çıktı', after)
        self.assertNotIn(again, after)
        self.assertIn(cut_frame.OTHER_AMOUNT['uzman'], self.describe_prices(both, profile='uzman'))
        self.assertEqual(self.describe_prices(both, profile='cocuk'), self.describe_prices(both, installed=False, profile='cocuk'))

    def test_a_price_that_is_not_verified_keeps_its_warning(self):
        for prices, more in ((['316,50 TL'], ()), (['199,90 TL'], ()), (['189,90 TL'], ())):
            self.assertEqual(self.describe_prices(prices, more=more), self.describe_prices(prices, installed=False, more=more), prices)
        date = [{'kind': 'expiry', 'value': '14.08.2027'}]      # something else is not verified: another photo may help
        said = self.describe_prices(['189,90 TL', '316,50 TL'], more=date)
        self.assertIn(cut_frame.OTHER_AMOUNT['yetiskin'], said)
        self.assertIn(app.retake_hint('hold_steady', 'yetiskin'), said)

    def test_a_cut_number_is_never_marked_as_verified(self):
        class Describer:
            deadline_s = 5.0

            def status(self):
                return 'ok'

            def submit(self, *args, **kwargs):
                return object()

            def wait(self, future, timeout_s):
                return {'speech': 'Kapıda 28 yazıyor.', 'hazards': [], 'visible_text': 'DAİRE 28 KAT 14',
                        'critical_values': [{'kind': 'door_number', 'value': '28'}, {'kind': 'other', 'value': '14'}],
                        'confidence': 'high', 'retake_advice': 'none'}
        for installed, want in ((False, [True, True]), (True, [False, True])):
            engine = self.engine((row(100, 60, (400, 'DAİRE')), row(300, 150, (2, '28')), row(600, 60, (500, 'KAT'), (650, '14'))), installed)
            engine.scene = Describer()
            photo = io.BytesIO()
            Image.radial_gradient('L').resize(SIZE).convert('RGB').save(photo, 'JPEG')
            got = engine.describe(photo.getvalue(), cloud_consent=True)
            self.assertEqual([c['verified'] for c in got['critical_values']], want)
        self.assertEqual(got['critical_values'][0]['status'], 'unconfirmed')
        self.assertNotIn('28', got['answer'])

    def test_the_service_has_it_and_the_experiment_does_not(self):
        with unittest.mock.patch.dict(os.environ, {'REHBER_TOKEN': secrets.token_hex(32)}):
            self.assertNotIn('_line_contradicts', vars(app.create_app().engine))
            self.assertIn('_line_contradicts', vars(service.create_app().engine))


class FlowingTest(unittest.TestCase):
    def test_a_sentence_over_two_lines_has_no_stop_inside(self):
        for heard, said in (('gömlek giymesini. rica ederiz.', 'gömlek giymesini rica ederiz.'), ('salonda ve. bahçede', 'salonda ve bahçede'),
                            ('Tören. Yapılacaktır.',) * 2, ('PEYNİR. 250 g. Tutar 48,75 TL.',) * 2, ('09.30. da',) * 2, ('Dr. ayşe',) * 2,
                            ('500 mg. ağızdan',) * 2, ('', ''), (None, '')):
            self.assertEqual(cut_frame.flowing(heard), said)


class CompareTest(unittest.TestCase):
    """scripts/tests/compare_edge_rule.py: the same photo with and without the rule, for the rehearsal's real photos."""
    engine = ReadingTest.engine

    def setUp(self):
        sys.path.insert(0, str(ROOT / 'scripts/tests'))
        self.addCleanup(sys.path.remove, str(ROOT / 'scripts/tests'))
        import compare_edge_rule
        self.tool = compare_edge_rule

    def test_it_shows_what_changed_and_only_that(self):
        with tempfile.TemporaryDirectory() as tmp:
            photo = Path(tmp) / 'F1.jpg'
            Image.radial_gradient('L').resize(SIZE).convert('RGB').save(photo, 'JPEG')
            for left, changed in ((2, 1), (500, 0)):
                rows, said = (row(100, 60, (500, 'PEYNİR')), row(400, 100, (left, '48,75'), (left + 320, 'TL'))), []
                with self.subTest(left):
                    engines = self.engine(rows, False), self.engine(rows, True)
                    self.assertEqual(self.tool.compare([str(photo)], engines, said.append), changed)
                    self.assertIn('FARKLI' if changed else 'aynı', said[0])
                    self.assertEqual(any('kuralsız: ' in s and '48,75' in s for s in said), bool(changed))

    def test_the_experiment_is_not_read_before_its_day(self):
        with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            self.tool.main([str(ROOT / 'release/deney-a/foto/F001.jpg')], engines=())
        self.assertIn('Deney A', err.getvalue())
        with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            self.tool.main([str(ROOT / 'release/deney-a-prova/foto/yok.jpg')], engines=())
        self.assertIn('dosya yok', err.getvalue())


if __name__ == '__main__':
    unittest.main()
