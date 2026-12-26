"""Alarm isteklerinin asistandan geçişi (agent.py + alarms.py, TELEFONSUZ_AJAN.md §4.17): söz -> eylem ve cevap."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services/ocr'), str(ROOT / 'tests/service')]
import agent  # noqa: E402
import alarms  # noqa: E402
import reminders  # noqa: E402
from agent_test import make_agent, make_ctx  # noqa: E402
from state_store import StateStore  # noqa: E402

TOMORROW_0730 = alarms.pack(450, 1, once=True)
DAILY_0800 = alarms.pack(480, 127)
NEW = {'clock': True, 'alm': ()}


class AlarmTurn(unittest.TestCase):
    def setUp(self):
        self.bot = make_agent()

    def say(self, text, *table, **state):
        return self.bot.respond(text, make_ctx(state={'clock': True, 'alm': tuple(table), **state}))

    def test_set(self):
        reply = self.say('yarın sabah yedi buçuğa alarm kur')
        self.assertEqual((reply.intent, reply.actions), ('alarm_set', [('alarm', str(TOMORROW_0730))]))
        self.assertEqual(reply.speech, 'Tamam. Alarm yarın sabah yedi buçukta çalacak.')
        self.assertEqual(agent.parse_actions(reply.actions_header()), reply.actions)
        self.assertEqual(self.say('her sabah sekizde uyandır').actions, [('alarm', str(DAILY_0800))])

    def test_ask_then_answer(self):
        self.assertEqual(self.say('alarm kur').intent, 'alarm_ask')
        self.assertEqual(self.say('yarın sabah yedi buçuk').actions, [('alarm', str(TOMORROW_0730))])
        self.say('alarm kur')
        self.assertEqual(self.say('vazgeçtim').actions, [])
        self.say('alarm kur')
        self.assertEqual(self.say('sesi aç').actions, [('volume', 'up')])      # başka bir istek soruyu kapatır
        self.say('alarm kur')
        self.assertEqual(self.say('imdat').actions, [('sos', None)])

    def test_cancel_list_move(self):
        self.assertEqual(self.say('alarmı iptal et', TOMORROW_0730).actions, [('alarmoff', str(TOMORROW_0730))])
        self.assertEqual(self.say('bütün alarmları sil', TOMORROW_0730, DAILY_0800).actions, [('alarmoff', '0')])
        self.assertIn('her gün sabah sekizde', self.say('alarmlarım neler', DAILY_0800).speech)
        self.assertEqual(self.say('alarmı sekize al', TOMORROW_0730).actions,
                         [('alarmoff', str(TOMORROW_0730)), ('alarm', str(alarms.pack(480, 1, once=True)))])
        self.assertEqual(self.say('alarmı kapat').speech, 'Kurulu alarm yok.')

    def test_ringing(self):
        reply = self.say('kapat', DAILY_0800, ring=True)
        self.assertEqual((reply.intent, reply.actions), ('alarm_dismiss', [('alarmoff', '1')]))
        self.assertEqual(self.say('on dakika ertele', DAILY_0800, ring=True).actions, [('snooze', '10')])
        self.assertEqual(self.say('imdat', DAILY_0800, ring=True).actions, [('sos', None)])
        self.assertEqual(self.say('saat kaç', DAILY_0800, ring=True).intent, 'time')

    def test_the_words_come_back_when_it_is_closed(self):
        self.say('her gün sekize ilaç için alarm kur')
        reply = self.say(f'{alarms.RUNG_TEXT} {DAILY_0800}', DAILY_0800)
        self.assertEqual((reply.intent, reply.speech, reply.actions), ('alarm_closed', 'Bu alarmı ilaç için kurmuştun.', []))
        self.assertEqual(self.say(f'{alarms.RUNG_TEXT} {TOMORROW_0730}').speech, '')
        self.say('alarmı sil', DAILY_0800)
        self.assertEqual(self.say(f'{alarms.RUNG_TEXT} {DAILY_0800}').speech, '')

    def test_words_survive_a_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            state = StateStore(folder + '/s.db')
            alarms.Labels(state).put('k', DAILY_0800, 'ilaç için')
            self.assertEqual(alarms.Labels(state).get('k', DAILY_0800), 'ilaç için')
            alarms.Labels(state).drop('k', [DAILY_0800])
            self.assertEqual(alarms.Labels(state).get('k', DAILY_0800), '')
            state.close()

    def test_a_doubtful_delete_is_asked_first(self):
        ctx = make_ctx(state={'clock': True, 'alm': (DAILY_0800,)}, heard_logprob=-0.9)
        reply = self.bot.respond('bütün alarmları sil', ctx)
        self.assertEqual(reply.actions, [])
        self.assertIn('?', reply.speech)

    def test_the_model_can_never_set_one(self):
        for name in ('alarm', 'alarmoff', 'snooze'):
            self.assertIn(name, agent.NOT_FOR_LLM)
            self.assertNotIn(name, agent.LLM_ACTIONS)

    def test_whitelist(self):
        for good in (('alarm', str(DAILY_0800)), ('alarmoff', '0'), ('alarmoff', '1'), ('alarmoff', str(TOMORROW_0730)), ('snooze', '60')):
            self.assertEqual(agent.normalize_action(*good), good)
        for bad in (('alarm', '0'), ('alarm', '1'), ('alarm', '999'), ('alarm', '194400'), ('alarmoff', '7'), ('snooze', '0'),
                    ('snooze', '61'), ('alarm', None)):
            self.assertIsNone(agent.normalize_action(*bad), bad)

    def test_state_header(self):
        self.assertEqual(agent.parse_device_state('alm=0')['alm'], ())
        self.assertEqual(agent.parse_device_state(f'alm={DAILY_0800}.{TOMORROW_0730};ring=1'),
                         {'alm': (DAILY_0800, TOMORROW_0730), 'ring': True})
        for bad in ('alm=', 'alm=x', 'alm=5', 'alm=1.2', 'alm=' + '.'.join(['183360'] * 7)):
            self.assertNotIn('alm', agent.parse_device_state(bad), bad)


class OldWristband(unittest.TestCase):
    """`alm` yoksa bileklikte çalar saat yok, `clock=0` ise saatini bilmiyor: 24 saate kadar hatırlatıcı kurulur."""

    def setUp(self):
        self.bot = make_agent()

    def say(self, text, **state):
        return self.bot.respond(text, make_ctx(state=state))

    def test_once_within_a_day_is_a_reminder_at_the_right_time(self):
        self.assertEqual(self.say('yarın sabah yedi buçuğa alarm kur', rem=0).actions, [('remind', str(16 * 60 + 55))])
        self.assertEqual(self.say('yirmi dakikaya alarm kur', alm=(), clock=False).actions, [('remind', '20')])

    def test_repeating_is_refused_instead_of_set_once(self):
        for state in ({'rem': 0}, {'alm': (), 'clock': False}):
            reply = self.say('her sabah yedide alarm kur', **state)
            self.assertEqual((reply.intent, reply.actions), ('alarm_unsupported', []))

    def test_delete_and_list_go_to_the_reminders(self):
        self.say('yarın sabah yediye alarm kur', rem=0)
        self.assertIn('sabah yedide', self.say('alarmlarım neler', rem=1).speech)
        self.assertEqual(self.say('alarmı iptal et', rem=1).actions, [('remind', '0')])


if __name__ == '__main__':
    unittest.main()
