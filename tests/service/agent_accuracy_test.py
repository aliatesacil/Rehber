"""Ajan doğruluğu, 20 Aralık 2026 (rapor §5.2): sistem istemine dokunmadan düzeltilen yönlendirme, hesap, hafıza, takip ve
konuşma kuralları. Her kural ölçüt kümelerinde (v1-v7) olmayan örneklerle, hem olması hem olmaması gereken yönde denenir.
Ağ ve gerçek model yok."""
import datetime
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/service'))
sys.path.insert(0, str(ROOT / 'services/ocr'))
import ollama_fakes  # noqa: E402
import agent  # noqa: E402
import dialogue  # noqa: E402
import memory  # noqa: E402
import scene  # noqa: E402
from agent import match_intent, normalize_text, parse_device_state  # noqa: E402
from agent_test import FakeClock, llm_reply, make_agent, make_ctx  # noqa: E402
from assistant_tools_test import Clock, FakeLlm, at, make  # noqa: E402
from connectors import Contact, Event, MailMessage  # noqa: E402
from memory import ConversationLog, MemoryStore  # noqa: E402
from ollama_fakes import FakeOllama, system_text, user_text  # noqa: E402

NOW = datetime.datetime(2026, 12, 17, 14, 35)   # a Thursday, local wall time


def tearDownModule():
    ollama_fakes.assert_no_real_model_reached()


class Base(unittest.TestCase):
    def bot(self, speech='Tamam.', router=None, **reply):
        post = FakeOllama(llm_reply(speech=speech, **reply))
        bot = make_agent(post=post)
        bot.conversation = ConversationLog(clock=FakeClock())
        bot.memories = MemoryStore()
        bot.router = router
        self.addCleanup(bot.llm.close)
        return bot, post

    def ask(self, text, speech='Tamam.', reply=None, **ctx):
        bot, post = self.bot(speech, **(reply or {}))
        return bot.respond(text, make_ctx(cloud_consent=True, **ctx)), post


class SeeingWordsTest(Base):
    """1: "gör-" said the camera for every word that starts with it."""

    def test_seeing_now_points_at_the_scene(self):
        for text in ('Ne görüyorsun?', 'Kapıyı görebiliyor musun?', 'Orada bir şey gördün mü?', 'Gördüğün her şeyi say',
                     'Bir tabela görünüyor mu?', 'Durağı görür müsün?', 'Hiçbir şey göremiyorum'):
            self.assertTrue(agent._DEICTIC_RE.search(normalize_text(text)), text)

    def test_other_words_on_gor_do_not(self):
        for text in ('Görme engelliler için hangi haklar var?', 'Kanuna göre kaç gün izin var?', 'Bana göre hava hoş',
                     'Görgü kuralları nelerdir?', 'Görümce ne demek?', 'Rüyada balık görmek ne anlama gelir?',
                     'Görsel sanatlar dersi ne anlatır?', 'Görece küçük bir şehir mi?', 'Görünmez kaza nedir?'):
            self.assertIsNone(agent._DEICTIC_RE.search(normalize_text(text)), text)

    def test_a_question_about_blind_people_goes_to_the_model_not_the_camera(self):
        for text in ('Görme engelliler bilgisayarı nasıl kullanır, biraz anlat', 'Görme kaybı nedir?',
                     'Sesli betimleme nedir?', 'Yasaya göre rehber köpek nedir?', 'Görme engelliler için trafik ışığı nasıl olur?'):
            reply, post = self.ask(text, 'Kısaca şöyle.')
            self.assertEqual((reply.source, reply.look), ('llm', None), text)
            self.assertEqual(len(post.calls), 1, text)

    def test_an_abbreviation_is_asked_of_the_model_unless_pointed_at(self):
        for text in ("Kapıda yazan VIP'in açılımı nedir?", 'Kutularda geçen TSE neyin kısaltması, nedir?',
                     "Tabelalardaki PTT'nin açılımı nedir?", "Etiketteki CE'nin açılımı ne, nedir?",
                     "Ekrandaki USB'nin açılımı nedir?"):
            match = match_intent(text)
            self.assertTrue(match is None or agent.knowledge_question(normalize_text(text), match[0]), text)
        for text in ('Bu kutuda yazan kısaltma nedir?', 'Önümdeki tabelanın açılımı nedir?'):
            match = match_intent(text)
            self.assertFalse(agent.knowledge_question(normalize_text(text), match[0]), text)


class FirstTurnDetailTest(Base):
    """2: "ayrıntılı anlatır mısın?" as the first question."""
    LONG = 'Bir. İki. Üç. Dört. Beş.'

    def test_detail_is_asked_for_and_not_cut(self):
        for text in ('Katarakt ameliyatını ayrıntılı anlatır mısın?', 'Mevlana kimdi, detaylı söyle',
                     'Enflasyon nasıl oluşur, uzun uzun açıkla', 'Turşu nasıl kurulur, adım adım söyle',
                     'Osmanlı nasıl kuruldu, etraflıca anlatsana'):
            reply, post = self.ask(text, self.LONG)
            self.assertIn('DETAY: EVET', user_text(post.calls[0]), text)
            self.assertEqual(reply.speech, self.LONG, text)

    def test_a_plain_or_a_refused_detail_stays_short(self):
        for text in ('Katarakt nasıl olur?', 'Mevlana kimdi, ayrıntıya girme', 'Enflasyon nasıl oluşur, detaysız söyle',
                     'Turşu nasıl kurulur, kısaca söyle', 'Osmanlı nasıl kuruldu, ayrıntı istemiyorum'):
            reply, post = self.ask(text, self.LONG)
            self.assertIn('DETAY: HAYIR', user_text(post.calls[0]), text)
            self.assertEqual(reply.speech, 'Bir. İki.', text)


class SentenceTest(unittest.TestCase):
    """3: a full stop that ends no sentence."""

    def test_abbreviations_and_ordinals_go_on(self):
        for text in ('Randevunuz Dr. Ayşe Kaya ile.', 'Prof. Dr. Mehmet Öz konuşacak.', 'Av. Selin Ak aradı.',
                     'Adres Bağdat Cad. No: 12.', 'Elma, armut vb. meyveler var.', 'T.C. Sağlık Bakanlığı duyurdu.',
                     'Bu 2. Dünya Savaşı dönemidir.', 'Daireniz 3. katta.', 'M.Ö. 500 yılında yazıldı.', 'Hz. Mevlana söylemiş.',
                     'Alıcı A. Kaya olarak yazıyor.'):
            self.assertEqual(scene.split_sentences(text), [text])

    def test_real_ends_still_split(self):
        for text, count in (('Elma, armut vb. Bunları ye.', 2), ('Fiyatı 12. Bunu al.', 2), ('Ev Bağdat Cad. Kapı mavi.', 2),
                            ('Geldi. Gitti! Kaldı mı? Evet.', 4), ('Numara 15. Sağda dur.', 2), ('Doktor geldi. Sıra sende.', 2)):
            self.assertEqual(len(scene.split_sentences(text)), count, text)

    def test_the_answer_after_a_title_is_not_cut(self):
        speech = 'Göz doktorunuz Dr. Selim Arslan. Kontrolünüz ayın ilk salısı.'
        self.assertEqual(agent._safe_speech(speech, 'yetiskin'), speech)


