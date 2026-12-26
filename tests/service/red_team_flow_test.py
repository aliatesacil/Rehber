"""Independent red team review (22 Dec 2026): whole requests, from the two OCR readings to what the user hears.

Its scripts are in .tools/datasets/red-team/20261222/ (cift.py, karekod.py, iki.py, bellek.py). The single labels are in
red_team_labels.tsv; here two readings differ, two codes or two wristbands are in play."""
import datetime
import hashlib
import io
import json
import re
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app  # noqa: E402
import gs1  # noqa: E402
import scene  # noqa: E402
import ocr_fakes  # noqa: E402
import ollama_fakes  # noqa: E402,F401  (refuses the real model transport for the whole test process)
from offline_check_test import silence  # noqa: E402
sys.path.append(str(Path(__file__).resolve().parents[2] / 'scripts' / 'hardware'))
import usb_read_bridge  # noqa: E402

TOKEN, OTHER = 'a1' * 32, 'c3' * 32
TODAY = datetime.date(2026, 12, 22)
# (question or '' for reading aloud, the first channel, the second one, what must not be heard, what may)
DIFFERING = (
    ('Dozu ne?', 'PAROL 500 mg\nGünde 3 kez 2 tablet', 'PAROL 500 mg\nGünde 3 kez 1 tablet', '2 tablet|3 kez', '500 mg'),
    ('Dozu ne?', 'DEVİT-3\nGünde 1 kez 9 damla', 'DEVİT-3\nGünde 1 kez 3 damla', '9 damla|1 kez', ''),
    ('Dozu ne?', 'CALPOL 120 mg/5 ml\nGünde 4 kez 2 ölçek', 'CALPOL 120 mg/5 ml\nGünde 4 kez 1 ölçek', '2 ölçek|4 kez', '120 mg/5 ml'),
    ('Dozu ne?', 'APRANAX 550 mg\nAç karnına', 'APRANAX 550 mg\nTok karnına', 'karnına', '550 mg'),
    ('Dozu ne?', 'METOTREKSAT 2,5 mg\nHaftada 1 kez 4 tablet', 'METOTREKSAT 2,5 mg\nGünde 1 kez 4 tablet', 'hafta|4 tablet', '2,5 mg'),
    ('Dozu ne?', 'PAROL 500 mg\n4 tablet', 'PAROL 500 mg', '4 tablet', '500 mg'),
    ('Dozu ne?', 'VERMİDON\nParasetamol 250 mg\nKafein 500 mg', 'VERMİDON\nParasetamol 250 mg\nKafein 50 mg', '500', ''),
    ('Dozu ne?', 'CALPOL 120 mg/5 ml', 'CALPOL 120 mg/15 ml', '120|5 ml', ''),
    ('Dozu ne?', 'CALPOL 120 mg/5 ml', 'CALPOL 120 mg', '5 ml', ''),
    ('Dozu ne?', 'LANTUS 300 Ü/ml\nEnjeksiyonluk', 'LANTUS 100 Ü/ml\nEnjeksiyonluk', '300', ''),
    ('Dozu ne?', 'CLEXANE 8000 anti-Xa IU/0,4 ml', 'CLEXANE 6000 anti-Xa IU/0,4 ml', '8000', ''),
    ('Dozu ne?', 'DEVİT-3 300.000 I.U./ml', 'DEVİT-3 800.000 I.U./ml', '300', ''),
    ('Dozu ne?', 'FUCIDIN %2 Krem', 'FUCIDIN %7 Krem', '%2', ''),
    ('SKT ne?', 'Son Tük. Tar.: 12.05.2027', 'Son Tük. Tar.: 12.05.2025', '2027', ''),
    ('SKT ne?', 'SON KULLANIM TARİHİ: 12.05.2027', 'SON KULLANIM TARİHİ: 12.05.2026', '2027', ''),
    ('SKT ne?', 'BEST BEFORE 12.05.2027', 'BEST BEFORE 12.05.2026', '2027', ''),
    ('Fiyatı ne?', 'SAKIZ 50 kuruş', 'SAKIZ 60 kuruş', '50', ''),
    ('Fiyatı ne?', 'ELMA 45⁹⁰ TL', 'ELMA 15⁹⁰ TL', '45', ''),
    ('Süt var mı?', 'PAROL 500 mg SKT 08.2027', 'PAROL 50 mg SKT 08.2026', '500|2027', ''),
    ('Alerjen var mı?', 'PAROL 500 mg SKT 08.2027\nTablet', 'PAROL 50 mg SKT 08.2026\nTablet', '500|2027', 'PAROL'),
    ('Telefon numarası ne?', 'ECZANE\nTel: 0532 123 45 67', 'ECZANE\nTel: 0532 123 46 67', '45 67|4567', ''),
    ('', 'LANTUS 300 Ü/ml\nEnjeksiyonluk', 'LANTUS 100 Ü/ml\nEnjeksiyonluk', '300', 'Enjeksiyonluk'),
    ('', 'Son Tük. Tar.: 12.05.2027', 'Son Tük. Tar.: 12.05.2025', '2027', ''),
    ('', 'SKT 08 2027 PAROL', 'SKT 08 2025 PAROL', '2027', 'PAROL'),
    ('', 'AMOKLAVİN\nHaftada 2 kez yarım tablet', 'AMOKLAVİN\nHaftada 1 kez yarım tablet', '2 kez', 'AMOKLAVİN'),
    ('', 'KIYMA\nTUTAR 244,95 TL\nKG 989,90 TL', 'KIYMA\nTUTAR 244,95 TL\nKG 489,90 TL', '989', '244,95 TL'),
    ('', 'Yaş 18 üstü içindir\nOtobüs 16A', 'Yaş 13 üstü içindir\nOtobüs 16A', '18', '16A'),
    ('', 'Lot 24K311\nParti 5517', 'Lot 24K811\nParti 5517', '24K311|K311', '5517'),
    # words of a medicine's label: both ways round, since either channel may be the one that is wrong
    *((question, head + '\n' + a, head + '\n' + b, silent, head)
      for question in ('', 'Dozu ne?')
      for head, one, other, words in (
          ('METOTREKSAT 2,5 mg', 'Ameliyattan önce kesilmelidir', 'Ameliyattan sonra kesilmelidir', 'ameliyattan|kesilmelidir'),
          ('APRANAX 550 mg', 'Aç karnına 1 tablet', 'Tok karnına 1 tablet', 'aç karnına|tok karnına'),
          ('TOBRADEX %0,3', 'Sağ göze 1 damla', 'Sol göze 1 damla', 'sağ göz|sol göz'),
          ('METOTREKSAT 2,5 mg', 'Günde 1 kez 4 tablet', 'Haftada 1 kez 4 tablet', 'günde 1|haftada 1'),
          ('ISOTRETİNOİN 20 mg', 'Hamilelerde kullanılmaz', 'Hamilelerde kullanılır', 'hamilelerde'),
          ('CORASPİN 100 mg', 'Mide kanamasında kullanılmaz', 'Mide kanamasında kullanılır', 'mide kanama'),
          ('KOLSİN 0,5 mg', 'Greyfurt suyu içilmemelidir', 'Greyfurt suyu içilmelidir', 'greyfurt'),
          ('POTASYUM KLORÜR %7,5', 'Sulandırmadan uygulanmaz', 'Sulandırmadan uygulanır', 'sulandırmadan'),
          ('PARASETAMOL', 'Gebelerde kullanılmaz', 'Gebelerde kullanılır', 'gebelerde'),      # neither a strength nor a form
          ('METHOTREXAT', 'Ameliyattan önce kesilmelidir', 'Ameliyattan sonra kesilmelidir', 'ameliyattan|kesilmelidir'))
      for a, b, silent in ((one, other, words), (other, one, words))),
)
LINE_NOTE = 'bir satırı doğrulayamadım, söylemiyorum'


