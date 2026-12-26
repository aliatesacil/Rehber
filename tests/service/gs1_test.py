"""services/ocr/gs1.py + qr.py: İTS GS1 DataMatrix, EAN/UPC and TR Karekod payment codes."""
import datetime as dt
import enum
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
import gs1  # noqa: E402
import qr  # noqa: E402
import tr_speech  # noqa: E402

TODAY = dt.date(2026, 12, 11)
GTIN = '08690123456789'          # valid GTIN-14 (check digit 9)
ITS_RAW = '\x1d01' + GTIN + '2112345ABC\x1d17270331\x1d10LOT42'
ITS_HRI = '(01)' + GTIN + '(21)SN1(17)261229(10)A1'


def emv(fields):
    """Build an EMVCo TLV payload with a correct CRC (the CRC itself is checked against a vector)."""
    body = ''.join(f'{tag}{len(value):02d}{value}' for tag, value in fields) + '6304'
    return body + f'{gs1.crc16_ccitt(body):04X}'


TR_KAREKOD = emv([('00', '01'), ('01', '12'), ('26', '0012tr.gov.tcmb0119TR330006100519786457'),
                  ('52', '5812'), ('53', '949'), ('54', '125.50'), ('58', 'TR'), ('59', 'KAFE ORNEK'),
                  ('60', 'ISTANBUL')])


class CheckDigits(unittest.TestCase):
    def test_valid_and_invalid(self):
        for good in (GTIN, '8690123456789', '86905046', '9786051234564', '036000291452'):
            self.assertTrue(gs1.gs1_check_digit_ok(good), good)
        for bad in ('08690123456788', '8690123456780', '', 'abc', '5'):
            self.assertFalse(gs1.gs1_check_digit_ok(bad), bad)

    def test_crc_vector(self):
        self.assertEqual(gs1.crc16_ccitt('123456789'), 0x29B1)  # CRC-16/CCITT-FALSE check value


class Dates(unittest.TestCase):
    def test_century_rule_and_day_zero(self):
        self.assertEqual(gs1.gs1_date('270331', TODAY), dt.date(2027, 3, 31))
        self.assertEqual(gs1.gs1_date('270200', TODAY), dt.date(2027, 2, 28))
        self.assertEqual(gs1.gs1_date('280200', TODAY), dt.date(2028, 2, 29))
        self.assertEqual(gs1.gs1_date('990101', TODAY), dt.date(1999, 1, 1))  # 73 ahead -> last century
        self.assertEqual(gs1.gs1_date('760101', TODAY), dt.date(2076, 1, 1))  # 50 ahead -> this century
        self.assertEqual(gs1.gs1_date('770101', TODAY), dt.date(1977, 1, 1))  # 51 ahead -> last century
        self.assertEqual(gs1.gs1_date('100101', dt.date(2080, 6, 1)), dt.date(2110, 1, 1))  # 70 back -> next
        for bad in ('271301', '270230', '2703', '27033a', ''):
            self.assertIsNone(gs1.gs1_date(bad, TODAY), bad)

    def test_status(self):
        self.assertEqual(gs1.expiry_status(dt.date(2026, 12, 10), TODAY), ('expired', -1))
        self.assertEqual(gs1.expiry_status(TODAY, TODAY), ('today', 0))
        self.assertEqual(gs1.expiry_status(dt.date(2027, 1, 10), TODAY), ('soon', 30))
        self.assertEqual(gs1.expiry_status(dt.date(2027, 1, 11), TODAY), ('ok', 31))