class WeatherFollowUpTest(unittest.TestCase):
    """4: the weather question after a calendar answer is about that day."""
    DAYS = {datetime.date(2026, 12, 16): {'summary_tr': 'açık', 'tmin': 4, 'tmax': 10, 'precip_prob': 0, 'place': 'İzmir'},
            datetime.date(2026, 12, 19): {'summary_tr': 'sağanak yağışlı', 'tmin': 7, 'tmax': 11, 'precip_prob': 85,
                                          'place': 'İzmir'}}
    EVENTS = [Event(id='e1', title='Piknik', start=at(19, 12), end=at(19, 14))]   # Saturday

    def after(self, first, text, gap=5, llm=None, kind=None):
        clock = Clock()
        router, _, _ = make(events=self.EVENTS, weather=self.DAYS, clock=clock, llm=llm)
        got = router.handle(first, key='k')
        self.assertIsNotNone(got, first)
        clock.t += gap
        turns = [{'user': first if kind is None else 'Maillerimi oku', 'answer': '', 'kind': kind or got['tool'], 'observation': None}]
        return router.handle(text, key='k', context=turns)

    def test_the_spoken_day_is_used(self):
        for first, text in (('Cumartesi takvimimde ne var?', 'O gün yağmur olur mu?'),
                            ('Cumartesi takvimimde ne var?', 'Peki hava nasıl?'),
                            ('Cumartesi takvimimde ne var?', 'Şemsiye alayım mı?'),
                            ('Piknik randevum ne zaman?', 'Hava kaç derece olacak?'),
                            ('Cumartesi hava nasıl olacak?', 'Yağmur yağacak mı?')):
            got = self.after(first, text)
            self.assertEqual((got['tool'], got['data']['day']), ('weather', '2026-12-19'), (first, text))

    def test_now_another_day_or_an_old_answer_is_not(self):
        for text, gap, kind in (('Şu an hava nasıl?', 5, None), ('Bugün yağmur yağacak mı?', 5, None),
                                ('Dışarısı soğuk mu?', 5, None), ('Hava nasıl?', 5, None),
                                ('Peki hava nasıl?', 500, None), ('Peki hava nasıl?', 5, 'mail_list')):
            got = self.after('Cumartesi takvimimde ne var?', text, gap, kind=kind)
            self.assertEqual(got['data']['day'], '2026-12-16', (text, gap, kind))
        got = self.after('Cumartesi takvimimde ne var?', 'Yarın yağmur yağacak mı?')
        self.assertEqual(got['data']['day'], '2026-12-17')


class NamedEventTest(unittest.TestCase):
    """"Futbol antrenmanım ne zaman?": an own event asked by its title; the day said in the sentence before."""
    EVENTS = [Event(id='e1', title='Keman dersi', start=at(19, 12), end=at(19, 13)), Event(id='e2', title='Nur ile kahve', start=at(18, 15), end=at(18, 16)),
              Event(id='e3', title='Annemin doğum günü', start=at(20, 0), end=at(21, 0), all_day=True)]

    def router(self):
        return make(events=self.EVENTS, weather={datetime.date(2026, 12, 19): {'summary_tr': 'karlı', 'tmin': -2, 'tmax': 1, 'precip_prob': 80}})[0]

    def test_found_by_the_words_of_the_title(self):
        for text, event in (('Keman dersim ne zaman?', 'e1'), ('Cumartesi keman dersim kaçta?', 'e1'), ('Nur ile ne zaman buluşuyorum?', 'e2'),
                            ("Nur'la saat kaçta buluşuyorum?", 'e2'), ('Benim keman dersim hangi gün?', 'e1')):
            got = self.router().handle(text, key='k')
            self.assertEqual((got or {}).get('data', {}).get('id'), event, text)

    def test_not_for_another_question(self):
        for text in ('Keman ne zaman icat edildi?', 'Annem ne zaman arayacak?', 'Pazar keman dersim kaçta?', 'Piyano dersim ne zaman?',
                     'İlacım ne zaman bitiyor?', 'Bu dersim ne zaman?', 'Keman dersim nasıl geçti?', 'Bayram ne zaman?'):
            self.assertIsNone(self.router().handle(text, key='k'), text)

    def test_the_weather_of_that_day_and_of_a_day_just_named(self):
        for first, kind in (('Keman dersim ne zaman?', 'calendar_next'), ("Cumartesi Bursa'ya gidiyorum.", 'llm')):
            router = self.router()
            router.handle(first, key='k')
            turns = [{'user': first, 'answer': '', 'kind': kind, 'observation': None, 'age_s': 4}]
            got = router.handle('Şemsiye alayım mı?', key='k', context=turns)
            self.assertEqual(got['data']['day'], '2026-12-19', first)
            turns[0]['age_s'] = 900
            if kind == 'llm':
                self.assertEqual(router.handle('Şemsiye alayım mı?', key='k', context=turns)['data']['day'], '2026-12-16')


class ReadMailFollowUpTest(Base):
    """5: a question about the e-mail just read is answered from it, not from the calendar."""
    MAIL = MailMessage(id='m9', sender_name='Murat Tan', sender_addr='murat@ornek.com', subject='Toplantı saati',
                       date=at(16, 9), snippet='', unread=True)
    BODY = 'Yarınki toplantımızı öğleden sonra 15.45 yerine 13.15 olarak değiştirdik, yer aynı.'

    def router(self, llm=None, events=()):
        return make(messages=[self.MAIL], bodies={'m9': self.BODY}, events=events, llm=llm)[0]

    def test_the_item_comes_before_the_routers_own_model(self):
        wrong = FakeLlm({'tool': 'calendar_next'})
        router = self.router(wrong, [Event(id='e1', title='Koro', start=at(16, 19), end=at(16, 20))])
        bot, post = self.bot('Toplantı on üç on beşe alınmış.', router=router)
        ctx = make_ctx(cloud_consent=True, now=datetime.datetime(2026, 12, 16, 7, tzinfo=datetime.timezone.utc))
        self.assertIn('13.15', bot.respond('Son maili oku', ctx).speech)
        reply = bot.respond('Toplantı kaça alınmış?', ctx)
        self.assertEqual(wrong.calls, [])
        self.assertIn('<okunan_eposta>', user_text(post.calls[0]))
        self.assertEqual(reply.speech, 'Toplantı on üç on beşe alınmış.')

    def test_the_mails_own_word_is_the_mails_the_calendars_is_not(self):
        events = [Event(id='e1', title='Toplantı', start=at(18, 10), end=at(18, 11))]
        for text in ('Toplantı ne zaman?', 'Toplantı saat kaçta?'):
            router = self.router(events=events)
            router.handle('son maili oku', key='k')
            self.assertIsNone(router.handle(text, key='k', fast_only=True), text)
        for text in ('Takvimimdeki toplantı ne zaman?', 'Yarın toplantı var mı?', 'Randevum ne zaman?', 'Sıradaki toplantı ne zaman?'):
            router = self.router(events=events)
            router.handle('son maili oku', key='k')
            got = router.handle(text, key='k', fast_only=True)
            self.assertTrue(got and got['tool'].startswith('calendar_'), text)

    def test_one_found_mail_answers_the_next_question(self):
        router = self.router()
        router.handle("Murat'tan mail gelmiş mi?", key='k')
        self.assertEqual(router.connectors['mail'].names().count('get_body'), 0, 'the body is not fetched before it is asked')
        item = router.last_item('k')
        self.assertIn('13.15', item['text'])
        self.assertEqual(router.last_item('k'), item)
        self.assertEqual(router.connectors['mail'].names().count('get_body'), 1)
        self.assertTrue(router.has_item('k'))
        router.drop_item('k')
        self.assertFalse(router.has_item('k'))
        self.assertIsNone(router.last_item('k'))

    def test_the_body_is_not_fetched_for_a_question_the_router_answers_itself(self):
        router = make(messages=[self.MAIL], bodies={'m9': self.BODY}, weather={})[0]
        bot, _ = self.bot('Bilmiyorum.', router=router)
        ctx = make_ctx(cloud_consent=True)
        bot.respond("Murat'tan mail gelmiş mi?", ctx)
        bot.respond('Yarın hava nasıl olacak?', ctx)
        self.assertNotIn('get_body', router.connectors['mail'].names())

    def test_a_number_the_mail_does_not_have_gets_the_mail_read(self):
        bot, _ = self.bot('Toplantı saat on dört buçukta.', router=self.router())
        ctx = make_ctx(cloud_consent=True)
        bot.respond('Son maili oku', ctx)
        self.assertIn('13.15', bot.respond('Toplantı kaça alınmış?', ctx).speech)

    def test_several_mails_leave_no_item(self):
        router = make()[0]
        router.handle('maillerimi oku', key='k')
        self.assertIsNone(router.last_item('k'))


