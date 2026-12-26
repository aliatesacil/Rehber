"""A spoken dose, price or date is the whole printed number or nothing: never a piece of a longer one.

Both OCR channels go through the same extractor, so a number cut by it ("2x0.125 mg" -> "125 mg", found on 21 Dec 2026)
agrees with itself and no second reading catches it. Same rules on the phone: SmartTextAnalyzer.java, smart_text_golden.tsv.
"""
import datetime
import random
import re
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app  # noqa: E402
import scene  # noqa: E402

TODAY = datetime.date(2026, 12, 5)
ASK = {'dosage': 'dozu kaç', 'price': 'fiyatı ne', 'expiry': 'son kullanma tarihi ne'}
NOT_SURE = {'dosage': 'Doz bilgisini doğrulayamadım', 'price': 'Fiyatı doğrulayamadım',
            'expiry': 'Son kullanma tarihini doğrulayamadım'}


def answer(text, kind, profile='yetiskin'):
    return app.answer_question(text, ASK[kind], today=TODAY, profile=profile)['answer']


def highlights(text):
    return app.extract_smart_highlights(text, today=TODAY)


class CutNumbers(unittest.TestCase):
    def assert_unsure(self, text, kind):
        for raw in (text, scene.normalize_ocr_numbers(text)):
            hi = highlights(raw)
            self.assertNotIn(kind, hi, raw)
            self.assertIn(kind, hi['unsure'], raw)
            for profile in app.PROFILES:
                self.assertNotRegex(answer(raw, kind, profile), r'\d', raw)
            self.assertIn(NOT_SURE[kind], answer(raw, kind))
            for mode in ('full', 'smart', 'summary'):      # and it is not read out with the rest of the text either
                speech = app.format_speech_text(raw, mode=mode, today=TODAY)
                self.assertNotRegex(speech, r'\d\s*(?:mg|TL|IU|tablet)|\d[./]\d', (raw, mode))
            self.assertEqual(app.offline_agreement(kind, '5 mg' if kind == 'dosage' else '5 TL', raw, TODAY), 'missing')

    def test_a_multiplier_is_said_with_the_dose(self):
        for text, dose in (('DIGOXIN\n2x0.125 mg', '2x0.125 mg'), ('2x0,5 mg', '2x0,5 mg'), ('Levotiroksin 1x0,05 mg', 'Levotiroksin 1x0,05 mg'),
                           ('2 x 0,25 mg', '2 x 0,25 mg'), ('2x500 mg', '2x500 mg'), ('D VİTAMİNİ 1.200.000 IU', '1.200.000 IU'),
                           ('0.125 mg', '0.125 mg'), ('PAROL 500 mg', '500 mg'), ('Devit D3 1000 IU', '1000 IU'),
                           ('Omega-3 1000 mg', '1000 mg'), ('B12 500 mg', '500 mg'), ('250 mg/5 ml', '250 mg/5 ml')):
            self.assertEqual(highlights(text).get('dosage'), dose, text)
            self.assertIn(dose, answer(text, 'dosage'))

    def test_a_dose_that_may_be_a_piece_is_not_said(self):
        for text in ('XYZ 12 5 mg', '2 50 mg tablet', 'PARASETAMOL\n5 00 mg tablet', '.5 mg tablet', 'O,5 mg tablet', '05 mg',
                     '1.2.3 mg', 'v1.500 mg', '500/125 mg', '5-10 mg', '2x1 25 mg', '0, 5 mg', '1/2 tablet', '1-2 tablet',
                     'Günde 2,5 ölçek', 'Günde 2-3 kez', '2,5 ölçek', '1 2 saatte bir'):
            with self.subTest(text=text):
                self.assert_unsure(text, 'dosage')

    def test_a_price_that_may_be_a_piece_is_not_said(self):
        for text in ('TV 1 250 TL', 'FİYAT: 12 50 TL', 'FİYAT: 1 250,00 TL', 'TOPLAM: 12 50', 'TV 12345.678 TL', 'TOPLAM: 1.2.3 TL',
                     'TOPLAM .50 TL', 'Kablo 10-15 TL', 'TOPLAM 2 x 45,00 TL', 'E 12 200 TÜRK LİRASI',
                     'TV 1 250 TL\nKablo 30 TL', 'TOPLAM: 12 50 TL\nFİYAT: 10,00 TL', '3x12,50 TL'):
            with self.subTest(text=text):
                hi = highlights(text)
                self.assertNotIn('price', hi)
                self.assertIn('price', hi['unsure'])
                self.assertIn(NOT_SURE['price'], answer(text, 'price'))
                self.assertNotRegex(answer(text, 'price'), r'\d')
        for text, price in (('TOPLAM: 1000 TL', '1000 TL'), ('TOPLAM: 1.000,00 TL', '1.000,00 TL'), ('TOPLAM: 12345,67', '12345,67 TL'),
                            ('FİYAT.221,69 TL', '221,69 TL'), ('200 TÜRK LİRASI', '200 TL'),
                            ('1.200 TÜRK LİRASI', None)):
            self.assertEqual(highlights(text).get('price'), price, text)

    def test_a_date_that_may_be_a_piece_or_another_date_is_not_said(self):
        for text in ('ÜT:\nSKT:\n01.2024\n01.2027', 'ÜT / SKT: 01.2024 / 01.2027', 'SKT / ÜT: 01.2027 / 01.2024',
                     'Üretim ve Son Kullanma Tarihi: 01.2024 - 01.2027', 'ÜT/SKT: 01.2027', 'SKT: 01.2024 01.2027',
                     'SKT\n01.2024\n01.2027', 'SKT: 08.2027\nSKT: 03.2026', '08.2027 SKT 08.2024 ÜT', 'SKT: 08/27 / 01/24',
                     'SKT: 08.20', 'SKT: 31.12.20', 'TETT: 12.01', 'SKT: 08.20 27'):
            with self.subTest(text=text):
                self.assert_unsure(text, 'expiry')
                self.assertEqual(scene.verify_critical_values([{'kind': 'expiry', 'value': '01.2027'}], text, highlights(text),
                                                              parse_date=app.parse_expiry_date)[0]['status'], 'unconfirmed')
        self.assertNotRegex(answer('ZEYTİNYAĞI SKT: 1.250,00 TL', 'expiry'), r'\d')
        for text, date in (('SKT 03.2027', '03.2027'), ('ÜT: 08.2024 SKT: 08.2027', '08.2027'), ('ÜT: 08.2024\nSKT: 08.2027', '08.2027'),
                           ('SKT: 08.2027 ÜT: 08.2024', '08.2027'), ('SKT: 08.2027 8690123456789', '08.2027'),
                           ('SKT: 08.2027 20 tablet', '08.2027'), ('SKT 08/27', '08/27'), ('SKT 08/27 20 tablet', '08/27'),
                           ('SKT: 15.03.2027 Lot 12', '15.03.2027'), ('Üretim yeri: Ankara\nSKT: 08.2027', '08.2027'),
                           ('SKT: 08.2027\nSKT: 08.2027', '08.2027'), ('SKT: 15 Mart 2027', '15 Mart 2027')):
            self.assertEqual(highlights(text).get('expiry'), date, text)

    def test_nothing_of_a_masked_number_is_left(self):
        for text, masked in (('TOPLAM: 12O,50 TL', 'TOPLAM: (emin değilim) TL'), ('TOPLAM 12 TL 50 kuruş', 'TOPLAM (emin değilim) kuruş'),
                             ('TV 12 TL 50 kuruş\nKablo 30 TL', 'TV (emin değilim) kuruş\nKablo 30 TL'),
                             ('XYZ 12 5 mg', 'XYZ (emin değilim)'), ('ÜT / SKT: 01.2024 / 01.2027', 'ÜT / SKT: (emin değilim)')):
            self.assertEqual(app.withhold_unsure(text), masked)
            if 'TL' in text:      # asked again from the read memory: still no other amount in its place
                self.assertNotIn('price', highlights(masked))
                self.assertIn('price', highlights(masked)['unsure'])

    def test_the_scene_model_is_not_confirmed_by_a_piece(self):
        for kind, value, text in (('dosage', '125 mg', '500/125 mg'), ('dosage', '5 mg', '12 5 mg'), ('dosage', '5 mg', '.5 mg'),
                                  ('price', '250 TL', 'TV 1 250 TL'), ('expiry', '01.2025', 'SKT: 1.25,00 TL'),
                                  ('dosage', '2 tablet', '1/2 tablet')):
            status = scene.verify_critical_values([{'kind': kind, 'value': value}], text, highlights(text),
                                                  parse_date=app.parse_expiry_date)[0]['status']
            self.assertNotEqual(status, 'verified', (value, text))