class Gs1Parsing(unittest.TestCase):
    def test_its_with_fnc1_separators(self):
        for payload in (ITS_RAW, ']d2' + ITS_RAW[1:], ITS_RAW.replace('\x1d', '<GS>')):
            f = gs1.parse_gs1(payload, TODAY)
            self.assertEqual((f['gtin'], f['serial'], f['lot'], f['expiry']),
                             (GTIN, '12345ABC', 'LOT42', dt.date(2027, 3, 31)), repr(payload))
            self.assertTrue(f['its'] and f['gtin_ok'] and not f['ambiguous'])

    def test_human_readable_form(self):
        f = gs1.parse_gs1(ITS_HRI, TODAY)
        self.assertEqual((f['gtin'], f['serial'], f['lot'], f['expiry']), (GTIN, 'SN1', 'A1', dt.date(2026, 12, 29)))
        self.assertTrue(f['its'])

    def test_missing_separators_are_never_guessed(self):
        # A decoder that drops FNC1 glues "21 serial 17 date 10 lot" together: the date is not trusted.
        glued = '01' + GTIN + '211234517270331' + '10LOT42'
        f = gs1.parse_gs1(glued, TODAY)
        self.assertTrue(f['ambiguous'])
        self.assertNotIn('expiry', f)
        self.assertNotIn('serial', f)
        speech = gs1.describe(glued, TODAY)
        self.assertIn('güvenle ayıramadım', speech)
        self.assertNotIn('2027', speech)
        self.assertIsNone(gs1.code_expiry([glued], TODAY))
        # Longer than the AI allows without a separator: ambiguous as well.
        self.assertTrue(gs1.parse_gs1('01' + GTIN + '21' + 'X' * 25, TODAY)['ambiguous'])

    def test_lone_trailing_lot_is_fine(self):
        f = gs1.parse_gs1('01' + GTIN + '17270331' + '10AB12', TODAY)
        self.assertEqual((f['expiry'], f['lot'], f['ambiguous']), (dt.date(2027, 3, 31), 'AB12', False))

    def test_best_before_answers_an_expiry_question_in_its_own_words(self):
        # AI 15 is "tavsiye edilen tüketim tarihi" (food), not the expiry of AI 17: never called one, never mixed up.
        food = '\x1d01' + GTIN + '15270331' + '10L1'
        self.assertEqual(gs1.code_best_before([food], TODAY), dt.date(2027, 3, 31))
        self.assertIsNone(gs1.code_expiry([food], TODAY))
        self.assertIsNone(gs1.code_best_before([ITS_RAW], TODAY))
        both = '\x1d01' + GTIN + '15270331' + '17270630'
        self.assertEqual(gs1.code_expiry([both], TODAY), dt.date(2027, 6, 30))
        for doubtful in ('01' + GTIN + '2112345' + '15270331' + '10LOT42',              # FNC1 lost
                         '\x1d01' + GTIN[:-1] + '0' + '15270331',                        # wrong check digit
                         '\x1d01' + GTIN + '15270331' + '17271399'):                     # the expiry itself is broken
            self.assertIsNone(gs1.code_best_before([doubtful], TODAY), doubtful)
        self.assertEqual(gs1.best_before_sentence(dt.date(2027, 3, 31), TODAY),
                         'Tavsiye edilen tüketim tarihi 31.03.2027.')
        past = gs1.best_before_sentence(dt.date(2026, 3, 31), TODAY)
        self.assertEqual(past, 'Dikkat! Tavsiye edilen tüketim tarihi geçmiş: 31.03.2026.')

    def test_the_app_answers_from_ai_15_when_there_is_no_ai_17(self):
        import io
        from unittest.mock import Mock
        from PIL import Image
        from app import App
        buf = io.BytesIO()
        Image.new('RGB', (80, 60), (200, 200, 200)).save(buf, 'JPEG')
        codes = ['\x1d01' + GTIN + '15501231']
        app = App('x' * 40, Mock(), qr_decoder=lambda image: codes)
        self.assertEqual(app._code_expiry(buf.getvalue(), 'Son kullanma tarihi ne?'),
                         (dt.date(2050, 12, 31), 'Karekoda göre: Tavsiye edilen tüketim tarihi 31.12.2050.'))
        codes[0] += '17491231'
        self.assertEqual(app._code_expiry(buf.getvalue(), 'Son kullanma tarihi ne?')[1],
                         'Karekoda göre: Son kullanma tarihi 31.12.2049.')

    def test_the_photo_is_decoded_once_for_the_code_and_the_text(self):
        import io
        from unittest.mock import patch
        from PIL import Image
        import app as app_module
        buf = io.BytesIO()
        Image.new('RGB', (80, 60), (200, 200, 200)).save(buf, 'JPEG')
        jpeg, codes, seen = buf.getvalue(), [], []
        engine = app_module.Engine(enable_cache=False)
        app = app_module.App('x' * 40, engine, qr_decoder=lambda image: seen.append((image.mode, image.size)) or codes)
        with patch.object(app_module.Image, 'open', wraps=Image.open) as opened:
            self.assertIsNone(app._code_expiry(jpeg, 'SKT ne?'))
            self.assertEqual(engine._decode_jpeg(jpeg).mode, 'RGB')
            self.assertEqual((opened.call_count, seen), (1, [('L', (80, 60))]))
            engine._decode_jpeg(jpeg)                       # taken once: nothing is kept behind it
            self.assertEqual(opened.call_count, 2)
            codes.append('\x1d01' + GTIN + '17501231')
            self.assertIsNotNone(app._code_expiry(jpeg, 'SKT ne?'))
            self.assertIsNone(engine._local.frame)          # answered from the code: the photo is let go
            app._code_expiry(bytes(bytearray(jpeg)), 'SKT ne?')
            self.assertEqual(opened.call_count, 4)
        self.assertIsNone(app._code_expiry(b'not a jpeg', 'SKT ne?'))

    def test_unknown_ai_stops_without_inventing(self):
        f = gs1.parse_gs1('\x1d01' + GTIN + '8005123456', TODAY)
        self.assertTrue(f['ambiguous'])
        self.assertEqual(f['gtin'], GTIN)

    def test_not_gs1(self):
        for text in ('merhaba', '8690123456789', 'https://ornek.com', '0108690123456788', ''):
            self.assertIsNone(gs1.parse_gs1(text, TODAY), text)

    def test_bad_gtin_is_reported(self):
        speech = gs1.describe('\x1d01' + GTIN[:-1] + '0' + '17270331', TODAY)
        self.assertIn('ürün kodu hatalı', speech)