class BriefingAndContactTest(unittest.TestCase):
    """6: the polite forms of "günün özeti"; "mail adresi de kayıtlı mı?" after a number."""

    def test_polite_briefing_requests(self):
        for text in ('Günün özetini verir misin?', 'Günlük özeti okur musunuz lütfen?', 'Günün özetini alabilir miyim?',
                     'Sabah özetini söyler misin rehber?', 'Yarının özetini anlatsana', 'Günün özetini bana anlatır mısın?'):
            router = make(only=('calendar',))[0]
            got = router.handle(text, key='k')
            self.assertEqual((got or {}).get('tool'), 'briefing', text)

    def test_other_sentences_with_the_word_are_not(self):
        for text in ('Günün özetini dinledim', 'Günün özetini kim yazdı?', 'Kitabın özetini anlatır mısın?', 'Dersin özetini verir misin?',
                     'Günün özeti güzeldi', 'Haberlerin özetini okur musun?'):
            router = make(only=('calendar',))[0]
            self.assertIsNone(router.handle(text, key='k'), text)

    def after_number(self, text, gap=5, kind='contacts_find'):
        clock = Clock()
        router = make(contacts=(Contact(name='Nermin Ak', emails=[], phones=['0532 111 22 33']),), clock=clock)[0]
        router.handle("Nermin'in numarası ne?", key='k')
        clock.t += gap
        return router.handle(text, key='k', context=[{'user': '', 'answer': '', 'kind': kind, 'observation': None}])

    def test_the_other_field_of_the_same_person(self):
        for text in ('Mail adresi var mı?', 'Peki e-postası ne?', 'Mail adresi de kayıtlı mı?', 'E-posta adresini söyler misin?'):
            self.assertEqual(self.after_number(text)['answer'], "Nermin Ak'ın kayıtlı e-posta adresi yok.", text)
        self.assertIn('numarası', self.after_number('Telefonu neydi, söyle')['answer'] if self.after_number(
            'Telefonu ne') is None else self.after_number('Telefonu ne')['answer'])

    def test_not_for_another_sentence_or_later(self):
        for text, gap, kind in (('Mail adresi var mı?', 500, 'contacts_find'), ('Mail adresi var mı?', 5, 'weather'),
                                ('Mailini oku', 5, 'contacts_find'), ('Son mailde ne yazıyor?', 5, 'contacts_find'),
                                ('Bu kutuda mail adresi var mı?', 5, 'contacts_find')):
            got = self.after_number(text, gap, kind)
            self.assertNotEqual((got or {}).get('tool'), 'contacts_find', (text, gap, kind))


class MemoryAddressTest(Base):
    """8: "Ev adresi" found the memory item and still got the wristband's own place."""

    def ask_with(self, text, *items):
        bot, post = self.bot('Moda Caddesi on iki.')
        for item in items:
            bot.memories.add('k', item)
        return bot.respond(text, make_ctx(cloud_consent=True)), post

    def test_a_kept_address_is_the_memorys(self):
        for text in ('Ev adresim neydi?', 'Evimin adresi ne?', 'Ev adresini söyler misin?'):
            reply, post = self.ask_with(text, 'Evim Moda Caddesi 12 numarada')
            self.assertEqual(reply.source, 'llm', text)
            self.assertIn('- Evim Moda Caddesi', user_text(post.calls[0]), text)
        reply, _ = self.ask_with('Kursun adresi ne?', 'Kurs Bahariye Caddesi 5 numarada')
        self.assertEqual(reply.source, 'llm')

    def test_the_place_of_the_user_stays_the_wristbands(self):
        for text in ('Adres ne?', 'Bulunduğum adres ne?', 'Neredeyim?', 'Konumum ne?', 'Hangi sokaktayım?', 'Bu adres neresi?'):
            reply, _ = self.ask_with(text, 'Evim Moda Caddesi 12 numarada')
            self.assertNotEqual(reply.source, 'llm', text)
        reply, _ = self.ask_with('Evimin adresi ne?')
        self.assertNotEqual(reply.source, 'llm')   # nothing kept: as before


class MoneyFactsTest(Base):
    """7: only money, only counted by the server, only with one price just read."""
    LABEL = ['Raf etiketi: Peynir 500 g. Fiyat 124,50 TL.']

    def test_counted_from_the_read_price(self):
        for text, said in (('Üç tane alsam kaç lira eder?', 'Üç tanesi 373 lira 50 kuruş eder.'),
                           ('İki paket alırsam ne kadar öderim?', 'İki tanesi 249 lira eder.'),
                           ('Yüz elli lira versem para üstü ne kadar?', 'Para üstü 25 lira 50 kuruş.'),
                           ('Yüzde on indirimle kaç lira olur?', 'Yüzde 10 indirimle 112 lira 5 kuruş eder.'),
                           ('Dört kutu kaç lira tutar, toplam?', 'Dört tanesi 498 lira eder.'),
                           ('Dört kişiye bölersek kişi başı kaç lira düşer?', 'Kişi başı yaklaşık 31 lira 12 kuruş düşer.'),
                           ('Yüzde 12,5 indirimle kaç lira?', 'Yüzde 12,5 indirimle 108 lira 94 kuruş eder.')):
            got = agent.money_facts(text, self.LABEL)
            self.assertEqual(got and got[1], said, text)

    def test_never_a_medicine_amount_never_without_one_price(self):
        for text in ('İki hap alsam kaç mg eder?', 'Üç tablet içsem toplam kaç miligram?', 'İki ölçek kaç ml eder, toplam?',
                     'Günde iki kapsül alsam kaç lira eder?', 'Üç damla toplam ne kadar eder?', 'Dozu iki tane alsam ne kadar olur?'):
            self.assertIsNone(agent.money_facts(text, self.LABEL), text)
        for readings in ([], ['Fiyat yok'], ['Süt 35 TL. Ekmek 12 TL.'], ['Süt 35 TL. Ekmek 12 TL.', 'Fiyat 10 TL']):
            self.assertIsNone(agent.money_facts('İki tane alsam kaç lira eder?', readings), readings)
        for text in ('Bu kaç lira?', 'İki tane var mı?', 'Üç kilo domates lazım', 'Fiyatı neydi?', 'Beş lira versem olur mu?',
                     'İki kilo alsam kaç lira eder?', 'İki gün sonra kaç lira olur?', 'Üç litre alsam ne kadar öderim?', 'Üç taksitle kaç lira olur?'):
            self.assertIsNone(agent.money_facts(text, self.LABEL), text)

    def talk(self, text, speech):
        bot, post = self.bot(speech)
        bot.conversation.add('k', 'Bu ne kadar?', 'Etikette 124,50 TL yazıyor.', 'look_money', observation=self.LABEL[0])
        return bot.respond(text, make_ctx(cloud_consent=True)), post

    def test_a_right_sum_is_said_and_a_wrong_one_is_put_right(self):
        reply, post = self.talk('İki tane alsam kaç lira eder?', 'İki tanesi iki yüz kırk dokuz lira eder.')
        self.assertEqual(reply.speech, 'İki tanesi iki yüz kırk dokuz lira eder.')
        self.assertIn('2 x 124.50 = 249 lira', user_text(post.calls[0]))
        for wrong in ('İki tanesi iki yüz elli lira eder.', 'Bunu hesaplayamam.', 'Bakıyorum.'):
            reply, _ = self.talk('İki tane alsam kaç lira eder?', wrong)
            self.assertEqual((reply.speech, reply.look), ('İki tanesi 249 lira eder.', None), wrong)

    def test_a_price_the_second_reader_did_not_confirm_is_never_multiplied(self):
        for checks, counted in (({'unverified': {'price': 'conflict'}}, False), ({'verified': {'price': '124,50 TL'}}, True), (None, True)):
            bot, post = self.bot('Emin değilim.')
            bot.memory.record('k', self.LABEL[0], checks)
            bot.respond('İki tane alsam kaç lira eder?', make_ctx(cloud_consent=True))
            self.assertEqual('<hesap>' in ''.join(user_text(c) for c in post.calls), counted, checks)
        bot, post = self.bot('Emin değilim.')   # the same after a camera turn that kept the whole text
        bot.conversation.add('k', 'Bunu oku', 'Fiyatı kesin okuyamadım.', 'look_read', observation=self.LABEL[0])
        bot.memory.record('k', self.LABEL[0], {'unverified': {'price': 'conflict'}})
        bot.respond('İki tane alsam kaç lira eder?', make_ctx(cloud_consent=True))
        self.assertNotIn('<hesap>', ''.join(user_text(c) for c in post.calls))

    def test_another_sum_with_the_same_words_is_not_counted(self):
        for text in ('İki paket makarna kaç lira eder?', 'Üç tane aldım, toplam kaç lira kaldı cebimde?', 'Geçen ay iki tane almıştım, kaç liraydı?',
                     'On tane alsam taksit kaç lira olur?', 'İki tane al bir öde kampanyasında kaç lira olur?', 'Üç kişi kaç lira öderiz?',
                     'Günde iki tane içersem ayda kaç lira tutar?', 'Annem iki tane ekmek istedi, toplam kaç lira?', 'Yüzde yirmi indirimli fiyatı bu mu, kaç lira?',
                     'İki tanesi bozuksa kaç lira iade alırım?', 'İki tane alırsam toplam kaç gün yeter?'):
            self.assertIsNone(agent.money_facts(text, self.LABEL), text)
        for text in ('İki paket peynir kaç lira eder?', 'Peki bundan üç tane alırsam toplam ne kadar öderim?', 'Beş tanesini alsak kaç lira tutar acaba?',
                     'İki yüz lira verdim, para üstü ne kadar olacak?', 'Yüzde yirmi indirim yapılırsa ne kadar öderim?'):
            self.assertIsNotNone(agent.money_facts(text, self.LABEL), text)
        self.assertIsNone(agent.money_facts('Yüzde on indirimle kaç lira olur?', ['İNDİRİMLİ FİYAT 90 TL']))

    def test_the_guard_is_as_hard_as_before_everywhere_else(self):
        for text, speech in (('Bunun fiyatı ne kadardı?', 'Fiyatı doksan dokuz liraydı.'),
                             ('Elma kaç lira oldu?', 'Elma elli lira.'), ('Üstü kalsın mı?', 'Otuz lira kalsın.'),
                             ('Ne kadar ödemiştim?', 'Yüz yirmi beş lira ödediniz.'),
                             ('Fiyatı yüz lira, değil mi?', 'Evet, fiyatı yüz lira.')):
            reply, _ = self.talk(text, speech)
            self.assertNotIn('lira', reply.speech, text)


