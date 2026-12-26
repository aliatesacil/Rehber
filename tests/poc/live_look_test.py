"""Canlı bakış (services/ocr/live_look.py): Gemma'nın JSON'undan söylenecek cümle ve ortak döngü.

Model sahte: kipe verilen JSON elle yazılır; döngüye verilen kare ve ölçüler sahte nesnelerdir. Gemma'nın gerçek
kutu doğruluğu bu testin işi değil (bkz. scripts/tests/eval_panel_guide.py)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/ocr'))
import live_look as ll  # noqa: E402


def reply(new=True, say='', box=(0, 0, 0, 0), warn=False, about_person=False, light=None):
    out = {'new': new, 'say': say, 'box': list(box), 'warn': warn, 'about_person': about_person}
    return json.dumps({**out, 'light': light} if light else out)


class HelpersTest(unittest.TestCase):
    def test_boxes(self):
        self.assertEqual(ll.valid_box([10, 20, 300, 400]), (10, 20, 300, 400))
        for bad in ([0, 0, 0, 0], [300, 20, 10, 400], [1, 2, 3], [0, 0, 1001, 10], None, ['a', 0, 1, 2], [0, 0, 5, 5]):
            self.assertIsNone(ll.valid_box(bad), bad)
        self.assertEqual(ll.side_of((0, 0, 100, 200)), 'solda')
        self.assertEqual(ll.side_of((0, 400, 100, 600)), 'önünde')
        self.assertEqual(ll.side_of((0, 800, 100, 990)), 'sağda')

    def test_gemmas_own_side_words_go(self):
        self.assertEqual(ll.strip_side_words('Solunda bir kapı var.'), 'bir kapı var.')
        self.assertEqual(ll.strip_side_words('Sağ tarafta merdiven var.'), 'merdiven var.')
        self.assertEqual(ll.strip_side_words('Soluk bir duvar, sağlam bir masa.'), 'Soluk bir duvar, sağlam bir masa.')
        self.assertEqual(ll.strip_side_words('Solundaki kapı açık.'), 'kapı açık.')
        self.assertEqual(ll.strip_side_words('Sağındaki masada bir bardak var.'), 'masada bir bardak var.')
        self.assertEqual(ll.strip_side_words('Sağı solu boş.'), 'boş.')
        self.assertEqual(ll.strip_side_words('Sola dönen bir yol, sağlık ocağı.'), 'dönen bir yol, sağlık ocağı.')
        self.assertEqual(ll.strip_side_words('Kapı sağ tarafınızda.'), 'Kapı.')
        self.assertEqual(ll.LookMode().react(reply(say='Kapı sağ tarafınızda.'), 1.0)[0]['text'], 'Kapı var.')

    def test_turkish_case(self):
        self.assertEqual(ll.cap_tr('ileride bir kapı'), 'İleride bir kapı')
        self.assertEqual(ll.low_tr('İleride'), 'ileride')


class LookModeTest(unittest.TestCase):
    def mode(self, **kw):
        return ll.LookMode(**kw)

    def test_nothing_new_is_silence(self):
        m = self.mode()
        self.assertEqual(m.react(reply(new=False, say='Bir masa var.'), 1.0), [])
        self.assertEqual(m.react('not json', 1.0), [])

    def test_side_comes_from_the_box_not_from_the_words(self):
        m = self.mode()
        ev = m.react(reply(say='Sağında açık bir kapı var.', box=(200, 30, 700, 250), warn=True), 1.0)
        self.assertEqual(ev, [{'text': 'Solda: açık bir kapı var.', 'urgent': True, 'answer_to': None}])
        ev = m.react(reply(say='İleride bir merdiven var', box=(500, 400, 900, 600)), 2.0)
        self.assertEqual(ev[0]['text'], 'İleride bir merdiven var.')   # in the middle: no side word

    def test_a_person_is_only_ever_a_person(self):
        m = self.mode()
        ev = m.react(reply(say='Kırmızı ceketli yaşlı bir kadın yürüyor.', box=(0, 0, 500, 200)), 1.0)
        self.assertEqual(ev[0]['text'], ll.PERSON_SENTENCE)
        ev = self.mode().react(reply(say='Yaşlı bir adam bekliyor.', about_person=True), 1.0)
        self.assertEqual(ev[0]['text'], ll.PERSON_SENTENCE)

    def test_numbers_are_never_said_from_the_live_view(self):
        ev = self.mode().react(reply(say='Kutuda SKT 12.2027 yazıyor.'), 1.0)
        self.assertEqual(ev[0]['text'], ll.NUMBER_SENTENCE)
        # smoke test 16 Dec 2026, real Gemma on a 500 mg label: the number came spelled out
        for said in ('Parasetamol yüz miligram tabletler var.', 'Amoksisilin trihidrat beş yüz miligram yazıyor.',
                     'Fiyatı on iki lira.', 'Son kullanma tarihi mayıs iki bin yirmi yedi.'):
            self.assertEqual(self.mode().react(reply(say=said), 1.0)[0]['text'], ll.NUMBER_SENTENCE, said)
        # safety review 17 Dec: spelled numbers, ordinals and "bir" as a number went out
        for said in ('Hız sınırı elli.', 'Yüz on iki numaralı otobüs geliyor.', 'Dört numaralı kapı var.',
                     'İkinci kat.', 'Üçüncü katta asansör var.', 'Bir numaralı peron.', 'Peron bir.',
                     'Altı numaralı kapı.', 'Saat on iki.', 'On metre ileride kapı var.', 'Yarım tablet.'):
            self.assertEqual(self.mode().react(reply(say=said), 1.0)[0]['text'], ll.NUMBER_SENTENCE, said)
        # a count is left out, the thing is said
        self.assertEqual(self.mode().react(reply(say='Üç basamak var.'), 1.0)[0]['text'], 'Basamak var.')
        self.assertEqual(self.mode().react(reply(say='Önünde iki kapı var.'), 1.0)[0]['text'], 'Önünde kapı var.')
        # the article "bir", "ön" (front) and "altı" (underneath) are not numbers
        for said in ('Bir kapı var.', 'Kapı bir adım ileride.', 'Binanın ön kapısı açık.', 'Masanın altı boş.'):
            self.assertEqual(self.mode().react(reply(say=said), 1.0)[0]['text'], said, said)
        self.assertIn('Do not say numbers', self.mode().request()[0])

    def test_people_by_any_word_but_not_signs_about_people(self):
        for said in ('Kırmızı montlu biri yaya geçidinde yürüyor.', 'Gözlüklü biri bekliyor.', 'Yayalar karşıdan geliyor.'):
            self.assertEqual(self.mode().react(reply(say=said), 1.0)[0]['text'], ll.PERSON_SENTENCE, said)
        for said in ('Okul geçidi tabelası var, çocuklar çıkabilir.', 'Yaya geçidi var.'):   # with the ear check
            self.assertEqual(self.mode().react(reply(say=said), 1.0)[0]['text'], said + ' ' + ll.EAR_CHECK, said)

    def test_the_person_flag_alone_does_not_drop_the_sentence(self):
        ev = self.mode().react(reply(say='Önünüzde bir yaya geçidi var.', about_person=True), 1.0)
        self.assertEqual(ev[0]['text'], 'Önünüzde bir yaya geçidi var. Bir kişi de var. ' + ll.EAR_CHECK)
        for said in ('Kırmızı ceket giyiyor.', 'Kapının önünde bekliyor.', 'Uzun saçları var.'):   # flagged: a person
            self.assertEqual(self.mode().react(reply(say=said, about_person=True), 1.0)[0]['text'],
                             ll.PERSON_SENTENCE, said)

    def test_a_crossing_question_always_gets_the_ear_check(self):
        m = self.mode()
        m.steer('Karşıya geçebilir miyim?', 0.0)
        ev = m.react(reply(new=False, say='Önünüzde bir yaya geçidi var.'), 1.0)
        self.assertEqual(ev[0]['text'], 'Önünüzde bir yaya geçidi var. ' + ll.EAR_CHECK)

    def test_a_light_colour_is_told_when_asked_and_comes_with_the_ear_check(self):
        m = self.mode()
        m.steer('Yaya ışığı ne renk?', 0.0)
        ev = m.react(reply(say='Yaya ışığı yeşil.', light='green'), 1.0)
        self.assertEqual(ev[0]['text'], 'Yaya ışığı yeşil. ' + ll.EAR_CHECK)
        self.assertFalse(ev[0]['urgent'])

    def test_green_is_never_told_unasked(self):
        # A vehicle's green light means cars go; and a wrong "yeşil" is the one mistake that sends someone into the road.
        for said in ('Yaya ışığı yeşil.', 'Önünüzde bir trafik ışığı var ve yeşil yanıyor.'):
            for light in ('green', 'none', None):
                ev = self.mode().react(reply(say=said, light=light), 1.0)
                self.assertEqual(ev[0]['text'], ll.LIGHT_SENTENCE + ' ' + ll.EAR_CHECK, (said, light))
        ev = self.mode().react(reply(say='Önünüzde bir yaya geçidi var.', light='green'), 1.0)
        self.assertEqual(ev[0]['text'], 'Önünüzde bir yaya geçidi var. ' + ll.EAR_CHECK)
        self.assertNotIn('yeşil', ll.LIGHT_SENTENCE)

    def test_a_red_light_is_an_urgent_warning(self):
        ev = self.mode().react(reply(say='Önünüzde bir yaya geçidi var.', light='red'), 1.0)
        self.assertEqual(ev, [{'text': ll.RED_SENTENCE, 'urgent': True, 'answer_to': None}])
        # either field saying red is enough: a false stop costs seconds
        for light in ('none', 'unclear', 'green', None):
            ev = self.mode().react(reply(say='Trafik ışığı kırmızı yanıyor.', light=light), 1.0)
            self.assertEqual(ev[0]['text'], ll.RED_SENTENCE, light)
            self.assertTrue(ev[0]['urgent'])
        # "dur" in the middle of the road would be the wrong word: the sentence is for someone still on the kerb
        self.assertIn('Kaldırımdaysan', ll.RED_SENTENCE)

    def test_a_red_light_is_told_again_while_it_stays_red(self):
        m = self.mode()
        self.assertEqual(m.react(reply(say='Trafik ışığı kırmızı.', light='red'), 0.0)[0]['text'], ll.RED_SENTENCE)
        self.assertEqual(m.react(reply(say='Trafik ışığı kırmızı.', light='red'), 3.0), [])
        self.assertEqual(m.react(reply(say='Trafik ışığı kırmızı.', light='red'), 9.0)[0]['text'], ll.RED_SENTENCE)
        m.react(reply(say='Trafik ışığı yeşil.', light='green'), 12.0)
        self.assertEqual(m.react(reply(say='Trafik ışığı kırmızı.', light='red'), 15.0)[0]['text'], ll.RED_SENTENCE)

    def test_what_a_red_light_hid_is_told_next(self):
        m = self.mode()
        m.react(reply(say='Önünüzde bir yaya geçidi var.', light='red'), 0.0)
        self.assertEqual(m.react(reply(say='Önünüzde bir yaya geçidi var.', light='red'), 3.0)[0]['text'],
                         'Önünüzde bir yaya geçidi var. ' + ll.EAR_CHECK)

    def test_an_obstacle_is_told_together_with_the_red_light(self):
        ev = self.mode().react(reply(say='Önünde bir direk var.', warn=True, light='red'), 1.0)
        self.assertEqual(ev, [{'text': ll.RED_SENTENCE + ' Önünde bir direk var.', 'urgent': True, 'answer_to': None}])

    def test_a_question_is_answered_after_the_red_light(self):
        m = self.mode()
        m.steer('Kapıyı arıyorum.', 0.0)
        ev = m.react(reply(say='Önünde bir kapı var.', light='red'), 1.0)
        self.assertEqual((ev[0]['text'], ev[0]['answer_to']), (ll.RED_SENTENCE + ' Önünde bir kapı var.', 'Kapıyı arıyorum.'))
        m = self.mode()
        m.steer('Karşıya geçebilir miyim?', 0.0)
        ev = m.react(reply(say='Işık kırmızı.', light='red'), 1.0)
        self.assertEqual(ev[0]['text'], ll.RED_SENTENCE + ' ' + ll.EAR_CHECK)

    def test_the_model_is_asked_about_the_light(self):
        prompt, schema, _ = self.mode().request()
        self.assertIn('light:', prompt)
        self.assertEqual(schema['properties']['light']['enum'], ['none', 'red', 'green', 'unclear'])
        self.assertIn('light', schema['required'])

    def test_an_unanswered_question_is_not_silence(self):
        m = self.mode()
        m.steer('Karşıya geçebilir miyim?', 0.0)
        ev = m.react(reply(new=False, say=''), 1.0)
        self.assertEqual(ev[0]['text'], ll.CANNOT_TELL + ' ' + ll.EAR_CHECK)

    def test_unsafe_sentences_go_through_the_filter(self):
        m = self.mode(filter_unsafe=lambda s: ('', ['crossing']) if 'geç' in s else (s, []))
        self.assertEqual(m.react(reply(say='Karşıya geçebilirsin.'), 1.0), [])

    def test_the_same_thing_is_not_said_twice_soon(self):
        m = self.mode()
        self.assertEqual(len(m.react(reply(say='Önünde bir masa var.'), 1.0)), 1)
        self.assertEqual(m.react(reply(say='Önünde bir masa var'), 5.0), [])
        self.assertEqual(len(m.react(reply(say='Önünde bir masa var.'), 5.0 + ll.REPEAT_WINDOW_S + 1)), 1)
        m = self.mode()   # without a known topic the sentence itself is compared
        self.assertEqual(len(m.react(reply(say='Önünde bir şey var.'), 1.0)), 1)
        self.assertEqual(m.react(reply(say='Önünde bir şey var'), 5.0), [])
        self.assertEqual(len(m.react(reply(say='Önünde bir şey var.'), 1.0 + ll.REPEAT_WINDOW_S + 1)), 1)

    def test_a_warning_comes_back_after_a_while(self):
        m = self.mode()
        self.assertTrue(m.react(reply(say='Önünde basamak var.', warn=True), 1.0)[0]['urgent'])
        self.assertEqual(m.react(reply(say='Önünde basamak var.', warn=True), 4.0), [])
        self.assertEqual(len(m.react(reply(say='Önünde basamak var.', warn=True), 10.0)), 1)

    def test_a_question_is_answered_even_when_nothing_changed(self):
        m = self.mode()
        m.steer('Kapıyı arıyorum.', 0.0)
        self.assertTrue(m.wants(changed=False, kicked=False, now=1.0))
        prompt, schema, _ = m.request()
        self.assertIn('"Kapıyı arıyorum."', prompt)
        self.assertIn('Answer that now', prompt)
        ev = m.react(reply(new=False, say='Kapı görmüyorum.'), 1.0)
        self.assertEqual(ev[0]['text'], 'Kapı görmüyorum.')
        self.assertEqual(ev[0]['answer_to'], 'Kapıyı arıyorum.')
        prompt, _, _ = m.request()
        self.assertIn('as soon as it comes into view', prompt)   # then it is a standing goal
        self.assertTrue(m.react('broken', 2.0) == [])
        m.steer('Kırmızı bir şey var mı?', 3.0)
        self.assertEqual(m.react('broken', 4.0)[0]['text'], 'Bunu göremedim, bir daha bakıyorum.')

    def test_a_question_expires(self):
        m = self.mode()
        m.steer('Kapıyı arıyorum.', 0.0)
        m.react(reply(new=False, say='Kapı yok.'), 1.0)
        self.assertFalse(m.wants(changed=False, kicked=False, now=ll.STEER_MAX_AGE_S + 2))
        self.assertEqual(m.focus, '')

    def test_prompt_rules_and_instructions(self):
        m = self.mode(instructions='\nThe user\'s standing preferences: 1) "Kısa konuş."')
        m.react(reply(say='Önünde bir masa var.'), 1.0)
        prompt, schema, tokens = m.request()
        # what was already said is not shown (Gemma then kept saying "the corridor goes on"): the code decides
        self.assertNotIn('Önünde bir masa var', prompt)
        self.assertIn('Never say left or right', prompt)
        self.assertIn('call them only \'bir kişi\'', prompt)
        self.assertIn('Always fill it', prompt)
        self.assertIn('about_person: true if a person is anywhere in the photo', prompt)
        self.assertTrue(prompt.endswith('"Kısa konuş."'))
        # `say` before `new` (Gemma decided "nothing new" first and left `say` empty); the server checks the set
        self.assertEqual(schema['required'], ['say', 'box', 'warn', 'about_person', 'new', 'light'])
        self.assertEqual(list(schema['properties']), schema['required'])
        self.assertLessEqual(tokens, 160)

    def test_topics(self):
        cases = {
            'Önünüzde açık bir kapı var.': {'open_door'}, 'Kapı açık duruyor.': {'open_door'},
            'Kapalı bir kapı var.': {'door'}, 'Solunda bir kapı var.': {'door'},
            'Önünde yukarı çıkan bir merdiven var.': {'stairs'}, 'Önünüzde yaya geçidi var.': {'crossing'},
            'Trafik ışığı kırmızı.': {'light'}, 'Tavanda lambalar var.': set(),
            'Okul geçidi tabelası var.': {'school_sign'}, 'Hız sınırı tabelası var.': {'speed_sign'},
            'Bir trafik tabelası var.': {'sign'}, 'Sağda bir direk var.': {'pole'},
            'Parasetamol tabletleri.': {'box'},
            'Önünüzde boş bir koridor var.': {'place'}, 'Kapalı bir alan.': {'place'}, 'Ne olduğu belirsiz.': set(),
            'Önünüzde beyaz çizgili bir geçit var.': {'crossing'},   # dev seed 3: a crossing without "yaya"
            'Önünüzde İbuprofen yazan bir kutu var.': {'box', 'text'},
        }
        for text, want in cases.items():
            self.assertEqual(ll.topics_of(text), want, text)
        self.assertEqual(ll.topics_of('Yaya geçidinde bir kişi var.', person=True), {'crossing', 'person'})


class NoveltyTest(unittest.TestCase):
    """What counts as new is decided in code from the sentence's topic (eval_live_look.py, 17 Dec)."""

    def test_something_important_entering_is_said_even_if_gemma_calls_it_not_new(self):
        m = ll.LookMode()
        self.assertEqual(len(m.react(reply(say='Önünüzde boş bir koridor var.'), 3.0)), 1)
        self.assertEqual(m.react(reply(new=False, say='Koridor boş.'), 6.0), [])          # not important: Gemma decides
        ev = m.react(reply(new=False, say='Solunuzda bir kapı var.', box=(250, 100, 900, 270)), 9.0)
        self.assertEqual([e['text'] for e in ev], ['Solda: bir kapı var.'])
        ev = m.react(reply(new=False, say='Sağda açık bir kapı var.', box=(270, 520, 870, 900), warn=True), 12.0)
        self.assertEqual([(e['text'], e['urgent']) for e in ev], [('Sağda: açık bir kapı var.', True)])
        ev = m.react(reply(new=False, say='Önünüzde merdiven var.', box=(300, 150, 860, 920), warn=True), 15.0)
        self.assertEqual([(e['text'], e['urgent']) for e in ev], [('Önünüzde merdiven var.', True)])

    def test_a_thing_in_view_is_not_announced_again(self):
        m = ll.LookMode()
        self.assertEqual(len(m.react(reply(say='Önünüzde bir kapı var.'), 0.0)), 1)
        for t in range(3, 61, 3):   # a minute in front of the same door: Gemma names it each time, new or not
            self.assertEqual(m.react(reply(new=(t % 2 == 0), say='Önünüzde bir kapı var.'), float(t)), [], t)
        for t in range(63, 87, 3):   # the door is gone for longer than the window
            m.react(reply(new=False, say='Koridor boş.'), float(t))
        self.assertEqual(len(m.react(reply(new=False, say='Önünüzde bir kapı var.'), 90.0)), 1)

    def test_different_things_in_alike_sentences_are_both_said(self):
        m = ll.LookMode()
        self.assertEqual(len(m.react(reply(say='Önünde bir kapı var.'), 0.0)), 1)
        self.assertEqual(len(m.react(reply(say='Önünde bir direk var.', warn=True), 3.0)), 1)   # 0.8 alike

    def test_a_number_sentence_records_only_numbered_text(self):
        # safety review 17 Dec: the user heard only "sayılı bir yazı", so the door or box is still news
        m = ll.LookMode()
        ev = m.react(reply(say='Önünde İbuprofen 400 mg yazan bir kutu var.'), 0.0)
        self.assertEqual(ev[0]['text'], ll.NUMBER_SENTENCE)
        self.assertEqual(m.react(reply(say='Önünde İbuprofen 400 mg yazan bir kutu var.'), 3.0), [])   # not again
        self.assertEqual(m.react(reply(say='Önünde İbuprofen yazan bir kutu var.'), 6.0)[0]['text'],
                         'Önünde İbuprofen yazan bir kutu var.')
        m = ll.LookMode()
        self.assertEqual(m.react(reply(say='Dört numaralı kapı var.'), 0.0)[0]['text'], ll.NUMBER_SENTENCE)
        self.assertEqual(m.react(reply(new=False, say='Önünüzde bir kapı var.'), 3.0)[0]['text'],
                         'Önünüzde bir kapı var.')

    def test_a_no_in_one_clause_does_not_silence_the_stairs(self):
        for said in ('Merdiven var, korkuluk yok.', 'Basamak var, tutunacak yer yok.',
                     'Önünde merdiven var ama korkuluk yok.'):
            ev = ll.LookMode().react(reply(new=False, say=said, warn=True), 0.0)
            self.assertEqual([(e['text'], e['urgent']) for e in ev], [(said, True)], said)
        self.assertEqual(ll.LookMode().react(reply(new=False, say='Merdiven var, korkuluk yok.'), 0.0)[0]['text'],
                         'Merdiven var, korkuluk yok.')   # the stairs are the topic, even unflagged
        self.assertEqual(ll.LookMode().react(reply(say='Merdiven yok, korkuluk yok.'), 0.0), [])   # all absence
        self.assertEqual(len(ll.LookMode().react(reply(say='Basamak yok.', warn=True), 0.0)), 1)   # flagged: said
        m = ll.LookMode()   # an absence still records nothing
        m.react(reply(say='Kapı yok, merdiven var.', warn=True), 0.0)
        self.assertEqual(len(m.react(reply(new=False, say='Solda bir kapı var.'), 3.0)), 1)

    def test_a_person_entering_is_said_but_not_again(self):
        m = ll.LookMode()
        self.assertEqual(len(m.react(reply(say='Önünüzde yaya geçidi var.'), 0.0)), 1)
        ev = m.react(reply(new=False, say='Yaya geçidinde mavi montlu bir adam var.', about_person=True), 3.0)
        self.assertEqual([e['text'] for e in ev], [ll.PERSON_SENTENCE])
        self.assertEqual(m.react(reply(new=True, say='Yaya geçidinde bir kişi duruyor.', about_person=True), 6.0), [])

    def test_the_same_kind_of_thing_elsewhere_is_another_one(self):
        m = ll.LookMode()
        self.assertEqual(len(m.react(reply(say='Solunda bir kapı var.', box=(266, 109, 896, 266)), 0.0)), 1)
        self.assertEqual(m.react(reply(say='Kapı duruyor.', box=(270, 120, 880, 270)), 3.0), [])   # the same door
        # dev seed 2: the open door standing in the corridor, which Gemma called just "a brown door"
        ev = m.react(reply(new=False, say='Önünüzde kahverengi bir kapı var.', box=(241, 264, 693, 553)), 6.0)
        self.assertEqual([e['text'] for e in ev], ['Önünüzde kahverengi bir kapı var.'])
        whole = m.react(reply(new=False, say='Kapı var.', box=(0, 0, 1000, 1000)), 9.0)
        self.assertEqual(whole, [])   # a box over the whole picture tells no place

    def test_another_kind_of_sign_at_the_same_place_is_said(self):
        # held-out seed 7: a speed sign where a school sign had stood 6 s before
        m = ll.LookMode()
        school = reply(say='Önünüzde bir okul geçidi işareti var.', box=(273, 133, 593, 387))
        self.assertEqual(len(m.react(school, 3.0)), 1)
        self.assertEqual(m.react(reply(say='Önünüzde okul geçidi işareti var.', box=(303, 133, 587, 375)), 6.0), [])
        ev = m.react(reply(say='Önünüzde bir hız sınırı işareti var.', box=(237, 147, 503, 347)), 9.0)
        self.assertEqual([e['text'] for e in ev], ['Solda: önünüzde bir hız sınırı işareti var.'])

    def test_an_absence_is_not_news_and_does_not_hide_what_comes(self):
        m = ll.LookMode()
        self.assertEqual(m.react(reply(say='Önünüzde kapı görmüyorum.'), 0.0), [])
        self.assertEqual(m.react(reply(say='Merdiven yok.'), 3.0), [])
        self.assertEqual(len(m.react(reply(new=False, say='Önünüzde bir kapı var.'), 6.0)), 1)
        m.steer('Kapıyı arıyorum.', 7.0)   # as an answer it is said
        self.assertEqual(m.react(reply(say='Kapı görmüyorum.'), 8.0)[0]['text'], 'Kapı görmüyorum.')

    def test_a_person_in_view_is_added_without_losing_the_obstacle(self):
        m = ll.LookMode()
        ev = m.react(reply(say='Önünüzde gri bir direk duruyor.', warn=True, about_person=True), 0.0)
        self.assertEqual([(e['text'], e['urgent']) for e in ev],
                         [('Önünüzde gri bir direk duruyor. Bir kişi de var.', True)])
        ev = ll.LookMode().react(reply(say='Bir araba geliyor.', about_person=True), 0.0)
        self.assertEqual(ev[0]['text'], 'Bir araba geliyor. Bir kişi de var.')
        for said in ('Kapının önünde bekliyor.', 'Orada duruyor.', 'Kırmızı ceket giyiyor.'):   # about the person
            self.assertEqual(ll.LookMode().react(reply(say=said, about_person=True), 0.0)[0]['text'],
                             ll.PERSON_SENTENCE, said)
        m = ll.LookMode()   # the door in "Kapının önünde bekliyor." was not heard: it is still news when named
        m.react(reply(say='Kapının önünde bekliyor.', about_person=True), 0.0)
        self.assertEqual(m.react(reply(new=False, say='Önünüzde bir kapı var.'), 3.0)[0]['text'],
                         'Önünüzde bir kapı var.')

    def test_people_by_role_age_or_job_are_only_a_person(self):
        # safety review 17 Dec: "Sakallı bir amca bekliyor." went out as it was
        for said in ('Sakallı bir amca bekliyor.', 'Bir teyze duruyor.', 'Abla kapıda.', 'Bir abi geçiyor.',
                     'Yaşlı bir hanım oturuyor.', 'Bir bey bekliyor.', 'Küçük bir kız koşuyor.', 'Bir oğlan geçiyor.',
                     'Annesiyle bir çocuk.', 'Bir baba ve oğlu.', 'Bir dede bankta.', 'Nine yürüyor.',
                     'Bir polis duruyor.', 'Görevli kapıda bekliyor.', 'Garson geliyor.', 'Satıcı tezgahta.',
                     'Kasiyer orada.', 'Şoför araçta.', 'Ağabeyi bekliyor.', 'Kızlar geçiyor.'):
            self.assertEqual(ll.LookMode().react(reply(say=said), 0.0)[0]['text'], ll.PERSON_SENTENCE, said)
        ev = ll.LookMode().react(reply(say='Bir amca yolun karşısına geçiyor.', about_person=True), 0.0)
        self.assertEqual([e['text'] for e in ev], [ll.PERSON_SENTENCE])   # no age or sex guess, no extra sentence
        for said in ('Beyaz bir kapı var.', 'Kızıl renkli bir tabela var.', 'Önünde bir babalık var.',
                     'Bir polis arabası geliyor.', 'Önünde bir abide var.'):   # not people
            self.assertEqual(ll.LookMode().react(reply(say=said), 0.0)[0]['text'], said, said)

    def test_a_crossing_by_any_name_gets_the_ear_check(self):
        for said in ('Önünüzde beyaz çizgili bir geçit var.', 'Önünüzde bir yaya geçidi var.', 'Trafik ışığı yanıyor.'):
            text = ll.LookMode().react(reply(say=said), 0.0)[0]['text']
            self.assertTrue(text.endswith(ll.EAR_CHECK), text)
        self.assertFalse(ll.LookMode().react(reply(say='Tavanda lambalar var.'), 0.0)[0]['text'].endswith(ll.EAR_CHECK))

    def test_a_repeated_warning_is_only_for_what_one_walks_into(self):
        m = ll.LookMode()
        self.assertEqual(len(m.react(reply(say='Önünüzde bir yaya geçidi var.', warn=True), 0.0)), 1)
        # dev seed 1: the same crossing flagged `warn` 9 s later came back "dikkatli ilerleyin"
        self.assertEqual(m.react(reply(new=False, say='Önünüzde bir yaya geçidi var, dikkatli ilerleyin.',
                                       warn=True), 9.0), [])

    def test_a_repeated_warning_still_comes_back(self):
        m = ll.LookMode()
        self.assertTrue(m.react(reply(say='Önünde bir direk var.', warn=True), 0.0)[0]['urgent'])
        self.assertEqual(m.react(reply(new=False, say='Önünde bir direk var.', warn=True), 3.0), [])
        self.assertTrue(m.react(reply(new=False, say='Önünde bir direk var.', warn=True), 9.0)[0]['urgent'])


