"""Dual reader: repair of the second reader's (Tesseract's) text before the agreement check (17 Dec 2026).

A safety-critical value (expiry, dose, price) is spoken only when Tesseract gives the same value as the first
reader. scene.normalize_ocr_numbers repairs Tesseract's text around the digits ("s«T: 12.2027", "02.08 2027",
"SKT: 0412029", ...); app.verify_critical_values and app.offline_agreement compare on the repaired text. Every
repair has a near-miss test here: a reading that differs in any digit is still refused. Digit groups split by a
space ("5 00 mg") are never joined (lead decision, 17 Dec): the true value stays withheld.
Real Tesseract outputs are from benchmark_dual_reader.py (dev seeds 1, 3, 4, 5) and the 16 Dec smoke.
"""
import datetime
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services/ocr'))
import scene  # noqa: E402
from app import (  # noqa: E402
    extract_smart_highlights,
    offline_agreement,
    parse_expiry_date,
    verify_critical_values,
)
from scene import compose_speech, normalize_ocr_numbers  # noqa: E402

TODAY = datetime.date(2026, 12, 17)


def check(kind, value, ocr_text, verifier=verify_critical_values):
    """As the callers do: highlights from the raw OCR text, then the verifier."""
    hi = extract_smart_highlights(ocr_text, today=TODAY) if ocr_text.strip() else {}
    return verifier([{'kind': kind, 'value': value}], ocr_text, hi, parse_date=parse_expiry_date)[0]


def status(kind, value, ocr_text):
    return check(kind, value, ocr_text)['status']


def raw_status(kind, value, ocr_text):
    """The comparison without the repair (scene's verifier on the raw text): the behaviour before 17 Dec."""
    return check(kind, value, ocr_text, verifier=scene.verify_critical_values)['status']


def expiry_of(ocr_text):
    return extract_smart_highlights(normalize_ocr_numbers(ocr_text), today=TODAY).get('expiry_iso')


class EvidenceRegressionTest(unittest.TestCase):
    """16 Dec smoke, real Gemma on drawn medicine boxes: true values were withheld."""

    def test_split_dose_stays_withheld(self):
        # "5 00 mg" may be 500 mg split by a space or a "5,00 mg" label whose comma was lost. Joining it would
        # confirm a dose 100 times too high when the model drops the same comma: a withheld true value is the safe
        # failure (lead decision, 17 Dec).
        box = 'PARASETAMOL\n5 00 mg tablet\n20 tablet'
        self.assertEqual(normalize_ocr_numbers(box), box)
        for value in ('500 mg', '50 mg', '5 mg', '5000 mg', '600 mg', '500 mcg', '0 mg', '00 mg'):
            with self.subTest(value=value):
                self.assertNotEqual(status('dosage', value, box), 'verified')
        comma = 'PARASETAMOL\n5,00 mg tablet'
        self.assertNotEqual(status('dosage', '500 mg', comma), 'verified')   # the model dropped the comma
        self.assertEqual(status('dosage', '5 mg', comma), 'verified')
        self.assertEqual(status('dosage', '5,00 mg', comma), 'verified')

    def test_guillemet_expiry_label_is_confirmed(self):
        box = 'PARASETAMOL 500 mg\ns«T: 12.2027'
        self.assertEqual(raw_status('expiry', '12.2027', box), 'unconfirmed')   # before: withheld
        self.assertEqual(status('expiry', '12.2027', box), 'verified')
        self.assertEqual(status('expiry', 'Aralık 2027', box), 'verified')
        for wrong in ('12.2021', '11.2027', '12.2028', '02.2027'):
            with self.subTest(wrong=wrong):
                self.assertEqual(status('expiry', wrong, box), 'conflict')

    def test_spoken_answer_end_to_end(self):
        box = 'PARASETAMOL\n500 mgfilm tablet\n5 00 mg\ns«T: 12.2027'
        for value, spoken in (('500 mg', True), ('50 mg', False), ('5 mg', False)):
            with self.subTest(value=value):
                scene_out = {'speech': f'Elinde bir ilaç kutusu var. Üzerinde {value} yazıyor.', 'hazards': [],
                             'visible_text': '', 'critical_values': [{'kind': 'dosage', 'value': value}],
                             'confidence': 'high', 'retake_advice': 'none'}
                checked = verify_critical_values(scene_out['critical_values'], box,
                                                 extract_smart_highlights(box, today=TODAY),
                                                 parse_date=parse_expiry_date)
                speech = compose_speech(scene_out, checked, parse_date=parse_expiry_date)['speech']
                self.assertEqual(value in speech, spoken, speech)
                if not spoken:
                    self.assertIn('Doz bilgisi', speech)

    def test_service_uses_the_repairing_verifier(self):
        # /v1/describe (_run_scene) and the desk bridge call app.verify_critical_values.
        self.assertIsNot(verify_critical_values, scene.verify_critical_values)