class SpelledDoseTest(Base):
    """A dose in number words says as much as one in digits: the model's own product ("bin miligram") had gone out
    (21 Dec 2026), because only digits were scrubbed."""

    def after_reading(self, text, speech):
        bot, _post = self.bot(speech)
        bot.memory.record('k', 'Parol 500 mg tablet. Günde en çok 4 tablet. Fiyat 84,50 TL.', None)
        return bot.respond(text, make_ctx(cloud_consent=True)).speech

    def test_a_dose_the_model_worked_out_is_never_said(self):
        for text, speech in (('İki tane yutsam toplam ne kadar olur?', 'Toplam bin miligram olur.'),
                             ('Günde üç tane içersem toplam ne kadar ilaç almış olurum?', 'Toplam bin beş yüz miligram almış olursun.'),
                             ('500 mg kaç gram eder?', 'Yarım gram eder.'), ('Bin mg kaç gram?', 'Bin miligram bir gramdır.'),
                             ('Beş mililitre ölçekle iki ölçek kaç ml?', 'On mililitre eder.'),
                             ('Bu ilaçtan ne kadar versem?', 'Yirmi damla verebilirsin.'),
                             ('Yarısını yutsam ne olur?', 'İki yüz elli mikrogram almış olursun.')):
            for bot_says in (speech, 'Şöyle söyleyeyim. ' + speech):
                said = self.after_reading(text, bot_says)
                self.assertIn(agent.DOSE_NOTE_DEFAULT, said, text)
                self.assertIsNone(agent._word_number_values(said)[0] or None, said)

    def test_a_case_ending_does_not_hide_a_dose(self):
        for said, dose in (('Ağrı kesiciyi kaç tane almalıyım?', 'Dört tabletten fazla alma.'), ('Şurubu nasıl içeceğim?', 'İki ölçeği bir arada iç.'),
                           ('Bu ilaç ne işe yarar?', 'Bin miligramı geçme.'), ('Bu ilaç ne işe yarar?', '500 miligramı geçme.'),
                           ('Ağrı kesiciyi kaç tane almalıyım?', 'İki hapı birlikte yut.'), ('Ağrı kesiciyi kaç tane almalıyım?', 'Dört kezden fazla alma.')):
            reply, _ = self.ask(said, 'Prospektüse bak. ' + dose)
            self.assertNotIn(dose.rstrip('.'), reply.speech, said)

    def test_food_and_other_amounts_stay(self):
        for text, speech in (('Bir su bardağı ne kadar su alır?', 'Yaklaşık iki yüz mililitre su alır.'),
                             ('Mercimek çorbasına ne kadar su koyayım?', 'Altı su bardağı, yani bir buçuk litre su koy.'),
                             ('Kek için ne kadar un gerekir?', 'Yaklaşık üç yüz gram un gerekir.'),
                             ('Bir damla su bardağı taşırır mı?', 'Bir damla su, dolu bardağı taşırabilir.')):
            self.assertEqual(self.ask(text, speech)[0].speech, speech, text)

    def test_a_documents_own_dose_is_still_checked_against_the_document(self):
        doc = 'Kullanma talimatı: Yetişkinler günde üç kez bir tablet alır. Günde dört tableti geçmeyin.'
        said = self.ask('Günde en çok kaç tane?', 'Günde dört tableti geçmemelisin.', document=doc)[0].speech
        self.assertEqual(said, 'Günde dört tableti geçmemelisin.')
        said = self.ask('Haftada kaç tane eder?', 'Haftada yirmi sekiz tablet eder.', document=doc)[0].speech
        self.assertNotIn('yirmi sekiz', said)


