"""Çevrimdışı bilgi tablosu (services/ocr/tr_facts.py) ve agent.py'nin onu kullanması: hangi soru eşleşir, hangisi asla
eşleşmez, sayılar kendi içinde tutarlı mı, yanlış model cevabı bilginin kendi cümlesiyle değiştirilir mi. Ağ yok."""
import datetime
import re
import sys
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/service'))
sys.path.insert(0, str(ROOT / 'services/ocr'))
import ollama_fakes  # noqa: E402
import agent  # noqa: E402
import tr_facts  # noqa: E402
from agent_test import FakeClock, llm_reply, make_agent, make_ctx  # noqa: E402
from memory import ConversationLog  # noqa: E402
from ollama_fakes import FakeOllama, system_text, user_text  # noqa: E402


def tearDownModule():
    ollama_fakes.assert_no_real_model_reached()


def topics(text):
    return [f.topic for f in tr_facts.lookup(text)]


class LookupTest(unittest.TestCase):
    def test_questions_the_table_answers(self):
        cases = {
            'Dünya İşaret Dilleri Günü hangi gün kutlanıyor?': 'gun:isaret_dilleri',
            'Otizm farkındalık günü ne zaman?': 'gun:otizm',
            'Babalar Günü hangi ay?': 'gun:babalar',
            'Rehber Köpek Günü ne zamandı?': 'gun:rehber_kopek',
            'Dünya Sağlık Günü 7 Nisan mı?': 'gun:saglik',
            'Hastane randevusu için hangi numara aranıyor?': 'telefon:182',
            'CİMER’in numarası kaç?': 'telefon:150',
            'Sigara bırakma hattının numarası ne?': 'telefon:171',
            'Sekiz kilometre kaç metre eder?': 'birim:km-m',
            'Beş lira kaç kuruş?': 'birim:lira-kurus',
            'İki ton kaç kilo?': 'birim:ton-kg',
            'Üç günde kaç saat var?': 'birim:gun-saat',
            'İki dönüm kaç metrekare?': 'birim:donum-m2',
            'On yedi plaka hangi şehrin?': 'plaka:17',
            'Trabzon’un plaka kodu kaç?': 'plaka:61',
            'Antep’in plakası kaç?': 'plaka:27',
            'Alfabemizde kaç harf var?': 'dil:harf_sayi',
            'Ünlü harf ne demek?': 'dil:unlu_tanim',
            'Braille alfabesini kim buldu?': 'erisim:braille_kim',
            'Kırmızı beyaz baston ne anlama geliyor?': 'erisim:kirmizi_beyaz_baston',
            'Peronun kenarındaki sarı çizgi ne anlama geliyor?': 'erisim:kabartma',
            'Türkiye’nin en yüksek dağı hangisi?': 'tr:dag',
            'Türkiye’nin kaç komşusu var?': 'tr:komsu',
            'Kimlik numarası kaç haneli?': 'tr:kimlik',
            'Saatler ne zaman ileri alınacak?': 'tr:saat_dilimi',
            'İnce pil kaç volt?': 'olcu:pil',
            'Işık mı daha hızlı ses mi?': 'olcu:isik_ses',
            'Voleybolda kaç oyuncu oynar?': 'oyun:voleybol',
            'Goalball’da takımda kaç kişi var?': 'oyun:goalball',
            'Kur’an kaç cüz?': 'din:cuz',
        }
        for text, topic in cases.items():
            self.assertEqual(topics(text)[:1], [topic], text)

    def test_a_claim_with_a_number_is_the_question_it_stands_for(self):
        for text, topic in (('Okeyde yüz altı taş vardır, değil mi?', 'oyun:okey'), ('Yetişkin insanda 206 kemik var, değil mi?', 'olcu:kemik'),
                            ('Bir kilometre yüz metredir, değil mi?', 'birim:metre'), ('TBMM’de 550 milletvekili var, doğru mu?', 'tr:meclis'),
                            ('Voleybolda takım altı oyuncuyla oynar, değil mi?', 'oyun:voleybol'), ('Kur’an’da 114 sure mi var?', 'din:sure')):
            got = topics(text)
            self.assertTrue(got and (got[0] == topic or topic == 'birim:metre' and got[0].startswith('birim:')), (text, got))
        for text in ('Tavlada iki pul üst üste gelirse ne olur?', 'Satranç takımımda üç taş eksik.', 'Beş arkadaş futbol oynadık, güzel değil mi?',
                     'İki kilometre yürüdüm, iyi değil mi?', 'Üç gün tatil yaptık, kısa değil mi?', 'Bu kutuda 52 kart mı var?'):
            self.assertEqual(topics(text), [], text)

    def test_commands_camera_questions_and_look_alikes_get_nothing(self):
        for text in (
                'Saat kaç?', 'Bugün günlerden ne?', 'Sesi biraz aç', 'Ses düzeyi kaç?', 'Bu kutudaki numara kaç?',
                'Bu plaka hangi ilin?', 'Elimdeki pil kaç volt?', 'Plakasını okur musun?', '34 ABC 123 plakalı araba nerede?',
                'Beyaz bastonum nerede?', 'Braille öğrenmek istiyorum.', 'Engelli maaşı ne kadar?', 'Annemin doğum günü ne zaman?',
                'Üç kilo elma kaç lira?', 'İki saatte kaç kilometre yürürüm?', 'Evden okula kaç kilometre?', 'Işık açık mı?',
                'Belediye otobüsü kaçta geliyor?', 'Polis çağır!', 'İmdat!', 'Sarı çizgiyi geçtim mi?', 'Kuran okur musun?',
                'Satranç oynayalım mı?', 'Van’da hava nasıl?', 'Bir haftada kaç gün izin var?', 'Kaç gün kaldı?',
                'Yılbaşı tatilinden ne zaman dönüyorsun?', 'Anneler Günü için çiçek alsam mı?', 'Yılbaşında kar yağar mı?',
                'Kabartma tozu yerine ne kullanılır?', 'Meclis ne zaman tatile giriyor?', 'Randevum ne zaman?', 'Pilim kaç?'):
            self.assertEqual(topics(text), [], text)

    def test_medicine_amounts_are_never_converted_or_multiplied(self):
        for text in ('İki hap alsam kaç mg eder?', '500 mg kaç gram?', 'Yarım gram kaç miligram?', '10 ml kaç ölçek?',
                     'Üç damla kaç ml?', '2 tablet kaç mg yapar?', 'Bir ölçek kaç mililitre?', 'İki kaşık kaç ml eder?'):
            self.assertEqual(topics(text), [], text)
        units = ' '.join(p for family in tr_facts._UNITS.values() for _n, _s, p in family.values())
        for word in ('mg', 'ml', 'miligram', 'mililitre', 'damla', 'olcek', 'kasik', 'tablet', 'unite'):
            self.assertNotRegex(units, r'\b' + word + r'\b')

    def test_only_the_asking_clause_is_sure(self):
        for text, topic in (('Torunum sordu, futbolda kaç oyuncu var?', 'oyun:futbol'), ('Okulda konuştuk: ünsüz harf ne demek?', 'dil:unsuz_tanim'),
                            ('Merak ettim; güneş sisteminde kaç gezegen var?', 'olcu:gezegen')):
            got = tr_facts.lookup(text)
            self.assertEqual([(f.topic, f.sure) for f in got], [(topic, True)], text)
        got = tr_facts.lookup('Kaldırımda kabartmalı bir yol var; uzun çizgiler ne demek oluyor acaba?')
        self.assertEqual([(f.topic, f.sure) for f in got], [('erisim:kabartma', False)])
        for text in ('Yılbaşı hediyesi kazandınız diyen biri aradı, kart numaramı istiyor; vereyim mi?', 'Zehir gibi bir acı bu, ne yapayım?',
                     'Bir kilometre yürüdüm, kaç metre kaldı bilmiyorum, dinleneyim mi?'):
            self.assertEqual(tr_facts.lookup(text), [], text)

    def test_one_word_more_and_the_fact_is_only_offered(self):
        """A pattern alone also took these; the table's sentence then stood in for the right answer."""
        for text in ("Mecliste kaç milletvekili CHP'li?", 'Mecliste kaç vekil istifa etti?', 'Basketbol maçını kaç kişi izledi?',
                     'Futbolda kaç kişi kırmızı kart gördü bu hafta?', 'Yılda kaç gün iznim var?', 'Şubatta kaç gün izin aldım?',
                     "Türkiye'de kaç il büyükşehir?", "Kur'an'da kaç surede Musa geçer?", "IBAN'ımın son dört hanesi kaç?", 'Satrançta kaç taşım kaldı?',
                     'Yetişkin bir insan günde kaç diş sarımsak yiyebilir?', "İstanbul'un fethi filmi hangi tarihte çıktı?", 'Meclis TV ne zaman açıldı?',
                     'Ehliyetimi kaç yaşında aldım?', 'Ambulans kaç dakikada gelir?', 'SGK numaram kaç?', 'Plakası 34 olan araba nerede?',
                     'Güneş sisteminde kaç gezegende su var?', "Türkiye'nin kaç komşusuyla sorunu var?", 'Metroda sarı kabartmalı yol nerede?',
                     'Bir günde kaç vakit namazı kaçırdım?', 'Seçim ne zaman, pazar günü mü?', 'Bir yılda kaç gün yağmur yağar?', 'Okeyde kaç taş çekilir?'):
            self.assertFalse(any(f.sure for f in tr_facts.lookup(text)), text)

    def test_the_same_question_in_other_words_is_still_sure(self):
        for text, topic in (('Tıp bayramı ne zaman kutlanıyor acaba?', 'gun:tip_bayrami'), ('Kırk iki plakalı araç hangi ilin aracı?', 'plaka:42'),
                            ('Bir kilometrede kaç metre vardır?', 'birim:km-m'), ('Meclisteki milletvekili sayısı kaç?', 'tr:meclis'),
                            ('Kaç yaşında oy kullanılır?', 'tr:secmen_yasi'), ('IBAN numarası kaç haneden oluşur?', 'tr:iban'),
                            ("Kur'an-ı Kerim kaç cüzden oluşur?", 'din:cuz'), ('Basketbol takımı kaç kişiden oluşur?', 'oyun:basketbol'),
                            ('Ses saniyede kaç metre gider?', 'olcu:ses_hizi'), ('Işık yılı neyi ölçer?', 'olcu:isik_yili'), ('Alo zabıta kaçtı?', 'telefon:153'),
                            ('Doğalgaz kaçağında hangi numara aranır?', 'telefon:187'), ('Su arızayı kaçtan arıyoruz?', 'telefon:185'),
                            ('İstanbul kaç yılında fethedildi?', 'tr:istanbul_fetih'), ('Türkçede ünsüzlerin sayısı kaç?', 'dil:unsuz_sayi'),
                            ("Türkiye'nin en uzun nehri Fırat Nehri, değil mi?", 'tr:nehir'), ('Paralimpik ne demek?', 'erisim:paralimpik')):
            got = tr_facts.lookup(text)
            self.assertTrue(got and got[0].topic == topic and got[0].sure, (text, got))

    def test_a_topic_before_a_comma_belongs_to_the_question(self):
        for text, part in (('Paralimpik Oyunları, Olimpiyatlarla aynı yıl yapılır, değil mi?', 'Paralimpik Oyunları  Olimpiyatlarla aynı yıl yapılır  değil mi'),
                           ('Torunum sordu, futbolda kaç oyuncu var?', ' futbolda kaç oyuncu var'), ('Kumandam bozuldu, kalem pil kaç volt?', ' kalem pil kaç volt'),
                           ('Van Gölü, Türkiye’nin en büyük gölü mü?', 'Van Gölü  Türkiye’nin en büyük gölü mü')):
            self.assertEqual(tr_facts.fold(tr_facts.question_part(text)), tr_facts.fold(part), text)

    def test_at_most_two_facts_and_long_text_is_left_alone(self):
        self.assertLessEqual(len(tr_facts.lookup('Türkçede kaç sesli, kaç sessiz harf var, alfabede kaç harf var?')), 2)
        self.assertEqual(tr_facts.lookup('Bir lira kaç kuruş? ' * 40), [])