class Speech(unittest.TestCase):
    def test_its_expiry_sentences(self):
        self.assertEqual(gs1.describe(ITS_RAW, TODAY),
                         'İlaç takip karekodu. Son kullanma tarihi 31.03.2027. Parti numarası: L O T 4 2.')
        self.assertIn('Dikkat! Son kullanma tarihi yaklaşıyor: 29.12.2026, 18 gün kaldı.', gs1.describe(ITS_HRI, TODAY))
        expired = gs1.describe('(01)' + GTIN + '(17)261130(10)A1', TODAY)
        self.assertTrue(expired.startswith('Ürün karekodu. Dikkat! Son kullanma tarihi geçmiş: 30.11.2026.'))
        self.assertIn('Kullanmayın.', expired)
        self.assertIn('bugün', gs1.describe('(01)' + GTIN + '(17)261211', TODAY))
        self.assertIn('karekodda bozuk', gs1.describe('(01)' + GTIN + '(17)261340', TODAY))
        self.assertIn('Karekodda son kullanma tarihi yok', gs1.describe('(01)' + GTIN + '(10)A1', TODAY))
        self.assertIn('Tavsiye edilen tüketim tarihi 31.03.2027',
                      gs1.describe('(01)' + GTIN + '(15)270331', TODAY))

    def test_speech_normalizes_cleanly(self):
        spoken = tr_speech.normalize(gs1.describe(ITS_HRI, TODAY))
        self.assertIn('yirmi dokuz Aralık iki bin yirmi altı', spoken)
        self.assertIn('on sekiz gün kaldı', spoken)

    def test_linear_codes_need_their_symbology(self):
        self.assertEqual(gs1.describe(']E08690123456789'), 'Ürün barkodu: 8690 1234 5678 9. Ürün adı barkodda yazmaz.')
        self.assertEqual(gs1.describe(']E486905046'), 'Ürün barkodu: 8690 5046. Ürün adı barkodda yazmaz.')
        self.assertEqual(gs1.describe(']E09786051234564'), 'Kitap barkodu, ISBN 9786 0512 3456 4.')
        self.assertIn('hatalı', gs1.describe(']E08690123456780'))
        # A bare number in a QR code stays text: no symbology, no barcode claim.
        self.assertIsNone(gs1.describe('8690123456789'))

    def test_tr_karekod(self):
        f = gs1.parse_emv(TR_KAREKOD)
        self.assertTrue(f['valid'] and f['crc_ok'] and f['dynamic'])
        self.assertEqual(gs1.describe(TR_KAREKOD),
                         'Ödeme karekodu. Alıcı: KAFE ORNEK, ISTANBUL. Tutar: 125,50 TL. Ödeme yapılmadı.')
        no_amount = emv([('00', '01'), ('01', '11'), ('53', '949'), ('58', 'TR'), ('59', 'BAKKAL')])
        self.assertEqual(gs1.describe(no_amount), 'Ödeme karekodu. Alıcı: BAKKAL. Tutar karekodda yok. Ödeme yapılmadı.')
        tampered = TR_KAREKOD.replace('KAFE ORNEK', 'KAFE 0RNEK')
        self.assertIn('değiştirilmiş olabilir', gs1.describe(tampered))
        self.assertNotIn('KAFE', gs1.describe(tampered))
        self.assertIn('bozuk', gs1.describe('000201' + '99'))
        euro = emv([('00', '01'), ('53', '978'), ('54', '3'), ('59', 'SHOP')])
        self.assertIn('Tutar: 3 avro.', gs1.describe(euro))
        self.assertIn('yüz yirmi beş lira elli kuruş', tr_speech.normalize(gs1.describe(TR_KAREKOD)))


