"""Masa köprüsü günlük yaşam araçları, hızlı yerel cevaplar ve yaş profilleri (scripts/hardware/bridge_tools.py)."""
import datetime
import importlib.util
import io
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('bridge_tools', ROOT / 'scripts/hardware/bridge_tools.py')
bt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bt)
qr_crc = bt.qr_mod.gs1.crc16_ccitt


def _have_pil():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def _have_cv2_and_segno():
    try:
        import cv2  # noqa: F401
        import segno  # noqa: F401
        return True
    except ImportError:
        return False


def _swatch_jpeg(rgb, size=(240, 160), watermark_rect=None):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', size, rgb)
    if watermark_rect:
        ImageDraw.Draw(im).rectangle(watermark_rect, fill=(238, 235, 228))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=92)
    return buf.getvalue()


def _qr_jpeg(payload, scale=8, fg=(15, 15, 15), bg=(240, 240, 240)):
    import segno
    from PIL import Image
    qr = segno.make(payload, error='m')
    mat = list(qr.matrix_iter(scale=1, border=4))
    h, w = len(mat), len(mat[0])
    im = Image.new('RGB', (w * scale, h * scale), bg)
    px = im.load()
    for y, row in enumerate(mat):
        for x, cell in enumerate(row):
            if cell:
                for dy in range(scale):
                    for dx in range(scale):
                        px[x * scale + dx, y * scale + dy] = fg
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=90)
    return buf.getvalue()


_EAN_L = ('0001101', '0011001', '0010011', '0111101', '0100011', '0110001', '0101111', '0111011', '0110111',
          '0001011')
_EAN_G = ('0100111', '0110011', '0011011', '0100001', '0011101', '0111001', '0000101', '0010001', '0001001',
          '0010111')
_EAN_R = ('1110010', '1100110', '1101100', '1000010', '1011100', '1001110', '1010000', '1000100', '1001000',
          '1110100')
_EAN_PARITY = ('LLLLLL', 'LLGLGG', 'LLGGLG', 'LLGGGL', 'LGLLGG', 'LGGLLG', 'LGGGLL', 'LGLGLG', 'LGLGGL', 'LGGLGL')


def _ean_bits(code):
    """EAN-13 / EAN-8 module pattern (1 = bar), drawn from the standard's L/G/R tables."""
    if len(code) == 8:
        left, right = ''.join(_EAN_L[int(c)] for c in code[:4]), code[4:]
    else:
        parity = _EAN_PARITY[int(code[0])]
        left = ''.join((_EAN_L if p == 'L' else _EAN_G)[int(c)] for p, c in zip(parity, code[1:7]))
        right = code[7:]
    return '101' + left + '01010' + ''.join(_EAN_R[int(c)] for c in right) + '101'


