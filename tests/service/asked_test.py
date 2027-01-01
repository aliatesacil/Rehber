#!/usr/bin/env python3
"""Etikette yazan şey sorulunca o satır söylenir, okunaklı yazı boşa bırakılmaz (services/ocr/asked.py; 27 Aralık 2026)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/ocr'))

import app  # noqa: E402
import asked  # noqa: E402

BOX = 'PARASEN 500 mg\nParasetamol\n20 tablet\nGünde 3 kez 1 tablet\nSKT: 08.2028\nParti No: A1234'
FOOD = 'FINDIKLI BİSKÜVİ\nNet 250 g\nYağ 12 g\nFiyat: 64,90 TL'


class LineTest(unittest.TestCase):
    def test_the_printed_line_is_the_answer(self):
        for question, text, line in (
                ('Parti numarası ne?', BOX, 'Parti No: A1234.'), ('Kaç tablet var?', BOX, '20 tablet.'), ('Kaç gram?', FOOD, 'Net 250 g.'),
                ('Bu kaç gram?', FOOD, 'Net 250 g.'), ('Paketin ağırlığı ne kadar?', FOOD, 'Net 250 g.'), ('Kaç mililitre?', 'AYRAN\n300 ml', '300 ml.'),
                ('Kaç gram?', 'Yağ 12 g', ''), ('Kaç gram?', 'Yağ\n12 g\nŞeker\n3 g\nNet 250 g', 'Net 250 g.'), ('Kaç gram?', 'Yağ\n12 g\nŞeker\n3 g', ''),
                ('Kaç tablet var?', 'PAROL 500 mg tablet\n20 tablet', '20 tablet.'), ('Kaç tablet var?', 'PAROL 500 mg film tablet', ''),
                ('Kaç tablet var?', 'Günde 12 tablet', ''), ('Kaç tablet var?', '30 film kaplı tablet', '30 film kaplı tablet.'),
                ('Kaç tablet var?', 'Günde 3 kez 1 tablet', ''), ('Parti numarası ne?', '', ''),
                ('Bu ne?', BOX, ''), ('Kaç gram?', None, '')):
            self.assertEqual(asked.line_for(question, text), line, question)

    def test_other_questions_are_left_alone(self):
        for question in ('Bir yumurta kaç gram?', 'Evde kaç kilo un var?', 'Kaç kiloyum?', 'Günde kaç tablet içeyim?', 'Kaç lira?', '', None):
            self.assertFalse(asked.is_asked(question), question)

    def test_what_is_missing_is_named(self):
        said = 'Numara veya tabela kodu görünmedi. Kutuda görünen: AYRAN.'
        self.assertEqual(asked.answer_for('Kaç mililitre?', 'AYRAN', said), 'Hacmi görünmedi. Kutuda görünen: AYRAN.')
        self.assertEqual(asked.answer_for('Bu kaç numara?', 'AYRAN', said), said)
        self.assertEqual(asked.answer_for('Kaç tablet var?', 'PAROL', 'Doz 500 mg.'), 'Doz 500 mg.')


class TwoQuestionsTest(unittest.TestCase):
    """"Parti numarası ve son kullanma tarihi ne?": yalnız biri cevaplanıyor, öbürünün atlandığı söylenmiyordu (1 Ocak 2027)."""
    BOX = BOX + '\nFiyat: 64,90 TL'

    def test_only_a_sentence_whose_every_part_is_on_the_label_is_split(self):
        for question, count in (('Parti numarası ve son kullanma tarihi ne?', 2), ('Son kullanma tarihi ve dozu ne?', 2), ('Kaç lira? Kaç tablet var?', 2),
                                ('Son kullanma tarihi, dozu ve parti numarası ne?', 3), ('Alerjen var mı, fiyatı ne?', 2),
                                ('Parti ve seri numarası ne?', 1), ('Telefonu ve numarası ne?', 1), ('Süt ve fındık var mı?', 1), ('Bu ne ve kaç lira?', 1),
                                ('Günde kaç tablet ve nasıl içilir?', 1), ('Bunu içebilir miyim ve son kullanma tarihi ne?', 1), ('Kaç tablet var?', 1)):
            self.assertEqual(len(asked.question_parts(app, question)), count, question)
        self.assertEqual((asked.question_parts(app, ''), asked.question_parts(app, None)), ([''], [None]))

    def ask(self, question, first=None, second=None):
        """Sunucunun katı, kameranın yerine hazır iki okumayla."""
        engine, first = app.Engine(), first or self.BOX

        def reading(jpeg, question='', **kwargs):
            engine.last_read_text = first

            def answer(text, withheld=()):
                return app.answer_question(text, question=question, read_mode='smart', profile='yetiskin', today=None, withheld=withheld)
            return engine._offline_checked(answer(first), first, second or first, 'yetiskin', None, None, None, answer)
        engine.ask = reading
        return asked.install_engine(engine).ask(b'', question=question)

    def test_both_are_answered(self):
        self.assertEqual(self.ask('Parti numarası ve son kullanma tarihi ne?')['answer'], 'Parti No: A1234. Son kullanma tarihi 08.2028.')
        self.assertEqual(self.ask('Kaç lira ve kaç tablet var?')['answer'], 'Tutar 64,90 TL. 20 tablet.')
        both = self.ask('Son kullanma tarihi ve dozu ne?')
        self.assertIn('08.2028', both['answer'])
        self.assertIn('500 mg', both['answer'])
        self.assertTrue(both['answer'].startswith(both['first_sentence']))

    def test_each_half_keeps_the_two_reader_rule(self):
        out = self.ask('Parti numarası ve son kullanma tarihi ne?', second=self.BOX.replace('08.2028', '03.2026'))
        self.assertIn('Parti No: A1234.', out['answer'])
        self.assertNotRegex(out['answer'], r'08\.2028|03\.2026')
        self.assertIn('doğrulayamadım', out['answer'])
        self.assertNotIn(out['offline_check'], (None, 'agree'))
        self.assertFalse(out['verified'])

    def test_a_dose_is_no_answer_to_how_many(self):
        self.assertEqual(self.ask('Kaç tablet var?')['answer'], '20 tablet.')
        self.assertEqual(self.ask('Kaç tablet var?', first='PARASEN 500 mg\nSKT: 08.2028')['answer'], asked.NOT_ON_LABEL)
        self.assertEqual(self.ask('Kaç tablet var?', second=self.BOX.replace('20 tablet', '28 tablet'))['answer'], asked.NOT_ON_LABEL)
        self.assertIn('500 mg', self.ask('Dozu ne?')['answer'])


class SpeechTest(unittest.TestCase):
    def test_every_twelve_hours_is_no_bus_line(self):
        self.assertEqual(asked.without_false_line('Doz 500 mg. Hat 12.', 'Amoksil 500 mg\n12 saatte bir'), 'Doz 500 mg.')
        self.assertEqual(asked.without_false_line('Otobüs hattı 12.', '12 saatte bir'), '')
        for text in ('12 BEŞİKTAŞ', '12', '12 BEŞİKTAŞ\nher 12 dakikada', 'başka yazı'):
            self.assertEqual(asked.without_false_line('Hat 12.', text), 'Hat 12.', text)

    def test_a_yes_or_no_question_names_the_product(self):
        self.assertEqual(self.named('Son kullanma tarihi 08.2028.', 'Bu şurup mu?'), 'PARASEN. Son kullanma tarihi 08.2028.')
        self.assertEqual(self.named('Hayır, PARASEN tablet.', 'Bu şurup mu?'), 'Hayır, PARASEN tablet.')
        self.assertEqual(self.named('Yazarı görünmüyor.', 'Bunun yazarı kim?'), 'Yazarı görünmüyor.')

    def named(self, speech, question='Bu ne?', product='PARASEN', raw=BOX, seen=BOX, confirmed=BOX):
        out = {'highlights': {'product': product}, 'raw_text': raw, 'visible_text': seen}
        return asked.named(speech, question, out, confirmed, lambda t: app.format_speech_text(t, mode='summary'))

    def test_the_name_is_said_when_the_filters_took_it(self):
        self.assertEqual(self.named('Son kullanma tarihi 08.2028.'), 'PARASEN. Son kullanma tarihi 08.2028.')
        self.assertEqual(self.named('Görüntüyü net anlayamadım.'), 'PARASEN.')
        self.assertEqual(self.named('Bu, Parasen adlı bir ilaç.'), 'Bu, Parasen adlı bir ilaç.')
        self.assertEqual(self.named('Sağda kapı var.', 'Kapı nerede?'), 'Sağda kapı var.')

    def test_noise_one_reader_saw_is_no_name(self):
        for raw, seen in ((BOX, ''), ('', BOX), (BOX, 'ağaç')):
            self.assertEqual(self.named('Bir ağaç var.', raw=raw, seen=seen), 'Bir ağaç var.')

    def test_a_sentence_over_two_lines_is_one(self):
        self.assertEqual(asked.unwrapped('pazartesi günü tören\nyapılacaktır.\nSaat 09.30\nda bahçede'),
                         'pazartesi günü tören yapılacaktır.\nSaat 09.30\nda bahçede')
        self.assertEqual(asked.unwrapped(None), '')


class InHandTest(unittest.TestCase):
    """27 Dec 2026: the box had changed, the answer had not. These questions are answered from a new photo."""
    def test_which_questions_are_about_the_thing_in_the_hand(self):
        for question in ('Bunu içebilir miyim?', 'Bunu çocuğuma verebilir miyim?', 'Fındık alerjim var, yesem olur mu?', 'Bozulmuş mu?',
                         'Çölyak hastasıyım, yiyebilir miyim?', 'Bu zararlı mı?', 'Bu taze mi?', 'Bu ilacı alabilir miyim?', 'Bu bebeğe verilir mi?', 'Bu yenir mi?'):
            self.assertTrue(asked.is_permission(question), question)
        for question in ('Aç karnına kahve içebilir miyim?', 'Bu akşam şarap içebilir miyim?', 'Süt alerjim var, peynir yiyebilir miyim?',
                         'Aspirin ile parol alabilir miyim?', 'Bunu sana söyleyebilir miyim?', 'Bu ne?', '', None):
            self.assertFalse(asked.is_permission(question), question)
        for question in ('Bu ilaç ne işe yarar?', 'İlacın adı ne?', 'Bu ilacın yan etkisi ne?'):
            self.assertTrue(asked.is_what_for(question), question)
        for question in ('Parol ne işe yarar?', 'Bu ne işe yarar?', 'Aldığım ilacın adı neydi?'):
            self.assertFalse(asked.is_what_for(question), question)
        for question in ('Bu, az öncekiyle aynı mı?', 'Aynı mı?', 'İkisi aynı mı?', 'Yine aynı şey mi?', 'Bu deminki ilaç mı?', 'Az öncekinden farkı ne?',
                         'Bu ondan daha mı ucuz?', 'Bunun rengi az öncekinden farklı mı?', 'Bu az öncekinden daha mı büyük?'):
            self.assertTrue(asked.is_comparison(question), question)
        for question in ('Parol ile Minoset aynı mı?', 'Aynı anda iki ilaç içilir mi?', 'Kedi ile köpek aynı mı?', 'Saat aynı mı?',
                         'Bu az önce söylediğin doğru mu?', 'Bu mesajı az önce mi gönderdin?'):
            self.assertFalse(asked.is_comparison(question), question)
        for question in ('Az öncekinin fiyatı ne?', 'Deminkinin üstünde ne yazıyordu?', 'Peki az önceki ne renkti?'):
            self.assertTrue(asked.is_about_last(question), question)
            self.assertFalse(asked.is_comparison(question), question)
        self.assertFalse(asked.is_about_last('Bu az öncekiyle aynı mı?'))
        for question in ('Bu ilacı ne zaman içeceğim?', 'Bu ilacı aç mı tok mu içeceğim?', 'Günde kaç tane içeceğim?', 'Günde kaç kez almalıyım?'):
            self.assertTrue(asked.is_usage(question), question)
        for question in ('Bu ilacı kim üretmiş?', 'Günde kaç bardak su içmeliyim?', 'Günde kaç saat uyumalıyım?'):
            self.assertFalse(asked.is_usage(question), question)
        for question in ('Bunun yazarı kim?', 'Bu da mı süt?', 'Peki bunun markası ne?', 'Bunu kim yazmış?', 'Bu kitap kaç sayfa?', 'Kim yazmış bunu?', 'Kimin bu?'):
            self.assertTrue(asked.is_about_it(question), question)
        for question in ('Annem bunu merak ediyor, ne diyeyim?', 'Bu kadar mı?', 'Bu mümkün mü?', 'Bu nasıl oluyor?', 'Bu doğru mu?',
                         'Bunu neden söylüyorsun?', 'Bu ne demek?', 'Ne demek bu?', 'Kim söyledi bunu?', 'Bu akşam ne yapsam?', 'Bu ne kadar sürer?'):
            self.assertFalse(asked.is_about_it(question), question)


class EngineTest(unittest.TestCase):
    """The rule inside a real app.Engine: both readings are given, nothing runs Tesseract or a model."""

    def engine(self, first, second):
        from PIL import Image
        engine = app.Engine()
        meta = {'framing': None, 'low_light_enhanced': False, 'glare_compensated': False, 'ocr_cache_hit': False, 'layout': None}
        engine._extract_raw_text = lambda *a, **k: (first, dict(meta))
        engine._second_text = lambda *a, **k: second
        engine._decode_jpeg = lambda jpeg: Image.radial_gradient('L').resize((640, 480))
        return asked.install_engine(engine)

    def test_only_a_confirmed_line_is_said(self):
        self.assertEqual(self.engine(FOOD, FOOD).ask(b'x', question='Kaç gram?')['answer'], 'Net 250 g.')
        self.assertEqual(self.engine(BOX, BOX).ask(b'x', question='Kaç tablet var?')['answer'], '20 tablet.')
        said = self.engine(FOOD, FOOD.replace('250', '280')).ask(b'x', question='Kaç gram?')['answer']
        self.assertNotRegex(said, '250|280')

    def test_no_leave_is_given_and_a_medicine_goes_to_the_doctor(self):
        no, doctor = 'Buna kameradan bakıp karar veremem.', 'Doktoruna ya da eczacına sor.'
        for question in ('Bunu içebilir miyim?', 'Bunu çocuğuma verebilir miyim?'):
            said = self.engine(BOX, BOX).ask(b'x', question=question)['answer']
            self.assertIn('08.2028', said)
            self.assertTrue(said.endswith(f'{no} {doctor}'), said)
        for question in ('Bu ilaçtan ne kadar versem?', 'Bu ilacı ne zaman içeceğim?'):
            said = self.engine(BOX, BOX).ask(b'x', question=question)['answer']
            self.assertIn('Günde 3 kez 1 tablet', said)
            self.assertTrue(said.endswith(doctor), said)
            self.assertNotIn('kez', self.engine(BOX, BOX.replace('3', '8')).ask(b'x', question=question)['answer'])
        engine, spoken = self.engine(BOX, BOX), []
        engine._synthesize_mp3 = lambda text, *a, **k: spoken.append(text) or b'mp3'
        engine.ask(b'x', question='Bu ilaçtan ne kadar versem?', want_audio=True)
        self.assertTrue(spoken[-1].endswith(doctor), spoken)      # yazıda değil, seste de
        said = self.engine(BOX, BOX).ask(b'x', question='Bu ilacı ne zaman içeceğim?', profile='cocuk')['answer']
        self.assertTrue(said.endswith('Bir büyüğüne sor.'), said)
        food = FOOD + '\nAlerjen: gluten, fındık'
        said = self.engine(food, food).ask(b'x', question='Fındık alerjim var, yesem olur mu?')['answer']
        self.assertIn('fındık', said)
        self.assertTrue(said.endswith(no), said)
        said = self.engine(BOX, BOX).ask(b'x', question='Bu ilaç ne işe yarar?')['answer']
        self.assertTrue(said.endswith(f'Neye yaradığını ve yan etkisini kameradan söyleyemem. {doctor}'), said)
        engine = self.engine(BOX, BOX)
        engine.ask(b'x', question='Bunu içebilir miyim?')
        self.assertNotIn(no, engine.ask(b'x', question='Son kullanma tarihi ne?')['answer'])

    def test_the_next_question_is_not_answered_with_the_last_line(self):
        engine = self.engine(BOX, BOX)
        engine.ask(b'x', question='Parti numarası ne?')
        self.assertNotEqual(engine.ask(b'x', question='Son kullanma tarihi ne?')['answer'], 'Parti No: A1234.')


if __name__ == '__main__':
    unittest.main()