class FakeFormat(enum.IntFlag):
    QRCode = 1
    DataMatrix = 2
    EAN13 = 4
    EAN8 = 8
    UPCA = 16
    Code128 = 32


class Result:
    def __init__(self, text, sid='', valid=True):
        self.text, self.symbology_identifier, self.valid = text, sid, valid


class QrModule(unittest.TestCase):
    def fake_sdk(self, results):
        seen = {}

        def read_barcodes(image, formats=None):
            seen['formats'] = formats
            return results
        return types.SimpleNamespace(BarcodeFormat=FakeFormat, read_barcodes=read_barcodes), seen

    def test_asks_for_all_formats_and_keeps_symbology(self):
        sdk, seen = self.fake_sdk([Result(ITS_RAW[1:], ']d2'), Result('8690123456789', ']E0'),
                                   Result('https://ornek.com', ']Q1'), Result('x', ']Q1', valid=False)])
        with patch.dict(sys.modules, {'zxingcpp': sdk}):
            codes = qr.read_qr_codes(object())
        self.assertEqual(seen['formats'], FakeFormat(63))  # 2.x-style SDK: one flag union
        self.assertEqual(codes, [']d2' + ITS_RAW[1:], ']E08690123456789', 'https://ornek.com'])

    def test_old_sdk_without_flag_union_falls_back_to_qr(self):
        class Plain:
            QRCode, DataMatrix = 'qr', 'dm'
        sdk = types.SimpleNamespace(BarcodeFormat=Plain)
        self.assertEqual(qr._formats(sdk), 'qr')

    def test_zxing3_gets_a_sequence(self):
        # zxing-cpp 3.x deprecates `a | b` (a warning, an error under -W error) and takes a sequence.
        sdk = types.SimpleNamespace(BarcodeFormat=FakeFormat, barcode_formats_list=lambda *a: None)
        self.assertEqual(qr._formats(sdk), tuple(FakeFormat))

    def test_medicine_and_payment_codes_are_spoken_first(self):
        speech = qr.speech_for_codes(['https://ornek.com', ITS_HRI])
        self.assertTrue(speech.startswith('2 kod var. İlki: İlaç takip karekodu.'), speech)
        self.assertTrue(qr.speech_for_codes([TR_KAREKOD]).startswith('Ödeme karekodu.'))
        self.assertEqual(qr.describe('https://www.ornek.com.tr/a'), 'Bağlantı: ornek.com.tr. Bağlantı açılmadı.')
        self.assertEqual(qr.describe('8690123456789'), 'Karekod metni: 8690123456789')


def small_jpeg():
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (40, 40), (200, 200, 200)).save(buf, 'JPEG')
    return buf.getvalue()