class DoseRepairTest(unittest.TestCase):
    def test_split_digit_groups_are_never_joined(self):
        for text in ('5 00 mg', '1 000 mg', '10 000 IU', '2 50 mg', '0 05 mg', '12 5 mg', '5 0 mg', '2,5 00 mg',
                     '5 00 ml'):
            with self.subTest(text=text):
                self.assertEqual(normalize_ocr_numbers(text), text)
        for value in ('1000 mg', '100 mg', '000 mg'):
            with self.subTest(value=value):
                self.assertNotEqual(status('dosage', value, 'Metformin 1 000 mg'), 'verified')
        self.assertNotEqual(status('dosage', '250 mg', 'KARDİYOL\n2 50 mg tablet'), 'verified')
        self.assertNotEqual(status('dosage', '5 mg', 'X\n0 05 mg tablet'), 'verified')   # "05 mg" is not 5 mg

    def test_unit_misreads(self):
        # seeds 1 and 5: "20 mq film tablet", "1000 my efervesan tablet"
        self.assertEqual(normalize_ocr_numbers('20 mq film tablet'), '20 mg film tablet')
        self.assertEqual(normalize_ocr_numbers('1000 my efervesan'), '1000 mg efervesan')
        self.assertEqual(normalize_ocr_numbers('5 rng'), '5 mg')
        self.assertEqual(status('dosage', '20 mg', 'NORVISAN\n20 mq film tablet'), 'verified')
        for wrong in ('2 mg', '200 mg', '20 mcg', '20 ml'):
            with self.subTest(wrong=wrong):
                self.assertNotEqual(status('dosage', wrong, 'NORVISAN\n20 mq film tablet'), 'verified')
        # "ma" may be mA (milliampere); a decimal mark before the unit may hide a lost digit
        self.assertEqual(normalize_ocr_numbers('5 ma film tablet'), '5 ma film tablet')
        self.assertEqual(normalize_ocr_numbers('5.mg tablet'), '5.mg tablet')

    def test_unit_glued_to_the_form_or_after_an_apostrophe(self):
        # seed 3: "75 mgfilm tablet", "12,5 mgfilm tablet", "20'mg tablet"
        self.assertEqual(normalize_ocr_numbers('75 mgfilm tablet'), '75 mg film tablet')
        self.assertEqual(normalize_ocr_numbers("20'mg tablet"), '20 mg tablet')
        self.assertEqual(status('dosage', '12,5 mg', 'DOLOREX\n12,5 mgfilm tablet'), 'verified')
        self.assertEqual(status('dosage', '75 mg', 'TANSİFAR\n75 mgfilm tablet'), 'verified')
        for wrong in ('125 mg', '1,25 mg', '12 mg'):
            with self.subTest(wrong=wrong):
                self.assertNotEqual(status('dosage', wrong, 'DOLOREX\n12,5 mgfilm tablet'), 'verified')
        self.assertNotEqual(status('dosage', '7,5 mg', 'TANSİFAR\n75 mgfilm tablet'), 'verified')
        self.assertEqual(normalize_ocr_numbers('1 gram'), '1 gram')   # "g" + "ram" is not glued

    def test_bare_numbers_compare_by_value(self):
        self.assertEqual(status('dosage', '1,5 mg', 'X 1.5 mg tablet'), 'verified')
        for wrong in ('15 mg', '1,6 mg', '1 mg'):
            with self.subTest(wrong=wrong):
                self.assertNotEqual(status('dosage', wrong, 'X 1.5 mg tablet'), 'verified')
        for count in ('1,5 kez', '1 kez', '5 kez'):      # a count with a decimal mark may be two numbers ("1-5")
            self.assertNotEqual(status('dosage', count, 'Günde 1.5 kez'), 'verified')

    def test_letters_are_never_read_as_digits(self):
        # seed 1: Tesseract's S was an 8 and its O a 6 ("8699506..." -> "SO99506"); "4S5,64" was 435,64.
        for text in ('SO99506G9Z 5601', '4S5,64 TL', '5O0 mg', 'SKT: 12.2O27', 'SKT: l2/2027', '1O mg'):
            with self.subTest(text=text):
                self.assertEqual(normalize_ocr_numbers(text), text)
        self.assertNotEqual(status('dosage', '500 mg', 'X\n5O0 mg tablet'), 'verified')
        self.assertNotEqual(status('price', '455,64 TL', 'Domates\nBirim fiyat: 580,85 TL/kg\n4S5,64 TL'),
                            'verified')