class OfflineReading(unittest.TestCase):
    def test_a_doubtful_value_is_named_and_not_read_out(self):
        engine = app.Engine(enable_cache=False, offline_check=True)
        text = 'KARDİYOL\n2 50 mg tablet\nÇocuklardan uzak tutun'
        for mode in ('full', 'smart', 'summary'):
            def rebuild(raw, withheld=(), mode=mode):
                return app.format_speech_text(raw, mode=mode, today=TODAY, withheld=withheld)
            speech, verdict = engine._checked_speech(text, rebuild(text), rebuild, text, 'yetiskin', TODAY)
            self.assertEqual(verdict, 'missing', mode)
            self.assertIn('KARDİYOL', speech)
            self.assertIn(NOT_SURE['dosage'], speech)
            self.assertNotRegex(speech, r'\d')
        qa = engine._offline_checked(app.answer_question(text, 'dozu kaç', today=TODAY), text, text, 'yetiskin', TODAY)
        self.assertEqual((qa['offline_check'], qa['verified']), ('missing', False))
        self.assertNotRegex(qa['answer'], r'\d')

    def test_the_product_line_does_not_bring_it_back(self):
        for text in ('PAROL 2 50 mg tablet\nSKT: 08.2027', '1 250 TL\nTELEVİZYON'):
            for question in ('alerjen var mı', 'kapı numarası ne', 'telefon numarası ne'):
                self.assertNotRegex(app.answer_question(text, question, today=TODAY)['answer'], r'50', text)


