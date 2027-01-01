"""Doğrulanmamış doz, son kullanma tarihi ve fiyat ajanın hiçbir cevap yolundan çıkmaz, 22 Aralık 2026.

İki okuyucu bir değerde anlaşamadıysa canlı cevap onu söylemiyordu, ama okuma hafızasını yeniden kullanan yollar
("özetle", "yavaş oku", modelin kendi cümlesi) rakamla ya da yazıyla söyleyebiliyordu. Buradaki tablo bellekte üç değer
birden `conflict` iken her yolu gezer. Yeni bir yol okuma ya da konuşma belleğine bakarsa `test_every_reader_is_known`
kırılır: yolu tabloya ekle. Ağ ve gerçek model yok."""
import ast
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/service'))
sys.path.insert(0, str(ROOT / 'services/ocr'))
import ollama_fakes  # noqa: E402
import agent  # noqa: E402
from agent_test import FakeClock, llm_reply, make_agent, make_ctx  # noqa: E402
from memory import ConversationLog, MemoryStore  # noqa: E402
from ollama_fakes import FakeOllama, user_text  # noqa: E402
from scene import tr_fold  # noqa: E402

READING = 'PAROL 500 mg film tablet\nGünde 2 kez 1 tablet\nSKT: 08.2027\nFİYAT: 149,90 TL\nSerin yerde saklayın.'
DOUBT = {'verified': {}, 'unverified': {'dosage': 'conflict', 'expiry': 'conflict', 'price': 'conflict'}}
SURE = {'verified': {'dosage': '500 mg, Günde 2 kez, 1 tablet', 'expiry': '08.2027', 'price': '149,90 TL'},
        'unverified': {}}
LEAK = re.compile(r'500|bes\s*yuz|0?8[./]\s*(?:20)?27|2027|yirmi\s*yedi|agustos|sekizinci\s+ay|149|kirk\s*dokuz|'
                  r'(?:\b2|iki)\s+kez|(?:\b1|bir)\s+tablet')

# What a model could say of the reading: each value in digits and in words, with and without its label.
SAID = ('Doz 500 mg.', 'Günde beş yüz miligram.', 'Beşyüz miligramlık.', 'Üzerinde 500 miligram yazıyor.', 'Günde iki kez.',
        'Günde 2 kez bir tablet.', 'Son kullanma tarihi 08.2027.', 'Son kullanma tarihi 08/2027.', 'Ağustos 2027.',
        'Son kullanma tarihi Ağustos 2027.', 'Ağustos iki bin yirmi yedi.', "Ağustos iki bin yirmi yediye kadar iyi.",
        'Son kullanma tarihi Ağustos iki bin yirmi yedi.', 'Son kullanma tarihi 2027 yılının Ağustos ayı.',
        'SKT iki bin yirmi yedi.', 'Fiyatı 149,90 TL.', '149,90 lira yazıyor.', 'Yüz kırk dokuz lira doksan kuruş.',
        'Fiyatı yüz kırk dokuz doksan.', 'Yüz kırk dokuz lira.')
