"""web_lookup: Gemma'nın isteğe bağlı Wikipedia araması; dışarı giden sorgunun süzülmesi (ağ yok, sahte fetch)."""
import json
import sys
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))   # shared with the wristband's server since 18 Dec 2026
import web_lookup as wl  # noqa: E402

LOOK = {'sign': 'none', 'object': 'bir kitap'}


def block(query, text='', look=LOOK, names=()):
    return wl.WebLookup(search=lambda q: [], blocked_names=lambda: list(names)).block_reason(query, text, look)


class BlockTest(unittest.TestCase):
    def test_a_plain_thing_may_be_searched(self):
        for q in ('Galata Kulesi', 'Ülker çikolatalı gofret', 'Galaxy S24', 'Suç ve Ceza Dostoyevski'):
            self.assertIsNone(block(q), q)

    def test_nothing_is_sent_without_a_query(self):
        self.assertEqual(block(''), 'empty')
        self.assertEqual(block('   '), 'empty')

    def test_long_queries_are_not_sent(self):
        self.assertEqual(block('bir iki üç dört beş altı yedi sekiz dokuz'), 'too_long')
        self.assertEqual(block('x' * 81), 'too_long')

    def test_numbers_that_could_identify_someone(self):
        for q in ('0532 123 45 67', 'abone 4471', 'TR33 0006 1005', '12345678901'):
            self.assertEqual(block(q), 'number', q)

    def test_contact_details(self):
        for q in ('ali@example.com', 'www.ornek.com.tr', 'https://ornek.org'):
            self.assertEqual(block(q), 'contact', q)

    def test_personal_and_address_words(self):
        for q in ('Sayın Yılmaz', 'Atatürk Mahallesi', 'Lale Sokak', 'Ahmet Bey', 'Dr. Kaya', 'T.C. kimlik'):
            self.assertEqual(block(q), 'personal', q)

    def test_medicine_is_never_searched(self):
        for q in ('Parol tablet', 'ilaç kutusu', 'Arveles 25 mg', 'paracetamol dose'):
            self.assertIn(block(q), ('medicine', 'number'), q)

    def test_enrolled_faces_are_never_searched(self):
        self.assertEqual(block('Ayşe Demir', names=['Ayşe Demir']), 'enrolled_name')
        self.assertEqual(block('ayse kitap', names=['Ayşe Demir']), 'enrolled_name')
        self.assertIsNone(block('Galata Kulesi', names=['Ayşe Demir']))

    def test_a_personal_document_blocks_every_search(self):
        for text in ('Sayın Ali Veli\nborcunuz', 'Adı Soyadı: Ali Veli', 'IBAN TR12', 'Doğum tarihi 1.1.2000',
                     'Hasta: Ali\nReçete'):
            self.assertEqual(block('Galata Kulesi', text=text), 'personal_document', text)

    def test_a_medicine_frame_blocks_every_search(self):
        self.assertEqual(block('Galata Kulesi', text='PAROL 500 mg 20 tablet'), 'medicine_frame')

    def test_a_person_is_never_searched(self):
        self.assertEqual(block('mavi mont', look={'sign': 'none', 'object': 'genç bir kadın'}), 'person')


class SearchTest(unittest.TestCase):
    @staticmethod
    def pages(*titles):
        return {'query': {'pages': [{'title': t, 'index': i, 'extract': f'{t} bir şeydir. İkinci cümle.'}
                                    for i, t in enumerate(titles, 1)]}}

    def test_turkish_first_and_only_the_query_leaves(self):
        urls = []

        def fetch(url):
            urls.append(url)
            return self.pages('Galata Kulesi', 'Galata', 'Beyoğlu')
        got = wl.WikipediaSearch(fetch=fetch)('Galata Kulesi')
        self.assertEqual([r['title'] for r in got], ['Galata Kulesi', 'Galata'])
        self.assertEqual(got[0]['lang'], 'tr')
        self.assertEqual(len(urls), 1)
        url = urllib.parse.urlsplit(urls[0])
        self.assertEqual(url.netloc, 'tr.wikipedia.org')
        params = urllib.parse.parse_qs(url.query)
        free_text = {k: v for k, v in params.items() if k not in wl.WikipediaSearch.FIXED_PARAMS}
        self.assertEqual(free_text, {'gsrsearch': ['Galata Kulesi']})   # nothing else from the frame

    def test_english_when_turkish_has_nothing(self):
        seen = []

        def fetch(url):
            seen.append(urllib.parse.urlsplit(url).netloc)
            return {'batchcomplete': True} if 'tr.' in url else self.pages('Jack Purcell')
        got = wl.WikipediaSearch(fetch=fetch)('Jack Purcell sneakers')
        self.assertEqual(seen, ['tr.wikipedia.org', 'en.wikipedia.org'])
        self.assertEqual((got[0]['title'], got[0]['lang']), ('Jack Purcell', 'en'))

    def test_extracts_are_cut(self):
        got = wl.WikipediaSearch(fetch=lambda url: {'query': {'pages': [{'title': 'A', 'index': 1,
                                                                         'extract': 'x' * 2000}]}})('A')
        self.assertLessEqual(len(got[0]['extract']), wl.WikipediaSearch.MAX_EXTRACT)


class SentenceTest(unittest.TestCase):
    def test_harmless_context_is_kept(self):
        for s in ("Galata Kulesi, İstanbul'un Beyoğlu ilçesinde bir kuledir.",
                  'Kule 14. yüzyılda Cenevizliler tarafından yapılmıştır.'):
            self.assertTrue(wl.sentence_ok(s), s)

    def test_doses_prices_dates_phones_and_medicine_are_dropped(self):
        for s in ('Günde 500 mg alınır.', 'Fiyatı 45 TL civarındadır.', 'Son kullanma 12.05.2027.',
                  'Müşteri hattı 0850 222 33 44.', 'Bu bir ağrı kesici ilaçtır.', '', 'x' * 260):
            self.assertFalse(wl.sentence_ok(s), s)

    def test_summary_answer_is_parsed(self):
        self.assertEqual(wl.parse_summary(json.dumps({'relevant': True, 'sentence': '  Bir kule. '})), 'Bir kule.')
        self.assertEqual(wl.parse_summary(json.dumps({'relevant': False, 'sentence': 'Bir kule.'})), '')
        self.assertEqual(wl.parse_summary('not json'), '')
        self.assertEqual(wl.parse_summary(json.dumps(['x'])), '')

    def test_summary_prompt_holds_the_results_and_no_image(self):
        body = wl.summary_request('m', 'Galata Kulesi', 'bir kule', [{'title': 'Galata Kulesi', 'lang': 'tr',
                                                                     'extract': 'Bir kuledir.'}])
        self.assertNotIn('images', body)
        self.assertIn('Galata Kulesi', body['prompt'])
        self.assertIn('Bir kuledir.', body['prompt'])
        self.assertEqual(body['format'], wl.SUMMARY_SCHEMA)


if __name__ == '__main__':
    unittest.main()