def _barcode_jpeg(code, module=3, size=(640, 480), bar_h=200):
    """A printed-looking barcode: slightly blurred, JPEG-compressed, on an off-white label."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new('RGB', size, (236, 234, 228))
    bits = _ean_bits(code)
    x0, y0 = (size[0] - len(bits) * module) // 2, (size[1] - bar_h) // 2
    draw = ImageDraw.Draw(im)
    for i, bit in enumerate(bits):
        if bit == '1':
            draw.rectangle((x0 + i * module, y0, x0 + (i + 1) * module - 1, y0 + bar_h), fill=(25, 25, 25))
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=88)
    return buf.getvalue()


class ProfilesAndFlashTest(unittest.TestCase):
    def test_profiles_and_aliases(self):
        self.assertEqual(bt.normalize_profile('Çocuk'), 'cocuk')
        self.assertEqual(bt.normalize_profile('Kıdemli'), 'yasli')
        self.assertEqual(bt.normalize_profile('senior'), 'yasli')
        self.assertEqual(bt.normalize_profile('Standart'), 'yetiskin')
        self.assertEqual(bt.normalize_profile('Uzman'), 'uzman')
        self.assertEqual(bt.normalize_profile('bilinmeyen'), 'yetiskin')

        self.assertLessEqual(bt.PROFILES['cocuk']['max_volume'], 0.75)
        self.assertTrue(bt.PROFILES['yasli']['high_contrast'])
        self.assertGreaterEqual(bt.PROFILES['yasli']['earcon_min_hz'], 500)
        self.assertLessEqual(bt.PROFILES['yasli']['earcon_max_hz'], 2000)
        self.assertFalse(bt.PROFILES['uzman']['spoken_filler'])

    def test_piper_length_scale_ordering(self):
        s_expert = bt.piper_length_scale(220)
        s_adult = bt.piper_length_scale(165)
        s_senior = bt.piper_length_scale(140)
        s_slow = bt.piper_length_scale(165, slow=True)
        self.assertLess(s_expert, s_adult)
        self.assertLess(s_adult, s_senior)
        self.assertGreater(s_slow, s_adult)
        self.assertGreaterEqual(s_expert, 0.65)
        self.assertLessEqual(s_slow, 1.55)

    def test_classify_luma_and_flash_planner(self):
        self.assertEqual(bt.classify_luma(None), 'unknown')
        self.assertEqual(bt.classify_luma(18), 'dark')
        self.assertEqual(bt.classify_luma(60), 'dim')
        self.assertEqual(bt.classify_luma(150), 'bright')
        self.assertEqual(bt.classify_luma(240), 'very_bright')

        self.assertEqual(bt.plan_bench_flash(10, 'off'), 0)
        self.assertGreater(bt.plan_bench_flash(200, 'on'), 0)
        self.assertEqual(bt.plan_bench_flash(120, 'auto'), 0)
        d_dark = bt.plan_bench_flash(20, 'auto', glare_seen=False)
        d_dark_glare = bt.plan_bench_flash(20, 'auto', glare_seen=True)
        d_dim = bt.plan_bench_flash(45, 'auto', glare_seen=False)
        self.assertGreater(d_dark, d_dim)
        self.assertGreater(d_dim, 0)
        self.assertLess(d_dark_glare, d_dark)


class InstantAnswerTest(unittest.TestCase):
    NOW = datetime.datetime(2026, 12, 10, 14, 5)  # Perşembe

    def test_an_emergency_takes_no_photo_and_promises_nothing(self):
        # The bench has no SOS: "Yangın var" used to take a photo and ask the model about it.
        for q in ('Yangın var!', 'nefes alamıyorum', 'İmdat', 'bana araba çarptı', 'Yakınlarıma haber ver', 'düştüm'):
            r = bt.try_instant_answer(q, now=self.NOW)
            self.assertEqual(r['intent'], 'emergency', q)
            self.assertIn("112'yi ara", r['answer'])
            self.assertIn('gönderemez', r['answer'])
        self.assertIn('yalnız değilsin', bt.try_instant_answer('Ölmek istiyorum', now=self.NOW)['answer'])
        for q in ('Yangın tüpünün tarihi ne?', 'Acı sos var mı?', 'Acil yardım istemiyorum', 'Fiyatı düştü mü?', 'Bu ne?'):
            self.assertIsNone(bt.try_instant_answer(q, now=self.NOW), q)

    def test_time_and_date(self):
        r = bt.try_instant_answer('Saat kaç?', now=self.NOW)
        self.assertEqual((r['intent'], r['answer']), ('time', 'Saat 14:05.'))
        for q in ('Saat kaç oldu?', 'Saat kaç şimdi?', 'Şu an saat kaç acaba?'):
            self.assertEqual(bt.try_instant_answer(q, now=self.NOW)['intent'], 'time', q)
        self.assertIsNone(bt.try_instant_answer('Saat kaçta açılıyor?', now=self.NOW))
        r = bt.try_instant_answer('Bugün günlerden ne?', now=self.NOW)
        self.assertEqual(r['intent'], 'date')
        self.assertIn('10 Aralık 2026', r['answer'])
        self.assertIn('Perşembe', r['answer'])

    def test_product_date_question_is_never_intercepted_as_today(self):
        for q in ('Son kullanma tarihi ne?', 'SKT nedir?', 'İlacın tarihi ne?', 'Bu ürünün son kullanma tarihi?'):
            self.assertIsNone(bt.try_instant_answer(q, now=self.NOW), q)

    def test_live_light_uses_camera_luma_without_vlm(self):
        self.assertIsNone(bt.try_instant_answer('Işık açık mı?', luma=None))
        r_dark = bt.try_instant_answer('Oda karanlık mı?', luma=15.0)
        self.assertEqual(r_dark['intent'], 'light')
        self.assertIn('Karanlık', r_dark['answer'])
        r_bright = bt.try_instant_answer('Işık açık mı?', luma=160.0)
        self.assertIn('açık', r_bright['answer'])

    def test_repeat_slow_repeat_flash_profile_and_help(self):
        r = bt.try_instant_answer('Tekrar et', last_answer='Parasetamol 500 mg.')
        self.assertEqual((r['intent'], r['answer'], r['slow']), ('repeat', 'Parasetamol 500 mg.', False))
        rs = bt.try_instant_answer('Yavaş tekrar et', last_answer='Parasetamol 500 mg.')
        self.assertEqual((rs['intent'], rs['answer'], rs['slow']), ('repeat_slow', 'Parasetamol 500 mg.', True))
        empty = bt.try_instant_answer('Tekrar et', last_answer='')
        self.assertIn('yok', empty['answer'])

        f_on = bt.try_instant_answer('Flaşı aç')
        self.assertEqual(f_on['action'], ('flash', 'on'))
        f_off = bt.try_instant_answer('Feneri kapat')
        self.assertEqual(f_off['action'], ('flash', 'off'))
        f_auto = bt.try_instant_answer('Flaş otomatik')
        self.assertEqual(f_auto['action'], ('flash', 'auto'))

        pr = bt.try_instant_answer('Yaşlı profiline geç')
        self.assertEqual(pr['action'], ('profile', 'yasli'))
        self.assertIn('Kıdemli', pr['answer'])

        h_child = bt.try_instant_answer('Yardım', profile='cocuk')
        h_expert = bt.try_instant_answer('Yardım', profile='uzman')
        self.assertIn('sorabilirsin', h_child['answer'])
        self.assertIn('Kısayollar', h_expert['answer'])

    def test_visual_questions_return_none(self):
        for q in ('Bu ne renk?', 'Bu kaç lira?', 'Karekodu oku', 'Bu ne?', 'Dozu ne?'):
            self.assertIsNone(bt.try_instant_answer(q, now=self.NOW, luma=120.0), q)

    def test_every_spoken_flash_mode_is_understood(self):
        # 10 Dec audit: "Flaş oto" fell through to the camera; page "Flaş: Oto/Açık/Kapalı" = these three modes
        for q, mode in (('Flaş oto', 'auto'), ('Flaşı otomatik yap', 'auto'), ('Otomatik flaş', 'auto'),
                        ('Flaş otomatik', 'auto'), ('Flaş aç', 'on'), ('Flaşı aç', 'on'), ('Flaş açık', 'on'),
                        ('Flaş kapat', 'off'), ('Flaşı kapat', 'off'), ('Flaş kapalı', 'off')):
            r = bt.try_instant_answer(q)
            self.assertIsNotNone(r, q)
            self.assertEqual((r['intent'], r['action']), ('flash', ('flash', mode)), q)
            self.assertNotIn('fener', r['answer'].lower(), q)   # a capture flash, not a torch

    def test_time_and_date_together(self):
        r = bt.try_instant_answer('Saat ve tarih', now=self.NOW)
        self.assertEqual(r['intent'], 'datetime')
        self.assertEqual(r['answer'], 'Saat 14:05. Bugün 10 Aralık 2026, Perşembe.')
        self.assertEqual(bt.try_instant_answer('Tarih ve saat ne?', now=self.NOW)['intent'], 'datetime')

    def test_a_medicine_question_about_light_is_not_answered_with_the_room_light(self):
        for q in ('Işık açık mı, son kullanma tarihi ne?', 'Karanlık mı, dozu ne?'):
            self.assertIsNone(bt.try_instant_answer(q, luma=150.0), q)

    def test_medicine_question_parts(self):
        sys_path = str(ROOT / 'services/ocr')
        import sys
        if sys_path not in sys.path:
            sys.path.insert(0, sys_path)
        import app
        self.assertEqual(bt.medicine_parts(app, 'Son kullanma tarihi ve dozu ne?'),
                         ['Son kullanma tarihi ne?', 'Dozu ne?'])
        self.assertEqual(bt.medicine_parts(app, 'Dozu ne, SKT ne?'), ['Son kullanma tarihi ne?', 'Dozu ne?'])
        self.assertIsNone(bt.medicine_parts(app, 'Son kullanma tarihi ne?'))
        self.assertIsNone(bt.medicine_parts(app, 'Dozu ne?'))
        self.assertIsNone(bt.medicine_parts(app, 'Bu ne renk ve kaç lira?'))


@unittest.skipUnless(_have_cv2_and_segno() and _have_pil(), 'cv2, segno veya PIL yok')
class OfflineQrTest(unittest.TestCase):
    def test_decodes_url_domain_only_and_hides_secrets(self):
        r_url = bt.read_qr_jpeg(_qr_jpeg('https://ornek.gov.tr/menu/123?secret=xyz'))
        self.assertTrue(r_url['ok'], r_url)
        self.assertIn('ornek.gov.tr', r_url['answer'])
        self.assertNotIn('secret=xyz', r_url['answer'])

        r_wifi = bt.read_qr_jpeg(_qr_jpeg('WIFI:T:WPA;S:EvAgi;P:GizliParola99;;'))
        self.assertTrue(r_wifi['ok'], r_wifi)
        self.assertIn('EvAgi', r_wifi['answer'])
        self.assertNotIn('GizliParola99', r_wifi['answer'])

        r_otp = bt.read_qr_jpeg(_qr_jpeg('otpauth://totp/Banka?secret=JBSWY3DPEHPK3PXP'))
        self.assertTrue(r_otp['ok'], r_otp)
        self.assertNotIn('JBSWY3DPEHPK3PXP', r_otp['answer'])

    def test_dim_low_contrast_qr_decoded_via_clahe_fallback(self):
        r = bt.read_qr_jpeg(_qr_jpeg('İlaç kutusu seri 4471', fg=(40, 40, 40), bg=(90, 90, 90)))
        self.assertTrue(r['ok'], r)
        self.assertIn('4471', r['answer'])

    def test_ean_barcodes_and_gs1_payloads(self):
        r = bt.read_qr_jpeg(_barcode_jpeg('8690123456789'))
        self.assertTrue(r['ok'], r)
        self.assertEqual(r['codes'], [']E08690123456789'])
        self.assertEqual(r['answer'], 'Ürün barkodu: 8690 1234 5678 9. Ürün adı barkodda yazmaz.')
        r8 = bt.read_qr_jpeg(_barcode_jpeg('86905046'))
        self.assertTrue(r8['ok'], r8)
        self.assertEqual(r8['answer'], 'Ürün barkodu: 8690 5046. Ürün adı barkodda yazmaz.')
        # GS1 element string in a QR code: the expiry comes from the code, not from OCR.
        gs1_qr = bt.read_qr_jpeg(_qr_jpeg('(01)08690123456789(17)501231(10)A7'))
        self.assertEqual(gs1_qr['answer'],
                         'Ürün karekodu. Son kullanma tarihi 31.12.2050. Parti numarası: A 7.')

    def test_tr_karekod_payment_qr(self):
        body = ''.join(f'{t}{len(v):02d}{v}' for t, v in (
            ('00', '01'), ('01', '12'), ('53', '949'), ('54', '42.00'), ('58', 'TR'), ('59', 'ORNEK MARKET'),
            ('60', 'ANKARA'))) + '6304'
        payload = body + f'{qr_crc(body):04X}'
        r = bt.read_qr_jpeg(_qr_jpeg(payload))
        self.assertEqual(r['answer'], 'Ödeme karekodu. Alıcı: ORNEK MARKET, ANKARA. Tutar: 42,00 TL. Ödeme yapılmadı.')
        forged = bt.read_qr_jpeg(_qr_jpeg(payload.replace('42.00', '92.00')))
        self.assertIn('değiştirilmiş olabilir', forged['answer'])

    def test_blank_or_bad_jpeg_reports_no_qr(self):
        r_blank = bt.read_qr_jpeg(_swatch_jpeg((220, 220, 220)))
        self.assertFalse(r_blank['ok'])
        self.assertEqual(r_blank['diagnosis'], 'no_qr')
        r_bad = bt.read_qr_jpeg(b'not-a-jpeg')
        self.assertFalse(r_bad['ok'])


@unittest.skipUnless(_have_pil(), 'PIL yok')
class BanknoteRecognizerTest(unittest.TestCase):
    # TCMB E9 representative colors (RGB)
    SWATCH = {
        5:   (125, 88, 55),    # kahverengi
        10:  (205, 72, 82),    # kırmızı
        20:  (72, 165, 95),    # yeşil
        50:  (230, 138, 48),   # turuncu
        100: (58, 128, 210),   # mavi
        200: (145, 78, 185),   # mor
    }

    def test_all_six_e9_denominations_recognized_with_dual_cues(self):
        for denom, rgb in self.SWATCH.items():
            jpg = _swatch_jpeg(rgb, watermark_rect=(15, 15, 75, 145))
            r = bt.recognize_banknote(jpg, text=f'TÜRKİYE CUMHURİYET MERKEZ BANKASI {denom}')
            self.assertTrue(r['ok'], (denom, r))
            self.assertEqual(r['denomination'], denom)
            self.assertIn(f'{denom} Türk lirası', r['answer'])

    def test_brown_5_and_orange_50_do_not_confuse_each_other(self):
        jpg5 = _swatch_jpeg(self.SWATCH[5])
        jpg50 = _swatch_jpeg(self.SWATCH[50])
        r5 = bt.recognize_banknote(jpg5, ocr_text='5')
        r50 = bt.recognize_banknote(jpg50, ocr_text='50')
        self.assertEqual((r5['ok'], r5['denomination']), (True, 5))
        self.assertEqual((r50['ok'], r50['denomination']), (True, 50))
        # Wrong numeral on brown or orange refuses to guess
        self.assertFalse(bt.recognize_banknote(jpg5, ocr_text='50')['ok'])
        self.assertFalse(bt.recognize_banknote(jpg50, ocr_text='5')['ok'])

    def test_single_cue_only_refuses_to_guess(self):
        # Color alone without numeral/words -> must refuse
        r_color = bt.recognize_banknote(_swatch_jpeg(self.SWATCH[100]), text='', ocr_text='')
        self.assertFalse(r_color['ok'])
        self.assertIsNone(r_color['denomination'])
        # Numeral alone on neutral gray -> must refuse
        r_num = bt.recognize_banknote(_swatch_jpeg((190, 190, 190)), text='50', ocr_text='')
        self.assertFalse(r_num['ok'])

    def test_conflicting_numerals_refuse(self):
        r = bt.recognize_banknote(_swatch_jpeg(self.SWATCH[50]), text='50', ocr_text='100')
        self.assertFalse(r['ok'])
        self.assertEqual(r['diagnosis'], 'conflict')

    def test_price_tags_and_dosages_are_rejected(self):
        jpg50 = _swatch_jpeg(self.SWATCH[50])
        self.assertFalse(bt.recognize_banknote(jpg50, text='₺50', ocr_text='₺50')['ok'])
        self.assertFalse(bt.recognize_banknote(jpg50, text='50,00 TL', ocr_text='50,00')['ok'])
        self.assertFalse(bt.recognize_banknote(jpg50, text='50 mg tablet', ocr_text='50 mg')['ok'])

    def test_price_labels_on_an_orange_card_are_not_a_50_note(self):
        # 10 Dec audit: "50 TL" / "İNDİRİM 50 TL" on an orange shelf label was spoken as a 50 TL note
        jpg50 = _swatch_jpeg(self.SWATCH[50])
        for text in ('50 TL', 'İNDİRİM 50 TL', 'TL 50', '50₺', 'FİYAT 50', 'KDV DAHİL 50', '50 TL 75 kuruş',
                     'Birim fiyat 50', '50.00'):
            for kw in ({'text': text}, {'ocr_text': text}, {'text': 'ELLİ TÜRK LİRASI', 'ocr_text': text}):
                r = bt.recognize_banknote(jpg50, **kw)
                self.assertFalse(r['ok'], (kw, r))
                self.assertIsNone(r['denomination'], kw)
                self.assertEqual(r['diagnosis'], 'price_label', kw)

    def test_the_tail_of_a_longer_amount_is_not_a_note(self):
        # "yüz elli lira" ends in "elli lira", "milyon lira" in "on lira": on a card of the matching colour it was spoken
        for text, rgb in (('Yüz elli lira', 50), ('YİRMİ BEŞ LİRA', 5), ('Bir milyon Türk lirası', 10), ('Son lira', 10),
                          ('Otuz beş lira ceza', 5), ('Bin yüz lira', 100)):
            r = bt.recognize_banknote(_swatch_jpeg(self.SWATCH[rgb]), text=text)
            self.assertFalse(r['ok'], (text, r['answer']))
        for text, value in (('ELLİ TÜRK LİRASI', 50), ('İKİ YÜZ\nTÜRK LİRASI', 200), ('TCMB 5 BEŞ TÜRK LİRASI', 5),
                            ('yüz liralık banknot', 100)):
            r = bt.recognize_banknote(_swatch_jpeg(self.SWATCH[value]), text=text)
            self.assertEqual(r['denomination'], value, text)

    def test_words_alone_without_the_colour_are_not_enough(self):
        grey = _swatch_jpeg((190, 190, 190))
        for kw in ({'text': 'ELLİ TÜRK LİRASI'}, {'ocr_text': 'ELLİ TÜRK LİRASI'},
                   {'text': 'ELLİ TÜRK LİRASI', 'ocr_text': '50'}):
            r = bt.recognize_banknote(grey, **kw)
            self.assertFalse(r['ok'], (kw, r))
        # words that disagree with the colour band: refused as a conflict
        r = bt.recognize_banknote(_swatch_jpeg(self.SWATCH[100]), text='ELLİ TÜRK LİRASI')
        self.assertEqual((r['ok'], r['diagnosis']), (False, 'conflict'))
        # words and the matching colour band: both cues agree
        r = bt.recognize_banknote(_swatch_jpeg(self.SWATCH[100]), text='YÜZ TÜRK LİRASI')
        self.assertEqual((r['ok'], r['denomination']), (True, 100))

    def test_darkness_refuses_even_with_words(self):
        dark = _swatch_jpeg((30, 22, 18))
        for kw in ({'text': 'ELLİ TÜRK LİRASI'}, {'text': '50', 'ocr_text': '50'}):
            r = bt.recognize_banknote(dark, **kw)
            self.assertEqual((r['ok'], r['diagnosis']), (False, 'dark'), kw)

    def test_conflicting_words_and_numerals_refuse(self):
        r = bt.recognize_banknote(_swatch_jpeg(self.SWATCH[50]), text='ELLİ TÜRK LİRASI', ocr_text='20')
        self.assertEqual((r['ok'], r['diagnosis']), (False, 'conflict'))

    def test_dark_frame_refuses_with_dark_hint(self):
        r = bt.recognize_banknote(_swatch_jpeg((12, 10, 10)), text='', ocr_text='')
        self.assertFalse(r['ok'])
        self.assertEqual(r['diagnosis'], 'dark')

    def test_ocr_o_to_zero_repair_and_expert_profile(self):
        r = bt.recognize_banknote(_swatch_jpeg(self.SWATCH[200]), ocr_text='2OO', profile='uzman')
        self.assertTrue(r['ok'], r)
        self.assertEqual(r['denomination'], 200)
        self.assertEqual(r['answer'], '200 Türk lirası.')


class VoiceRouteTest(unittest.TestCase):
    """Konuşmadan isteğe: stt_turkish.py'nin yazısı ne yapılacağını söyler (sayfa /hear)."""

    def route(self, text, need_wake=False, faces=True):
        r = bt.voice_route(text, need_wake=need_wake, faces=faces)
        return r['action'], r['tool'], r['question']

    def test_requests(self):
        cases = {
            'Bunu oku.': ('read', None), 'Bu ne oku?': ('read', None), 'Ne yazıyor?': ('read', None),
            'Lütfen bunu oku': ('read', None), 'Son kullanma tarihini oku': ('ask', None),
            'Bu ne renk?': ('tool', 'color'), 'Gömleğimin rengi ne?': ('tool', 'color'),
            'Karekodu oku': ('tool', 'qr'), 'Bu kaç liralık?': ('tool', 'money'), 'Bu para kaç lira?': ('tool', 'money'),
            'Bu banknot kaç lira': ('tool', 'money'), 'Bu kaç para?': ('ask', None),
            'Etiketteki fiyat kaç lira?': ('ask', None), 'Parasetamol dozu ne?': ('ask', None),
            'Kim var?': ('who', None), 'Karşımda kim var?': ('who', None), 'Önümde ne var?': ('ask', None),
            'Saat kaç?': ('ask', None), 'Dur.': ('stop', None), 'Sus': ('stop', None), 'İptal et': ('stop', None),
        }
        for text, (action, tool) in cases.items():
            self.assertEqual(self.route(text)[:2], (action, tool), text)
        self.assertEqual(self.route('Bu ne renk, son kullanma tarihi ne?')[:2], ('ask', None))   # the date wins
        self.assertEqual(self.route('Kim var?', faces=False)[:2], ('ask', None))   # no face recognition: just ask

    def test_stop_is_heard_however_it_is_said(self):
        for text in ('Dur artık.', 'Dur dur!', 'Yeter artık', 'Tamam, yeter.', 'Tamam dur', 'Sus lütfen', 'Susar mısın?',
                     'Kes sesini', 'Konuşmayı kes', 'Durdur şunu', 'Vazgeç artık', 'Sessiz.', 'Durun'):
            self.assertEqual(self.route(text)[:2], ('stop', None), text)
        for text in ('Durak nerede?', 'Dur bakalım ne yazıyor?', 'Kapat düğmesi nerede?', 'Tamam.', 'Susuz mu bu?',
                     'Durum ne?', 'Kesme işareti var mı?', 'Konuşma ne zaman?'):
            self.assertEqual(self.route(text)[0], 'ask', text)

    def test_read_in_another_word_order(self):
        for text in ('Bana bunu oku.', 'Bunu bana oku', 'Yazıyı okusana', 'Şunu bana okur musun?'):
            self.assertEqual(self.route(text)[0], 'read', text)
        self.assertEqual(self.route('Bana son kullanma tarihini oku')[0], 'ask')

    def test_wake_word_in_hands_free_mode(self):
        self.assertEqual(self.route('Önümde ne var?', need_wake=True), ('ignore', None, ''))   # someone else talking
        self.assertEqual(self.route('Rehber, önümde ne var?', need_wake=True), ('ask', None, 'önümde ne var?'))
        self.assertEqual(self.route('Hey Rehber bunu oku', need_wake=True), ('read', None, 'bunu oku'))
        self.assertEqual(self.route('Rehberim saat kaç', need_wake=True), ('ask', None, 'saat kaç'))
        for misheard in ('Pehber', 'Fehber', 'Rehper', 'Rehbir', 'Rehbe',   # Whisper moves one letter...
                         'Ferdar', 'Fehbar', 'Vehtar', 'Rehbaj'):          # ...or two, in the same shape
            self.assertEqual(self.route(misheard + ', dur', need_wake=True)[0], 'stop', misheard)
        for other in ('Rehin bu', 'Berber nerede', 'Rehavet var', 'Hey sen dur', 'Serdar geldi', 'Ferhat dur',
                      'Ferdi dur', 'Perde açık mı', 'Verdi mi', 'Barbar', 'Darbar dur', 'Seher dur'):
            self.assertEqual(self.route(other, need_wake=True)[0], 'ignore', other)
        self.assertEqual(self.route('Rehber.', need_wake=True), ('wake', None, ''))
        self.assertEqual(self.route('Rehber, lütfen', need_wake=True)[0], 'wake')
        self.assertEqual(self.route('Rehber, dur', need_wake=False)[0], 'stop')   # push-to-talk: the name is allowed

    def test_the_word_rehber_in_someone_elses_sentence_does_not_wake(self):
        # "rehber" is also a guide, a phone's contact list, a school counsellor and the dog beside a blind user
        for other in ('Rehberlik dersi var.', 'Rehberi aç.', "Rehber'i bıraktılar.", 'Rehberde Ali var mı?',
                      'Rehberler geldi.', 'Rehberimiz çok iyiydi.', 'Rehberin nerede?', 'Rehber öğretmen geldi.',
                      'Rehber köpek burada.', 'Bizim rehber geldi.'):
            self.assertEqual(self.route(other, need_wake=True), ('ignore', None, ''), other)
        for call, question in (('Rehber, köpek var mı?', 'köpek var mı?'), ('Rehber. Öğretmen geldi mi?', 'Öğretmen geldi mi?'),
                               ('Rehberim, saat kaç?', 'saat kaç?')):   # called, then asked
            self.assertEqual(self.route(call, need_wake=True), ('ask', None, question), call)

    def test_a_broken_hey_rehber_still_wakes(self):
        # what Whisper small wrote for "(Hey) Rehber, ..." in eval_stt_turkish.py's four voices
        for heard, question in (('Hey be, ber saat kaç?', 'saat kaç?'), ('Hebe, beri saat kaç?', 'saat kaç?'),
                                ('Hey be Rehber, saat kaç?', 'saat kaç?'), ('Heydehber, saat kaç?', 'saat kaç?'),
                                ('Heyde var, saat kaç?', 'saat kaç?'), ('Hey rehber saat kaç?', 'saat kaç?'),
                                ('Heyrehber saat kaç?', 'saat kaç?'), ('Beybar. Önümde ne var?', 'Önümde ne var?'),
                                ('Teybar, dur.', 'dur.')):
            self.assertEqual(self.route(heard, need_wake=True)[2], question, heard)
        self.assertEqual(self.route('Gehpash.', need_wake=True)[0], 'wake')
        for other in ('Hey Berber, saat kaç?', 'Hey be, beş saat oldu!', 'Hey, bak saat kaç?', 'Hey Bahar, saat kaç?',
                      'Heybe nerede?', 'Hey, saat kaç?', 'Bey var mı?', 'Zeybek oynadı.', 'Gerber mama'):
            self.assertEqual(self.route(other, need_wake=True)[0], 'ignore', other)

    def test_nothing_heard(self):
        self.assertEqual(self.route(''), ('unclear', None, ''))            # push-to-talk: say so
        self.assertEqual(self.route('', need_wake=True), ('ignore', None, ''))   # hands-free: stay quiet
        self.assertEqual(self.route('  ...  ')[0], 'unclear')


