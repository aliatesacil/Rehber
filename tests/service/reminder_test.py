"""Spoken reminders and timers (docs/architecture/TELEFONSUZ_AJAN.md §4.8): Turkish time phrases,
the words kept for the moment it goes off, the RAM store, the `remind` action, the agent
conversation ("ne zaman?", "ertele", list, delete) and the wristband's due request. No network."""
import datetime
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/service'))
sys.path.insert(0, str(ROOT / 'services/ocr'))
import agent  # noqa: E402
import reminders  # noqa: E402
from agent import match_intent, normalize_action, parse_device_state, render_actions  # noqa: E402
from agent_test import FakeClock, HttpBase, llm_reply, make_agent, make_ctx  # noqa: E402
from ollama_fakes import FakeOllama  # noqa: E402
from reminders import (  # noqa: E402
    ReminderStore,
    clock_speech,
    duration_speech,
    label_of,
    parse_when,
    reminder_speech,
)

NOW = datetime.datetime(2026, 12, 9, 14, 35)   # local (İstanbul) wall time
# make_ctx's NOW is 2026-12-07 11:35 UTC = 14:35 in İstanbul: the same wall clock


class WhenTest(unittest.TestCase):
    def minutes(self, text, now=NOW):
        when = parse_when(text, now)
        return None if when is None else when.minutes

    def test_durations(self):
        cases = {'10 dakika sonra hatırlat': 10, 'on dakika sonra': 10, 'kırk beş dakika sonra': 45,
                 'yarım saat sonra beni uyar': 30, 'çeyrek saat sonra': 15, 'bir buçuk saat sonra': 90,
                 '2 saat 15 dakika sonra': 135, 'iki saat sonra': 120, '30 saniye sonra': 1, '90 saniye sonra': 2,
                 'beş dakikalık zamanlayıcı kur': 5, '7 dakikaya alarm kur': 7, 'yirmi dört saat sonra': 1440}
        for text, minutes in cases.items():
            self.assertEqual(self.minutes(text), minutes, text)
        self.assertTrue(parse_when('beş dakikalık zamanlayıcı kur', NOW).timer)
        self.assertIsNone(parse_when('10 dakika sonra', NOW).at)

    def test_two_separate_durations_are_not_added(self):
        # 19 Dec 2026 v7: "Otobüsüm on iki dakika sonra durakta olacakmış; on dakika sonra beni uyarır mısın" set 22
        cases = {'Otobüsüm on iki dakika sonra durakta olacakmış; on dakika sonra beni uyarır mısın, aşağı ineyim.': 10,
                 'Beni on dakika sonra uyar, ilacı yirmi dakika sonra alacağım.': 10,
                 'Hatırlat bana, beş dakika sonra; yemek yirmi dakika sonra hazır.': 5,
                 'Toplantı bir saat sürecek, on beş dakika sonra hatırlat.': 15,
                 'Yarım saat ve 10 dakika sonra hatırlat.': 40, '2 saat 15 dakika sonra': 135}
        for text, minutes in cases.items():
            self.assertEqual(self.minutes(text), minutes, text)

    def test_times_of_day(self):
        # 14:35 now: "saat 9" is the next nine o'clock, this evening; "sabah" pins the morning
        cases = {"saat 9'da": (21, 0), 'saat dokuzda': (21, 0), 'saat 3te': (15, 0), "saat 21.30'da": (21, 30),
                 'saat on bir buçukta': (23, 30), "akşam 8'de": (20, 0), 'sabah yedide': (7, 0),
                 "öğleden sonra 3'te": (15, 0), "gece 2'de": (2, 0), "yarın sabah 9'da": (9, 0),
                 'saat 14.40ta': (14, 40), "saat 14'te": (14, 0)}
        for text, (hour, minute) in cases.items():
            when = parse_when(text, NOW)
            self.assertIsNotNone(when, text)
            self.assertEqual((when.at.hour, when.at.minute), (hour, minute), text)
            self.assertGreater(when.at, NOW, text)
            self.assertEqual(when.minutes, round((when.at - NOW).total_seconds() / 60), text)
        self.assertEqual(parse_when("saat 14'te", NOW).at.day, 10)        # already past today
        self.assertEqual(parse_when("yarın sabah 9'da", NOW).at.day, 10)

    def test_no_time(self):
        for text in ('hatırlat', 'ilacımı hatırlat', 'saat kaç', 'zamanlayıcı kur', '', 'bir dakika'):
            when = parse_when(text, NOW)
            if text == 'bir dakika':
                self.assertEqual(when.minutes, 1)
            else:
                self.assertIsNone(when, text)

    def test_labels_keep_the_users_words(self):
        cases = {"saat 9'da ilacımı hatırlat": 'ilacımı', "akşam 8'de çöpü çıkarmayı hatırlat": 'çöpü çıkarmayı',
                 'bir buçuk saat sonra fırını kontrol et diye hatırlat': 'fırını kontrol et',
                 '10 dakika sonra hatırlat': '', 'beş dakikalık zamanlayıcı kur': '',
                 "öğleden sonra 3'te annemi ara diye hatırlatır mısın": 'annemi ara'}
        for text, label in cases.items():
            self.assertEqual(label_of(text, parse_when(text, NOW)), label, text)
        self.assertLessEqual(len(label_of('on dakika sonra ' + 'çok uzun bir not ' * 20, parse_when('on dakika', NOW))),
                             reminders.MAX_LABEL_CHARS)

    def test_speech(self):
        self.assertEqual(reminder_speech('ilacımı'), 'İlacımı hatırlatmamı istedin.')
        self.assertEqual(reminder_speech('annemi ara', polite=True), 'Annemi ara diye hatırlatmamı istediniz.')
        self.assertEqual(reminder_speech('ıspanak'), 'Ispanak diye hatırlatmamı istedin.')
        self.assertEqual(reminder_speech(''), '')
        self.assertEqual(clock_speech(datetime.datetime(2026, 1, 1, 9, 0)), 'sabah dokuzda')
        self.assertEqual(clock_speech(datetime.datetime(2026, 1, 1, 21, 30)), 'akşam dokuz buçukta')
        self.assertEqual(clock_speech(datetime.datetime(2026, 1, 1, 15, 0)), 'öğleden sonra üçte')
        self.assertEqual(clock_speech(datetime.datetime(2026, 1, 1, 14, 15)), 'öğleden sonra iki on beşte')
        self.assertEqual(clock_speech(datetime.datetime(2026, 1, 1, 0, 40)), 'gece on iki kırkta')
        self.assertEqual(duration_speech(90), 'bir saat otuz dakika')
        self.assertEqual(duration_speech(60), 'bir saat')
        self.assertEqual(duration_speech(5), 'beş dakika')