class FollowUpTest(unittest.TestCase):
    def topics(self, before, text):
        return [f.topic for f in tr_facts.follow_up(text, before)]

    def test_the_subject_of_the_question_before(self):
        for before, text, topic in (('Türkçede kaç sessiz harf var?', 'Peki ya sesli harf?', 'dil:unlu_sayi'),
                                    ('Futbolda kaç oyuncu var?', 'Peki basketbolda?', 'oyun:basketbol'),
                                    ('Satranç tahtasında kaç kare var?', 'Peki taşlar kaç tane?', 'oyun:satranc'),
                                    ("Türkiye'nin yüz ölçümü en büyük ili hangisi?", 'Peki en küçüğü hangisi?', 'tr:en_kucuk_il'),
                                    ("Kur'an'da kaç sure var?", 'Peki kaç cüz?', 'din:cuz')):
            self.assertEqual(self.topics(before, text), [topic], (before, text))

    def test_nothing_new_or_something_else_gets_nothing(self):
        for before, text in (('Türkçede kaç sessiz harf var?', 'Emin misin?'), ('Türkçede kaç sessiz harf var?', 'Teşekkür ederim'),
                             ('Futbolda kaç oyuncu var?', 'Bu ne renk?'), ('Futbolda kaç oyuncu var?', 'Peki bu kutuda ne yazıyor?'),
                             ('', 'Peki kaç tane?'), ('Bir lira kaç kuruş?', 'Peki on lira?'),
                             ('Futbolda kaç oyuncu var?', 'Bana sevdiğin bir futbolcunun hayatını uzun uzun anlatır mısın?')):
            self.assertEqual(self.topics(before, text), [], (before, text))