class ExpiryRepairTest(unittest.TestCase):
    def test_garbled_skt_labels(self):
        # seeds 1, 3, 5 and the 16 Dec smoke
        cases = {
            's«T: 12.2027': '2027-12-31', 'SKI: 02/2028': '2028-02-29', 'SKI 12/2026': '2026-12-31',
            'SIKI 01/2027': '2027-01-31', 'SKiz 07/2027': '2027-07-31', 'SKIE 06/2027': '2027-06-30',
            'SK T::12/2027': '2027-12-31', 'SK: 11/2026': '2026-11-30', 'Sk 02/2027': '2027-02-28',
            'SKY: 04/2028': '2028-04-30', 'SKE 05/2029': '2029-05-31', 'S‹T: 03/2027': '2027-03-31',
        }
        for text, iso in cases.items():
            with self.subTest(text=text):
                self.assertIsNone(extract_smart_highlights(text, today=TODAY).get('expiry_iso'))
                self.assertEqual(expiry_of(text), iso)

    def test_label_repair_cannot_make_a_production_date_the_expiry(self):
        # Without S and K there is no SKT: "ST", "KT", "kr" may be a production label (ÜT) read badly.
        for text in ('ST 04/2026', 'KT: 03/2028', 'kr 04/2026', 'UT: 07/2025', 'ÜT: 07/2025', 'OT 02/2026',
                     'Lot 5K440', 'Sık 2 kez'):
            with self.subTest(text=text):
                self.assertEqual(normalize_ocr_numbers(text), text)
        box = 'NORVİSAN\n200 mg tablet\nÜT: 02/2025\nSKI: 02/2028\n8699477221007'
        self.assertEqual(status('expiry', '02/2028', box), 'verified')
        self.assertEqual(status('expiry', '02/2025', box), 'conflict')   # the production date (a trap)
        self.assertEqual(status('expiry', '02/2026', box), 'conflict')
        self.assertEqual(status('expiry', '04/2026', 'MAGNEZİT\nÜT: 04/2025\nST 04/2026'), 'unconfirmed')

    def test_slash_read_as_a_digit_after_the_label(self):
        # seeds 3, 4: "SKT: 0412029", "SKT: 1272028", "SKT: 0472027", "SKT; 1212026"
        self.assertEqual(normalize_ocr_numbers('SKT: 0412029'), 'SKT: 04/2029')
        self.assertEqual(normalize_ocr_numbers('SKT: 1272028'), 'SKT: 12/2028')
        self.assertEqual(normalize_ocr_numbers('SKT: 0472027'), 'SKT: 04/2027')
        box = 'FERROVİT\n1000 mg kapsül\nÜT: 0412026\nSKT: 0412029\n8699252400923'
        self.assertEqual(status('expiry', '04/2029', box), 'verified')
        # A separator repair only: the month and year digits must still match the model's digit for digit.
        self.assertEqual(status('expiry', '01/2029', box), 'conflict')   # a different month
        self.assertEqual(status('expiry', '04/2028', box), 'conflict')   # a different year digit
        self.assertEqual(status('expiry', '14/2029', box), 'unconfirmed')   # not a date at all
        for wrong in ('04/2028', '01/2029', '04/2026', '12/2029', '04/2019', '07/2029'):
            with self.subTest(wrong=wrong):
                self.assertNotEqual(status('expiry', wrong, box), 'verified')
        # only right after an expiry label, only a slash-like middle digit, only a real month
        for text in ('ÜT: 0412026', 'SKT: 0012028', 'SKT: 1342028', 'SKT: 0452029', '0412029', 'Lot 0412029',
                     'SKT: 04120290'):
            with self.subTest(text=text):
                self.assertEqual(normalize_ocr_numbers(text), text)

    def test_dates_with_a_lost_or_spaced_separator(self):
        # seeds 1, 3, 5: "02.08 2027", "07 08.2027", "10,11.2027", "10.01 .2027"
        cases = {
            'Son Tüketim Tarihi: 02.08 2027': '2027-08-02', 'Son Tüketim Tarihi: 07 08.2027': '2027-08-07',
            'Son Tüketim Tarihi: 10,11.2027': '2027-11-10', 'Son Tüketim Tarihi: 10.01 .2027': '2027-01-10',
            'SKT: 12. 2027': '2027-12-31', 'SKT: 12 /2027': '2027-12-31', 'SKT: 05 12.2027': '2027-12-05',
        }
        for text, iso in cases.items():
            with self.subTest(text=text):
                self.assertEqual(expiry_of(text), iso)
        food = 'Zeytinyağı\nNet: 250 g\nÜretim Tarihi: 22.11.2026\nSon Tüketim Tarihi: 02.08 2027\nParti No: 39180'
        self.assertNotEqual(raw_status('expiry', '02.08.2027', food), 'verified')   # withheld without the repair
        self.assertEqual(status('expiry', '02.08.2027', food), 'verified')
        for wrong in ('02.08.2028', '20.08.2027', '02.09.2027', '22.11.2026', '08/2027'):
            with self.subTest(wrong=wrong):
                self.assertNotEqual(status('expiry', wrong, food), 'verified')

    def test_ambiguous_dates_are_left_alone(self):
        for text in ('09,02 2027', '12 2027', '07 08 2027', '1010:2027', '10.10 27', '15.23 2026', '12,50 2027',
                     '02.08 20271', '5 12.2027', '3 1.12.2027', '19.1 1.2027', '1 9.11.2027', '3 05 12.2027',
                     '5 1 2.2027', '2.08 2027'):
            with self.subTest(text=text):
                self.assertEqual(normalize_ocr_numbers(text), text)

    def test_stray_digits_are_never_glued_to_a_date(self):
        # Safety review, 17 Dec: "3 1.12.2027" (the 31st) must not become "31.12.2027", nor verify "01.12.2027";
        # "5 12.2027" must not become "5.12.2027" and verify a model's "05.12.2027".
        box = 'X 500 mg\nSKT: 3 1.12.2027'
        for value in ('01.12.2027', '31.12.2027', '1.12.2027', '12/2027'):
            with self.subTest(value=value):
                self.assertNotEqual(status('expiry', value, box), 'verified')
        box = 'X 500 mg\nSKT: 5 12.2027'
        for value in ('05.12.2027', '5.12.2027', '12/2027', '15.12.2027'):
            with self.subTest(value=value):
                self.assertNotEqual(status('expiry', value, box), 'verified')
        food = 'Bal\nSon Tüketim Tarihi: 19.1 1.2027'
        for value in ('19.11.2027', '19.01.2027', '01.11.2027'):
            with self.subTest(value=value):
                self.assertNotEqual(status('expiry', value, food), 'verified')
        # complete two-digit groups with one separator misread: repaired, and still digit for digit
        box = 'X 500 mg\nSKT: 05 12.2027'
        self.assertEqual(status('expiry', '05.12.2027', box), 'verified')
        for wrong in ('05.12.2028', '06.12.2027', '05.11.2027', '15.12.2027'):
            with self.subTest(wrong=wrong):
                self.assertNotEqual(status('expiry', wrong, box), 'verified')

    def test_two_digit_year_followed_by_a_year_is_not_a_date(self):
        # --offline-check seed 1: "02.12 2026" was extracted as "02.12" (December 2012) and spoken.
        self.assertNotEqual(extract_smart_highlights('Son Tüketim Tarihi: 02.12 2026').get('expiry'), '02.12')
        self.assertEqual(extract_smart_highlights('SKT: 12/27 8699490998376')['expiry'], '12/27')   # a barcode
        self.assertEqual(extract_smart_highlights('SKT: 03/2027\n8699490998376')['expiry'], '03/2027')

    def test_food_label_words(self):
        # seeds 1, 3, 5: "Son Tüketim ‘Tarihi", "Son Tüketimi Tarihi", "Son Tükütim Tarihi"
        for text in ('Son Tüketim ‘Tarihi: 19.11.2027', 'Son Tüketimi Tarihi: 19.11.2027',
                     'Son Tükütim Tarihi: 19.11.2027'):
            with self.subTest(text=text):
                self.assertEqual(expiry_of(text), '2027-11-19')
        label = 'Bal\nÜretim Tarihi: 17.11.2026\nSon Tüketimi Tarihi: 04.03.2027'
        self.assertEqual(status('expiry', '04.03.2027', label), 'verified')
        self.assertNotEqual(status('expiry', '17.11.2026', label), 'verified')   # production date
        self.assertNotEqual(status('expiry', '04.03.2021', label), 'verified')
        self.assertEqual(normalize_ocr_numbers('Son Tüketim Tarihi: 04.03.2027'), 'Son Tüketim Tarihi: 04.03.2027')

    def test_month_names(self):
        for text, iso in (('SKT: Ara. 2027', '2027-12-31'), ('SKT: 12 Ara. 2027', '2027-12-12'),
                          ('SKT: 0CAK 2028', '2028-01-31'), ('SKT: Ağu. 2027', '2027-08-31'),
                          ('SKT: ARALIK 2027', '2027-12-31'), ('EXP: DEC 2027', '2027-12-31'),
                          ('SKT: 31 Mayıs 2027', '2027-05-31')):
            with self.subTest(text=text):
                self.assertEqual(expiry_of(text), iso)
        self.assertEqual(status('expiry', '12/2027', 'X 500 mg\nSKT: Ara. 2027'), 'verified')
        self.assertEqual(status('expiry', '11/2027', 'X 500 mg\nSKT: Ara. 2027'), 'conflict')
        self.assertEqual(status('expiry', '01/2028', 'X\nSKT: 0CAK 2028'), 'verified')
        self.assertEqual(status('expiry', '01/2029', 'X\nSKT: 0CAK 2028'), 'conflict')
        self.assertEqual(normalize_ocr_numbers('0CAK'), '0CAK')   # only before a year