class StoreTest(unittest.TestCase):
    def test_due_order_limits_and_snooze_memory(self):
        clock = FakeClock()
        store = ReminderStore(clock=clock)
        self.assertIsNotNone(store.add('k', 10, 'b'))
        self.assertIsNotNone(store.add('k', 5, 'a'))
        self.assertEqual([r.label for r in store.pending('k')], ['a', 'b'])
        store.add('k', 30)
        store.add('k', 40)
        self.assertIsNone(store.add('k', 50))                 # four per wristband
        self.assertIsNone(store.take_due('k'))                # nothing due yet
        clock.now += 5 * 60 - reminders.DUE_GRACE_S           # a little early still counts
        self.assertEqual(store.take_due('k').label, 'a')
        self.assertEqual(store.last_fired('k').label, 'a')
        self.assertEqual(store.pending('other'), [])
        clock.now += reminders.FIRED_TTL_S + 1
        self.assertIsNone(store.last_fired('k'))
        store.reconcile('k', 2)
        self.assertEqual(len(store.pending('k')), 3)
        store.reconcile('k', 0)                              # the wristband rebooted: its timers are gone
        self.assertEqual(store.pending('k'), [])
        store.add('k', 1)
        self.assertEqual(store.clear('k'), 1)
        self.assertEqual(store.clear('k'), 0)

    def test_old_reminders_are_forgotten(self):
        clock = FakeClock()
        store = ReminderStore(clock=clock)
        store.add('k', 1, 'x')
        clock.now += 2 * 3600                                # due an hour+ ago and never asked for
        self.assertEqual(store.pending('k'), [])
        self.assertIsNone(store.take_due('k'))