class ShotPlanTest(unittest.TestCase):
    """Her istek kendi fotoğrafını alır: yazı yakın ve loşsa flaşlı, uzak sahne flaşsız, kişi hiç flaşsız."""

    def test_plans(self):
        plan = bt.shot_plan
        self.assertEqual(plan('read')['name'], 'text')
        self.assertEqual(plan('who')['name'], 'person')
        self.assertEqual([plan('tool', t)['name'] for t in ('qr', 'money', 'color', 'light')],
                         ['qr', 'money', 'color', 'light'])
        self.assertEqual(plan('ask', intent='expiry', question='Son kullanma tarihi ne?')['name'], 'text')
        self.assertEqual(plan('ask', intent='full', question='Önümde ne var?')['name'], 'scene')
        self.assertEqual(plan('ask', intent='number', question='Yoldaki tabelada ne yazıyor?')['name'], 'scene')
        self.assertEqual(plan('ask', intent='price', question='Karşıdaki rafta fiyat ne?')['name'], 'text')
        self.assertEqual(plan('ask', intent='summary', question='Bu ne?')['name'], 'text')
        self.assertEqual(plan('ask', intent='color', question='Bu ne renk?')['name'], 'color')
        self.assertEqual(plan('ask', intent='light', question='Flaş gerekir mi?')['name'], 'light')
        self.assertEqual(plan('ask', intent='full', question='Karekodda ne var?')['name'], 'qr')
        self.assertEqual(plan('nothing')['name'], 'none')
        for name, p in bt.SHOT_PLANS.items():
            self.assertTrue(p['label'].endswith('.'), name)
        p = plan('read')
        p['flash'] = 'off'   # a copy: the table is not changed
        self.assertEqual(bt.SHOT_PLANS['text']['flash'], 'auto')

    def test_flash_per_plan(self):
        duty = bt.plan_shot_flash
        text, scene, person, qr, light = (bt.shot_plan(*a) for a in (('read',), ('ask', None, 'full', 'Önümde ne var?'),
                                                                     ('who',), ('tool', 'qr'), ('tool', 'light')))
        self.assertEqual([duty(l, 'auto', text) for l in (20, 45, 120)], [160, 100, 0])   # the user's Oto curve
        self.assertEqual([duty(l, 'auto', scene) for l in (20, 45, 120, None)], [160, 0, 0, 0])   # only when dark
        self.assertEqual([duty(l, 'auto', qr) for l in (20, 45)], [100, 70])                # glare-safe
        for mode in ('auto', 'on', 'off'):
            self.assertEqual(duty(20, mode, person), 0, mode)                               # never into a face
            self.assertEqual(duty(20, mode, light), 0, mode)                                # no photo at all
        self.assertEqual([duty(120, 'on', p) for p in (text, scene)], [140, 140])           # "Flaş: Açık" wins...
        self.assertEqual([duty(20, 'off', p) for p in (text, scene, qr)], [0, 0, 0])        # ...and so does Kapalı
        self.assertEqual(duty(45, 'auto', None), bt.plan_bench_flash(45, 'auto'))           # no plan: as before


if __name__ == '__main__':
    unittest.main()