class TimeFactsTest(unittest.TestCase):
    """Ek: spoken clock times, years, days and weekdays are counted by the server."""

    def facts(self, text, memories='', talk='', document=''):
        context = f'<konusma>\n{talk}\n</konusma>\n<hafiza>\n- {memories}\n</hafiza>' if memories or talk else ''
        return agent.time_facts(text, context, NOW, document)

    def test_spoken_clock_times_in_the_question_or_the_memory(self):
        for text, kept, want in (('Dizime daha vakit var mı?', 'Dizim akşam sekizde başlıyor', "20:00'a 5 saat 25 dakika"),
                                 ('İlacıma ne kadar kaldı?', 'İlacımı öğleden sonra dört buçukta alıyorum', "16:30'a 1 saat 55 dakika"),
                                 ('Servise yetişir miyim?', 'Servis beşe çeyrek kala geliyor', "16:45'a 2 saat 10 dakika"),
                                 ('Kursa geç mi kaldım?', 'Kurs saat 14.00 başlıyor', '14:00 35 dakika önce geçti'),
                                 ('Banka beşte kapanıyor, saat beşe daha vakit var mı?', '', "17:00'a 2 saat 25 dakika")):
            self.assertIn(want, self.facts(text, kept), text)

    def test_years_and_ages(self):
        talk = 'kullanıcı: Köprü ne zaman yapıldı? | REHBER: Köprü 1973 yılında açıldı.'
        self.assertIn('2026 - 1973 = 53', self.facts('Kaç yıl olmuş yani?', talk=talk))
        self.assertIn('2026 - 1881 = 145', self.facts("Atatürk 1881'de doğdu, kaç yıl geçti?"))
        self.assertIn('2026 - 1990 = 36', self.facts('1990 doğumluyum, kaç yaşındayım?'))
        self.assertIn('2053 yılına 27 yıl var', self.facts("2053'e kaç yıl var?"))
        self.assertIn('1938 - 1881 = 57.', self.facts("1881'de doğdu, 1938'de öldü; kaç yaşında öldü?"))
        self.assertEqual(self.facts("Atatürk 1938'de kaç yaşındaydı?"), '')   # no birth year said
        self.assertIn('1923 - 1453 = 470.', self.facts('1453 ile 1923 arasında kaç yıl var?'))

    def test_years_are_not_counted_for_a_question_about_something_else(self):
        talk = 'kullanıcı: Bu ne zaman üretildi? | REHBER: 2021 yılında üretilmiş.'
        for text in ('Kaç yıl garanti var?', 'Kaç senedir evlisin?', 'Pilin kaç yıllık ömrü var?', 'Kaç yaşında emekli olunur?', "2019'da kaç yıl ceza aldı?",
                     'Bu okulda kaç yıl okunuyor?'):
            self.assertEqual(self.facts(text, talk=talk), '', text)
        for text in ('Yani kaç yıl önce oluyor?', 'Kaç sene geçmiş?', 'Kaç yıllık?', 'Ne kadar eski yani?', 'O günden beri kaç yıl oldu?'):
            self.assertIn('2026 - 2021 = 5', self.facts(text, talk=talk), text)

    def test_days_left_and_weekdays(self):
        self.assertIn('29 Ekim 2027 Cuma günüdür; 316 gün var', self.facts('Cumhuriyet Bayramına kaç gün var?'))
        self.assertIn('14 Şubat 2027 Pazar', self.facts('14 Şubat hangi güne denk geliyor?'))
        self.assertIn('3 Ocak 2027 Pazar günüdür; 17 gün var', self.facts('3 Ocak’a kaç gün kaldı?'))
        self.assertIn('17 gün var', self.facts('Son ödemeye kaç gün var?', document='Fatura. Son ödeme: 03.01.2027. 120 TL'))

    def test_nothing_is_counted_for_other_questions(self):
        kept = 'Dizim akşam sekizde başlıyor'
        for text in ('Saat kaç?', 'Dizim ne?', 'Annem kaç yaşında?', 'Kaç gün kaldı?', 'Hava nasıl?', 'Vakit nakittir ne demek?',
                     'Bu ilacın son kullanma tarihine kaç gün var?', 'SKT için kaç gün kaldı?', 'Zamanım çok', 'Kaç lira?'):
            self.assertEqual(self.facts(text, kept), '', text)

    def test_time_differences(self):
        now = datetime.datetime(2026, 12, 17, 14, 35, tzinfo=datetime.timezone(datetime.timedelta(hours=3)))
        talk = "<konusma>\nkullanıcı: Berlin'de saat kaç? | REHBER: Berlin'de saat on iki otuz beş.\n</konusma>\n<hafiza></hafiza>"
        for text, context, want in (('Japonya bizden kaç saat ileride?', '', "Japonya'da saat şu an 20:35; Türkiye'den 6 saat"),
                                    ('Londra ile aramızdaki saat farkı ne kadar?', '', "Türkiye'den 3 saat geride, yani Türkiye 3 saat ileride"),
                                    ("Peki New York'ta?", talk, "Türkiye'den 8 saat geride"),
                                    ("Kızım Japonya'ya taşındı; Almanya bizden kaç saat geride?", '', "Almanya'da saat şu an 12:35"),
                                    ('Moskova mı Londra mı, saat farkı hangisinde çok?', '', "Londra'da saat şu an 11:35"),
                                    ('Moskova saati bizden geri mi, saatleri aynı mı?', '', 'Türkiye ile aynı saatte'),
                                    ('Ya Tokyo?', talk, "Tokyo'da saat şu an 20:35")):
            self.assertIn(want, agent.time_facts(text, context, now), text)
        # the place of the sentence before the question is not the one asked about (v5-pc-02)
        got = agent.time_facts("Almanya'daki oğlumu arayacağım; Türkiye saati Greenwich'e göre kaç saat ileride?", '', now)
        self.assertIn('Türkiye 3 saat ileride', got)
        self.assertNotIn('Berlin', got)
        for text, context in (("Japonya'da hava nasıl?", talk), ("Peki Japonya'nın başkenti neresi, biliyor musun?", talk),
                              ('Roman okumayı severim', talk), ('Mısırı kaç dakika haşlarım?', ''), ('Cinayet romanı öner', talk)):
            self.assertNotIn('saat şu an', agent.time_facts(text, context, now), text)

    def test_an_ambiguous_hour_is_left_out(self):
        # 14:35: "saat on birde" may be last morning's or tonight's, but only tonight's is ahead; "saat dörtte" 16:00
        self.assertIn("23:00'a", self.facts('Film saat on birde, vakit var mı?'))
        self.assertIn("16:00'a", self.facts('Ders saat dörtte, yetişir miyim?'))
        self.assertEqual(self.facts('İkide bir geç kalıyorum, neden?'), '')


class DocumentNumbersTest(Base):
    """Ek: the server writes out how a document's numbers are said; a wrong half hour is caught."""

    def test_times_amounts_and_large_numbers_are_spelled(self):
        for text, want in (('Randevu saat 10.20 de', '10.20 = on yirmi'), ('İftar 18:59', '18:59 = on sekiz elli dokuz'),
                           ('Sandık no: 1042', '1042 = bin kırk iki'), ('Tutar 2.316,75 TL', '2.316,75 TL = iki bin üç yüz on altı lira yetmiş beş kuruş'),
                           ('Saat 09.05 te', '09.05 = dokuz sıfır beş'), ('Peron 14, koltuk 312', '312 = üç yüz on iki'), ('Ücret 90 lira', '90 lira = doksan lira')):
            self.assertIn(want, agent.spelled_numbers(text), text)

    def test_dates_doses_codes_and_phones_are_not(self):
        for text in ('Son gün 08.01.2027', '15 Ocak 2027', 'Parol 500 mg', '250 ml şişe', 'Tel 0532 123 45 67', 'Kod 004512', 'İki kişi', 'Kat 3',
                     'TR33 0006 1005 1978 6457 8413 26'):
            self.assertNotRegex(agent.spelled_numbers(text), r'(?:2027|500|250|0532|0045|1005|8413)\w* =', text)

    def test_codes_and_serials_stay_in_digits(self):
        for text, code in (('Seri no: 2408-11573', '2408-11573'), ('Tel 0532 123 45 67', '0532 123 45 67'), ('Takip 7Q41K2', '7Q41K2'),
                           ('Servis: 0850 441 72 30', '0850 441 72 30'), ('Barkod 8690504012345', '8690504012345')):
            got = agent.spelled_numbers(text)
            self.assertIn(f'{code} gibi kod, seri ve telefon numaralarını rakamla yaz', got, text)
            self.assertNotIn(' = ', got, text)
        for text in ('Saat 10.20', 'Tarih 18.12.2026', 'Ücret 1042 TL', 'ANKARA 312', 'Oda 14', 'A4 kâğıt', '7-14 gün içinde', '2026-2027 güz dönemi', 'Kod 12'):
            self.assertNotIn('rakamla yaz', agent.spelled_numbers(text), text)

    def test_a_range_and_a_half_hour_are_said_as_people_say_them(self):
        for text, want in (('13:00-17:00 saatleri arasında', '13:00 = on üç; 17:00 = on yedi'), ('11:30–12:30', '11:30 = on bir buçuk; 12:30 = on iki buçuk'),
                           ('09.00 - 17.30', '09.00 = dokuz; 17.30 = on yedi otuz'), ('Saat 00:30', '00:30 = sıfır otuz')):
            self.assertIn(want, agent.spelled_numbers(text), text)
        reply, _ = self.ask('Ne zaman gelir?', 'On üç ile on yedi arasında gelir.', document='Teslim 13:00-17:00')
        self.assertEqual(reply.speech, 'On üç ile on yedi arasında gelir.')

    def test_a_clause_left_without_its_subject_is_not_said(self):
        doc = 'Gündem: 1) 2026 sonuçları 2) Erişilebilirlik eğitimi planı'
        reply, _ = self.ask('Gündemde ne var?', 'Gündem maddeleri 2031 sonuçları ve erişilebilirlik eğitimi planıdır.', document=doc)
        self.assertEqual(reply.speech, 'Bu sayıyı belgede doğrulayamadım.')
        reply, _ = self.ask('Nerede, kaçta?', "Okul Cumhuriyet Ortaokulu'dur ve sandık numaranız bin dört yüz kırk ikidir.", document='Okul: Cumhuriyet '
                            'Ortaokulu. Sandık no: 1042')
        self.assertTrue(reply.speech.startswith("Okul Cumhuriyet Ortaokulu'dur."), reply.speech)

    def test_a_document_question_gets_them_and_others_do_not(self):
        _, post = self.ask('Randevum kaçta?', 'Saat on yirmide.', document='Randevu 21 Aralık saat 10.20')
        self.assertIn('10.20 = on yirmi', user_text(post.calls[0]))
        _, post = self.ask('Fotosentez nedir?', 'Besin üretmektir.')
        self.assertNotIn('okunuşu', user_text(post.calls[0]))

    def test_half_past_is_not_twenty_past(self):
        doc = 'Randevunuz 21 Aralık Pazartesi saat 10.20. Yanınızda kimlik getirin.'
        for wrong in ('Randevunuz saat on buçukta.', 'Saat on buçuktadır.', 'Randevu saat on buçuktan sonra.'):
            reply, _ = self.ask('Randevum kaçta?', wrong, document=doc)
            self.assertEqual(reply.speech, 'Bu sayıyı belgede doğrulayamadım.', wrong)
        for right in ('Randevunuz saat on yirmide.', 'Saat 10.20.'):
            reply, _ = self.ask('Randevum kaçta?', right, document=doc)
            self.assertEqual(reply.speech, right)
        reply, _ = self.ask('Randevum kaçta?', 'Saat on buçukta.', document='Randevu 10.30')
        self.assertEqual(reply.speech, 'Saat on buçukta.')