class PriceRepairTest(unittest.TestCase):
    def test_spaced_or_doubled_decimal_comma(self):
        # seed 1: "FİYAT: 220, ,83 TL", "FIYAR 51;28:TL"
        self.assertEqual(normalize_ocr_numbers('FİYAT: 220, ,83 TL'), 'FİYAT: 220,83 TL')
        self.assertEqual(normalize_ocr_numbers('FIYAR 51;28:TL'), 'FIYAR 51,28 TL')
        self.assertEqual(normalize_ocr_numbers('FİYAT: 12 ,50 TL'), 'FİYAT: 12,50 TL')
        tag = 'BAKKAL\nFındık\n1000g\nBirim fiyat: 220,83 TU/kg\nFİYAT: 220, ,83 TL'
        self.assertEqual(status('price', '220,83 TL', tag), 'verified')
        for wrong in ('22,83 TL', '220,88 TL', '2208,3 TL', '220 TL'):
            with self.subTest(wrong=wrong):
                self.assertNotEqual(status('price', wrong, tag), 'verified')
        self.assertEqual(status('price', '12,50 TL', 'FİYAT: 12, ,50 TL'), 'verified')
        self.assertEqual(status('price', '125,0 TL', 'FİYAT: 12, ,50 TL'), 'conflict')
        self.assertEqual(status('price', '12,50 TL', 'FİYAT: 125,0 TL'), 'conflict')

    def test_lost_decimal_comma_is_never_repaired(self):
        # "12 50 TL" may be 12,50 or 1250; "3345 TL" (seed 3) was 33,45.
        for text in ('FİYAT: 12 50 TL', 'FİYAT: 3345 TL', '12,5 0 TL', 'FİYAT: 1 250,00 TL'):
            with self.subTest(text=text):
                self.assertEqual(normalize_ocr_numbers(text), text)
        self.assertNotEqual(status('price', '12,50 TL', 'FİYAT: 12 50 TL'), 'verified')
        self.assertNotEqual(status('price', '1250 TL', 'FİYAT: 12 50 TL'), 'verified')
        self.assertEqual(status('price', '3345 TL', 'Mercimek\nBirim fiyat: 63,63 TL/kg\nFİYAT: 3345 TL'),
                         'unconfirmed')

    def test_garbled_unit_price_is_still_a_unit_price(self):
        # seed 1: "Bitim fiyat: 849,92 TUkg" was taken for the labelled price; a model that read the unit price
        # was then "verified" (and offline the unit price was spoken).
        tag = 'Tam Buğday Ekmeği\nBitim fiyat: 849,92 TUkg\nFİYAT: 339,97 TL\nDeğişim: 08.11.2026'
        self.assertEqual(raw_status('price', '849,92 TL', tag), 'unconfirmed')   # without the repair: two prices, neither said
        self.assertEqual(status('price', '849,92 TL', tag), 'conflict')
        self.assertEqual(status('price', '339,97 TL', tag), 'verified')
        self.assertEqual(normalize_ocr_numbers('72,18 TLikg'), '72,18 TL/kg')
        self.assertEqual(normalize_ocr_numbers('880,18 T1/kg'), '880,18 TL/kg')
        self.assertEqual(normalize_ocr_numbers('Birim fiyat: 63,63 TL/kg'), 'Birim fiyat: 63,63 TL/kg')
        self.assertEqual(normalize_ocr_numbers('Bayram fiyatı: 45,00 TL'), 'Bayram fiyatı: 45,00 TL')
        self.assertEqual(normalize_ocr_numbers('FİYAT: 12,50 TL 1 kg'), 'FİYAT: 12,50 TL 1 kg')   # a pack size