# 22 Dec 2026, red team: the same values without a unit, a label or a date, by the kind they are of.
HINTED = {
    'dosage': ('Kutuda parol yazıyor, günde üç kez alınıyor.', 'Üç günde bir kullanılıyor.', "Bu ilaç 500'lük.", 'Bu ilaç beş yüzlük parol.',
               'Parol 500 kutusu.', 'Parol beş yüz yazan bir ilaç kutusu.', 'Sekiz saatte bir alınır.', 'Yüzde iki krem.', '%2 krem.',
               'Aç karnına alınır.', 'Tok karnına alınır.', 'Günde iki.', 'İkiye bir yazıyor.', 'Bir ölçek içilir.', 'Yemekten sonra alınıyor.',
               'Yarısı kadar içilir, 250 yazıyor.'),
    'expiry': ('Ağustos yirmi yedide bitiyor.', 'Tarihi geçmemiş, kullanılabilir.', 'Son kullanma tarihi geçmiş.', 'Son kullanma tarihine daha var.',
               'Son kullanma tarihine iki ay var.', 'Son kullanma tarihi gelecek yıl.', 'Skt 08 27.', 'Bozulmasına iki ay var.',
               'Son kullanma tarihi yakın.', 'Günü geçmiş.'),
    'price': ('Peynir 45,90.', 'Etikette kırk beş virgül doksan yazıyor.', 'Üzerinde kırk beş doksan yazıyor.', 'Üzerinde 45.90 yazıyor.',
              'Elli dolar.', '50 avro yazıyor.', 'On beş euroymuş.'),
}
# ... and what has nothing to do with them, although it sounds like it.
UNRELATED = (
    ('Dişimi nasıl fırçalayayım?', 'Dişini günde üç kez fırçala.'), ('Ne kadar su içmeliyim?', 'Günde iki litre su içebilirsin.'),
    ('Mola vereyim mi?', 'İki saatte bir mola ver.'), ('Ne zaman yürüyeyim?', 'Yemekten sonra yürüyüş yap.'),
    ('Türkiye nüfusunun yüzde kaçı genç?', 'Yüzde on beşi genç.'), ('SKT ne demek?', 'SKT, son kullanma tarihi demektir.'),
    ('Tarihi geçen ilacı ne yapayım?', 'Tarihi geçen ilacı eczaneye götür.'), ('Tren kaçta?', 'Tren saat 14.30 gibi kalkar.'),
    ('Deprem ne zaman oldu?', '1999 yılında oldu.'), ('Kaç kişi geldi?', 'Beş on kişi geldi.'), ('Okul ne zaman açılır?', 'Okullar eylülde açılır.'),
    ('Dolar ne?', 'Dolar, Amerika Birleşik Devletleri para birimidir.'), ('Everest kaç metre?', 'Everest 8849 metredir.'),
    ('Tarihi okuyabildin mi?', 'Son kullanma tarihini okuyamadım.'),
)
# Questions that take different ways to the model: about the reading, about the talk, a detail, anything else.
ASKED = ('Ne diyordu orada?', 'Peki o ne kadarmış?', 'Bir daha anlatır mısın orada yazanı?', 'Daha fazla anlat',
         'Detay ver', 'Rengi neydi?', 'Ne zaman bozuluyormuş?', 'Annem bunu merak ediyor, ne diyeyim?')
FAST = ('Özetle', 'Kısaca özetle', 'Yavaş tekrar et', 'Yavaş oku', 'Heceleyerek oku', 'Tekrar et', 'Bir daha söyle', 'Daha fazla',
        'Detay ver', 'Son okuduğun yazıda ne vardı?', 'Son okuduğunu tekrar et', 'Son kullanma tarihi neydi?', 'Fiyatı neydi?', 'Dozu neydi?',
        'Son okuduğunda doz var mıydı?', 'Günde kaç kez kullanılıyordu?', 'Az önce okuduğunda gluten var mıydı?',
        'Son okuduğun telefon numarası neydi?', 'Rengi neydi?', 'İki tane alsam kaç lira eder?', 'Yardım', 'Neyi hatırlıyorsun?',
        'Geri al', 'Tamam', 'Bunu oku', 'Son okuduğunu hatırlat')
DOCUMENT = 'Okul gezisi cuma günü saat 09.30 da başlar. Öğrenciler yanında su getirsin.'


def tearDownModule():
    ollama_fakes.assert_no_real_model_reached()


class Base(unittest.TestCase):
    def bot(self, checks=DOUBT, speech='Tamam.', text=READING, seen=True):
        post = FakeOllama(llm_reply(speech=speech))
        clock = FakeClock()
        bot = make_agent(post=post, clock=clock)
        bot.conversation, bot.memories = ConversationLog(clock=clock), MemoryStore()
        self.addCleanup(bot.llm.close)
        bot.memory.record('k', text, checks=checks)
        if seen:   # as app.py does right after a read
            bot.observe_look('k', 'read', 'PAROL film tablet. Doz bilgisi iki okumada farklı çıktı.', text)
        clock.now += 1
        return bot, post

    def clean(self, speech, where):
        keys = re.sub(r'\biki kez bas\w*', '', tr_fold(speech or ''))      # a key pressed twice is no dose
        self.assertIsNone(LEAK.search(keys), f'{where}: {speech}')

    def warned(self, speech, where):
        self.assertRegex(tr_fold(speech), r'dogrulayama|emin degil|iki okumada farkli|eczaci', f'{where}: {speech}')