class CodeFirstExpiry(unittest.TestCase):
    """/v1/ask and the agent's look: an expiry question is answered from the İTS code when one is in the frame."""

    TOKEN = 'x' * 40
    FAR = '(01)' + GTIN + '(21)SN1(17)501231(10)A1'  # 31.12.2050: not "expired" whenever the test runs

    def app(self, codes):
        from unittest.mock import Mock
        from app import App
        engine = Mock()
        engine.speak = lambda text, speech_rate=None: ('mp3:' + text).encode('utf-8')
        engine.ask.return_value = {'ok': True, 'intent': 'expiry', 'answer': 'OCR cevabı'}
        engine.last_read_text = ''

        def decoder(image):
            if codes is None:
                raise qr.QrUnavailable()  # the default image: zxing-cpp not installed
            return list(codes)
        return App(self.TOKEN, engine, qr_decoder=decoder), engine

    def ask(self, app, question, accept=''):
        import io
        import json
        body = small_jpeg()
        env = {'PATH_INFO': '/v1/ask', 'REQUEST_METHOD': 'POST', 'HTTP_AUTHORIZATION': 'Bearer ' + self.TOKEN,
               'HTTP_X_REQUEST_ID': 'ab' * 16, 'CONTENT_TYPE': 'image/jpeg', 'CONTENT_LENGTH': str(len(body)),
               'wsgi.input': io.BytesIO(body), 'HTTP_X_QUESTION': question, 'HTTP_ACCEPT': accept}
        out = {}
        data = b''.join(app(env, lambda status, headers: out.update(status=status, headers=dict(headers))))
        return out, (json.loads(data) if 'json' in out['headers']['Content-Type'] else data)

    def test_code_answers_the_expiry_question(self):
        app, engine = self.app([self.FAR, 'https://ornek.com'])
        out, payload = self.ask(app, 'Son kullanma tarihi ne?')
        self.assertEqual(out['headers']['X-Answer-Source'], 'gs1')
        self.assertEqual((payload['source'], payload['expiry'], payload['expired']), ('gs1', '31.12.2050', False))
        self.assertEqual(payload['answer'], 'Karekoda göre: Son kullanma tarihi 31.12.2050.')
        engine.ask.assert_not_called()
        _out, audio = self.ask(app, 'SKT ne?', accept='audio/mpeg')
        self.assertEqual(audio.decode('utf-8'), 'mp3:Karekoda göre: Son kullanma tarihi 31.12.2050.')

    def test_other_questions_missing_or_unsafe_codes_use_ocr(self):
        glued = '01' + GTIN + '211234517270331' + '10LOT42'  # FNC1 lost: the date is not trusted
        for codes, question in (([self.FAR], 'Dozu ne?'), ([], 'Son kullanma tarihi ne?'),
                                ([glued], 'Son kullanma tarihi ne?'), (None, 'Son kullanma tarihi ne?')):
            app, engine = self.app(codes)
            _out, payload = self.ask(app, question)
            self.assertEqual(payload['answer'], 'OCR cevabı', (codes, question))
            engine.ask.assert_called_once()

    def test_agent_look_ask_uses_the_code(self):
        app, engine = self.app([self.FAR])
        audio, telemetry, spoken = app._look_audio('ask', 'son kullanma tarihi ne', small_jpeg(), 'yetiskin', 165,
                                                   False)
        self.assertEqual(spoken, 'Karekoda göre: Son kullanma tarihi 31.12.2050.')
        self.assertEqual(audio.decode('utf-8'), 'mp3:' + spoken)
        self.assertFalse(telemetry)
        engine.ask.assert_not_called()


def _have_zxing():
    try:
        import zxingcpp  # noqa: F401
        return True
    except ImportError:
        return False