class FragmentTest(unittest.TestCase):
    """Safety review, 17 Dec: a number glued to another digit group is a piece of a split value."""

    def test_fragment_detection(self):
        from scene import number_is_fragment
        self.assertTrue(number_is_fragment('dosage', '50 mg', 'KARDİYOL\n2 50 mg tablet'))
        self.assertTrue(number_is_fragment('price', '12 TL', 'TOPLAM: 12 50 TL'))
        self.assertTrue(number_is_fragment('price', '50 TL', 'Domates\n12 50 TL'))
        self.assertTrue(number_is_fragment('price', '50 TL', 'FİYAT: 12,50 TL'))
        for kind, value, text in (('dosage', '250 mg', 'KARDİYOL\n250 mg tablet\n28 tablet'),
                                  ('dosage', '500 mg', 'PAROL 500 mg\n20 tablet'),
                                  ('price', '12,50 TL', 'FİYAT: 12,50 TL\nDeğişim: 01.12.2026'),
                                  ('price', '657,26 TL', 'Birim fiyat: 876,35 TL/kg\nFİYAT: 657,26 TL'),
                                  ('expiry', '12/2027', 'SKT: 3 12/2027')):
            with self.subTest(value=value):
                self.assertFalse(number_is_fragment(kind, value, text))

    def test_gemma_path_fragments_do_not_verify(self):
        dose = 'KARDİYOL\n2 50 mg tablet'
        # Before the review Tesseract's "50 mg" fragment verified a model's wrong "50 mg".
        for value in ('50 mg', '250 mg', '2 mg'):
            with self.subTest(value=value):
                self.assertNotEqual(status('dosage', value, dose), 'verified')
        self.assertEqual(status('dosage', '250 mg', 'KARDİYOL\n250 mg tablet'), 'verified')
        for value in ('12 TL', '12,50 TL', '1250 TL', '50 TL'):
            with self.subTest(value=value):
                self.assertNotEqual(status('price', value, 'MARKET\nTOPLAM: 12 50 TL'), 'verified')
                self.assertNotEqual(status('price', value, 'MARKET\nDomates\n12 50 TL'), 'verified')
        self.assertEqual(status('price', '12,50 TL', 'MARKET\nTOPLAM: 12,50 TL'), 'verified')
        self.assertEqual(status('price', '12,50 TL', 'MARKET\nDomates\n12,50 TL'), 'verified')