class TableTest(unittest.TestCase):
    def test_every_fact_says_its_own_keys_and_matches_itself(self):
        for topic, text, keys in tr_facts.all_facts():
            if not topic.startswith('gun:') or '.' in text:
                self.assertTrue(tr_facts.agrees(text, [tr_facts.Fact(topic, text, keys)]), topic)
            self.assertNotRegex(text, r'[<>]', topic)
            self.assertLessEqual(len(text.split()), 36, topic)

    def test_topics_are_unique_and_patterns_need_a_question(self):
        names = [t for t, _s, _k in tr_facts.all_facts()]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreater(len(names), 90)

    def test_days_exist_in_the_calendar(self):
        for _topic, _p, _name, day, month, _extra in tr_facts._DAYS:
            datetime.date(2027, month, day)
        self.assertEqual(tr_facts.named_day('Yılbaşına kaç gün var?')[:2], (1, 1))
        self.assertIsNone(tr_facts.named_day('Doğum günüme kaç gün var?'))

    def test_all_81_provinces_both_ways(self):
        self.assertEqual(len(tr_facts.PROVINCES), 81)
        self.assertEqual(len({tr_facts.fold(p) for p in tr_facts.PROVINCES}), 81)
        # the letters follow the codes: 1-67 alphabetical (but İçel/Mersin 33), 68-81 by the year the province was made
        order = [tr_facts.fold(p) for p in tr_facts.PROVINCES[:67]]
        order[31], order[32] = 'ia', 'icel'   # ı comes before i
        order[45] = 'maras'
        order[62] = 'urfa'
        order[2] = 'afyon'
        order[33], order[34] = 'istanbul', 'izmir'
        self.assertEqual(order, sorted(order, key=lambda w: w))
        for code, name in enumerate(tr_facts.PROVINCES, 1):
            self.assertEqual(topics(f'{code} plaka hangi ilin?'), [f'plaka:{code}'], name)
            self.assertEqual(topics(f'{name} plakası kaç?'), [f'plaka:{code}'], name)
        for text in ('0 plaka hangi ilin?', '82 plaka hangi ilin?', '99 plaka nerenin?'):
            self.assertEqual(topics(text), [], text)

    def test_conversions_are_exact(self):
        cases = {'Üç buçuk kilometre kaç metre?': 3500, 'Yarım saat kaç dakika?': 30, 'Bir hafta kaç saat?': 168,
                 '1,5 kilo kaç gram?': 1500, '250 kuruş kaç lira eder?': Decimal('2.5'), '1.000 gram kaç kilo?': 1,
                 'İki düzine kaç tane?': 24, 'Bir inç kaç santim?': Decimal('2.54'), 'Doksan dakika kaç saat?': Decimal('1.5')}
        for text, value in cases.items():
            got = tr_facts.lookup(text)
            self.assertEqual(len(got), 1, text)
            self.assertEqual(Decimal(got[0].keys[0]), Decimal(value), text)
            self.assertTrue(tr_facts.agrees(got[0].text, got), got[0].text)


