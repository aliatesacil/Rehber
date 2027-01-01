"""Tuş alıştırması (TELEFONSUZ_AJAN.md §4.22): "Tuşları deneyelim" -> `practice`. Yalnız bunu bilen saat için; ağ ve model yok."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services/ocr'))
import agent as agent_module  # noqa: E402
import agent_test  # noqa: E402
from agent import parse_device_state  # noqa: E402

CAN, OLD = parse_device_state('mic=1;nav=0;prac=1'), parse_device_state('mic=1;nav=0')


class PracticeTest(unittest.TestCase):
    setUp, reply, assertReply = (agent_test.FastPathTest.__dict__[n] for n in ('setUp', 'reply', 'assertReply'))

    def test_asking_to_try_the_keys_opens_the_practice(self):
        for text in ('Tuşları deneyelim', 'tuşları denemek istiyorum', 'Tuş alıştırması yapalım', 'tuş alıştırması', 'alıştırma yapalım',
                     'Tuşları öğrenmek istiyorum', 'tuşları deneyebilir miyim', 'düğmeleri deneyeyim', 'tuşlarla alıştırma yapmak istiyorum',
                     'alıştırma modunu aç', 'dur tuşunu deneyelim', 'kapatma tuşunu denemek istiyorum'):
            reply = self.assertReply(text, 'practice', 'practice', state=CAN)
            self.assertEqual(reply.actions, [('practice', None)], text)
        self.assertEqual(self.fake.calls, [])

    def test_who_does_not_want_it_does_not_get_it(self):
        for text in ('tuşları denemek istemiyorum', 'tuş alıştırması istemiyorum', 'tuş alıştırmasını kapat', 'tuş alıştırmasını bitir',
                     'tuşları sonra deneyelim', 'tuş alıştırmasından çık', 'tuşları denemek gerek yok'):
            found = agent_module.match_intent(text)
            self.assertNotEqual(found and found[0], 'practice', text)

    def test_the_introduction_says_how_it_ends_and_that_the_sos_keys_are_real(self):
        for profile, stop, real in (('yetiskin', 'iki kez bas', 'gerçekten'), ('yasli', 'iki kez basın', 'gerçekten'), ('cocuk', 'iki kez bas', 'gerçekten')):
            said = self.reply('tuşları deneyelim', state=CAN, profile=profile).speech
            self.assertIn(stop, said)
            self.assertIn(real, said)
            self.assertIn('acil yardım', said)
            self.assertLess(len(said.split()), 50, 'dinlemesi uzun sürer')

    def test_a_watch_without_it_gets_the_spoken_guide_not_a_false_promise(self):
        for state in (OLD, parse_device_state('mic=0'), {}):
            reply = self.reply('tuşları deneyelim', state=state)
            self.assertEqual((reply.intent, reply.actions), ('help_buttons', []))
            self.assertNotIn('dene', reply.speech)

    def test_not_while_the_watch_shows_the_way(self):
        reply = self.reply('tuşları deneyelim', state=parse_device_state('mic=1;nav=1;prac=1'))
        self.assertEqual(reply.actions, [])
        self.assertIn('yol', reply.speech.lower())

    def test_the_guide_offers_the_practice_where_it_exists(self):
        self.assertIn("'tuşları deneyelim' de", self.reply('tuşlar nasıl kullanılır', state=CAN).speech)
        self.assertNotIn('deneyelim', self.reply('tuşlar nasıl kullanılır', state=OLD).speech)

    def test_other_sentences_stay_what_they_were(self):
        for text in ('Tuşlar nasıl kullanılır', 'durdur tuşu ne işe yarar', 'Tuşu denedim ama çalışmıyor', 'matematik alıştırması çöz',
                     'bir daha dene', 'tekrar deneyelim', 'alıştırma kitabını oku', 'deneme sınavı ne zaman', 'düştüm tuşlara basamıyorum'):
            self.assertNotEqual(self.reply(text, state=CAN).intent, 'practice', text)
        self.assertIn(('sos', None), self.reply('imdat tuşları deneyemiyorum', state=CAN).actions)

    def test_the_model_may_not_open_it(self):
        self.assertIn('practice', agent_module.FLOW_ACTIONS)
        self.assertIn('practice', agent_module.NOT_FOR_LLM)


if __name__ == '__main__':
    unittest.main()