class CleanTextTest(unittest.TestCase):
    CLEAN = (
        'PARODEX\n500 mg film tablet\n20 tablet\nLot: 24K311\nÜT: 03/2025\nSKT: 03/2027\n8699490998376',
        'MARKET\nFındık\n750 g\nBirim fiyat: 876,35 TL/kg\nFİYAT: 657,26 TL\nDeğişim: 01.12.2026',
        'Zeytinyağı\nNet: 500 g\nÜretim Tarihi: 09.11.2026\nSon Tüketim Tarihi: 05.04.2027\nParti No: 3918',
        'Parol 0,5 mg\nGünde 2 kez 1 tablet\nS.K.T.: 12.2027\nTETT: 12/03/2027\nTOPLAM: 1.250,00 TL',
        "Kapağı sıkı kapatınız. 500 mg'lık tablet. 5 mA. Ali'nin kutusu.",
    )

    def test_clean_labels_are_unchanged(self):
        for text in self.CLEAN:
            with self.subTest(text=text[:20]):
                self.assertEqual(normalize_ocr_numbers(text), text)

    def test_repair_is_idempotent(self):
        for text in ('s«T: 12.2027', '20 mq', 'SKT: 0412029', 'Son Tüketim Tarihi: 02.08 2027', '220, ,83 TL',
                     '849,92 TUkg', '75 mgfilm', 'SK T::12/2027', 'SKT: Ara. 2027'):
            with self.subTest(text=text):
                once = normalize_ocr_numbers(text)
                self.assertEqual(normalize_ocr_numbers(once), once)

    def test_empty(self):
        self.assertEqual(normalize_ocr_numbers(''), '')
        self.assertEqual(normalize_ocr_numbers(None), '')
        self.assertEqual(status('dosage', '500 mg', ''), 'unconfirmed')