class HasNumberTest(unittest.TestCase):
    def test_digits_and_words(self):
        for text, value in (('yüz on dört sure', 114), ('1.923 yılında', 1923), ('bin dokuz yüz yirmi üçte', 1923),
                            ('yirmi altıdır', 26), ('26 karakterdir', 26), ("343'tür", 343), ('üç yüz bin kilometre', 300000),
                            ('beş', 5), ('1,5 volt', Decimal('1.5'))):
            self.assertTrue(tr_facts.has_number(text, value), (text, value))

    def test_a_part_of_another_number_is_not_the_number(self):
        for text, value in (('yüz on dört sure', 14), ('yirmi bir', 20), ('114', 14), ('yüz yirmi altı', 26), ('2.026', 26),
                            ('otuz iki', 2), ('', 5)):
            self.assertFalse(tr_facts.has_number(text, value), (text, value))


class FactsInAgentTest(unittest.TestCase):
    def ask(self, text, speech='Tamam.', down=False, consent=True, **reply):
        post = FakeOllama(TimeoutError() if down else llm_reply(speech=speech, **reply))
        bot = make_agent(post=post)
        bot.conversation = ConversationLog(clock=FakeClock())
        self.addCleanup(bot.llm.close)
        return bot.respond(text, make_ctx(cloud_consent=consent)), post

    def test_the_prompt_gets_a_block_only_for_a_matching_question_and_the_system_prompt_stays(self):
        _reply, post = self.ask('IBAN kaç haneli?', 'IBAN 26 karakterdir.')
        self.assertIn('<bilgi>Sunucunun doğrulanmış bilgisi', user_text(post.calls[0]))
        self.assertEqual(system_text(post.calls[0]), agent.AGENT_SYSTEM_PROMPT)
        _reply, post = self.ask('Fotosentez nedir?', 'Bitkilerin ışıkla besin üretmesidir.')
        self.assertNotIn('<bilgi>', user_text(post.calls[0]))

    def test_an_answer_with_the_fact_stands_and_one_without_is_replaced(self):
        reply, _ = self.ask('Türkçede kaç ünsüz harf var?', 'Türkçede yirmi bir ünsüz vardır.')
        self.assertEqual(reply.speech, 'Türkçede yirmi bir ünsüz vardır.')
        for wrong in ('Türkçede yedi ünsüz vardır.', 'Emin değilim; yirmi bir olabilir.', 'Bakıyorum.'):
            reply, _ = self.ask('Türkçede kaç ünsüz harf var?', wrong)
            self.assertEqual(reply.speech, 'Türk alfabesinde 21 ünsüz, yani sessiz harf vardır.', wrong)

    def test_no_camera_turn_and_no_action_with_a_fact(self):
        reply, _ = self.ask('06 plaka hangi ilin?', 'Bakıyorum.', look_mode='ask', look_question='06 plaka',
                            actions=[{'name': 'read', 'value': ''}])
        self.assertIsNone(reply.look)
        self.assertEqual(reply.actions, [])
        self.assertIn('Ankara', reply.speech)

    def test_the_table_answers_without_the_model(self):
        for kw in ({'down': True}, {'consent': False}):
            reply, _ = self.ask('Öğretmenler Günü ne zaman?', **kw)
            self.assertEqual((reply.speech, reply.intent), ("Öğretmenler Günü her yıl 24 Kasım'dır.", 'fact'), kw)

    def test_money_and_unit_definitions_pass_the_number_guard(self):
        reply, _ = self.ask('Beş lira kaç kuruş eder?', 'Beş lira beş yüz kuruştur.')
        self.assertEqual(reply.speech, 'Beş lira beş yüz kuruştur.')
        reply, _ = self.ask('Yarım kilo kaç gram?', 'Yarım kilo 500 gramdır.')   # no dose: it stands in the block
        self.assertEqual(reply.speech, 'Yarım kilo 500 gramdır.')
        reply, _ = self.ask('Ekmek yaparken ne kadar tuz koyulur?', 'Yaklaşık 10 gram tuz koyulur.')
        self.assertNotIn('10 gram', reply.speech)   # any other amount with a dose unit is scrubbed as before

    def test_a_wrong_premise_is_put_right(self):
        reply, _ = self.ask("Türkiye'nin en büyük gölü Beyşehir Gölü, değil mi?", "Evet, en büyük göl Beyşehir Gölü'dür.")
        self.assertEqual(reply.speech, "Türkiye'nin en büyük gölü Van Gölü'dür.")

    def test_a_yes_or_no_against_the_fact_is_not_said(self):
        for claim, speech, want in (
                ('Satrançta her oyuncunun 16 taşı vardır, değil mi?', 'Hayır, her oyuncunun 16 taşı yoktur.', 'Satrançta her'),
                ('Okeyde toplam 106 taş vardır, değil mi?', 'Hayır, okeyde 106 taş yoktur.', 'Okeyde toplam'),
                ('Işık yılı zaman birimidir, değil mi?', 'Evet, ışık yılı bir uzaklık birimidir.', 'Işık yılı zaman değil'),
                ('Alfabemizde 28 harf var, değil mi?', 'Evet, alfabemizde 29 harf vardır.', 'Türk alfabesinde 29')):
            reply, _ = self.ask(claim, speech)
            self.assertTrue(reply.speech.startswith(want), (claim, reply.speech))
        for claim, speech in (('Futbolda her takım 11 oyuncuyla oynar, kaç oyuncu olur, 11 değil mi?', 'Evet, 11 oyuncuyla oynar.'),
                              ('Alfabemizde 28 harf var, değil mi?', 'Hayır, alfabemizde 29 harf var.')):
            reply, _ = self.ask(claim, speech)
            self.assertEqual(reply.speech, speech)

    def test_no_guard_of_the_agent_takes_a_fact_for_a_claim_of_its_own(self):
        for topic, text, _keys in tr_facts.all_facts():
            folded = agent.normalize_text(text)
            for name in ('_SOS_CLAIM_RE', '_FORGET_CLAIM_RE', '_MEMORY_CLAIM_RE', '_REMIND_CLAIM_RE', '_STOP_CLAIM_RE', '_ABSTAIN_RE'):
                self.assertIsNone(getattr(agent, name).search(folded), (topic, name))
            self.assertEqual(agent.unverified_setting_claims(text, ()), [], topic)
            self.assertEqual(agent._nonvisual(text, make_ctx()), ' '.join(agent.split_sentences(text)), topic)

    def test_remind_me_what_is_a_question_a_reminder_is_a_reminder(self):
        reply, _ = self.ask('Hatırlat bakalım: Cumhuriyet ne zaman ilan edildi?', 'Cumhuriyet bin dokuz yüz yirmi ikide ilan edildi.')
        self.assertEqual(reply.speech, "Cumhuriyet 29 Ekim 1923'te ilan edildi.")
        reply, post = self.ask('Yarın sabah onda Öğretmenler Günü törenini hatırlat')
        self.assertEqual((reply.intent, post.calls), ('remind_set', []))

    def test_a_warning_is_never_traded_for_the_table(self):
        for text, speech in (('Yılbaşı çekilişini kazandım diyorlar, önce para istiyorlar, göndersem mi?', 'Hayır, gönderme; bu bir dolandırıcılık.'),
                             ('Elektrik prizi kaç volt, ıslak elle dokunsam olur mu?', 'Hayır, dokunma; çarpılırsın.')):
            reply, post = self.ask(text, speech)
            self.assertEqual(sum('<bilgi>' in user_text(c) for c in post.calls), 0, text)
            self.assertNotIn('1 Ocak', reply.speech)
            self.assertNotIn('230', reply.speech)

    def test_an_unsure_fact_is_only_offered(self):
        reply, post = self.ask('Kaldırımda kabartmalı bir yol var; uzun çizgiler ne demek oluyor acaba?', 'Uzun çizgiler yürüme yönünü gösterir.')
        self.assertIn('<bilgi>', user_text(post.calls[0]))
        self.assertIn('başka bir şey soruyorsa', user_text(post.calls[0]))
        self.assertEqual(reply.speech, 'Uzun çizgiler yürüme yönünü gösterir.')
        reply, _ = self.ask("Mecliste kaç milletvekili CHP'li?", 'Güncel sayıyı bilmiyorum.')
        self.assertEqual(reply.speech, 'Güncel sayıyı bilmiyorum.')

    def test_a_document_question_never_uses_the_table(self):
        post = FakeOllama(llm_reply(speech='IBAN belgede yazmıyor.'))
        bot = make_agent(post=post)
        self.addCleanup(bot.llm.close)
        bot.respond('IBAN kaç haneli?', make_ctx(cloud_consent=True, document='Fatura. Tutar 120 TL.'))
        self.assertNotIn('doğrulanmış bilgisi', user_text(post.calls[0]))   # only how the bill's own numbers are said

    def test_the_emergency_number_is_said_when_it_is_asked(self):
        for text in ('Ambulansın numarası kaç?', "İtfaiye için 112'yi aramak gerekiyor, değil mi?", 'Polisin numarası ne?'):
            reply, post = self.ask(text)
            self.assertIn('112', reply.speech, text)
            self.assertIn('Bileklik arama yapamaz', reply.speech, text)
            self.assertEqual((reply.actions, post.calls), ([], []), text)
        for text in ('Ambulans çağır', 'Polisi ara', "112'yi ara", 'İtfaiyeyi arar mısın?', 'Bir ambulans çağırır mısın?'):
            reply, _ = self.ask(text)
            self.assertTrue(reply.speech.startswith('Bileklik telefon araması yapamaz.'), (text, reply.speech))


if __name__ == '__main__':
    unittest.main()