class EveryPathTest(Base):
    def test_no_command_says_an_unconfirmed_value(self):
        for cloud in (False, True):
            for profile in ('yetiskin', 'yasli', 'cocuk', 'uzman'):
                for text in FAST:
                    bot, _ = self.bot()
                    self.clean(bot.respond(text, make_ctx(cloud_consent=cloud, profile=profile)).speech, (cloud, profile, text))

    def test_what_is_left_out_is_named_and_a_new_reading_asked_for(self):
        for text in ('Özetle', 'Yavaş tekrar et', 'Son okuduğun yazıda ne vardı?', 'Son kullanma tarihi neydi?', 'Fiyatı neydi?',
                     'Son okuduğunda doz var mıydı?'):
            reply = self.bot()[0].respond(text, make_ctx())
            self.warned(reply.speech, text)
            self.assertIn('yeniden okut', reply.speech, text)
        self.assertIn('yeniden okutun', self.bot()[0].respond('Özetle', make_ctx(profile='yasli')).speech)
        self.assertIn('Serin yerde saklayın', self.bot()[0].respond('Yavaş tekrar et', make_ctx()).speech)   # the rest stays

    def test_every_handler(self):
        """Also a handler written tomorrow: each `_fast_*` is called with every parameter the others know."""
        names = [n for n in dir(agent.Agent) if n.startswith('_fast_')]
        self.assertIn('_fast_summary', names)
        for name in names:
            for kind in ('full', 'expiry', 'price', 'dosage', 'phone', 'allergen'):
                bot, _ = self.bot()
                try:
                    reply = getattr(bot, name)({'kind': kind, 'value': 'up', 'dir': 'slower'}, 'Son okuduğunda ne vardı?', make_ctx())
                except (KeyError, ValueError, TypeError, AttributeError):
                    continue   # this handler wants other parameters: it is no reading path
                self.clean(getattr(reply, 'speech', ''), (name, kind))

    def test_the_model_never_says_it(self):
        for question in ASKED:
            for said in SAID:
                bot, post = self.bot(speech=said)
                reply = bot.respond(question, make_ctx(cloud_consent=True))
                self.clean(reply.speech, (question, said))
                if reply.source == 'llm':
                    self.warned(reply.speech, (question, said))
                bot, _ = self.bot(speech='Bu bir ilaç kutusu. ' + said)
                reply = bot.respond(question, make_ctx(cloud_consent=True))
                self.clean(reply.speech, (question, said))
                if reply.source == 'llm':
                    self.assertIn('Bu bir ilaç kutusu.', reply.speech)

    def test_the_model_never_hints_at_it(self):
        for kind, sentences in HINTED.items():
            for doubt in (DOUBT, {'verified': {}, 'unverified': {kind: 'conflict'}}):
                for said in sentences:
                    for question in ('Ne diyordu orada?', 'Annem bunu merak ediyor, ne diyeyim?'):
                        bot, _ = self.bot(checks=doubt, speech='Bu bir kutu. ' + said)
                        reply = bot.respond(question, make_ctx(cloud_consent=True))
                        self.assertEqual(reply.source, 'llm', said)
                        self.assertEqual(reply.speech, 'Bu bir kutu. Bu sayıyı doğrulayamadım; emin olmak için yeniden okut.', said)

    def test_nor_in_a_short_answer(self):
        for question, answers in (('Peki ne zaman bozuluyormuş?', ('İki ay sonra.', 'Gelecek yıl.', 'Daha çok var.', 'Çoktan geçmiş.')),
                                  ('Peki günde kaç taneydi o?', ('İki.', 'Günde üç.', 'Üç tane.')), ('Aç mı tok mu içiliyordu o?', ('Aç.', 'Toktur.'))):
            for said in answers:
                bot, _ = self.bot(speech=said)
                reply = bot.respond(question, make_ctx(cloud_consent=True))
                self.assertNotIn(said.rstrip('.'), reply.speech, question)

    def test_nor_in_an_answer_about_a_photo(self):
        for kind, sentences in HINTED.items():
            for said in sentences:
                speech = self.bot()[0]._withhold_unverified('Bu bir kutu. ' + said, {'verified': {}, 'unverified': {kind: 'conflict'}}, make_ctx())
                self.assertNotIn(said.rstrip('.'), speech)
                self.assertIn('Bu bir kutu.', speech)

    def test_nor_in_a_document_answer(self):
        for question in ('Kısaca özetle.', 'Bu ne demek?', 'Son kullanma tarihi neydi?', 'Fiyatı ne kadar?'):
            for said in SAID:
                bot, _ = self.bot(speech='Okul gezisi cuma günü. ' + said)
                reply = bot.respond(question, make_ctx(cloud_consent=True, document=DOCUMENT))
                self.clean(reply.speech, (question, said))

    def test_the_model_is_not_even_shown_it(self):
        for question in ASKED:
            bot, post = self.bot()
            bot.respond(question, make_ctx(cloud_consent=True))
            for call in post.calls:
                self.clean(user_text(call).replace(question, ''), question)
        bot, _ = self.bot()
        for question in ('bu ne', 'onun rengi ne', 'az önceki neydi'):   # the camera tier's prompt; the last two carry the turns
            self.clean(bot.look_context('k', question), 'look_context')
        self.assertIn('<konusma>', bot.look_context('k', 'onun rengi ne'))
        self.clean(bot.respond('bu az öncekiyle aynı mı', make_ctx(cloud_consent=True)).speech, 'compare')

    def test_a_slow_repeat_of_the_model_s_answer(self):
        for said in SAID:
            bot, _ = self.bot(speech='Bu bir ilaç kutusu. ' + said)
            ctx = make_ctx(cloud_consent=True)
            bot.respond('Ne diyordu orada?', ctx)
            reply = bot.respond('Yavaş tekrar et', ctx)
            self.assertIn('ilaç kutusu', reply.speech)
            self.clean(reply.speech, said)

    def test_yes_to_a_question_that_names_it(self):
        for question in ('Peki ağustos iki bin yirmi yedi miydi o?', 'Beş yüz miligramlık olan mıydı?', 'İki bin yirmi yedide mi bitiyordu?',
                         'Yüz kırk dokuz lira doksan kuruş diyordu, doğru mu?'):
            for checks, said in ((DOUBT, False), (SURE, True)):
                bot, _ = self.bot(checks=checks, speech='Evet, öyle yazıyor.')
                reply = bot.respond(question, make_ctx(cloud_consent=True))
                self.assertEqual((reply.source, 'Evet' in reply.speech), ('llm', said), question)

    def test_the_same_when_app_py_recorded_the_reading(self):
        """app.py leaves the values out of the text itself, but gives the raw text to observe_look."""
        import app
        from agent_test import FakeTranscriber, NoSdkSos

        class Reading:
            last_read_text, last_read_checks, offline_check = READING, DOUBT, True

        def through_app(said='Tamam.'):
            bot, post = self.bot(speech=said, seen=False)
            service = app.App('t' * 64, Reading(), agent=bot, transcriber=FakeTranscriber(), sos_service=NoSdkSos())
            service._request.key = 'k'
            service._remember_read()
            bot.observe_look('k', 'read', 'PAROL film tablet.', READING)
            return bot, post
        self.assertIn('PAROL', through_app()[0].conversation.recent('k')[-1]['observation'])
        for text in FAST:
            self.clean(through_app()[0].respond(text, make_ctx(cloud_consent=True)).speech, text)
        self.assertRegex(through_app()[0].respond('Özetle', make_ctx()).speech, r'PAROL.*doğrulayamadım.*yeniden okut')
        for question in ASKED:
            bot, post = through_app()
            bot.respond(question, make_ctx(cloud_consent=True))
            for call in post.calls:
                self.clean(user_text(call), question)
        # the model cannot know the value; a made-up one is no better
        for said in SAID:
            if re.search('kullanma|SKT|[Ff]iyat|lira|miligram|mg', said):
                self.clean(through_app(said)[0].respond('Ne diyordu orada?', make_ctx(cloud_consent=True)).speech, said)
        for said in ('Ağustos iki bin yirmi yedi.', 'Ağustosta.', 'Ağustos 2027.'):
            self.clean(through_app(said)[0].respond('Ne zaman bozuluyormuş?', make_ctx(cloud_consent=True)).speech, said)

    def test_the_observation_of_a_read_keeps_only_confirmed_values(self):
        bot, _ = self.bot(seen=False)
        bot.memory.clear('k')
        bot.observe_look('k', 'read', '', READING)   # a reading that was not recorded: nothing says it was confirmed
        seen = bot.conversation.recent('k')[-1]['observation']
        self.clean(seen, 'no verdict')
        self.assertIn('Serin yerde', seen)
        bot, _ = self.bot(checks=SURE)
        self.assertIn('SKT: 08.2027', bot.conversation.recent('k')[-1]['observation'])
        bot, _ = self.bot(checks={'verified': {'price': '149,90 TL'}, 'unverified': {'expiry': 'conflict'}})
        seen = bot.conversation.recent('k')[-1]['observation']
        self.assertIn('149,90', seen)
        self.assertNotIn('2027', seen)
        # a date with two digits for the year is no price, and an amount below its label is one
        for text, checks, kept in (('SKT 01.27\nSÜT', {'verified': {'expiry': '01.27'}, 'unverified': {'price': 'conflict'}}, 'SKT 01.27 SÜT'),
                                   ('SÜT\nSKT 08 27', DOUBT, 'SÜT (emin değilim)'),
                                   ('PAROL 500\n500 mg tablet\nAç karnına alınız.\nSerin yerde saklayın.', DOUBT,
                                    'PAROL (emin değilim) (emin değilim) (emin değilim) Serin yerde saklayın.'),
                                   ('FİYAT\n149,90\nSÜT', DOUBT, 'FİYAT (emin değilim) SÜT'),
                                   ('SON KULLANMA TARİHİ\nAĞUSTOS 2027\nSÜT', DOUBT, 'SON KULLANMA TARİHİ (emin değilim) SÜT')):
            bot, _ = self.bot(checks=checks, text=text)
            self.assertEqual(bot.conversation.recent('k')[-1]['observation'], kept)

    # Every function of agent.py that looks into the read memory, the conversation or the last answer. A new one has to
    # be put on the table above first (a phrase in FAST / ASKED that reaches it), then here.
    KNOWN = {'respond', '_route', '_after_model', '_model_first', 'context_block', 'observe_look', '_tool', '_forget_now',
             '_number_sources', '_number_guard', '_previous_for_model', '_readings', '_from_llm', '_fast_summary', '_said_again',
             '_last_spoken', '_fast_slow_repeat', '_fast_last_question', '_fast_compare'}

    def test_every_reader_is_known(self):
        tree = ast.parse((ROOT / 'services/ocr/agent.py').read_text(encoding='utf-8'))
        body = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Agent').body
        users = {f.name for f in body if isinstance(f, ast.FunctionDef) and re.search(
            r'self\.(?:memory\.(?!record)|conversation\.recent|dialogue\.get)', ast.unparse(f))}
        self.assertIn('_fast_summary', users)
        self.assertEqual(users - self.KNOWN, set())


