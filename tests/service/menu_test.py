"""Lokanta menüsü (services/ocr/menu.py): fiyat ancak iki okuyucu aynı satırda anlaşırsa söylenir. Model ve Tesseract sahte."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/ocr'))
sys.path.insert(0, str(ROOT / 'tests/service'))
import menu  # noqa: E402

DATA = {'menu': True, 'title': 'KÖŞE KEBAP', 'sections': [
    {'name': 'ÇORBALAR', 'rows': [{'name': 'Mercimek Çorbası', 'price': '90,00 TL'}, {'name': 'Yayla Çorbası', 'price': '85,00 TL'}]},
    {'name': 'TATLILAR', 'rows': [{'name': 'Sütlaç', 'price': '110,00 TL'}, {'name': 'Fırın Sütlaç', 'price': '120,00 TL'},
                                  {'name': 'Künefe', 'price': '180,00 TL'}]},
    {'name': 'İÇECEKLER', 'rows': [{'name': 'Ayran', 'price': '40,00 TL'}, {'name': 'Çay', 'price': '25,00 TL'}]}]}
LINES = ['ÇORBALAR', 'Mercimek Çorbası ..... 90,00 TL', 'Yayla Çorbası ... 85,00 TL', 'Sütlaç .... 110,00 TL',
         'Fırın Sütlaç ... 120,00 TL', 'Künefe .. e 130,00 TL', 'Ayran ... 40,00 TL', 'Çay ...... 25,00 TL']


def read(data=None, lines=LINES, passes=1):
    return menu.read(b'x', lambda *a, **k: DATA if data is None else data, second=lambda jpeg: [lines] * passes)


class AmountTest(unittest.TestCase):
    def test_printed_amounts(self):
        for text, kurus in (('350,00 TL', 35000), ('45 ₺', 4500), ('1.250 TL', 125000), ('12.50', 1250), ('1.250,75', 125075)):
            self.assertEqual(menu.amount(text), kurus, text)
        for text in ('', 'fiyat sorunuz', '90 / 120 TL'):
            self.assertIsNone(menu.amount(text), text)
        self.assertEqual(menu.spoken_amount(1250), '12 lira 50 kuruş')


class ReadTest(unittest.TestCase):
    def test_the_menu_is_told_section_by_section(self):
        m, said = read()
        self.assertEqual(said, 'Menü: Köşe Kebap. 3 bölüm var: Çorbalar, Tatlılar, İçecekler. Hangisini okuyayım?')
        self.assertEqual(menu.answer(m, 'Çorbaları oku.'),
                         'Çorbalar: Mercimek Çorbası, 90 lira. Yayla Çorbası, 85 lira.')

    def test_a_price_is_told_only_when_both_readers_agree(self):
        m, _ = read()
        self.assertEqual(menu.answer(m, 'Künefe ne kadar?'), 'Künefe, fiyatından emin değilim.')
        self.assertEqual(menu.answer(m, 'Ayran kaç lira?'), 'Ayran, 40 lira.')

    def test_shifted_prices_are_not_told(self):
        # 23 Dec 2026, real Gemma: it skipped a row and gave every later drink the price of the row above
        shifted = {'menu': True, 'title': '', 'sections': [{'name': 'İÇECEKLER', 'rows': [
            {'name': 'Su', 'price': ''}, {'name': 'Çay', 'price': '220 ₺'}, {'name': 'Kola', 'price': '320 ₺'}]}]}
        m, said = read(shifted, ['Su ... 2205', 'Çay ... 3205', 'Kola ... 1804'])
        self.assertFalse(any(row.sure for row in m.rows()))
        self.assertNotIn('lira', said)

    def test_the_lira_sign_read_as_a_digit_is_no_difference(self):
        data = {'menu': True, 'title': '', 'sections': [{'name': '', 'rows': [{'name': 'Çay', 'price': '25 ₺'}]}]}
        self.assertEqual(read(data, ['Çay ..... 254'])[1], 'Bu bir menü. Çay, 25 lira.')
        self.assertIn(menu.UNSURE, read(data, ['Çay ..... 250'])[1])      # 250 is another price, not 25 and a sign
        data['sections'][0]['rows'][0]['price'] = '25 TL'
        self.assertIn(menu.UNSURE, read(data, ['Çay ..... 254'])[1])

    def test_a_longer_name_does_not_answer_for_a_shorter_one(self):
        m, _ = read(lines=[line for line in LINES if not line.startswith('Sütlaç')])
        self.assertEqual(menu.answer(m, 'Sütlaç ne kadar?'), 'Sütlaç, fiyatından emin değilim.')

    def test_a_line_belongs_to_the_name_it_looks_most_like(self):
        rows = [{'name': 'Kaşarlı Pide', 'price': '180,00 TL'}, {'name': 'Kuşbaşılı Pide', 'price': '280,00 TL'}]
        data = {'menu': True, 'title': '', 'sections': [{'name': '', 'rows': rows}]}
        lines = ['Kaşarlı Pide 180,00 TL', 'Kuşbaşılı Pide 280,00 TL']
        self.assertEqual(read(data, lines)[1], 'Bu bir menü. Kaşarlı Pide, 180 lira. Kuşbaşılı Pide, 280 lira.')
        # the model skipped a row and gave its price to the other one: both lines look like the name, nothing is told
        data['sections'][0]['rows'] = [{'name': 'Kaşarlı Pide', 'price': '280,00 TL'}]
        self.assertIn(menu.UNSURE, read(data, lines)[1])

    def test_a_row_only_the_second_reader_saw_is_mentioned(self):
        lines = LINES + ['Kazandibi ... 95,00 TL']
        self.assertIn(menu.SKIPPED, read(lines=lines, passes=2)[1])
        self.assertNotIn(menu.SKIPPED, read(lines=lines)[1])             # one noisy pass alone is not enough
        self.assertNotIn(menu.SKIPPED, read(passes=2)[1])

    def test_what_is_not_a_menu(self):
        self.assertEqual(read({'menu': False, 'title': '', 'sections': []}), (None, menu.NOT_A_MENU))
        self.assertEqual(read({'menu': True, 'title': '', 'sections': []}), (None, menu.NOT_READ))

        def down(*a, **k):
            raise OSError('no model')
        self.assertEqual(menu.read(b'x', down, second=lambda j: []), (None, menu.NO_MODEL))

        def broken(jpeg):
            raise OSError('no tesseract')
        m, _ = menu.read(b'x', lambda *a, **k: DATA, second=broken)
        self.assertFalse(any(row.sure for row in m.rows()))


class StraightenTest(unittest.TestCase):
    def test_a_tilted_page_is_straightened_before_it_is_read(self):
        # 23 Dec 2026, real Gemma: on a page tilted by 4 degrees every dish got the price of the row below it
        import io
        from PIL import Image, ImageDraw
        page = Image.new('RGB', (1000, 750), 'white')
        d = ImageDraw.Draw(page)
        for y in range(80, 700, 40):
            d.rectangle([90, y, 260, y + 12], fill='black')
            d.rectangle([820, y, 900, y + 12], fill='black')
        for tilt in (-6, -4, 0, 3, 7):
            buf = io.BytesIO()
            page.rotate(tilt, fillcolor='white').save(buf, 'JPEG')
            self.assertAlmostEqual(menu.tilt_of(Image.open(io.BytesIO(buf.getvalue()))), tilt, delta=0.6)
        buf = io.BytesIO()
        page.rotate(5, fillcolor='white').save(buf, 'JPEG')
        seen = []
        menu.read(buf.getvalue(), lambda jpeg, *a, **k: seen.append(jpeg) or DATA, second=lambda j: seen.append(j) or [])
        for jpeg in seen:
            self.assertAlmostEqual(menu.tilt_of(Image.open(io.BytesIO(jpeg))), 0, delta=0.6)
        self.assertEqual(menu.straighten(b'not a jpeg'), b'not a jpeg')


class LeaderTest(unittest.TestCase):
    def test_the_dotted_line_goes_and_the_dots_of_the_text_stay(self):
        # 23 Dec 2026: Tesseract read "Kıymalı Pide ........ 110,00 TL" as noise, so the price could not be confirmed
        from PIL import Image, ImageDraw
        for paper, ink in ((250, 30), (40, 235)):
            page = Image.new('L', (400, 60), paper)
            d = ImageDraw.Draw(page)
            for x in range(120, 300, 7):
                d.rectangle([x, 30, x + 1, 31], fill=ink)                       # the leader
            d.rectangle([20, 14, 22, 16], fill=ink)                              # the dot of an "i" ...
            d.rectangle([20, 19, 22, 32], fill=ink)                              # ... and its stem
            d.rectangle([330, 18, 334, 32], fill=ink)
            d.rectangle([337, 30, 338, 31], fill=ink)                            # the point of "1.250"
            d.rectangle([341, 18, 345, 32], fill=ink)
            table = Image.new('L', (1200, 260), 120)      # most of a photo is the table, not the paper
            table.paste(page, (400, 100))
            clean = menu.without_leaders(table).crop((400, 100, 800, 160))
            self.assertLess(max(abs(v - paper) for v in clean.crop((115, 25, 305, 36)).tobytes()), 12)
            for x, y in ((21, 15), (21, 25), (332, 25), (337, 30), (343, 25)):
                self.assertEqual(clean.getpixel((x, y)), ink, (x, y))


class EdgeTest(unittest.TestCase):
    """27 Dec 2026, real Gemma: the menu ran out of the photo on the right, both readers saw "9" of "95,00": 7 of 7 prices wrong."""

    def lines(self, right):
        import cut_frame
        import io
        from PIL import Image
        photo = io.BytesIO()
        Image.new('RGB', (1000, 750), 'white').save(photo, 'JPEG')
        rows = (('Mercimek', 'Çorbası', '90,00'), ('Yayla', 'Çorbası', '85,00'))

        def run(image, psm):
            text = cut_frame.Text('\n'.join(' '.join(row) for row in rows))
            scale, words = image.width / 1000, []
            for n, row in enumerate(rows):
                for word, left in zip(row, (60, 260, right - 90)):
                    words.append((left * scale, (100 + 80 * n) * scale, 18 * len(word) * scale, 30 * scale, 95.0, word))
            text.meta = {'layout': (layout := {'words': words, 'size': image.size, 'angle': 0}), 'cut': cut_frame.cut_words(layout, image)}
            return text
        return menu.second_lines(photo.getvalue(), run)

    def ask(self, right):
        return menu.read(b'x', lambda *a, **k: {**DATA, 'sections': DATA['sections'][:1]}, second=lambda jpeg: self.lines(right))

    def test_a_price_at_the_edge_is_not_confirmed(self):
        said = self.ask(right=996)[1]
        self.assertNotIn('lira', said)
        self.assertEqual(said.count(menu.UNSURE), 2)
        self.assertIn('Yazının sağı kadraj dışında', said)

    def test_a_menu_inside_the_frame_is_told_as_before(self):
        self.assertEqual(self.ask(right=900)[1], 'Menü: Köşe Kebap. Çorbalar: Mercimek Çorbası, 90 lira. Yayla Çorbası, 85 lira.')

    def test_the_photo_is_looked_at_near_the_edge(self):
        """A menu that is whole, its prices close to the edge: paper between them, so the prices are told."""
        self.assertIn('90 lira', self.ask(right=979)[1])

    def test_numbered_rows(self):
        """"1. Kuru Fasulye 95,00" -> "9": the "9." of another row says nothing about that price."""
        import cut_frame
        words = [(900.0, 100.0, 90.0, 40.0, 95.0, '9'), (60.0, 500.0, 30.0, 40.0, 95.0, '9.'), (120.0, 500.0, 90.0, 40.0, 95.0, 'Sütlaç')]
        self.assertNotIn('9', cut_frame.without_cut('Fasulye 9\n9. Sütlaç', {'layout': {'words': words, 'size': (1000, 750), 'angle': 0}}))

    def test_the_number_of_a_name_is_not_its_price(self):
        """"Çay 2 bardak … 28,00" cut to "2": the pass that saw no price at all has the "2" of the name last."""
        data = {'menu': True, 'title': '', 'sections': [{'name': '', 'rows': [{'name': 'Çay 2 bardak', 'price': '2 TL'}]}]}
        self.assertIn(menu.UNSURE, read(data, ['Çay 2 bardak'])[1])
        data['sections'][0]['rows'][0] = {'name': 'Menü 3', 'price': '3 TL'}
        self.assertIn(menu.UNSURE, read(data, ['Menü 3 ....'])[1])
        data['sections'][0]['rows'][0] = {'name': 'Çay 2 bardak', 'price': '2 TL'}
        for line in ('Çay 2 bardak 2 TL', 'Çay 2 bardak 2 lira', 'Çay 2 bardak ... 2,00 TL porsiyon'):
            self.assertIn('2 lira', read(data, [line])[1], line)

    def test_tesseract_gives_the_places_too(self):
        """Without them the rule above would silently be off."""
        from pathlib import Path as P
        from unittest import mock
        from PIL import Image

        def tesseract(command, **kwargs):
            out = P(command[2])
            out.with_suffix('.txt').write_text('Çay 25,00', encoding='utf-8')
            out.with_suffix('.tsv').write_text('\t'.join(['level'] + ['x'] * 11) + '\n' + '\t'.join(
                ['5', '1', '1', '1', '1', '2', '900', '40', '98', '30', '95', '25,00']) + '\n', encoding='utf-8')
        with mock.patch.object(menu.subprocess, 'run', tesseract):
            text = menu._tesseract(Image.new('L', (1000, 100), 255), 6)
        self.assertEqual(text, 'Çay 25,00')
        self.assertEqual([word[5] for word, _ in text.meta['cut']], ['25,00'])
        with mock.patch.object(menu.subprocess, 'run', side_effect=OSError):
            self.assertEqual(menu._tesseract(Image.new('L', (1000, 100), 255), 6), '')

    def test_a_reader_that_knows_no_places(self):
        import io
        from PIL import Image
        photo = io.BytesIO()
        Image.new('RGB', (200, 100), 'white').save(photo, 'JPEG')
        got = menu.second_lines(photo.getvalue(), lambda image, psm: 'Çay 25,00\n\n')
        self.assertEqual((list(got), got.way), ([['Çay 25,00']] * 3, ''))


class AskTest(unittest.TestCase):
    def setUp(self):
        self.menu = read()[0]

    def test_requests(self):
        for text in ('Menüyü oku.', 'menüde neler var', 'Bu menüyü okur musun?', 'Menüye bak', 'Yemek listesini oku'):
            self.assertTrue(menu.is_request(text), text)
        for text in ('yardım menüsü', 'menü', 'Dosya menüsüne tıkla', 'Menüyü kapat', 'oku'):
            self.assertFalse(menu.is_request(text), text)

    def test_cheapest(self):
        self.assertEqual(menu.answer(self.menu, 'En ucuz çorba hangisi?'), 'En ucuzu Yayla Çorbası, 85 lira.')
        self.assertEqual(menu.answer(self.menu, 'En ucuz tatlı ne?'),
                         'Emin olduğum fiyatlar içinde en ucuzu Sütlaç, 110 lira.')
        self.assertEqual(menu.answer(self.menu, 'En pahalısı hangisi?'),
                         'Emin olduğum fiyatlar içinde en pahalısı Fırın Sütlaç, 120 lira.')

    def test_everything_and_the_sections_again(self):
        self.assertTrue(menu.answer(self.menu, 'Hepsini oku').startswith('Çorbalar: Mercimek'))
        self.assertIn('Hangisini okuyayım?', menu.answer(self.menu, 'Hangi bölümler var?'))

    def test_other_sentences_are_left_alone(self):
        for text in ('Çay demlemem için 5 dakika sonra hatırlat.', 'Saat kaç?', 'Annemi ara', 'oku', 'Sütlaç nasıl yapılır?',
                     'Dur', 'Pizza ne kadar?', ''):
            self.assertIsNone(menu.answer(self.menu, text), text)


class StoreTest(unittest.TestCase):
    def test_a_menu_is_forgotten_after_ten_minutes(self):
        now = [0.0]
        store = menu.MenuStore(clock=lambda: now[0])
        store.put('a', 1)
        self.assertEqual((store.get('a'), store.get('b')), (1, None))
        now[0] = menu.TTL_S + 1
        self.assertIsNone(store.get('a'))


class AgentTest(unittest.TestCase):
    def setUp(self):
        from live_agent_test import FakeOllama, make_ctx, make_live_agent
        self.make_ctx = make_ctx
        self.agent = make_live_agent(FakeOllama())

    def say(self, text):
        return self.agent.respond(text, self.make_ctx())

    def test_a_menu_turn_and_its_follow_ups(self):
        self.agent.menu_ready = True
        reply = self.say('Menüyü oku')
        self.assertEqual((reply.intent, reply.look), ('menu_read', ('menu', 'Menüyü oku')))
        self.assertIn('look', reply.actions_header())
        self.agent.menus.put('k', read()[0])
        self.assertEqual(self.say('Tatlılar neler?').speech.split(':')[0], 'Tatlılar')
        self.assertEqual(self.say('Ayran ne kadar?').speech, 'Ayran, 40 lira.')
        self.assertEqual(self.say('İmdat!').intent, 'sos')
        self.agent._forget_now(self.make_ctx())
        self.assertIsNone(self.agent.menus.get('k'))

    def test_without_the_menu_turn_nothing_changes(self):
        self.assertNotEqual(self.say('Menüyü oku').intent, 'menu_read')

    def test_the_service_answers_the_menu_turn_and_only_that(self):
        class App:
            agent, request_key = self.agent, 'k'

            def _look_audio(self, mode, *rest):
                return ('plain', mode)

            def _speak(self, text, rate):
                return text.encode()
        app = menu.install(App())
        self.agent.read_menu = lambda key, jpeg: f'{key} okundu'
        self.assertEqual(app._look_audio('menu', '', b'x', 'yetiskin', 1, False), ('k okundu'.encode(), False, 'k okundu'))
        self.assertEqual(app._look_audio('read', '', b'x', 'yetiskin', 1, False), ('plain', 'read'))
        self.assertTrue(self.agent.menu_ready)


if __name__ == '__main__':
    unittest.main()
