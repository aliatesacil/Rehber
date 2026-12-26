"""v14 (TELEFONSUZ_AJAN.md §4.20): "Nabzımı ölç" and "Neredeyim?" on a wristband with a pulse sensor and a satellite receiver.
The pulse number never reaches the server; the wristband says it itself. No network, no model."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services/ocr'))
import agent as agent_module  # noqa: E402
import agent_test  # noqa: E402
from agent import parse_device_state  # noqa: E402
from sos import parse_sos_request  # noqa: E402
from sos_test import FakeClock, FakeTransport, body, make_service  # noqa: E402



class AgentTestCase(unittest.TestCase):
    setUp, reply, assertReply = (agent_test.FastPathTest.__dict__[n] for n in ('setUp', 'reply', 'assertReply'))


HR, NO_HR = parse_device_state('hr=1;bat=3900'), parse_device_state('bat=3900')


class PulseTest(AgentTestCase):
    def test_the_wristband_measures_and_the_number_stays_there(self):
        for text in ('Nabzımı ölç', 'nabzım kaç', 'Nabzımı ölçer misin', 'nabzıma bak', 'kalp atışımı ölç', 'nabız ölç', 'kalp hızım kaç'):
            reply = self.assertReply(text, 'pulse', 'pulse', state=HR)
            self.assertEqual(reply.speech, 'Nabzını ölçüyorum. Kolunu kıpırdatma.', text)
        self.assertIn('Nabzınızı', self.reply('nabzımı ölç', state=HR, profile='yasli').speech)
        self.assertEqual(self.fake.calls, [])

    def test_no_sensor_no_number(self):
        reply = self.assertReply('nabzım kaç', 'pulse', state=NO_HR)
        self.assertEqual((reply.speech, reply.actions), ('Bu bileklikte nabız ölçer yok.', []))

    def test_other_questions_and_emergencies_are_not_measurements(self):
        for text in ('normal nabız kaç olmalı', 'annemin nabzı kaç', 'bebeğin nabzı kaç olur', 'kedinin kalp atışı kaç'):
            self.assertNotEqual(self.reply(text, state=HR).intent, 'pulse', text)
        for text in ('kalbim çok hızlı atıyor', 'kalbim sıkışıyor', 'babamın nabzı yok', 'nabzı atmıyor yardım et'):
            reply = self.reply(text, state=HR)
            self.assertNotEqual(reply.intent, 'pulse', text)
            self.assertNotIn(('pulse', None), reply.actions, text)

    def test_the_model_may_not_start_a_measurement(self):
        for name in ('pulse', 'locate'):
            self.assertIn(name, agent_module.FLOW_ACTIONS)
            self.assertIn(name, agent_module.NOT_FOR_LLM)


class LocateTest(AgentTestCase):
    def test_a_receiver_without_a_fix_starts_the_search(self):
        state = parse_device_state('gps=2')
        reply = self.assertReply('neredeyim', 'location', 'locate', state=state)
        self.assertEqual(reply.speech, 'Konumunu arıyorum. Açık havada dur; bulunca söylerim.')
        self.assertIn('durun', self.reply('neredeyim', state=state, profile='yasli').speech)

    def test_a_board_without_a_receiver_answers_as_before(self):
        reply = self.assertReply('neredeyim', 'location', state=parse_device_state('gps=0'))
        self.assertEqual(reply.speech, 'Konumunu bilmiyorum; bileklikte şu an konum bilgisi yok.')

    def test_an_old_position_says_its_age(self):
        self.agent.geocoder = agent_test.FakeGeocoder()
        fresh, old = (parse_device_state(f'gps={g};loc=41.012345,28.976543,8;lage={a}') for g, a in ((1, 20), (2, 200)))
        self.assertNotIn('dakika', self.assertReply('neredeyim', 'location', state=fresh).speech)
        self.assertTrue(self.assertReply('neredeyim', 'location', state=old).speech.endswith('Bu konum 3 dakika önceye ait.'))
        self.assertNotIn('lage', parse_device_state('lage=99999999'))


class LatePositionTest(unittest.TestCase):
    """The alert never waits for satellites; a position found later goes out once more, marked `follow`."""
    def setUp(self):
        self.clock, self.transport = FakeClock(), FakeTransport()
        self.service = make_service(self.transport, clock=self.clock, notifiers=['webhook'])

    def send(self, at, **fields):
        self.clock.now = 1000.0 + at
        return self.service.send(parse_sos_request(body(**fields)), key='k')

    def texts(self):
        return [c['payload']['text'] for c in self.transport.calls]

    def test_the_later_position_reaches_the_contacts_once(self):
        self.assertEqual(self.send(0, loc=None, wifi=[]).status, 'sent')
        self.assertEqual(self.send(35, follow=True, wifi=[]).status, 'sent')
        self.assertEqual(self.send(40, follow=True, wifi=[]).speech, 'Acil yardım isteği az önce gönderildi.')
        self.assertEqual(self.send(300, follow=True, wifi=[]).speech, 'Acil yardım isteği az önce gönderildi.')
        first, second = self.texts()
        self.assertIn('Konum alınamadı.', first)
        self.assertTrue(second.startswith('EK BİLGİ (REHBER): Ayşe: az önceki acil çağrının konumu bulundu.'), second)
        self.assertIn('Konum: https://', second)
        self.assertNotIn('ACİL DURUM', second)

    def test_a_follow_up_does_not_use_up_the_hourly_limit_or_the_window(self):
        self.send(0, loc=None, wifi=[])
        self.send(35, follow=True, wifi=[])
        for k in range(1, 5):
            self.assertEqual(self.send(61 * k).status, 'sent')        # five real alerts within the hour, not four
        self.assertEqual(self.send(61 * 5).status, 'rate_limited')

    def test_a_follow_up_is_a_full_alert_when_the_first_one_reached_nobody(self):
        self.transport.fail = ('+905321112233',)
        self.assertEqual(self.send(0, loc=None, wifi=[]).status, 'failed')
        self.transport.fail = ()
        self.assertEqual(self.send(35, follow=True, wifi=[]).status, 'sent')
        self.assertTrue(self.texts()[-1].startswith('ACİL DURUM'))

    def test_an_old_position_in_the_alert_does_not_swallow_the_fresh_one(self):
        old = {'lat': 41.0, 'lon': 29.0, 'acc_m': 12, 'age_s': 1800}
        self.send(0, loc=old, wifi=[])
        self.send(40, follow=True, loc=old, wifi=[])
        self.assertEqual(len(self.texts()), 1)
        self.send(45, follow=True, wifi=[])            # the wristband found itself
        self.send(50, follow=True, wifi=[])
        self.assertEqual(len(self.texts()), 2)
        self.assertTrue(self.texts()[1].startswith('EK BİLGİ'))

    def test_a_follow_up_without_a_position_or_after_a_located_alert_adds_nothing(self):
        self.send(0, loc=None, wifi=[])
        for at in (35, 90):
            self.send(at, follow=True, loc=None, wifi=[])
        self.assertEqual(len(self.transport.calls), 1)
        self.send(100)
        self.send(130, follow=True, wifi=[])
        self.assertEqual(len(self.transport.calls), 2)

    def test_a_real_second_press_is_always_a_full_alert(self):
        self.send(0, loc=None, wifi=[])
        self.send(90)
        self.assertTrue(self.texts()[-1].startswith('ACİL DURUM'))
        self.assertEqual(parse_sos_request(json.dumps({'kind': 'sos', 'follow': 'evet'}).encode())['follow'], False)


if __name__ == '__main__':
    unittest.main()