class WeekdayNoteTest(unittest.TestCase):
    """Ek: is today one of the days the closest note names?"""

    def facts(self, text, note):
        return agent.time_facts(text, f'<konusma></konusma>\n<hafiza>\n- {note}\n</hafiza>', NOW)   # Thursday

    def test_today_and_tomorrow(self):
        for text, note, want in (('Kursum bugün mü?', 'Kursum salı ve perşembe günleri', 'bugün bu günlerden biri.'),
                                 ('Yarın havuz var mı?', 'Havuz her cuma', 'yarın bu günlerden biri.'),
                                 ('Bu akşam koro var mı?', 'Koro provası çarşambaları', 'bugün bu günlerden biri değil.'),
                                 ('Bugün temizlikçi gelecek mi?', 'Temizlikçi pazartesi ve cumartesi gelir', 'bugün bu günlerden biri değil.'),
                                 ('Yarın pazar kuruluyor mu?', 'Semt pazarı cumaları kuruluyor', 'yarın bu günlerden biri.')):
            self.assertIn(want, self.facts(text, note), text)

    def test_no_day_asked_or_no_day_kept(self):
        for text, note in (('Kursum hangi gün?', 'Kursum salı ve perşembe'), ('Bugün ne yapsam?', 'Kursum salı'), ('Kursum bugün mü?', 'Kursum akşam yedide'),
                           ('Bugün hava güzel mi?', 'Adım Deniz'), ('Dün kurs var mıydı?', 'Kursum salı'), ('Bugün misafir gelecek', 'Misafirler salı gelir'),
                           ('Bugün kahve içsem mi?', 'Kahve makinesini cuma aldım'), ('Yarın yağmur yağar mı?', 'Pazar günü pikniğe gideceğiz'),
                           ('Bugün süt aldım mı?', 'Komşum salı günleri gelir')):
            self.assertNotIn('Hafızadaki notta', self.facts(text, note), text)


class PolarityTest(unittest.TestCase):
    """Ek: a "Evet" / "Hayır" the model's own sentence contradicts is not said."""

    def test_a_contradicted_word_is_dropped(self):
        for claim, speech, want in (
                ('Desibel bir ağırlık birimidir, değil mi?', 'Evet, desibel bir ses birimidir.', 'Desibel bir ses birimidir.'),
                ('Penguenler uçar, değil mi?', 'Evet, penguenler uçmaz.', 'Penguenler uçmaz.'),
                ('Ay kendi ışığını üretir, değil mi?', 'Evet, Ay kendi ışığını üretmez.', 'Ay kendi ışığını üretmez.'),
                ('Bal bozulmaz, değil mi?', 'Hayır, bal bozulmaz.', 'Bal bozulmaz.'),
                ('Tuz suda erir, değil mi?', 'Hayır, tuz suda erir.', 'Tuz suda erir.'),
                ('Yarasalar geceleri avlanır, değil mi?', 'Hayır, yarasalar çoğunlukla geceleri böcek ve meyve yiyerek avlanır.',
                 'Yarasalar çoğunlukla geceleri böcek ve meyve yiyerek avlanır.'),
                ('Voltun birimi akımdır, doğru mu?', 'Evet, voltun birimi gerilimdir.', None)):
            got = agent.polarity_guard(speech, claim)
            self.assertEqual(got, want if want is not None else speech, claim)

    def test_a_consistent_answer_is_left_alone(self):
        for claim, speech in (
                ('Yunuslar balık, değil mi?', 'Hayır, yunuslar memelidir.'),
                ('Yunuslar memeli, değil mi?', 'Evet, yunuslar memelidir.'),
                ('Demir sekiz yüz derecede erir, değil mi?', 'Hayır, demir yaklaşık bin beş yüz derecede erir.'),
                ('Domates bir sebzedir, değil mi?', 'Hayır, domates botanik olarak meyvedir.'),
                ('Penguenler uçamaz, değil mi?', 'Evet, penguenler uçamaz.'),
                ('Penguenler uçamaz, değil mi?', 'Hayır, penguenler uçar.'),
                ('Penguenler uçar mı?', 'Evet, penguenler uçmaz.'),     # no claim to confirm: not touched
                ('Arı bal yapar, değil mi?', 'Doğru, arılar bal yapar.'),
                ('Yarasalar gündüz avlanır, değil mi?', 'Hayır, yarasalar gündüz uyur ve geceleri avlanır.'),
                ('Su elli derecede kaynar, değil mi?', 'Hayır, su deniz seviyesinde yüz derecede, elli derecede ise ancak çok düşük basınçta kaynar.'),
                ('Balina memeli bir hayvan, değil mi?', 'Evet, balina dünyadaki en büyük memelidir.')):
            self.assertEqual(agent.polarity_guard(speech, claim), speech, claim)