class FakeMode:
    name = 'fake'

    def __init__(self, replies=None, want=True):
        self.replies, self.want, self.seen, self.steered = list(replies or []), want, [], []

    def steer(self, text, now):
        self.steered.append(text)

    def wants(self, changed, kicked, now):
        self.seen.append((changed, kicked))
        return self.want or kicked

    def request(self):
        return 'prompt', {'type': 'object'}, 50

    def react(self, raw, now):
        return [{'text': raw}] if raw else []


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class LiveLoopTest(unittest.TestCase):
    def loop(self, mode, responses, busy=lambda: False, every=3.0, diff=None, metrics=None):
        self.clock, self.bodies, self.events = Clock(), [], []
        responses = list(responses)

        def generate(body):
            self.bodies.append(body)
            r = responses.pop(0)
            if isinstance(r, Exception):
                raise r
            return {'response': r}
        return ll.LiveLoop(mode, next_frame=lambda t: b'jpeg', busy=busy, generate=generate,
                           emit=self.events.append, model='gemma4:e4b-it-q4_K_M', every_s=lambda: every,
                           metrics=metrics, diff=diff, log=lambda *a: None, now=self.clock)

    def test_one_call_per_interval_with_the_frame_and_a_schema(self):
        loop = self.loop(FakeMode(), ['bir', 'iki'])
        self.assertEqual(loop.step(b'jpeg'), [{'text': 'bir'}])
        self.clock.t = 1.0
        self.assertEqual(loop.step(b'jpeg'), [])          # too soon
        self.clock.t = 3.5
        self.assertEqual(loop.step(b'jpeg'), [{'text': 'iki'}])
        body = self.bodies[0]
        self.assertEqual((body['model'], body['format'], body['options']['temperature'], body['images']),
                         ('gemma4:e4b-it-q4_K_M', {'type': 'object'}, 0, ['anBlZw==']))
        self.assertEqual(self.events, [{'text': 'bir'}, {'text': 'iki'}])

    def test_a_box_checking_mode_gets_the_frame_and_a_second_call(self):
        class CheckingMode(FakeMode):
            checks_boxes = True

            def react(self, raw, now, frame=None, ask=None):
                self.got = (raw, frame, ask(b'part', 'check prompt', {'type': 'object'}, 24))
                return [{'text': raw}]
        mode = CheckingMode()
        loop = self.loop(mode, ['ana', 'kesit'])
        self.assertEqual(loop.step(b'jpeg'), [{'text': 'ana'}])
        self.assertEqual(mode.got, ('ana', b'jpeg', 'kesit'))
        check_body = self.bodies[1]
        self.assertEqual((check_body['prompt'], check_body['images'], check_body['options']['num_predict']),
                         ('check prompt', ['cGFydA=='], 24))

    def test_stop_during_the_check_says_nothing(self):
        class CheckingMode(FakeMode):
            checks_boxes = True

            def react(self, raw, now, frame=None, ask=None):
                loop.stop()
                try:
                    ask(b'part', 'p', {}, 24)
                except OSError:
                    pass
                return [{'text': raw}]
        loop = self.loop(CheckingMode(), ['ana'])
        self.assertEqual(loop.step(b'jpeg'), [])
        self.assertEqual((len(self.bodies), self.events), (1, []))   # the check was not even sent

    def test_a_steer_looks_at_once(self):
        mode = FakeMode(want=False)
        loop = self.loop(mode, ['cevap'])
        loop.last_call = 0.0
        self.clock.t = 0.5
        self.assertEqual(loop.step(b'jpeg'), [])
        loop.steer('Kapı nerede?')
        self.assertEqual(loop.step(b'jpeg'), [{'text': 'cevap'}])
        self.assertEqual((mode.steered, mode.seen[-1]), (['Kapı nerede?'], (True, True)))

    def test_an_unchanged_scene_is_not_looked_at_again(self):
        mode = FakeMode(want=False)
        frames = iter([5.0, 2.0, 9.0])   # the difference to the last described frame

        def metrics(jpeg):
            return 50.0, 'small', 100.0
        loop = self.loop(mode, ['ilk'], every=0.0, metrics=metrics, diff=lambda a, b: next(frames))
        mode.want = True
        loop.step(b'jpeg')                     # first frame: always
        mode.want = False
        loop.step(b'jpeg')
        loop.step(b'jpeg')
        loop.step(b'jpeg')
        self.assertEqual([c for c, _ in mode.seen], [True, False, False, True])

    def test_a_blurred_frame_is_skipped(self):
        mode = FakeMode()
        loop = self.loop(mode, ['x'], metrics=lambda j: (1.0, 'small', 90.0))
        self.assertEqual(loop.step(b'jpeg'), [])
        self.assertEqual(mode.seen, [])

    def test_a_dim_room_is_not_blurred_for_ever(self):
        loop = self.loop(FakeMode(), ['x'], metrics=lambda j: (1.0, 'small', 30.0))
        self.assertEqual(loop.step(b'jpeg'), [])
        self.clock.t = ll.BLUR_ANYWAY_S + 0.1
        self.assertEqual(loop.step(b'jpeg'), [{'text': 'x'}])

    def test_a_thin_new_thing_is_a_change_and_a_still_scene_is_looked_at_now_and_then(self):
        from PIL import Image, ImageDraw
        still = Image.new('L', (80, 60), 120)
        post = still.copy()
        ImageDraw.Draw(post).rectangle([38, 8, 41, 55], fill=40)    # a pole: 4 of 80 columns
        self.assertLess(ll.mean_change(still, post), ll.SCENE_STILL)
        frames = {b'a': still, b'b': post}
        mode = FakeMode()
        mode.wants = lambda changed, kicked, now: changed
        loop = self.loop(mode, ['1', '2', '3'], every=0.0, diff=ll.mean_change,
                         metrics=lambda j: (50.0, frames[j], 120.0))
        looked = []
        for t, jpeg in ((0.0, b'a'), (3.0, b'a'), (4.0, b'b'), (8.0, b'b'), (4.1 + ll.LOOK_ANYWAY_S, b'b')):
            self.clock.t = t
            looked.append(bool(loop.step(jpeg)))
        self.assertEqual(looked, [True, False, True, False, True])

    def test_the_request_uses_the_one_context_length(self):
        import local_vlm
        loop = self.loop(FakeMode(), ['x'])
        loop.step(b'jpeg')
        self.assertEqual((self.bodies[0]['options']['num_ctx'], self.bodies[0]['keep_alive']),
                         (local_vlm.env_num_ctx(), local_vlm.KEEP_ALIVE))

    def test_three_model_failures_end_live_look_with_a_sentence(self):
        loop = self.loop(FakeMode(), [OSError('x'), OSError('x'), OSError('x')], every=0.0)
        loop.step(b'j')
        loop.step(b'j')
        self.assertFalse(loop.finished)
        ev = loop.step(b'j')
        self.assertTrue(loop.finished)
        self.assertEqual(ev[0]['text'], 'Canlı bakış durdu: yerel model cevap vermiyor.')
        self.assertTrue(ev[0]['done'])

    def test_a_call_cut_for_a_read_is_not_a_failure(self):
        busy = {'on': False}
        loop = self.loop(FakeMode(), [OSError('cut'), OSError('cut'), OSError('cut'), 'sonra'], every=0.0,
                         busy=lambda: busy['on'])
        busy['on'] = True
        for _ in range(3):
            loop.step(b'j')
        busy['on'] = False
        self.assertEqual((loop.errors, loop.finished), (0, False))
        self.assertEqual(loop.step(b'j'), [{'text': 'sonra'}])

    def test_an_answer_that_comes_after_stop_is_not_said(self):
        loop = self.loop(FakeMode(), ['geç kalan'], every=0.0)
        real = loop.generate

        def generate(body):
            r = real(body)
            loop.stop()   # Durdur came while the model answered
            return r
        loop.generate = generate
        self.assertEqual(loop.step(b'j'), [])
        self.assertEqual(self.events, [])

    def test_a_crash_ends_live_look_with_a_sentence(self):
        mode = FakeMode()
        mode.react = lambda raw, now: 1 / 0
        loop = self.loop(mode, ['x'], every=0.0)
        loop.run()
        self.assertTrue(loop.finished)
        self.assertEqual(self.events[-1]['text'], 'Canlı bakış durdu: bir hata oldu.')
        self.assertIn('ZeroDivisionError', loop.error)

    def test_run_waits_while_busy_and_ends_on_stop_or_done(self):
        mode = FakeMode()
        done_reply = json.dumps({'x': 1})
        mode.react = lambda raw, now: [{'text': 'bitti', 'done': True}]
        loop = self.loop(mode, [done_reply], every=0.0)
        loop.run()
        self.assertTrue(loop.finished)
        self.assertEqual(self.events, [{'text': 'bitti', 'done': True}])
        loop2 = self.loop(FakeMode(), [], busy=lambda: True)
        loop2.next_frame = lambda t: (loop2.stop(), b'j')[1]
        loop2.run()   # returns: stopped while waiting, never called the model
        self.assertEqual(self.bodies, [])


if __name__ == '__main__':
    unittest.main()