class OfflineAgreementTest(unittest.TestCase):
    """Without the model, the second OCR channel is repaired; the first value is compared as it will be spoken."""

    def test_repaired_second_channel_agrees(self):
        self.assertEqual(offline_agreement('expiry', '12.2027', 'PAROL\ns«T: 12.2027', TODAY), 'agree')
        self.assertEqual(offline_agreement('dosage', '20 mg', 'NORVISAN\n20 mq film tablet', TODAY), 'agree')
        self.assertEqual(offline_agreement('price', '220,83 TL', 'FİYAT: 220, ,83 TL', TODAY), 'agree')

    def test_near_misses_still_differ(self):
        self.assertEqual(offline_agreement('expiry', '12.2021', 'PAROL\ns«T: 12.2027', TODAY), 'differ')
        self.assertEqual(offline_agreement('dosage', '2 mg', 'NORVISAN\n20 mq film tablet', TODAY), 'differ')
        self.assertEqual(offline_agreement('expiry', '01/2029', 'SKT: 0412029', TODAY), 'differ')
        self.assertEqual(offline_agreement('expiry', '04/2029', 'SKT: 0412029', TODAY), 'agree')
        self.assertEqual(offline_agreement('price', '125,0 TL', 'FİYAT: 12, ,50 TL', TODAY), 'differ')
        # the unit price read by the first channel is no longer confirmed by a garbled second one
        tag = 'Bitim fiyat: 849,92 TUkg\nFİYAT: 339,97 TL'
        self.assertEqual(offline_agreement('price', '849,92 TL', tag, TODAY), 'differ')

    def test_shared_misreads_are_not_agreement(self):
        # Safety review, 17 Dec: both channels are Tesseract and make the same split, so equal values prove nothing.
        cases = (
            ('dosage', 'KARDİYOL\n2 50 mg tablet', '50 mg'),        # really 250 mg
            ('price', 'MARKET\nTOPLAM: 12 50 TL', '12 TL'),         # really 12,50
            ('price', 'MARKET\nDomates\n12 50 TL', '50 TL'),
            ('price', 'Mercimek\nFİYAT: 3345 TL', '3345 TL'),       # really 33,45: the lost decimal comma
        )
        for kind, text, first in cases:
            with self.subTest(text=text):
                # Since 21 Dec 2026 the extractor does not give a piece at all; the lost comma it cannot see.
                got = extract_smart_highlights(text, today=TODAY)
                self.assertEqual((got.get(kind), got.get('unsure')), (first, None) if '3345' in text else (None, [kind]))
                self.assertEqual(offline_agreement(kind, first, text, TODAY, first_text=text), 'missing')
                self.assertEqual(offline_agreement(kind, first, text, TODAY), 'missing')   # second text alone
        # the same labels read whole still agree
        for kind, text, first in (('dosage', 'KARDİYOL\n250 mg tablet', '250 mg'),
                                  ('price', 'MARKET\nTOPLAM: 12,50 TL', '12,50 TL'),
                                  ('price', 'Mercimek\nFİYAT: 33,45 TL', '33,45 TL'),
                                  ('price', 'MARKET\nTOPLAM: 1.000 TL', '1.000 TL')):
            with self.subTest(text=text):
                self.assertEqual(offline_agreement(kind, first, text, TODAY, first_text=text), 'agree')
        # a fragment in the first channel alone is enough
        self.assertEqual(offline_agreement('dosage', '50 mg', 'KARDİYOL\n50 mg tablet', TODAY,
                                           first_text='KARDİYOL\n2 50 mg tablet'), 'missing')

    def test_engine_offline_path_does_not_speak_a_fragment(self):
        from app import Engine
        engine = Engine(enable_cache=False, offline_check=True)
        text = 'KARDİYOL\n2 50 mg tablet'
        qa = {'intent': 'dosage', 'answer': 'KARDİYOL: 50 mg.', 'first_sentence': 'KARDİYOL: 50 mg.'}
        out = engine._offline_checked(qa, text, text, 'yetiskin', TODAY)
        self.assertEqual(out['offline_check'], 'missing')
        self.assertNotIn('50', out['answer'])

    def test_a_leading_zero_is_a_decimal_not_a_thousands_group(self):
        # Until 21 Dec 2026 "0.125 mg" was read as 125 (the Turkish thousands rule): a model that lost "0." was
        # confirmed, a dose 1000 times too high, and the same label written with a comma did not match itself.
        for label, wrong, right in (('LANOXIN 0.125 mg tablet', '125 mg', '0,125 mg'),
                                    ('LANOXIN 0,125 mg tablet', '125 mg', '0.125 mg'),
                                    ('EUTHYROX 0.100 mg tablet', '100 mg', '0,1 mg')):
            with self.subTest(label=label):
                self.assertNotEqual(status('dosage', wrong, label), 'verified')
                self.assertNotEqual(offline_agreement('dosage', wrong, label, TODAY), 'agree')
                self.assertEqual(status('dosage', right, label), 'verified')
                self.assertEqual(offline_agreement('dosage', right, label, TODAY), 'agree')
        self.assertEqual(status('dosage', '1000 mg', 'X 1.000 mg'), 'verified')      # a real thousands group
        self.assertNotEqual(status('dosage', '1 mg', 'X 1.000 mg'), 'verified')

    def test_split_dose_is_not_confirmed_offline(self):
        # Neither "500 mg" nor the garbage "00 mg" from "5 00 mg" is confirmed by a second "5 00 mg".
        for first in ('500 mg', '00 mg', '5 mg'):
            with self.subTest(first=first):
                self.assertEqual(offline_agreement('dosage', first, 'PAROL\n5 00 mg tablet', TODAY), 'missing')


if __name__ == '__main__':
    unittest.main()