class RememberedReading(unittest.TestCase):
    """The agent's "özetle" and "yavaş tekrarla" read the remembered text again, without a second reading."""
    LABEL = 'PAROL 500 mg film tablet\nSKT: 08.2027\nFİYAT: 145,50 TL'

    def remembered(self, checks):
        class Reading:
            last_read_text, last_read_checks, offline_check = self.LABEL, checks, True
        kept = {}

        class Memory:
            def record(self, key, text, checks=None):
                kept['text'] = text
        service = app.App.__new__(app.App)
        service.token_key, service.engine, service.agent, service._request = 'k', Reading(), type('Bot', (), {'memory': Memory()})(), threading.local()
        service._remember_read()
        return kept['text']

    def test_only_confirmed_values_are_remembered(self):
        for checks in ({'verified': {}, 'unverified': {'dosage': 'conflict', 'expiry': 'unverified', 'price': 'conflict'}},
                       {'verified': {}, 'unverified': {}}):      # the question was about something else
            text = self.remembered(checks)
            for mode in ('full', 'smart', 'summary'):
                speech = app.format_speech_text(text, mode=mode, today=TODAY)
                self.assertIn('PAROL', speech)
                self.assertNotRegex(speech, r'\d', mode)
        every = {'dosage': '500 mg', 'expiry': '08.2027', 'price': '145,50 TL'}
        self.assertEqual(self.remembered({'verified': every, 'unverified': {}}), self.LABEL)
        self.assertEqual(self.remembered({'verified': {'dosage': '500 mg'}, 'unverified': {'price': 'conflict'}}),
                         'PAROL 500 mg film tablet\nSKT: (emin değilim)\nFİYAT: (emin değilim) TL')


class LongText(unittest.TestCase):
    def test_leaders_and_blank_runs_take_no_time(self):
        """The patterns look at what stands next to a number; dot leaders and blank areas must not make them slow."""
        for text in ('TOPLAM ' + '.' * 3000 + ' 12 5 mg', 'SKT' + ' ' * 400 + 'x', '1.' * 2000 + ' mg', '1 ' * 3000 + 'TL',
                     'SKT:\n' * 500, 'ÜT:\n' * 500 + 'SKT 01.2027', '01.2027 ' * 500, ('SKT 01.2027 / ' * 300)):
            started = time.perf_counter()
            answer(text, 'dosage')
            self.assertLess(time.perf_counter() - started, 1.0, text[:12])