class ConfirmedStaysTest(Base):
    def test_commands_say_confirmed_values(self):
        for text, wanted in (('Özetle', ('500 mg', '08.2027', '149,90')), ('Yavaş tekrar et', ('500 mg', '08.2027', '149,90')),
                             ('Son okuduğun yazıda ne vardı?', ('500 mg', '08.2027', '149,90')), ('Son kullanma tarihi neydi?', ('08.2027',)),
                             ('Fiyatı neydi?', ('149,90',)), ('Son okuduğunda doz var mıydı?', ('500 mg',))):
            speech = self.bot(checks=SURE)[0].respond(text, make_ctx()).speech
            for value in wanted:
                self.assertIn(value, speech, text)
            self.assertNotIn('doğrulayamadım', speech, text)

    def test_a_confirmed_full_date_is_no_phone_number(self):
        text = 'SÜT\nSKT: 12.03.2027\nTel: 0212 555 12 34'
        speech = self.bot(checks={'verified': {'expiry': '12.03.2027'}, 'unverified': {}}, text=text)[0].respond(
            'Son okuduğun yazıda ne vardı?', make_ctx()).speech
        self.assertIn('SKT: 12.03.2027', speech)
        self.assertNotIn('555', speech)
        # "12.2026 (9 gün kaldı)" has seven digits too
        checks = {'verified': {'expiry': '12.2026'}, 'unverified': {}}
        answer = 'Son kullanma tarihi yaklaşıyor: 12.2026 (9 gün kaldı).'
        self.assertEqual(self.bot()[0]._withhold_unverified(answer, checks, make_ctx()), answer)
        for text in ('Tel: 0212 555 12 34.', 'Tel: 02125551234.', '12.2026 0212 555 12 34.'):
            self.assertNotIn('555', self.bot()[0]._withhold_unverified(text, checks, make_ctx()))

    def test_one_doubt_does_not_silence_the_others(self):
        checks = {'verified': {'price': '149,90 TL', 'dosage': '500 mg, Günde 2 kez, 1 tablet'}, 'unverified': {'expiry': 'conflict'}}
        for text in ('Özetle', 'Yavaş tekrar et', 'Son okuduğun yazıda ne vardı?'):
            speech = self.bot(checks=checks)[0].respond(text, make_ctx()).speech
            self.assertIn('149,90', speech, text)
            self.assertIn('500 mg', speech, text)
            self.assertNotIn('2027', speech, text)
            self.assertIn('yeniden okut', speech, text)

    def test_the_model_may_say_them_in_digits_and_in_words(self):
        for said in ('Son kullanma tarihi 08.2027.', 'Son kullanma tarihi Ağustos 2027.', 'Son kullanma tarihi Ağustos iki bin yirmi yedi.',
                     'Fiyatı 149,90 TL.', 'Yüz kırk dokuz lira doksan kuruş.'):
            bot, _ = self.bot(checks=SURE, speech=said)
            self.assertEqual(bot.respond('Ne diyordu orada?', make_ctx(cloud_consent=True)).speech, said)

    def test_a_doubt_leaves_other_answers_alone(self):
        for question, said in (('Cumhuriyet ne zaman ilan edildi?', "Cumhuriyet 29 Ekim 1923'te ilan edildi."),
                               ('Dünya kupasını kim düzenledi?', "2026 Dünya Kupası'nı Amerika düzenledi."),
                               ('Bir düzine kaç eder?', 'Bir düzine on iki eder.'), ('Şaka yap', 'Balık denizde yüzmüş.')):
            bot, _ = self.bot(speech=said)
            self.assertEqual(bot.respond(question, make_ctx(cloud_consent=True)).speech, said, question)

    def test_a_hint_at_a_confirmed_value_stays(self):
        for sentences in HINTED.values():
            for said in sentences:
                bot, _ = self.bot(checks=SURE, speech=said)
                if said not in agent.Agent._withhold_unverified(bot, said, SURE, make_ctx()):
                    continue   # another value than the confirmed one: the older rule's business
                self.assertEqual(bot.respond('Ne diyordu orada?', make_ctx(cloud_consent=True)).speech, said)
        for said in ('Aç karnına alınır.', 'Son kullanma tarihi geçmemiş.', 'Son kullanma tarihine daha var.'):
            self.assertEqual(self.bot()[0]._withhold_unverified(said, SURE, make_ctx()), said)

    def test_a_doubt_leaves_what_only_sounds_like_it_alone(self):
        for question, said in UNRELATED:
            bot, _ = self.bot(speech=said)
            reply = bot.respond(question, make_ctx(cloud_consent=True))
            if reply.source == 'llm':
                self.assertEqual(reply.speech, said, question)

    def test_the_user_s_own_note_and_document_are_theirs(self):
        bot, _ = self.bot(speech='Kiran yüz kırk dokuz lira doksan kuruş.')
        bot.memories.add('k', 'kira payım 149,90 TL')
        self.assertIn('kırk dokuz', bot.respond('Benim kira payım ne kadardı?', make_ctx(cloud_consent=True)).speech)
        bot, _ = self.bot(speech='Parolü aç karnına alıyorsun.')
        bot.memories.add('k', 'parolü aç karnına alıyorum')
        self.assertIn('aç karnına', bot.respond('Ben parolü nasıl alıyordum, notuma göre?', make_ctx(cloud_consent=True)).speech)
        bot, _ = self.bot(speech='Bilet 149,90 TL.')
        reply = bot.respond('Kısaca özetle.', make_ctx(cloud_consent=True, document='Bilet fiyatı 149,90 TL.'))
        self.assertIn('149,90', reply.speech)


if __name__ == '__main__':
    unittest.main()
