"""scene_look: Gemma'nın tabela/cisim cevabının denetlenmesi ve sese çevrilmesi (model yok, saf kurallar)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import scene_look as sl  # noqa: E402

BASE = {'sign': 'none', 'speed_value': '', 'mandatory': 'none', 'destinations': [], 'object': '', 'confidence': 'high'}


def look(**kw):
    return sl.parse_look({**BASE, **kw})


class ParseTest(unittest.TestCase):
    def test_unknown_sign_or_garbage_is_dropped(self):
        self.assertIsNone(sl.parse_look({**BASE, 'sign': 'flying_saucer'}))
        self.assertIsNone(sl.parse_look('stop'))
        self.assertIsNone(sl.parse_look(None))

    def test_fields_are_cleaned(self):
        got = sl.parse_look({**BASE, 'sign': 'direction', 'confidence': 'very', 'mandatory': 'up',
                             'destinations': [{'place': '  Kızılay ', 'arrow': 'north', 'distance': 2},
                                              {'place': '', 'arrow': 'left', 'distance': ''}, 'x'],
                             'object': 'x' * 200})
        self.assertEqual(got['confidence'], 'low')            # unknown confidence counts as unsure
        self.assertEqual(got['mandatory'], 'none')
        self.assertEqual(got['destinations'], [{'place': 'Kızılay', 'arrow': 'unknown', 'distance': ''}])
        self.assertEqual(len(got['object']), 60)

    def test_the_page_gets_the_turkish_sign_name(self):
        self.assertEqual(look(sign='pedestrian_crossing')['sign_name'], 'Yaya geçidi tabelası')
        self.assertEqual(look(sign='direction')['sign_name'], 'Yön tabelası')
        self.assertEqual(look(sign='other')['sign_name'], 'Tanınmayan trafik tabelası')
        self.assertEqual(look()['sign_name'], '')

    def test_every_listed_sign_has_turkish_words_and_a_look(self):
        described = {key for key, _ in sl.SIGN_LOOKS}
        for key, (name, meaning) in sl.SIGNS.items():
            self.assertTrue(name.endswith('tabelası.'), key)
            self.assertIn(key, sl.LOOK_SCHEMA['properties']['sign']['enum'])
            self.assertIn(key, described)
            self.assertIn(f'- {key}: ', sl.LOOK_PROMPT)

    def test_the_sign_is_described_before_it_is_named(self):
        props = list(sl.LOOK_SCHEMA['properties'])
        self.assertLess(props.index('seen'), props.index('sign'))


class WebFieldTest(unittest.TestCase):
    def test_without_web_the_measured_request_is_unchanged(self):
        self.assertEqual(sl.look_request(web=False), (sl.LOOK_PROMPT, sl.LOOK_SCHEMA))
        self.assertNotIn('search_query', sl.LOOK_SCHEMA['properties'])

    def test_with_web_the_query_is_asked_last_and_may_be_empty(self):
        prompt, schema = sl.look_request(web=True)
        self.assertEqual(list(schema['properties'])[-1], 'search_query')
        self.assertIn('search_query', schema['required'])
        self.assertTrue(prompt.startswith(sl.LOOK_PROMPT))
        self.assertIn('leave it empty', prompt)
        self.assertNotIn('search_query', sl.LOOK_SCHEMA['properties'])   # the shared schema is not changed

    def test_query_is_cleaned(self):
        self.assertEqual(sl.parse_look({**BASE, 'search_query': '  Galata   Kulesi '})['search_query'], 'Galata Kulesi')
        self.assertEqual(sl.parse_look(BASE)['search_query'], '')
        self.assertEqual(sl.parse_look({**BASE, 'search_query': 7})['search_query'], '')


class CheckTest(unittest.TestCase):
    def test_numbers_must_stand_alone(self):
        self.assertTrue(sl.number_in_text('50', 'HIZ 50'))
        self.assertTrue(sl.number_in_text('50 km/h', 'azami 50'))
        self.assertFalse(sl.number_in_text('50', '150'))
        self.assertFalse(sl.number_in_text('50', '505'))
        self.assertFalse(sl.number_in_text('', '50'))

    def test_places_tolerate_case_and_letters_but_not_invention(self):
        self.assertTrue(sl.place_in_text('İstanbul', 'ISTANBUL'))
        self.assertTrue(sl.place_in_text('Şehir Merkezi', 'Şehir\nMerkezi'))
        self.assertTrue(sl.place_in_text('Pazarkule', 'Pazarkvle'))      # one letter off on the sign font
        self.assertFalse(sl.place_in_text('Ulus', 'KIZILAY 2 km'))
        self.assertFalse(sl.place_in_text('Ankara', ''))


class ComposeTest(unittest.TestCase):
    def test_sign_words_are_not_read_back(self):
        self.assertEqual(sl.compose(look(sign='stop'), 'DUR', 'DUR.'),
                         ('sign', 'Dur tabelası. Araçlar burada tamamen durmak zorunda.'))

    def test_extra_words_on_a_sign_are_read(self):
        kind, said = sl.compose(look(sign='bus_stop'), 'DURAK\nKızılay', 'Durak, Kızılay.')
        self.assertEqual(said, 'Otobüs durağı tabelası. Üzerinde: Durak, Kızılay.')

    def test_left_and_right_are_never_said(self):
        # seed 31: Gemma swapped left and right on 7 of 14 mandatory arrows and 1 of 4 no-turn signs
        for lk in (look(sign='mandatory_direction', mandatory='ahead_or_right'), look(sign='mandatory_direction'),
                   look(sign='no_left_turn'), look(sign='no_right_turn')):
            said = sl.compose(lk, '', '')[1]
            self.assertNotRegex(sl.fold(said), r'\b(sag|sol)', said)
            self.assertIn('söyleyemiyorum', said)

    def test_direction_without_any_read_place_falls_back_to_the_text(self):
        lk = look(sign='direction', destinations=[{'place': 'Ulus', 'arrow': 'left', 'distance': ''}])
        self.assertEqual(sl.compose(lk, 'KIZILAY', 'Kızılay.'), ('direction', 'Yön tabelası. Kızılay.'))
        self.assertEqual(sl.compose(lk, '', ''), ('direction', 'Yön tabelası, yazısını okuyamadım.'))

    def test_distance_needs_its_number_in_the_text(self):
        lk = look(sign='direction', destinations=[{'place': 'Kızılay', 'arrow': 'ahead', 'distance': '3 km'}])
        self.assertEqual(sl.compose(lk, 'KIZILAY 2 km', '')[1], 'Yön tabelası: Kızılay ileride.')
        lk['destinations'][0]['distance'] = '1.5 km'
        self.assertEqual(sl.compose(lk, 'KIZILAY 1.5 km', '')[1], 'Yön tabelası: Kızılay ileride, 1,5 kilometre.')
        lk['destinations'][0]['distance'] = '9'
        self.assertEqual(sl.compose(lk, 'KIZILAY 9', '')[1], 'Yön tabelası: Kızılay ileride, 9 kilometre.')
        lk['destinations'][0]['distance'] = '500 m'
        self.assertEqual(sl.compose(lk, 'KIZILAY 500 m', '')[1], 'Yön tabelası: Kızılay ileride, 500 metre.')

    def test_street_plate(self):
        self.assertEqual(sl.compose(look(sign='street_name'), 'ATATÜRK BULVARI', 'Atatürk Bulvarı.'),
                         ('street', 'Sokak tabelası: ATATÜRK BULVARI.'))

    def test_object_only_without_text(self):
        self.assertEqual(sl.compose(look(object='bir kalem'), '', ''), ('object', 'Önünde bir kalem var.'))
        self.assertEqual(sl.compose(look(object='bir kalem'), 'Faber', 'Faber.'), ('text', 'Faber.'))

    def test_people_are_never_described(self):
        for obj in ('yaşlı bir adam', 'Bir kadın', 'iki çocuk', 'a man', 'bir kişi'):
            self.assertEqual(sl.compose(look(object=obj), '', '')[1], 'Önünde bir kişi var.', obj)

    def test_unsafe_sentences_go_through_the_filter(self):
        seen = []

        def flt(sentence):
            seen.append(sentence)
            return 'FİLTRELENDİ', {}
        self.assertEqual(sl.compose(look(object='bir kalem'), '', '', filter_unsafe=flt)[1], 'FİLTRELENDİ')
        self.assertEqual(sl.compose(look(sign='pedestrian_crossing'), '', '', filter_unsafe=flt)[1], 'FİLTRELENDİ')
        self.assertEqual(len(seen), 2)

    def test_crossing_signs_end_with_the_ear_check(self):
        for key in sl.CROSSING_SIGNS:
            self.assertTrue(sl.compose(look(sign=key), '', '')[1].endswith(sl.EAR_CHECK), key)
        self.assertNotIn(sl.EAR_CHECK, sl.compose(look(sign='stop'), '', '')[1])

    def test_nothing_to_say(self):
        self.assertEqual(sl.compose(None, '', ''), ('', ''))
        self.assertEqual(sl.compose(look(), '', ''), ('', ''))


class ClothingTest(unittest.TestCase):
    def test_colour_comes_before_the_garment(self):
        self.assertEqual(sl.compose(look(object='bir tişört', clothing=True, colors=['red']), '', ''),
                         ('clothing', 'Önünde kırmızı bir tişört var.'))

    def test_two_colours_and_a_pattern(self):
        lk = look(object='Bir gömlek', clothing=True, colors=['navy', 'white'], pattern='striped')
        self.assertEqual(sl.compose(lk, '', '')[1], 'Önünde lacivert ve beyaz çizgili bir gömlek var.')
        lk = look(object='bir çift ayakkabı', clothing=True, colors=['black'], pattern='plain')
        self.assertEqual(sl.compose(lk, '', '')[1], 'Önünde siyah bir çift ayakkabı var.')

    def test_colour_words_the_model_put_in_the_name_are_not_said_twice(self):
        for obj in ('bir mavi kazak', 'mavi bir kazak', 'bir açık mavi ve beyaz kazak', 'bir mavili kazak'):
            lk = look(object=obj, clothing=True, colors=['green'])
            self.assertEqual(sl.compose(lk, '', '')[1], 'Önünde yeşil bir kazak var.', obj)
        lk = look(object='mavi', clothing=True, colors=['blue'])
        self.assertEqual(sl.compose(lk, '', '')[1], 'Önünde mavi bir giysi var.')

    def test_unsure_colour_is_said_as_unsure(self):
        lk = look(object='bir ceket', clothing=True, colors=['brown'], confidence='low')
        self.assertEqual(sl.compose(lk, '', '')[1], 'Galiba önünde kahverengi bir ceket var, emin değilim.')

    def test_text_on_clothes_follows_the_colour(self):
        lk = look(object='bir tişört', clothing=True, colors=['white'])
        self.assertEqual(sl.compose(lk, 'NASA', 'NASA.'), ('clothing', 'Önünde beyaz bir tişört var. Üzerinde: NASA.'))

    def test_colour_only_for_clothes(self):
        self.assertEqual(sl.compose(look(object='bir kupa', clothing=False, colors=['red']), '', '')[1],
                         'Önünde bir kupa var.')
        self.assertEqual(sl.compose(look(object='bir kupa', clothing=True, colors=['red']), '', '')[1],
                         'Önünde bir kupa var.')
        self.assertEqual(sl.compose(look(object='bir kupa', clothing=False, colors=['red']), 'Faber', 'Faber.'),
                         ('text', 'Faber.'))

    def test_colour_only_when_the_named_object_is_a_garment(self):
        # 10 Dec 2026 smoke run: a far-away person in a kilt -> clothing=true, object "bir yol" -> "kareli bir yol"
        self.assertEqual(sl.compose(look(object='bir yol', clothing=True, colors=['brown', 'blue'], pattern='checked'),
                                    '', '')[1], 'Önünde bir yol var.')
        self.assertEqual(sl.compose(look(object='bir salata', clothing=True, colors=['green']), '', '')[1],
                         'Önünde bir salata var.')       # "şal" (shawl) must not match "salata"
        for obj, said in (('bir çorabı', 'kırmızı bir çorabı'), ('Spor ayakkabıları', 'kırmızı spor ayakkabıları'),
                          ('bir kazağı', 'kırmızı bir kazağı'), ('bir sırt çantası', 'kırmızı bir sırt çantası')):
            self.assertEqual(sl.compose(look(object=obj, clothing=False, colors=['red']), '', '')[1],
                             f'Önünde {said} var.', obj)

    def test_clothing_without_a_colour_is_just_named(self):
        self.assertEqual(sl.compose(look(object='bir şapka', clothing=True), '', ''), ('object', 'Önünde bir şapka var.'))

    def test_a_person_is_still_only_a_person(self):
        lk = look(object='kırmızı montlu bir kadın', clothing=True, colors=['red'])
        self.assertEqual(sl.compose(lk, '', '')[1], 'Önünde bir kişi var.')

    def test_road_sign_wins_over_clothing(self):
        lk = look(sign='stop', object='bir tişört', clothing=True, colors=['red'])
        self.assertEqual(sl.compose(lk, '', '')[0], 'sign')

    def test_colours_are_cleaned(self):
        got = sl.parse_look({**BASE, 'clothing': 'yes', 'colors': ['red', 'red', 'chartreuse', 'blue', 'black'],
                             'pattern': 'paisley'})
        self.assertIs(got['clothing'], False)               # only a real true counts
        self.assertEqual(got['colors'], ['red', 'blue'])     # unknown and repeated colours dropped, at most two
        self.assertEqual(got['pattern'], 'plain')
        got = sl.parse_look(BASE)                            # an older answer without the fields
        self.assertEqual((got['clothing'], got['colors'], got['pattern']), (False, [], 'plain'))

    def test_every_colour_and_pattern_is_in_the_schema(self):
        props = sl.LOOK_SCHEMA['properties']
        self.assertEqual(props['colors']['items']['enum'], list(sl.COLORS))
        self.assertEqual(props['pattern']['enum'], list(sl.PATTERNS))
        order = list(props)
        self.assertLess(order.index('object'), order.index('clothing'))
        self.assertLess(order.index('clothing'), order.index('colors'))
        self.assertEqual(set(sl.LOOK_SCHEMA['required']), set(props))


if __name__ == '__main__':
    unittest.main()