class RandomLabels(unittest.TestCase):
    """Generated labels: what is said is a whole printed number, or the user hears "doğrulayamadım"."""
    WORDS = ('PAROL', 'DIGOXIN', 'D3', 'B12', 'TV', 'EKMEK', 'Lot', 'No:', '')

    def number(self, rng, decimals=True):
        kind = rng.randrange(5)
        if kind == 0:
            return str(rng.randint(1, 9999))
        if kind == 1 and decimals:
            return f'0{rng.choice(",.")}{rng.choice(["5", "05", "125", "25", "075"])}'
        if kind == 2:
            return f'{rng.randint(1, 999)}{rng.choice(",.")}{rng.choice(["5", "50", "25"])}'
        if kind == 3:
            return f'{rng.randint(1, 999)}.{rng.randint(0, 999):03d}' + rng.choice(['', ',50', f'.{rng.randint(0, 999):03d}'])
        return f'{rng.randint(1, 999)},{rng.randint(0, 99):02d}'

    def label(self, rng, unit, prefix=''):
        """(text, the printed number, True when nothing else could be a part of it)."""
        value, left, clear = self.number(rng), '', True
        shape = rng.randrange(6)
        if shape == 1:
            left, clear = f'{rng.randint(1, 4)}{rng.choice(["x", " x ", "×", "x "])}', unit != 'TL'   # one of several, or their sum
        elif shape == 2:
            left, clear = f'{rng.randint(1, 99)}{rng.choice([" ", "  ", ", ", "/", "-", " - ", " / "])}', False
        elif shape == 3:
            left, clear = rng.choice(['.', ',', '0 ', '0, ']), False
        elif shape == 4:
            left = f'{rng.randint(1, 999)}\n'
        word = rng.choice(self.WORDS)
        return f'{word} {prefix}{left}{value}{rng.choice(["", " "])}{unit}'.strip(), value, clear

    def check(self, kind, unit, prefix, seed):
        rng, said = random.Random(seed), 0
        for _ in range(4000):
            text, value, clear = self.label(rng, unit, prefix)
            repaired = scene.normalize_ocr_numbers(text)      # what the checking reader's text goes through
            if re.search(r'\d, \d', text) and kind == 'price':
                repaired = text                                # "44, 21 TL" is repaired to "44,21 TL" there, on purpose
            for raw in (text, repaired):
                body = answer(raw, kind)
                for name in ('D3', 'B12'):
                    body = body.replace(name, '')
                body = body.split('Kutuda görünen')[0].split(':')[-1] if kind == 'dosage' else body
                spoken = [n.rstrip('.,') for n in re.findall(r'\d[\d.,]*', body)]
                # "TOPLAM: 486\n0,50 TL": the labelled number is a whole one as well
                times = set(re.findall(r'(\d) ?[x×]', raw)) if spoken and 'usage' not in highlights(raw).get('unsure', ()) else set()
                self.assertLessEqual(times if kind == 'dosage' else set(), set(spoken), (raw, body))    # "2x0,5 mg" is not "0,5 mg"
                self.assertLessEqual(set(spoken), {value} | times | (set(re.findall(r'(\d+)\n', raw)) if prefix else set()), (raw, body))
                if spoken:
                    self.assertTrue(clear, (raw, body))
                    said += 1
                elif kind in highlights(raw).get('unsure', ()) and not re.search(r'\d ?[x×]', raw):   # nor is it read out with the text
                    self.assertNotRegex(app.format_speech_text(raw, today=TODAY), rf'\d\s*{unit}\b')
        self.assertGreater(said, 2000)      # silence alone would pass too

    def test_doses(self):
        self.check('dosage', 'mg', '', 1)

    def test_prices(self):
        self.check('price', 'TL', '', 2)
        self.check('price', 'TL', 'TOPLAM: ', 3)

    def test_dates(self):
        rng, said = random.Random(4), 0
        for _ in range(4000):
            month, year = rng.randint(1, 12), rng.randint(2025, 2031)
            date = rng.choice([f'{month:02d}.{year}', f'{month:02d}/{year}', f'{rng.randint(1, 28):02d}.{month:02d}.{year}',
                               f'{month:02d}/{year % 100}'])
            tail, clear = rng.choice([('', True), (' 8690123456789', True), ('\nLot 25', True), (' / 01.2024', False), (' 01.2024', False),
                                      (',50 TL', False), ('.5', False), ('5', False), ('-3', False)])
            text = rng.choice(['SKT: ', 'SKT ', 'EXP ', 'Son Kullanma Tarihi: ', 'TETT\n']) + date + tail
            got = highlights(text).get('expiry')
            self.assertIn(got, (None, date) if clear else (None,), text)
            said += got is not None
        self.assertGreater(said, 1000)


if __name__ == '__main__':
    unittest.main()