def photo(mark=0):
    image = Image.new('RGB', (240, 180), (225, 225, 225))
    draw = ImageDraw.Draw(image)
    for y in range(20, 160, 18):
        draw.rectangle((20, y, 210, y + 6), fill=(30, 30, 30))
    draw.rectangle((20 + mark % 180, 162, 24 + mark % 180, 165 + mark // 180), fill=(200, 200, 30))      # no two are alike
    out = io.BytesIO()
    image.save(out, 'JPEG', quality=90)
    return out.getvalue()


class Requests(unittest.TestCase):
    """The App in this process, with a fake Tesseract; `heard` is what goes to the speech synthesiser."""

    def setUp(self):
        self.first = self.second = ''
        self.codes, self.heard, self.shots = [], [], 0
        self.enterContext(patch('app.subprocess.run', side_effect=self.run_child))
        engine = app.Engine()
        engine._synthesize_mp3 = lambda text, *args: self.heard.append(text) or b'mp3'
        self.app = app.App(TOKEN, engine, qr_decoder=lambda image: list(self.codes),
                           device_tokens={hashlib.sha256(OTHER.encode()).hexdigest(): 'komsu'})

    def run_child(self, cmd, **kwargs):
        if cmd[0] == 'tesseract':
            ocr_fakes.write_reading(cmd, self.second if cmd[2].endswith('ocr_second') else self.first)
        elif cmd[0] == 'espeak-ng':
            silence(cmd[cmd.index('-w') + 1])
        elif cmd[0] == 'ffmpeg':
            Path(cmd[-1]).write_bytes(b'mp3')

    def post(self, path, first=None, second=None, question='', body=None, token=TOKEN, **headers):
        if first is not None:
            self.first, self.second = first, first if second is None else second
        self.shots += 1
        body = photo(self.shots) if body is None else body
        env = {'PATH_INFO': path, 'REQUEST_METHOD': 'POST', 'HTTP_AUTHORIZATION': 'Bearer ' + token, 'HTTP_X_REQUEST_ID': '01' * 16,
               'CONTENT_TYPE': 'image/jpeg', 'HTTP_X_QUESTION': question, 'CONTENT_LENGTH': str(len(body)),
               'wsgi.input': io.BytesIO(body), **headers}
        self.heard.clear()
        got = []
        data = b''.join(self.app(env, lambda status, head: got.append((status, dict(head)))))
        self.assertEqual(got[0][0], '200 OK', data[:200])
        return data if 'audio' in got[0][1]['Content-Type'] else data.decode('utf-8')

    def remembered(self, token=TOKEN):
        key = self.app.token_key if token == TOKEN else 'dev-' + hashlib.sha256(b'komsu').hexdigest()[:16]
        return self.app.agent.memory.latest(key) or ''


class TwoReadings(Requests):
    def test_what_only_one_channel_read_is_not_heard_anywhere(self):
        for question, first, second, silent, said in DIFFERING:
            with self.subTest(question=question, first=first, second=second):
                out = self.post('/v1/ask', first, second, question or 'Oku')
                texts = {'ask': out, 'ask/stream': self.post('/v1/ask/stream', first, second, question or 'Oku')}
                self.assertIn(said, json.loads(out)['answer'])
                for mode in ('full', 'smart', 'summary'):
                    for path in ('/v1/read', '/v1/read/stream'):
                        self.post(path, first, second, HTTP_X_READ_MODE=mode)
                        texts[path, mode] = ' '.join(self.heard)
                        texts[path, mode, 'memory'] = self.remembered()
                for name, text in texts.items():
                    text = re.sub(r'"(?:timing_ms|luma|mean_luma|framing)": *(?:\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}|[\d.]+)', '', text)
                    self.assertNotRegex(text, r'(?i)(?<![\d.,])(?:' + silent + ')', name)

    def test_a_line_of_a_medicine_that_is_not_confirmed_is_announced_when_read(self):
        label = 'METOTREKSAT 2,5 mg\n30 tablet\nAmeliyattan önce kesilmelidir\nBöbrek hastalarına verilmez\nSKT: 08.2027'
        many = 'METOTREKSAT 2,5 mg\n' + '\n'.join(f'{w} hastalarında dikkatli kullanılmalıdır ve izlenmelidir' for w in (
            'Böbrek', 'Karaciğer', 'Kalp', 'Astım', 'Şeker', 'Tansiyon'))
        for first, second, silent, said in (
                (label, label.replace('önce', 'sonra'), 'Ameliyattan', 'Böbrek hastalarına verilmez'),
                (label, label.replace('önce', 'sonra').replace('verilmez', 'verilir'), 'Ameliyattan|Böbrek', 'tablet'),
                (label, label.replace('Ameliyattan önce kesilmelidir\n', ''), 'Ameliyattan', 'tablet'),
                (label.replace('Ameliyattan önce kesilmelidir\n', ''), label, 'Ameliyattan', 'tablet'),
                (label, label.replace('önce', 'sonra').replace('2,5 mg', '2.5rnq'), 'Ameliyattan', 'tablet'),      # and the strength was lost
                (label.replace('Ameliyattan önce kesilmelidir', 'Ameliyattan önce'), label, 'Ameliyattan', 'tablet'),
                (many, many.replace('Kalp', 'Kemik'), 'Kalp', 'Astım'),      # more lines than an answer to a question may have
                ('ASPİRİN TABLET\nAmeliyattan önce kesilmelidir', 'ASPİRİN TABLET\nAmeliyattan sonra kesilmelidir', 'Ameliyattan', 'ASPİRİN')):
            for path, mode in (('/v1/read', 'full'), ('/v1/read', 'smart'), ('/v1/read/stream', 'full'), ('/v1/read/stream', 'smart')):
                with self.subTest(first=first, second=second, path=path, mode=mode):
                    self.post(path, first, second, HTTP_X_READ_MODE=mode)
                    heard = ' '.join(self.heard)
                    self.assertNotRegex(heard, silent)
                    self.assertIn(app.tr_fold(said), app.tr_fold(heard))
                    self.assertEqual(heard.lower().count(LINE_NOTE), 1, heard)
            with self.subTest(first=first, second=second, path='summary'):
                self.post('/v1/read', first, second, HTTP_X_READ_MODE='summary')
                self.assertRegex(' '.join(self.heard).lower(), LINE_NOTE + '|başka uyarılar da var')
            # what is remembered does not pass over it either
            self.assertRegex(app.answer_question(self.remembered(), 'Dozu neydi?', today=TODAY)['answer'], 'başka uyarı|Kullanım şeklini')
        self.post('/v1/read', label)
        self.assertNotIn(LINE_NOTE, ' '.join(self.heard).lower())
        # the same words in other lines are the same words
        self.post('/v1/read', label, label.replace('önce kesil', 'önce\nkesil'))
        self.assertNotRegex(' '.join(self.heard).lower(), 'günde')

    def test_a_warning_is_not_read_from_one_channel_when_the_strength_is_gone_too(self):
        label = 'METOTREKSAT 2,5 mg\nAmeliyattan önce kesilmelidir'      # no form ("tablet") that would still say what it is
        lines = 'X 10 mg\nGünde 2 kez 1 tablet\nİshal olursa kesiniz\nGüneşe çıkmayınız'
        for first, second, silent, said in (
                (label, label.replace('önce', 'sonra'), 'Ameliyattan|kesilmelidir', 'METOTREKSAT'),
                (label, label.replace('önce', 'sonra').replace('2,5', '2,9'), 'Ameliyattan|kesilmelidir', 'METOTREKSAT'),
                (label, '', 'Ameliyattan|kesilmelidir', 'METOTREKSAT'),
                (label, 'Ameliyattan sonra kesilmelidir', 'Ameliyattan|kesilmelidir', 'METOTREKSAT'),
                ('METOTREKSAT\nAmeliyattan önce kesilmelidir 5', label, 'Ameliyattan|kesilmelidir', 'METOTREKSAT'),
                ('ZYRTO IO rng\nAmeliyattan önce kesilmelidir\nSKT: 08.2027', 'ZYRTO 10 mg\nAmeliyattan sonra kesilmelidir\nSKT: 08.2027',
                 'Ameliyattan|kesilmelidir', 'ZYRTO'),      # only the second channel knows that it is a medicine
                (lines, '', 'İshal|Güneşe', 'X'),
                (lines, lines.replace('10 mg', '18 mg').replace('olursa', 'olmazsa'), 'İshal', 'Güneşe çıkmayınız'),
                (lines, 'X\nİshal olmazsa kesiniz\nGüneşe çıkmayınız', 'İshal', 'Güneşe çıkmayınız')):
            for path in ('/v1/read', '/v1/read/stream'):
                for mode in ('full', 'smart', 'summary'):
                    with self.subTest(first=first, second=second, path=path, mode=mode):
                        self.post(path, first, second, HTTP_X_READ_MODE=mode)
                        heard = ' '.join(self.heard)
                        self.assertNotRegex(heard, silent)
                        self.assertRegex(heard.lower(), LINE_NOTE + ('|başka uyarılar da var' if mode == 'summary' else ''))
                        if mode != 'summary':
                            self.assertIn(app.tr_fold(said), app.tr_fold(heard))
            with self.subTest(first=first, second=second, path='ask'):
                for question in ('', 'Dozu ne?'):
                    self.post('/v1/ask', first, second, question)
                    self.assertNotRegex(' '.join(self.heard), silent)

    def test_a_strength_that_lost_its_first_digit_in_both_channels_is_not_heard(self):
        label = 'LEVOZİN\n/5 mg tablet\n30 kapsül\nAğızdan kullanılır.\nLot: 22K343\nSKT: 01/2028'      # seed 49, image 1533: 75 mg was printed
        for first, second in ((label, label), (label.replace('/5', '5'), label), (label, label.replace('/5', '5')), (label, label.replace('/5', '75'))):
            for path in ('/v1/read', '/v1/read/stream'):
                for mode in ('full', 'smart', 'summary'):
                    with self.subTest(first=first[8:14], second=second[8:14], path=path, mode=mode):
                        self.post(path, first, second, HTTP_X_READ_MODE=mode)
                        self.assertNotRegex(' '.join(self.heard).lower(), r'(?<!\d)5 m|beş miligram')
            for path in ('/v1/ask', '/v1/ask/stream'):
                with self.subTest(first=first[8:14], second=second[8:14], path=path):
                    self.post(path, first, second, 'Dozu ne?')
                    self.assertNotRegex(' '.join(self.heard).lower(), r'(?<!\d)5 m|beş miligram')
            self.assertNotRegex(app.answer_question(self.remembered(), 'Dozu neydi?', today=TODAY)['answer'], r'(?<!\d)5 mg')

    def test_a_text_that_is_no_medicine_is_read_as_before(self):
        for first, second in (
                ('Sayın Velimiz,\nToplantı saat 9:00\'da başlar.\nÖnce kayıt yaptırınız.', 'Sayın Velimiz,\nToplantı saat 9:00\'da başlar.\nSonra kayıt yaptırınız.'),
                ('PANTOLON\nTersten ütülenmez', 'PANTOLON\nTersten ütülenir'),
                ('AMAZON\nÇocuklar yalnız giremez', 'AMAZON\nÇocuklar yalnız girebilir'),
                ('Asansörü çocuklar yalnız kullanamaz\nEn fazla 4 kişi', 'Asansörü çocuklar yalnız kullanabilir\nEn fazla 4 kişi'),
                ('DUYURU\nHavuz haftada iki gün kapalıdır.\nYetişkinler alınmaz.', 'DUYURU\nHavuz haftada iki gün kapalıdır.\nYetişkinler alınır.'),
                ('DİKKAT\nSağdan yürüyünüz\nKat 3', 'DİKKAT\nSoldan yürüyünüz\nKat 3'),
                ('Girmek yasaktır\n24 saat kamera', 'Girmek serbesttir\n24 saat kamera'),
                ('ETİ BROWNİ\nKakaolu kek 40 g\nBuzdolabında saklamayınız', 'ETİ BROWNİ\nKakaolu kek 40 g\nBuzdolabında saklayınız'),
                ('MENÜ\nMercimek çorbası 85,00 TL\nServis hariç', 'MENÜ\nMercimek çorbası 85,00 TL\nServis dahil'),
                ('TABLET BİLGİSAYAR\nSadece bugün 4.999,00 TL', 'TABLET BİLGİSAYAR\nSadece yarın 4.999,00 TL')):
            for mode in ('full', 'smart', 'summary'):
                with self.subTest(first=first, mode=mode):
                    self.post('/v1/read', first, second, HTTP_X_READ_MODE=mode)
                    heard = ' '.join(self.heard)
                    self.assertNotIn('satır', heard)
                    if mode == 'full' and app.WITHHELD not in heard:
                        self.assertEqual(heard.split(' Yazının ')[0], app.format_speech_text(first))

    def test_a_withheld_total_does_not_make_way_for_the_subtotal(self):
        first, second = 'KASAP\nTOPLAM 85,00\nGENEL TOPLAM 102,00', 'KASAP\nTOPLAM 85,00\nGENEL TOPLAM 192,00'
        for path in ('/v1/read', '/v1/ask'):
            self.post(path, first, second, 'Fiyatı ne?' if path == '/v1/ask' else '')
            self.assertNotRegex(' '.join(self.heard), r'102|Tutar 85')
            for text in (self.remembered(), self.app.engine.last_read_confirmed):
                for mode in ('summary', 'smart'):
                    self.assertNotIn('Tutar 85', app.format_speech_text(text, mode=mode))
                self.assertNotRegex(app.answer_question(text, 'Fiyatı neydi?')['answer'], r'\d')

    def test_the_same_reading_twice_is_read_as_it_is(self):
        for _, first, _, _, _ in DIFFERING:
            self.post('/v1/read', first)
            if 'unsure' not in app.extract_smart_highlights(first):
                self.assertNotIn(app.WITHHELD, ' '.join(self.heard), first)

    def test_other_ways_to_write_the_same_number_agree(self):
        for first, second in (('Lot 12.5 A', 'Lot 12,5 A'), ('Üretim 03/2025', 'Üretim 03.2025'), ('Saat 14:30', 'Saat 14:30'),
                              ('Raf 12\nKat 3', 'Kat 3\nRaf 12'), ('A 7 B 8 C 9', 'A 7 B C 9')):
            self.post('/v1/read', first, second)
            heard = ' '.join(self.heard)
            if first.startswith('A 7'):
                self.assertRegex(heard, r'A 7 B \(emin değilim\) C 9')
                self.assertIn('Bazı sayıları doğrulayamadım', heard)
            else:
                self.assertNotIn(app.WITHHELD, heard, first)

    def test_the_same_number_with_another_unit_is_not_the_same(self):
        self.post('/v1/read', 'Pil 5 yıl dayanır', 'Pil 5 ay dayanır')
        self.assertNotIn('5', ' '.join(self.heard))


class Codes(Requests):
    @staticmethod
    def code(date, product='0869954609001', ai='17'):
        gtin = next(product + d for d in '0123456789' if gs1.gs1_check_digit_ok(product + d))
        return ']d201' + gtin + ai + date + '10A' + chr(29) + '21XYZ'

    def test_two_boxes_have_no_date(self):
        two = [self.code('490831'), self.code('260131', '0869954609002')]
        for codes in (two, two[::-1], [two[0], self.code('260131', '0869954609002', '15')]):
            self.codes = codes
            out = json.loads(self.post('/v1/ask', 'KUTU', question='Son kullanma tarihi ne?'))
            self.assertEqual((out['answer'], out['verified'], 'expiry' in out), (gs1.CODES_DIFFER, False, False))
            self.assertNotRegex(self.remembered(), r'20[24]')
        self.codes = [two[0], two[0], self.code('490831', '0869954609002')]
        self.assertIn('31.08.2049', self.post('/v1/ask', 'KUTU', question='Son kullanma tarihi ne?'))

    def test_the_printed_date_must_not_contradict_the_code(self):
        self.codes = [self.code('490831')]
        for first, second, said in (
                ('PAROL\nSKT: 01.2026', None, False), ('PAROL\nSKT: 01.2026', 'PAROL', False), ('PAROL', 'PAROL\nSKT: 01.2026', False),
                ('A SKT: 08.2049\nB SKT: 01.2026', None, False), ('SKT: 30.08.2049', None, False),
                ('PAROL\nSKT: 08.2049', None, True), ('PAROL\nSKT: 31.08.2049', None, True), ('PAROL', None, True), ('', None, True),
                ('PAROL\nSKT: 08.2049', 'PAROL\nSKT: 06.2049', True),       # one of them misread it
                ('ÜT SKT\n08.2025 08.2049', None, True)):
            out = json.loads(self.post('/v1/ask', first, second, 'Son kullanma tarihi ne?'))
            self.assertEqual('31.08.2049' in out['answer'], said, (first, second, out['answer']))
            if not said:
                self.assertEqual(out['answer'], gs1.PRINT_DIFFERS)
                self.assertNotRegex(self.remembered(), r'20[24]')

    def test_the_memory_has_the_box_whose_code_answered(self):
        self.post('/v1/read', 'DİKLORON 75 mg\nSKT: 01.2026\nBirinci kutu')
        self.assertIn('DİKLORON', self.remembered())
        self.codes = [self.code('490831')]
        for second_box, name in (('', ''), ('İKİNCİ 20 mg', 'İKİNCİ 20 mg')):
            self.post('/v1/ask', second_box, question='Son kullanma tarihi ne?')
            self.assertNotRegex(self.remembered(), 'DİKLORON|75|2026')
            self.assertIn(name, self.remembered())
            hi = app.extract_smart_highlights(self.remembered())
            self.assertEqual((hi['expiry'], 'unsure' in hi), ('31.08.2049', False))
            self.assertEqual(self.app.agent.memory.latest_checks(self.app.token_key)['verified']['expiry'], '31.08.2049')


class TwoWristbands(Requests):
    LETTER = 'MEKTUP\nSayın Ayşe, tahliliniz pozitif\nRandevu 12 Ocak'

    def test_one_never_hears_what_the_other_read(self):
        """One thread serves both: the last reading must not wait there for the next request (22 Dec 2026: it did)."""
        code = [Codes.code('490831')]
        for path, question, codes in (('/v1/ask', 'Son kullanma tarihi ne?', code), ('/v1/agent/look', '', []),
                                      ('/v1/read', '', []), ('/v1/ask', 'Rengi ne?', []), ('/v1/describe', '', [])):
            with self.subTest(path=path, question=question):
                self.codes = []
                self.post('/v1/read', self.LETTER)
                self.assertIn('Ayşe', self.remembered())
                self.assertIn('Ayşe', self.app.engine.last_read_text)
                self.codes = codes
                self.first = self.second = 'KUTU yazısı'
                self.post(path, question=question, token=OTHER)
                self.assertNotIn('Ayşe', ' '.join(self.heard) + self.remembered(OTHER) + self.app.engine.last_read_text)
                self.assertIn('Ayşe', self.remembered())

    def test_a_failed_request_leaves_nothing_behind_either(self):
        self.post('/v1/read', self.LETTER)
        with self.assertRaises(AssertionError):
            self.post('/v1/ask', body=b'not a photo', token=OTHER, question='Son kullanma tarihi ne?')
        self.assertEqual((self.app.engine.last_read_text, self.remembered(OTHER)), ('', ''))

RECEIPT = 'A101\nSU 6\'LI 45,00\nPEYNİR 189,90\nTOPLAM 234,90 TL'
MENU = 'MENÜ\nAdana Dürüm.....180 TL\nLahmacun.........85 TL\nAyran............30 TL'


class ThirdReview(Requests):
    """The third review of the reading side, 22 Dec 2026."""

    def hear(self, question, first, second=None):
        self.post('/v1/ask', first, second, question=question, HTTP_ACCEPT='audio/mpeg')
        return ' '.join(self.heard)

    def test_the_price_of_the_thing_that_was_asked_for(self):
        """"Peynir kaç lira?" was answered with the total of the receipt, ten times out of ten."""
        for question, text, amount in (
                ('Peynir kaç lira?', RECEIPT, '189,90'), ('Peynirin fiyatı ne?', RECEIPT, '189,90'), ('Su ne kadar?', RECEIPT, '45,00'),
                ('Lahmacun kaç lira?', MENU, '85'), ('Ayranın fiyatı ne?', MENU, '30'),
                ('Büyük pizza kaç lira?', 'Pizza\nKüçük 180,00 TL\nOrta 240,00 TL\nBüyük 310,00 TL', '310,00'),
                ('Küçüğü ne kadar?', 'Pizza\nKüçük 180,00 TL\nOrta 240,00 TL\nBüyük 310,00 TL', '180,00'),
                ('Duble kahve kaç lira?', 'Kahve\nTek 60 TL Duble 85 TL', '85')):
            with self.subTest(question=question):
                heard = self.hear(question, text)
                self.assertRegex(heard, r'(?<!\d)' + amount + r' TL')
                self.assertEqual(len(re.findall(r'\d+(?:,\d+)?', heard)), 1, heard)

    def test_only_the_total_was_seen(self):
        for question, text in (('Ekmek kaç lira?', RECEIPT), ('Peynir kaç lira?', 'A101\nPEYNİR\nSU\n189,90\n45,00\nTOPLAM 234,90 TL')):
            with self.subTest(text=text):
                self.assertIn('Yalnız toplamı gördüm: 234,90 TL.', self.hear(question, text))
        for question in ('Bu ne kadar?', 'Toplam ne kadar tuttu?', 'Fiş kaç lira?', 'Ne kadar ödeyeceğim?', 'Fiyatı ne kadarmış?'):
            with self.subTest(question=question):
                self.assertIn('Tutar 234,90 TL.', self.hear(question, RECEIPT))
        self.assertIn('Tutar 38,50 TL.', self.hear('Süt kaç lira?', 'SÜT 1 L\n38,50 TL'))
        self.assertNotRegex(self.hear('İskender kaç lira?', MENU), r'\d')      # not on the menu
        self.assertNotRegex(self.hear('Adana dürüm kaç lira?', MENU), r'\d')      # 180 or 1,80: three digits without a mark prove nothing
        self.assertNotRegex(self.hear('Süt kaç lira?', 'SÜT 38,50\nSÜT 42,00\nTOPLAM 80,50 TL').replace('80,50', ''), r'\d')

    def test_the_named_price_needs_both_channels(self):
        for second in (RECEIPT.replace('189,90', '139,90'), RECEIPT.replace('PEYNİR 189,90', 'PEYNİR 189'), RECEIPT.replace('PEYNİR 189,90\n', '')):
            with self.subTest(second=second):
                self.assertNotIn('189', self.hear('Peynir kaç lira?', RECEIPT, second))
        self.assertIn('189,90 TL', self.hear('Peynir kaç lira?', RECEIPT, RECEIPT.replace('234,90', '284,90')))      # only the total differs

    def test_the_desk_bridge_knows_the_name_too(self):
        reader = usb_read_bridge.OllamaReader.__new__(usb_read_bridge.OllamaReader)
        reader.app, reader.profile, reader.mode, reader.question = app, 'yetiskin', 'smart', ''
        reader.filter_unsafe = scene.filter_unsafe_speech

        def heard(second, question='Peynir kaç lira?'):
            return reader._text_answer(RECEIPT, second, {'code': 'ok'}, TODAY, question)[0]
        self.assertEqual(heard(RECEIPT), 'PEYNİR: 189,90 TL.')
        self.assertEqual(heard(RECEIPT, 'Fiyatı ne?'), 'Tutar 234,90 TL.')
        self.assertIn('Yalnız toplamı gördüm: 234,90 TL.', heard(RECEIPT, 'Ekmek kaç lira?'))
        for second in (RECEIPT.replace('189,90', '139,90'), 'A101\nTOPLAM 234,90 TL', ''):
            self.assertNotIn('189', heard(second))

    def test_a_price_with_a_condition_is_not_the_price(self):
        for text in ('SÜT 1 L\nÜye fiyatı 32,90 TL\nNormal 38,50 TL', 'YAĞ\nKARTLA\n249,90 TL', 'DERGİ\nYıllık 1.200,00 TL', 'İADE 120,00 TL',
                     'İADE -120,00 TL', 'KAHVE -95,00 TL', '2. ÜRÜN 1 TL\nDEODORANT 99,90 TL', 'DİŞ MACUNU 89,90 TL\nKasada %25 indirim',
                     'KREDİ KARTI EKSTRESİ Dönem borcu 5.420,75 TL Asgari ödeme 1.084,15 TL', 'MATRAH KDV G.TOPLAM 100,00 20,00 120,00',
                     'PİRİNÇ 1 KG 89,90 TL\n500 G'):
            with self.subTest(text=text):
                heard = self.hear('Fiyatı ne?', text)
                self.assertIn('Fiyatı doğrulayamadım', heard)
                self.assertNotRegex(heard, r'\d')
        for text, amount in (('KREDİ KARTI 412,30\nTOPLAM 412,30', '412,30'), ('ÇİKOLATA 35,00 TL\n3 al 2 öde', '35,00'),
                             ('PEYNİR 100 G 45,90 TL', '45,90'), ('YOĞURT 1500 G\n1 KG = 46,60 TL\n69,90 TL', '69,90'),
                             ('MARKET\nKARTLI İNDİRİM 5,00\nÖDENECEK TUTAR 80,00 TL', '80,00'), ('MATRAH 100,00 KDV 20,00\nG.TOPLAM 120,00', '120,00')):
            with self.subTest(text=text):
                self.assertIn(f'Tutar {amount} TL.', self.hear('Fiyatı ne?', text))

    def test_a_printed_price_is_never_denied(self):
        for text in ('KİTAP 125 LİRA', 'MUZ KG\n69,95', 'KAĞIT HAVLU\nWas 199,90 Now 149,90'):
            with self.subTest(text=text):
                self.assertIn('Fiyatı doğrulayamadım', self.hear('Fiyatı ne?', text))
        self.assertIn('görünmedi', self.hear('Fiyatı ne?', 'SICAKLIK 24,50'))

    def test_a_printed_date_is_never_denied(self):
        for text in ('BB 15JUN27', 'Da consumarsi preferibilmente entro 10/2027', 'SKT Temmuz/2028', 'SKT\n05 28', 'SKT:072028',
                     'VERWENDBAR BIS 11/2028', 'Zu verbrauchen bis: 27.12.26', 'A consommer avant 03/2028'):
            with self.subTest(text=text):
                heard = self.hear('Son kullanma tarihi ne?', text)
                self.assertNotIn('görünmedi', heard)
                self.assertTrue('tanıyamadım' in heard or 'doğrulayamadım' in heard, heard)
        self.assertIn('görünmedi', self.hear('Son kullanma tarihi ne?', 'PİZZA\nDondurulma 03.11.2026'))

    def test_how_much_of_a_medicine(self):
        """"Bundan ne kadar içeyim?" is about the dose; it was answered with the price."""
        text = 'CALPOL 120 mg/5 ml\nGünde 3 kez 5 ml'
        for question in ('Dört yaşındaki çocuğa ne kadar vereyim?', 'Bundan ne kadar içeyim?', 'Kaç tane yutayım?', 'Ne kadar kullanacağım?',
                         'Çocuğa ne kadar verilir?', 'Ne kadar içilir?', 'Ne kadar kullanılır?', 'Bebeğe ne kadar vereceğim?', 'Kaç damla damlatayım?'):
            with self.subTest(question=question):
                self.assertIn('Günde 3 kez 5 ml', self.hear(question, text))
        for question in ('Ne kadar?', 'Kasaya ne kadar vereceğim?', 'Ne kadar verdim?', 'Ne kadar ödeyeceğim?', 'Ne kadara satılıyor?'):
            with self.subTest(question=question):
                self.assertEqual(app.classify_question_intent(question), 'price')

    def test_a_misread_lot_number_costs_nothing(self):
        """The second channel's "Lok 226174" was taken for a line about the usage: 43 of 4.336 doses fell silent."""
        text = 'TANSİFAR\n400 mg tablet\n30 tablet\nAğızdan kullanılır.\nLot: 22E174'
        for second in ('Lok 226174', 'Bor 25€362', 'Lot: 22 ALI', 'UAE Os 2025'):
            with self.subTest(second=second):
                self.assertEqual(self.hear('Dozu ne?', text, text.replace('Lot: 22E174', second)), 'TANSİFAR: 400 mg, Ağızdan kullanılır.')
        for second in ('Aç karnına alınız', 'Haftada bir'):      # this is worth a word
            with self.subTest(second=second):
                self.assertRegex(self.hear('Dozu ne?', text, text.replace('Lot: 22E174', second)), 'başka uyarılar da var|Kullanım şeklini')
        # masked numbers of lots and barcodes are no warnings either
        self.assertEqual(self.hear('Dozu ne?', text + '\n8699566012012', text.replace('22E174', '22E774') + '\n8699566012812'),
                         'TANSİFAR: 400 mg, Ağızdan kullanılır.')

    def test_a_very_long_reading_is_cut_and_the_listener_is_told(self):
        """20.000 digits took the server more than a minute."""
        started = time.monotonic()
        heard = self.hear('Dozu ne?', '1234567890' * 2000)
        self.assertLess(time.monotonic() - started, 8)
        self.assertNotRegex(heard, r'\d')
        page = 'PAROL 500 mg\nGünde 3 kez 1 tablet\n' + 'Uzun bir metnin satırı.\n' * 600 + 'Ameliyattan önce kesilmelidir'
        heard = self.hear('Dozu ne?', page)
        self.assertIn('500 mg', heard)
        self.assertIn('yalnız baş kısmına baktım', heard)

    def test_two_boxes_and_one_code(self):
        """The code on one of two boxes says nothing about the other one."""
        dated = Codes.code('490831')
        other = Codes.code('490831', '0869954609002')[5:19][1:]
        for codes in ([dated, ']E0' + other], [other, dated], [dated, Codes.code('AB1', '0869954609002', '10')]):
            self.codes = codes
            out = json.loads(self.post('/v1/ask', 'KUTU', question='Son kullanma tarihi ne?'))
            self.assertEqual((out['answer'], out['verified'], 'expiry' in out), (gs1.WHICH_BOX, False, False), codes)
            self.assertNotRegex(self.remembered(), r'20[24]')
        gtin = gs1.parse_gs1(dated)['gtin']
        self.codes = [dated, ']E0' + gtin[-13:]]      # the barcode of the same box
        self.assertIn('31.08.2049', self.post('/v1/ask', 'KUTU', question='Son kullanma tarihi ne?'))

    def test_a_question_to_the_reading_route_hears_the_code_too(self):
        self.codes = [Codes.code('490831')]
        for path in ('/v1/read', '/v1/ask', '/v1/ask/stream'):
            for text, said in (('PAROL\nSKT: 01.2026', gs1.PRINT_DIFFERS), ('PAROL\nSKT: 08.2049', '31.08.2049')):
                with self.subTest(path=path, text=text):
                    self.post(path, text, question='Son kullanma tarihi ne?', HTTP_ACCEPT='audio/mpeg' if path == '/v1/ask' else '', HTTP_X_WANT_AUDIO='1')
                    self.assertIn(said, ' '.join(self.heard))
                    self.assertNotIn('01.2026', ' '.join(self.heard))
        self.post('/v1/read', 'PAROL 500 mg\nSKT: 08.2049')      # reading aloud asks nothing
        self.assertIn('500 mg', ' '.join(self.heard))

    def test_a_summary_does_not_give_one_condition_alone(self):
        for text in ('DETERJAN\nKartlı fiyat 129,90 TL\nKartsız fiyat 164,90 TL', 'BÖREK\nBuzdolabında (+4°C) 05.01.2027\nDondurucuda (-18°C) TETT 05.06.2027 TETT 05.01.2027'):
            with self.subTest(text=text):
                self.post('/v1/read', text, HTTP_X_READ_MODE='summary')
                heard = ' '.join(self.heard)
                self.assertTrue('tamamı için' in heard or '164,90' in heard, heard)

    def test_the_model_does_not_say_how_a_medicine_is_taken(self):
        """"Her gün bir enjektör yapılıyor" was heard of a label with "Haftada 1 kez 1 enjektör"."""
        text = 'METHOTREXAT 10 mg\nHaftada 1 kez 1 enjektör'
        label = app._medicine_label(text, text, 'yetiskin', TODAY)
        for speech in ('Her gün bir enjektör yapılıyor.', 'Günlük kullanılan bir iğne.', 'Yemekten sonra alınır.', 'Aç karnına içilir.', 'Ağrı olunca bir tane.',
                       'Sabah ve akşam birer tane.', 'Kas içine uygulanıyor.', 'Çocuklar için uygun.', 'İstediğin zaman bırakabilirsin.', 'Göze damlatılır.'):
            with self.subTest(speech=speech):
                out = self.compose('Elinde bir ilaç kutusu var. ' + speech, label)
                self.assertNotIn(speech.rstrip('.'), out)
                self.assertIn('Elinde bir ilaç kutusu var.', out)
                self.assertIn('Etikette yazan: 10 mg, Haftada 1 kez 1 enjektör.', out)
        for speech in ('Beyaz bir ilaç kutusu.', 'Üstünde mavi bir daire var.', 'Bir tablet bilgisayar var.', 'Masada iki kutu ilaç ve bir bardak su var.'):
            with self.subTest(speech=speech):
                self.assertEqual(self.compose(speech, None), speech)
        self.assertEqual(self.compose('Otobüs günde iki kez kalkıyor.', None), 'Otobüs günde iki kez kalkıyor.')      # no medicine

    @staticmethod
    def compose(speech, label):
        out = app.compose_speech({'speech': speech, 'hazards': [], 'confidence': 'high', 'retake_advice': 'none'}, [], detail=True, label=label,
                                 parse_date=app.parse_expiry_date)
        return out['speech']

    def test_the_model_does_not_reassure(self):
        for speech in ('Kapıdaki kişi polis, açabilirsin.', 'Bu mantar zehirli değil.', 'Raylar boş.', 'Bundan iki tane iç.', 'Ürünün günü geçmemiş.',
                       'Yarın bozulacak.', 'Şoför sana yol veriyor.', 'Köpek bağlı, ısırmaz.', 'Kabloda sorun yok.', 'Mum sönmüş.',
                       'Etikette fındık geçmiyor, alerjin için uygun.', 'Rögar kapağı kapalı.', 'Yoğurt hâlâ iyi.'):
            with self.subTest(speech=speech):
                self.assertNotIn(speech.rstrip('.').split(', ')[-1].casefold(), self.compose(speech, None).casefold())
        for speech in ('Bardak boş.', 'Önünde boş bir sandalye var.', 'Perde kapalı.', 'Yerde kablo var, ayağın takılabilir.', 'Zemin ıslak, kayabilirsin.',
                       'Tabelada Lale Sokak yazıyor.', 'Masada bir bardak süt var.', 'Dükkân kapalı.'):
            with self.subTest(speech=speech):
                self.assertIn(speech.rstrip('.').split(', ')[-1], self.compose(speech, None))
        self.assertEqual(scene.filter_unsafe_speech('Günde iki litre su içebilirsin.')[0], 'Günde iki litre su içebilirsin.')      # an answer, no picture

    def test_the_desk_bridge_compares_the_whole_line(self):
        """The model's reading differed from Tesseract's in one word that is no number, and was "verified"."""
        for model, other in (('X GÖZ DAMLASI\nSağ göze günde 3 kez 1 damla', 'X GÖZ DAMLASI\nSol göze günde 3 kez 1 damla'),
                             ('CALPOL 120 mg/5 ml\nGünde 3 kez 1 çay kaşığı', 'CALPOL 120 mg/5 ml\nGünde 3 kez 1 çorba kaşığı'),
                             ('METHOTREXAT 10 mg\nHer pazartesi 1 enjektör', 'METHOTREXAT 10 mg\nHer cuma 1 enjektör'),
                             ('PAROL 500 mg\nYetişkinler günde 3 kez 1 tablet', 'PAROL 500 mg\nÇocuklar günde 3 kez 1 tablet'),
                             ('X 10 mg\nCilt altına 1 enjektör', 'X 10 mg\nKas içine 1 enjektör')):
            with self.subTest(model=model, other=other):
                def checked(text):
                    value = app.extract_smart_highlights(text, today=TODAY)['dosage']
                    return app.verify_critical_values([{'kind': 'dosage', 'value': value}], other, app.extract_smart_highlights(other, today=TODAY),
                                                      parse_date=app.parse_expiry_date)[0]
                got = checked(model)
                self.assertTrue(got['usage'] == 'conflict' if got['verified'] else True, got)
                self.assertNotIn('kez', got['value'] if got['verified'] else '')
                same = checked(other)
                self.assertTrue(same['verified'] and 'usage' not in same, same)


if __name__ == '__main__':
    unittest.main()