class ActionTest(unittest.TestCase):
    def test_remind_action_grammar(self):
        for value, expected in (('10', '10'), ('0', '0'), ('1440', '1440'), ('010', '10'), (5, '5')):
            self.assertEqual(normalize_action('remind', value), ('remind', expected))
        for value in (None, '', '1441', '-1', 'on', '1.5', '+5'):
            self.assertIsNone(normalize_action('remind', value), value)
        self.assertEqual(render_actions([('remind', '15'), ('read', None)]), 'remind=15,read')
        self.assertNotIn('remind', agent.LLM_ACTIONS)        # the model never sets one
        self.assertEqual(parse_device_state('rem=3')['rem'], 3)
        self.assertNotIn('rem', parse_device_state('rem=9'))

    def test_intents(self):
        cases = {'10 dakika sonra hatırlat': 'set', "saat 9'da ilacımı hatırlat": 'set', 'ilacımı hatırlat': 'set',
                 'beş dakikalık zamanlayıcı kur': 'set', 'yedi dakikaya alarm kur': None, 'zamanlayıcı kur': 'set',
                 'hatırlatıcılarım neler': 'list', 'kaç hatırlatıcı var': 'list', 'zamanlayıcı ne kadar kaldı': 'list',
                 'hatırlatıcıları iptal et': 'cancel', 'zamanlayıcıyı durdur': 'cancel', 'alarmı sil': None,
                 'ertele': 'snooze', 'on dakika ertele': 'snooze', 'hatırlatma zamanı': 'due'}
        for text, kind in cases.items():
            got = match_intent(text)
            self.assertEqual(got, ('remind', {'kind': kind}) if kind else got, text)
            if kind is None:
                self.assertNotEqual((got or ('',))[0], 'remind', text)
        # the read memory, the clock and the sound watch keep their words
        self.assertEqual(match_intent('son okuduğunu hatırlat')[0], 'last_question')
        self.assertEqual(match_intent('saat kaç')[0], 'time')
        self.assertEqual(match_intent('alarm dinle')[0], 'alerts')
        self.assertEqual(match_intent('iptal')[0], 'stop')