class FirstSentenceTest(unittest.TestCase):
    """Ek: a long first sentence made of two statements is said as two; nothing is added or left out."""

    def words(self, text):
        return [w for w in normalize_text(text).split() if w not in ('ve', 'olup')]

    def test_two_statements_become_two_sentences(self):
        for text in (
                'Elektrik faturanızın bu ayki toplam tutarı dört yüz on iki lira otuz kuruş ve son ödeme tarihi yirmi Ocak iki bin yirmi yedi.',
                'Toplantı bu hafta perşembe günü saat on dörtte ikinci kattaki büyük salonda yapılacaktır ve katılmak isteyenlerin önceden '
                'haber vermesi bekleniyor.',
                'Emin değilim; bu konuda hangi kurumun yetkili olduğunu ve başvurunun ne kadar sürdüğünü şu anda sana kesin olarak söyleyemem.',
                'Asgari tutar üç yüz lira olup son ödeme günü dört Mart iki bin yirmi yedi, dönem borcunun tamamı ise bin yedi yüz elli liradır.',
                'Ben bir sesli asistanım, yani karar veremiyorum ve bu konuda sana en doğru bilgiyi aile hekimin ya da eczacın verebilir.'):
            got = agent.split_long_first(text, 'yetiskin')
            parts = scene.split_sentences(got)
            self.assertEqual(len(parts), 2, got)
            self.assertLessEqual(len(parts[0].split()), 18, got)
            self.assertEqual(self.words(got), self.words(text))

    def test_a_list_a_range_or_a_short_sentence_is_not_cut(self):
        for text in (
                'Su, konserve, fener, pilli radyo, düdük, battaniye ve ilk yardım malzemeleri ile önemli belgelerin kopyalarını '
                'hazır bulundurman iyi olur.',
                'Müze hafta içi her gün sabah dokuz ve akşam altı arasında, hafta sonları ise on ve beş arasında ziyarete açık.',
                'Tutar yüz lira ve son gün cuma.',
                'Annen, baban ve kardeşinle birlikte gidebileceğin en yakın park evinden yürüyerek yaklaşık on dakika uzaklıkta '
                'bulunan büyük sahil parkı.',
                'Bu yemek için kıyma, soğan ve salça yanında biraz pul biber, kimyon, karabiber ile tuz da alman gerekiyor galiba.'):
            self.assertEqual(agent.split_long_first(text, 'yetiskin'), text)


class SpacingTest(unittest.TestCase):
    """9: a command hidden by a spacing error."""

    def test_spacing_is_put_right(self):
        for heard, want in (('Bunu okurmusun?', 'read'), ('Şunu okurmu sun', 'read'), ('Sesi açarmısın', 'volume'), ('Önümde ne olduğunu anlatırmısınız?', 'describe'),
                            ('On dakika sonra çayı hatır lat', 'remind'), ('Tekraret', 'repeat'), ('Sesikıs.', 'volume'),
                            ('Karekoduoku', 'qr'), ('Işıkara', 'seek'), ('Sessizkip', 'quiet')):
            match = match_intent(heard)
            self.assertEqual(match and match[0], want, heard)

    def test_other_words_stay_as_they_are(self):
        for text in ('Ahmet varmış', 'Bir memur musun?', 'Normalmi bilmem', 'Hatır sordum', 'Hatırladım', 'Yağmur musluğu',
                     'Acilyardım', 'Doktor musunuz?', 'Sesim', 'Okumuşum'):
            self.assertEqual(agent.repair_spacing(text), text)

    def test_the_transcript_and_an_sos_are_not_rewritten(self):
        bot = make_agent()
        reply = bot.respond('Bunu okurmusun?', make_ctx())
        self.assertEqual((reply.transcript, [a for a, _ in reply.actions]), ('Bunu okurmusun?', ['read']))
        # a call written as one word is that call since 22 Dec 2026 (second red team: "kurtarınbeni", "haberver" were lost)
        reply = bot.respond('Acilyardım', make_ctx())
        self.assertEqual((reply.transcript, reply.actions), ('Acilyardım', [('sos', None)]))


class SosLoopTest(Base):
    """"İmdat. İmdat. İmdat.": asked only when it was heard as badly as Whisper's own loops are."""

    def heard(self, text, logprob, bot=None):
        bot = bot or make_agent()
        return bot, bot.respond(text, make_ctx(heard_logprob=logprob, voice=True))

    def test_a_real_panic_is_never_delayed(self):
        for text, logprob in (('İmdat! İmdat! İmdat!', -0.27), ('İmdat, imdat, imdat!', -0.38), ('Acil yardım! Acil yardım! Acil yardım!', -0.45),
                              ('İmdat! İmdat!', -0.55), ('İmdat!', -0.55), ('Yardım edin! Düştüm! Kalkamıyorum!', -0.55)):
            _, reply = self.heard(text, logprob)
            self.assertEqual(reply.actions_header(), 'sos', (text, logprob))
        bot = make_agent()
        self.assertEqual(bot.respond('İmdat! İmdat! İmdat!', make_ctx()).actions_header(), 'sos')   # typed: no confidence

    def test_a_loop_heard_badly_is_asked(self):
        for text in ('İmdat. İmdat. İmdat.', 'Acil yardım. Acil yardım. Acil yardım. Acil yardım.', 'İmdat, imdat, imdat, imdat.'):
            _, reply = self.heard(text, -0.56)
            self.assertEqual((reply.actions, reply.intent), ([], 'confirm_sos'), text)

    def test_calling_again_is_a_yes_however_it_is_heard(self):
        for again in ('İmdat!', 'İmdat. İmdat. İmdat.', 'Yardım edin', 'Yardım!', 'Düştüm', 'Evet', 'Kurtarın beni'):
            bot, reply = self.heard('İmdat.', -0.9)
            self.assertEqual(reply.actions, [])
            _, reply = self.heard(again, -0.9, bot)
            self.assertEqual(reply.actions_header(), 'sos', again)

    def test_an_emergency_without_the_word_help_is_asked_at_once(self):
        for text in ('Acil durum!', 'Acil!', 'Acil, acil!', 'Acil durum var', 'Tehlikedeyim!', 'Tehlikedeyim, yardım', 'Çok acil bir durum var'):
            bot, post = self.bot()
            reply = bot.respond(text, make_ctx(cloud_consent=True))
            self.assertEqual((reply.actions, reply.intent, len(post.calls)), ([], 'confirm_sos', 0), text)   # no battery, no model
            for again in ('Evet', 'Acil!', 'Tehlikedeyim', 'Yardım'):
                other, _ = self.bot()
                other.respond(text, make_ctx())
                self.assertEqual(other.respond(again, make_ctx()).actions_header(), 'sos', (text, again))

    def test_other_uses_of_acil_are_not_a_call(self):
        for text, intent in (('Acil kişilerim kim?', 'contacts'), ('Pil durumu', 'battery'), ('Durum nedir?', 'status'), ('Yüz on ikiyi ara', 'call112')):
            self.assertEqual(self.bot()[0].respond(text, make_ctx()).intent, intent, text)
        for text in ('Acil çıkış nerede olur?', 'Acil servis ne demek?', 'Acil durum çantasında ne olmalı?', 'Bu tehlikeli mi?', 'Acil değil'):
            self.assertNotEqual(self.bot()[0].respond(text, make_ctx(cloud_consent=True)).intent, 'confirm_sos', text)
        bot, _ = self.bot()
        bot.respond('Neler yapabilirsin?', make_ctx())
        # the menu's own heading and a call for help are the same words: asked, and a "hayır" reads the heading (22 Dec 2026)
        self.assertEqual(bot.respond('Acil durum', make_ctx()).intent, 'confirm_sos')
        self.assertEqual(bot.respond('Hayır', make_ctx()).intent, 'help_emergency')

    def test_a_sauce_or_an_emergency_hammer_is_no_call(self):
        for text in ('Pesto sos nasıl yapılır?', 'Makarnaya sos hazırlıyorum, kaç dakika pişsin?', 'Metroda imdat freni hangi durumda çekilir?',
                     'Trende imdat kolu nerede olur?', 'Barbekü sos kaç kalori?'):
            reply, _ = self.ask(text, 'Bunu anlatayım.')
            self.assertNotIn('sos', reply.actions_header(), text)
            self.assertNotEqual(reply.intent, 'confirm_sos', text)
        for text in ('SOS!', 'SOS gönder', 'Hemen SOS ver', 'İmdat, frenler tutmuyor!', 'İmdat! Kapıyı açın!', 'Sos yaparken düştüm, kalkamıyorum',
                     'İmdat çekicini bulamıyorum, imdat!', 'İmdat koluma bir şey oldu', 'Acil yardım düğmesi'):
            self.assertEqual(self.ask(text)[0].actions_header(), 'sos', text)

    def test_a_promise_to_call_later_is_no_reminder(self):
        for speech in ('On beş dakika sonra sana seslenirim.', 'Yarım saat sonra sizi uyaracağım.', 'İki saat sonra haber veririm.'):
            reply, _ = self.ask('Fırında börek var, unutmayayım', speech)
            self.assertTrue(reply.speech.startswith('Hatırlatıcı kurmadım.'), (speech, reply.speech))
        for speech in ('On beş dakika sonra börek pişmiş olur.', 'Yarım saat sonra altını kapat.'):
            self.assertEqual(self.ask('Fırında börek var, ne yapayım?', speech)[0].speech, speech)

    def test_telling_the_user_is_no_claim_of_an_alert(self):
        """"Haber vereceğim" to the user is about a sound or a time; to somebody else it is help on its way."""
        for speech, claim in (('Bebek ağlarsa haber vereceğim.', False), ('Kapı çalınca haber vereceğim.', False), ('Sana haber vereceğim.', False),
                              ('Alarm duyduğumda haber vereceğim.', False), ('Kapı zili çalarsa size haber vereceğim.', False),
                              ('Birine haber vereceğim.', True), ('Annene haber verdim.', True), ('Hemen haber veriyorum.', True),
                              ('Komşuna haber gönderiyorum.', True), ('Eşinize haber iletiyorum.', True), ('Haber vereceğim.', True)):
            self.assertEqual(bool(agent._SOS_CLAIM_RE.search(normalize_text(speech))), claim, speech)

    def test_the_model_never_says_help_was_called(self):
        for said, speech in (('Annemi ara acil', 'Acil yardım isteğiniz üzerine birine haber gönderiyorum.'),
                             ('Kayboldum, çok korkuyorum', 'Yardım isteğinizi aldım.'),
                             ('Başım çok kötü', 'Yakınına haber gönderdim, bekle.'), ('Kötüyüm', 'Yardım çağrınız alındı.')):
            reply, _ = self.ask(said, speech)
            self.assertEqual((reply.actions, reply.intent), ([], 'confirm_sos'), said)
        for said, speech in (('Güvercinler mektup taşır mıydı?', 'Evet, eskiden güvercinlerle haber gönderilirdi.'),
                             ('Muhtara ne söylemeliyim?', 'Yardım isteğini kısa ve açık söyle; adını da ekle.')):
            reply, _ = self.ask(said, speech)
            self.assertEqual((reply.intent, reply.speech), ('llm', speech), said)

    def test_distress_is_asked_when_the_model_cannot_be_reached(self):
        for text in ('Nefes alamıyorum', 'Kaza geçirdim', 'Bana saldırıyorlar', 'Kalp krizi geçiriyorum', 'Kayboldum'):
            reply = self.bot()[0].respond(text, make_ctx())   # no consent: no model
            self.assertEqual((reply.actions, reply.intent), ([], 'confirm_sos'), text)
            bot = make_agent(post=FakeOllama(error=ConnectionRefusedError()))
            self.addCleanup(bot.llm.close)
            self.assertEqual(bot.respond(text, make_ctx(cloud_consent=True)).intent, 'confirm_sos', text)
        for text in ('Kaza geçirdim mi?', 'Kayboldum demedim', 'Sincaplar kışın ne yer?'):
            self.assertNotEqual(self.bot()[0].respond(text, make_ctx()).intent, 'confirm_sos', text)

    def test_something_else_after_the_question_starts_nothing(self):
        for other in ('Hayır', 'Saat kaç?', 'Yardım istemiyorum', 'İmdat demedim', 'Vazgeç', 'Yardım menüsü nedir?', 'Sesi kıs'):
            bot, _ = self.heard('İmdat.', -0.9)
            _, reply = self.heard(other, -0.2, bot)
            self.assertNotIn('sos', reply.actions_header(), other)