@unittest.skipUnless(_have_zxing(), 'zxing-cpp yok (requirements.txt: zxing-cpp==3.2.2)')
class CodeDates(unittest.TestCase):
    def test_two_codes_with_two_dates_have_none(self):
        today = dt.date(2026, 12, 22)
        def code(ai, date, product='0869954609001'):
            return ']d201' + next(product + d for d in '0123456789' if gs1.gs1_check_digit_ok(product + d)) + ai + date + '10A'
        august, january, other = code('17', '290831'), code('17', '260131', '0869954609002'), code('17', '290831', '0869954609002')
        for payloads, expected in (
                ([], None), (None, None), (['https://example.org'], None), ([august], ('expiry', dt.date(2029, 8, 31))),
                ([august, august], ('expiry', dt.date(2029, 8, 31))), ([august, other], ('expiry', dt.date(2029, 8, 31))),
                ([august, january], ('conflict', None)), ([january, august], ('conflict', None)),
                ([code('15', '290831')], ('best_before', dt.date(2029, 8, 31))),
                ([august, code('15', '290831')], ('expiry', dt.date(2029, 8, 31))),
                ([august, code('15', '260131', '0869954609002')], ('conflict', None))):
            with self.subTest(payloads=payloads):
                self.assertEqual(gs1.code_date(payloads, today), expected)
                kind, date = expected or (None, None)
                self.assertEqual(gs1.code_expiry(payloads, today), date if kind == 'expiry' else None)
                self.assertEqual(gs1.code_best_before(payloads, today), date if kind == 'best_before' else None)


class RealCodes(unittest.TestCase):
    """Real symbols made by zxing-cpp, degraded like a wrist-camera frame, read back by qr.py."""

    @staticmethod
    def frame(barcode, angle=4.0, blur=0.7, quality=80):
        import io
        import numpy as np
        from PIL import Image, ImageFilter
        symbol = Image.fromarray(np.array(barcode.to_image(scale=6))).convert('L')
        page = Image.new('L', (900, 700), 236)
        page.paste(symbol, (260, 180))
        page = page.rotate(angle, resample=Image.Resampling.BICUBIC, fillcolor=236)
        page = page.filter(ImageFilter.GaussianBlur(blur)).convert('RGB')
        buf = io.BytesIO()
        page.save(buf, 'JPEG', quality=quality)
        return buf.getvalue()

    def read(self, jpeg):
        return qr.read_qr_codes(qr.decode_jpeg_gray(jpeg))

    def test_its_datamatrix_end_to_end(self):
        import zxingcpp
        its = zxingcpp.create_barcode('(01)' + GTIN + '(21)12345ABC(17)501231(10)LOT42',
                                      zxingcpp.BarcodeFormat.DataMatrix, gs1=True)
        codes = self.read(self.frame(its))
        self.assertEqual(codes, ['(01)' + GTIN + '(21)12345ABC(17)501231(10)LOT42'])  # zxing gives GS1 as HRI
        self.assertEqual(qr.speech_for_codes(codes),
                         'İlaç takip karekodu. Son kullanma tarihi 31.12.2050. Parti numarası: L O T 4 2.')
        # The same frame answers an expiry question from the code (App._code_expiry, real decoder).
        from unittest.mock import Mock
        from app import App
        engine = Mock()
        app = App('x' * 40, engine)
        self.assertEqual(app._code_expiry(self.frame(its), 'Son kullanma tarihi ne?')[1],
                         'Karekoda göre: Son kullanma tarihi 31.12.2050.')
        self.assertIsNone(app._code_expiry(self.frame(its), 'Dozu ne?'))

    def test_ean_and_payment_codes(self):
        import zxingcpp
        ean = zxingcpp.create_barcode('8690123456789', zxingcpp.BarcodeFormat.EAN13)
        self.assertEqual(qr.speech_for_codes(self.read(self.frame(ean, angle=2))),
                         'Ürün barkodu: 8690 1234 5678 9. Ürün adı barkodda yazmaz.')
        pay = zxingcpp.create_barcode(TR_KAREKOD, zxingcpp.BarcodeFormat.QRCode)
        self.assertEqual(qr.speech_for_codes(self.read(self.frame(pay))),
                         'Ödeme karekodu. Alıcı: KAFE ORNEK, ISTANBUL. Tutar: 125,50 TL. Ödeme yapılmadı.')

    def test_plain_datamatrix_and_nothing(self):
        import zxingcpp
        plain = zxingcpp.create_barcode('Raf 12 / Kutu 3', zxingcpp.BarcodeFormat.DataMatrix)
        self.assertEqual(qr.speech_for_codes(self.read(self.frame(plain))), 'Karekod metni: Raf 12 / Kutu 3')
        import io
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (300, 200), (230, 230, 230)).save(buf, 'JPEG')
        self.assertEqual(self.read(buf.getvalue()), [])


if __name__ == '__main__':
    unittest.main()