class ReminderAgentTest(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.fake = FakeOllama(llm_reply())
        self.agent = make_agent(self.fake, clock=self.clock)

    def say(self, text, **kw):
        kw.setdefault('cloud_consent', False)
        return self.agent.respond(text, make_ctx(**kw))

    def test_set_then_due_then_snooze(self):
        reply = self.say("saat 9'da ilacımı hatırlat")
        self.assertEqual((reply.intent, reply.actions_header()), ('remind_set', 'remind=385'))
        self.assertEqual(reply.speech, 'Tamam, akşam dokuzda hatırlatacağım.')
        self.assertEqual(self.say('hatırlatma zamanı').speech, '')     # not yet: the wristband was early
        self.clock.now += 385 * 60
        reply = self.say('hatırlatma zamanı', profile='yasli')
        self.assertEqual((reply.intent, reply.actions), ('remind_due', []))
        self.assertEqual(reply.speech, "İlacımı hatırlatmamı istediniz. Ertelemek için 'beş dakika ertele' deyin.")
        reply = self.say('ertele')
        self.assertEqual((reply.actions_header(), reply.speech), ('remind=5', 'Tamam, beş dakika sonra hatırlatacağım.'))
        self.clock.now += 5 * 60
        self.assertTrue(self.say('hatırlatma zamanı').speech.startswith('İlacımı hatırlatmamı istedin.'))
        self.assertEqual(self.fake.calls, [])

    def test_timer(self):
        reply = self.say('beş dakikalık zamanlayıcı kur')
        self.assertEqual((reply.actions_header(), reply.speech), ('remind=5', 'Beş dakikalık zamanlayıcı başladı.'))
        self.clock.now += 300
        self.assertTrue(self.say('hatırlatma zamanı').speech.startswith('Beş dakika doldu.'))
        reply = self.say('bir saat otuz dakikalık zamanlayıcı kur')
        self.assertEqual(reply.speech, 'Bir saat otuz dakikalık zamanlayıcı başladı.')

    def test_asks_when_and_takes_the_answer(self):
        reply = self.say('fırını kapatmayı hatırlat')
        self.assertEqual((reply.intent, reply.actions), ('remind_when', []))
        self.assertIn("'on dakika sonra'", reply.speech)
        reply = self.say('yarım saat sonra')               # "saat" in the answer is not "saat kaç"
        self.assertEqual((reply.intent, reply.actions_header()), ('remind_set', 'remind=30'))
        self.clock.now += 1800
        self.assertTrue(self.say('hatırlatma zamanı').speech.startswith('Fırını kapatmayı hatırlatmamı istedin.'))
        self.assertEqual(self.say('zamanlayıcı kur').speech, 'Kaç dakika?')
        self.assertEqual(self.say('hayır').speech, 'Tamam, hatırlatıcı kurmadım.')
        self.say('ilacımı hatırlat')
        self.assertEqual(self.say('saat kaç').intent, 'time')  # a new command leaves the question

    def test_list_cancel_and_limits(self):
        self.assertEqual(self.say('hatırlatıcılarım neler').speech, 'Kurulu hatırlatıcı yok.')
        self.say('10 dakika sonra hatırlat')
        self.say("akşam 8'de çöpü çıkarmayı hatırlat")
        reply = self.say('hatırlatıcılarım neler', state={'rem': 2})
        self.assertEqual(reply.speech, 'İki hatırlatıcı var: on dakika sonra; akşam sekizde: çöpü çıkarmayı.')
        self.say('20 dakika sonra hatırlat')
        self.say('30 dakika sonra hatırlat')
        reply = self.say('40 dakika sonra hatırlat')
        self.assertEqual((reply.intent, reply.actions), ('remind_full', []))
        self.assertEqual(self.say('5 dakika sonra hatırlat', state={'rem': 4}).intent, 'remind_full')
        reply = self.say('hatırlatıcıları sil')
        self.assertEqual((reply.actions_header(), reply.speech), ('remind=0', 'Hatırlatıcılar silindi.'))
        self.assertEqual(self.say('hatırlatıcıları sil', state={'rem': 0}).actions, [])
        self.assertEqual(self.say('yarın akşam 9da hatırlat').intent, 'remind_far')   # > 24 h from 14:35

    def test_the_last_reminder_still_gets_its_words(self):
        # the wristband counts the reminder off before it asks: the due request says rem=0
        self.say('1 dakika sonra ilacımı hatırlat', state={'rem': 0})
        self.clock.now += 60
        reply = self.say(reminders.DUE_TEXT, state={'rem': 0})
        self.assertTrue(reply.speech.startswith('İlacımı hatırlatmamı istedin.'), reply.speech)

    def test_device_reboot_forgets_the_words(self):
        self.say("saat 9'da ilacımı hatırlat")
        self.assertEqual(self.say('hatırlatıcılarım neler', state={'rem': 0}).speech, 'Kurulu hatırlatıcı yok.')
        # the device count is trusted when the server lost the words (a server restart)
        fresh = make_agent(clock=self.clock)
        self.assertEqual(fresh.respond('hatırlatıcılarım neler', make_ctx(state={'rem': 2})).speech,
                         'Bileklikte iki hatırlatıcı kurulu.')

    def test_due_request_keeps_the_conversation(self):
        self.say('Son kullanna tarihi ne')                  # the agent asks "… mı demek istedin?"
        self.say('hatırlatma zamanı')                       # a timer went off in between
        self.assertEqual(self.say('evet').intent, 'ask_expiry')

    def test_help_topic(self):
        self.say('ne yapabilirsin')
        reply = self.say('hatırlatıcılar')
        self.assertEqual(reply.intent, 'help_reminders')
        self.assertIn("'ertele'", reply.speech)


class ReminderHttpTest(HttpBase):
    def test_over_http(self):
        app = self.make_app()
        status, headers, body = self.say(app, '10 dakika sonra hatırlat')
        self.assertEqual((status, headers['X-Agent-Actions'], headers['X-Agent-Intent']), ('200 OK', 'remind=10', 'remind_set'))
        status, headers, body = self.say(app, reminders.DUE_TEXT)
        self.assertEqual((status, headers['X-Agent-Intent']), ('200 OK', 'remind_due'))
        self.assertNotIn('X-Agent-Actions', headers)


class ToAndPastTheHourTest(unittest.TestCase):
    """20 Dec 2026: "beşe on dakika kala" set a reminder in ten minutes; "beşe çeyrek kala" was not a time at all."""

    def test_minutes_to_and_past_the_hour(self):
        for text, at in (('Beşe çeyrek kala ilacımı hatırlat', (16, 45)), ('Akşam sekize on kala hatırlat', (19, 50)),
                         ('Beşe on dakika kala haber ver', (16, 50)), ('Yediyi yirmi geçe hatırlat', (19, 20)),
                         ('Sabah yediyi çeyrek geçe uyandır', (7, 15)), ("8'e 5 kala hatırlat", (19, 55)),
                         ('On ikiye beş kala hatırlat', (23, 55)), ('Dördü on geçe hatırlat', (16, 10)),
                         ('Saat altıya yirmi beş kala hatırlat', (17, 35))):
            when = parse_when(text, NOW)
            self.assertEqual((when.at.hour, when.at.minute), at, text)
            self.assertGreater(when.at, NOW, text)

    def test_before_an_event_is_asked_not_guessed(self):
        for text in ('Maça on dakika kala hatırlat', 'Filme yarım saat kala haber ver', 'Toplantıya beş dakika kala uyar'):
            self.assertIsNone(parse_when(text, NOW), text)

    def test_durations_and_other_words_are_as_before(self):
        self.assertEqual(parse_when('on dakika sonra hatırlat', NOW).minutes, 10)
        self.assertEqual(parse_when('iki saat sonra hatırlat', NOW).minutes, 120)
        for text in ('Geceye on kala ne demek', 'Evde bir şey var', 'Eve beş kişi geliyor', 'Yediyi sevmem', 'Üçe bölünür'):
            self.assertIsNone(reminders.to_past(reminders.fold_words(text).split()), text)


if __name__ == '__main__':
    unittest.main()