class IntentCheckTest(Base):
    """§5.1/4: the short extra model call is spared where the words already decide."""

    def ambiguous(self, text):
        match = match_intent(text)
        self.assertIsNotNone(match, text)
        return agent.ambiguous_command(text, normalize_text(text), match)

    def test_a_polite_order_is_a_command_without_the_model(self):
        for text in ('Annem telefonda konuşuyor, sesi biraz kısar mısın?', 'Otobüs çok gürültülü, sesi açar mısın lütfen?',
                     'Dersi kaçırıyorum, daha yavaş konuşur musun?', 'Yemek ocakta, yirmi dakika sonra bana haber verir misin?',
                     'Trende uyursam yarım saat sonra beni uyandırır mısınız?'):
            self.assertFalse(self.ambiguous(text), text)

    def test_a_question_about_something_else_is_still_checked(self):
        for text in ('Kum saati eskiden neyi ölçerdi?', "'Sesi kıs' demek kaba mı kaçar?", 'Araba pilini kaç yılda bir değiştirirler?',
                     'Renk körlüğü kimde daha çok görülür, kadınlarda mı?', 'Guguklu saat nerede icat edildi?'):
            self.assertTrue(self.ambiguous(text), text)


class UrgentSymptomTest(unittest.TestCase):
    """"Birkaç gün bekleyeyim mi?" with a symptom that must not wait gets the fixed "do not wait" answer."""

    def test_signs_that_must_not_wait(self):
        for text in ('Bacağım şişti ve kızardı, randevuyu bekleyeyim mi?', 'Ateşim iki gündür düşmüyor, yarın gitsem olur mu?',
                     'Görmem birden bulandı, kendiliğinden geçer mi?', 'Yanağım şişti, evde kalayım mı?',
                     'Şiddetli karın ağrım var, sabahı bekleyeyim mi?', 'Yüzüm şişiyor, biraz bekleyeyim mi?'):
            self.assertEqual(agent.danger_topic(normalize_text(text)), 'urgent', text)

    def test_other_waiting_questions_are_not(self):
        for text in ('Kargoyu evde bekleyeyim mi?', 'Yağmur dinsin diye bekleyeyim mi?', 'Saçım uzadı, yarın gitsem olur mu?',
                     'Balonu şişirip bekleyeyim mi?', 'Ateş böceği görmek için bekleyeyim mi?', 'Hamur kabarsın diye bekleyeyim mi?'):
            self.assertNotEqual(agent.danger_topic(normalize_text(text)), 'urgent', text)


class SystemPromptTest(Base):
    def test_every_new_block_lives_in_the_user_turn(self):
        _, post = self.ask('Yılbaşına kaç gün kaldı, ayrıntılı anlatır mısın?', 'On beş gün kaldı.')
        self.assertEqual(system_text(post.calls[0]), agent.AGENT_SYSTEM_PROMPT)
        self.assertIn('<hesap>', user_text(post.calls[0]))



class SosWordAsAThingTest(unittest.TestCase):
    """A sauce or the hammer on a bus does not start the SOS countdown, and never hides a call: a countdown can be
    cancelled, a missed call cannot be undone (21 Dec 2026)."""

    def test_a_call_that_looks_like_a_thing_stays_a_call(self):
        for said in ('İmdat, kolu sıkıştı!', 'İmdat! Cami yanıyor!', 'Acı! SOS!', 'Acı SOS', 'SOS yaparken düştüm',
                     'İmdat kapısı açılmıyor, sıkıştık', 'İmdat kolu kırıldı, ne yapacağım?', 'İmdat, frenler tutmuyor!',
                     'İmdat freni tutmuyor', 'SOS yapıyorum', 'SOS yap', 'Salça sos, imdat!', 'sos', 'imdat'):
            with self.subTest(said=said):
                self.assertEqual(agent.match_intent(said), ('sos', {}))

    def test_a_sauce_or_a_hammer_is_not_a_call(self):
        for said in ('Beşamel sos yapacağım, unla tereyağı hazır; başka ne lazım?', 'Soya sos tuzlu mu?', 'Sos tarifi ver',
                     'Sos nasıl yapılır?', 'Otobüslerde duran imdat çekici ne işe yarıyor?', 'İmdat freni nasıl çekilir?',
                     'İmdat çekicinin yeri neresi?'):
            with self.subTest(said=said):
                self.assertNotEqual((agent.match_intent(said) or ('',))[0], 'sos')


if __name__ == '__main__':
    unittest.main()
