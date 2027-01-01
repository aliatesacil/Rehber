"""Server agent <-> wristband, across the two real implementations (TELEFONSUZ_AJAN.md §4.5, §5).

- X-Device-State written by the firmware (firmware/poc/AgentLink.h formatDeviceState) is parsed by
  the server (services/ocr/agent.py parse_device_state) with every field intact.
- Every X-Agent-Actions header the server can render, and the real fast-path replies to a set of
  Turkish commands, are parsed by the firmware (parseActions) with nothing skipped and the same
  meaning. A drift on either side fails here. Needs g++.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/service'))
sys.path.insert(0, str(ROOT / 'services/ocr'))
import agent  # noqa: E402
import alarms  # noqa: E402
from agent_test import make_agent, make_ctx  # noqa: E402

CPP = r'''
#include "firmware/poc/AgentLink.h"
#include "firmware/poc/PocRuntime.h"
#include <cstdio>
#include <iostream>
#include <string>
using namespace rehber::poc::agent;
static const char* kName[] = {"stop", "quiet", "volume", "profile", "rate", "obstacle", "fall", "cloud", "alerts",
                              "read", "look", "light", "seek", "repeat", "clock", "status", "sos", "setup",
                              "glass", "dir", "sounds", "remind", "live", "speed", "forget", "alarm", "alarmoff", "snooze", "update", "pulse", "locate",
                              "nav-start", "nav-stop", "practice"};
int main(int argc, char** argv) {
  if (argc > 1 && std::string(argv[1]) == "due") {   // what a wristband sends when a reminder runs out
    std::puts(kReminderDueText);
    return 0;
  }
  if (argc > 1 && std::string(argv[1]) == "closed") {   // ... and when the wearer closes an alarm
    std::printf("%s %d\n", kAlarmClosedText, 183360);
    return 0;
  }
  if (argc > 1 && std::string(argv[1]) == "arrived") {   // ... and at the end of a walking route (YOL_TARIFI.md)
    std::puts(kNavArrivedText);
    return 0;
  }
  if (argc > 1 && std::string(argv[1]) == "menu") {   // the agent menu of a wristband without a mic
    for (const rehber::poc::MenuEntry& e : rehber::poc::kAgentMenu)
      if (e.text) std::printf("%u\t%s\n", unsigned(e.name), e.text);
    return 0;
  }
  if (argc > 1) {   // device state
    DeviceState d;
    d.batteryMv = 3820; d.profile = 2; d.quiet = true; d.volume = 2; d.rateWpm = 140; d.obstacle = -1; d.fall = true;
    d.cloud = false; d.alerts = true; d.wifiRssi = -61; d.clockValid = true; d.haveAnswer = true; d.mic = true;
    d.contacts = 2; d.reminders = 3; d.locValid = true; d.latE7 = 410123456; d.lonE7 = 289765432; d.accM = 25;
    d.fw = "poc-0.6"; d.fast = true; d.live = true; d.nav = 1;
    d.alarmCount = 2; d.alarms[0] = 186210; d.alarms[1] = 183360; d.ringing = true;
    char out[kStateCap];
    formatDeviceState(d, out, sizeof out);
    std::puts(out);
    return 0;
  }
  std::string line;
  while (std::getline(std::cin, line)) {   // one X-Agent-Actions value per line
    const ActionList l = parseActions(line.c_str());
    std::printf("%u", unsigned(l.skipped));
    for (uint8_t i = 0; i < l.count; ++i) std::printf(" %s:%d", kName[unsigned(l.items[i].kind)], int(l.items[i].value));
    std::printf("\n");
  }
  return 0;
}
'''

# What each server value means on the device (AgentLink.h): numbers as int16 values.
DEVICE_VALUE = {
    ('volume', 'up'): 10, ('volume', 'down'): 11, ('fall', 'auto'): 2,
    ('profile', 'child'): 0, ('profile', 'standard'): 1, ('profile', 'senior'): 2, ('profile', 'expert'): 3,
    ('live', 'look'): 0, ('live', 'panel'): 1, ('speed', 'careful'): 0, ('speed', 'fast'): 1,   # §4.10, §4.11
}

COMMANDS = [
    'oku', 'son kullanma tarihi ne', 'bu kaç lira', 'bu ne renk', 'karekodu oku', 'ışığı bul', 'ışık açık mı',
    'tekrar et', 'saat kaç', 'sessiz saat', 'sessiz moda geç', 'sessiz modu kapat', 'sesi aç', 'sesi kıs',
    'ses seviyesi iki', 'daha yavaş konuş', 'daha hızlı konuş', 'yaşlı profiline geç', 'çocuk moduna geç',
    'engel uyarısını kapat', 'engel uyarısını aç', 'düşme algılamayı kapat', 'düşme algılamayı otomatiğe al',
    'bulut iznini aç', 'bulut iznini kapat', 'alarm dinle', 'çevre sesi dinlemeyi kapat', 'imdat', 'dur',
    'kurulum kipini aç', 'durum ne', 'pil ne durumda', 'önümde ne var',
    '10 dakika sonra hatırlat', "saat 9'da ilacımı hatırlat", 'beş dakikalık zamanlayıcı kur', 'hatırlatıcıları sil',
    'yarın sabah yediye alarm kur',
]


@unittest.skipUnless(shutil.which('g++'), 'g++ is needed')
class AgentDeviceInteropTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='rehber-agent-interop-')
        src = pathlib.Path(cls.tmp.name) / 'device.cpp'
        src.write_text(CPP, encoding='utf-8')
        cls.exe = pathlib.Path(cls.tmp.name) / 'device'
        subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', f'-I{ROOT}', str(src), '-o', str(cls.exe)],
                       check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def device_parse(self, headers):
        out = subprocess.run([str(self.exe)], input='\n'.join(headers) + '\n', check=True, capture_output=True,
                             text=True).stdout.splitlines()
        parsed = []
        for line in out:
            skipped, *items = line.split(' ')
            parsed.append((int(skipped), [tuple(i.split(':')) for i in items]))
        return parsed

    def expect(self, actions):
        out = []
        for name, value in actions:
            if name == 'nav':             # two kinds without a value on the device
                name, device = f'nav-{value}', 0
            elif (name, value) in DEVICE_VALUE:
                device = DEVICE_VALUE[(name, value)]
            elif name == 'sounds':
                device = int(value, 16)   # the sound mask travels as hex
            else:
                device = int(value) if value else 0
            out.append((name, str(device)))
        return out

    def test_device_state_from_firmware_is_fully_understood(self):
        header = subprocess.run([str(self.exe), 'state'], check=True, capture_output=True, text=True).stdout.strip()
        state = agent.parse_device_state(header)
        self.assertEqual(state['bat'], 3820)
        self.assertEqual(state['prof'], 'senior')
        self.assertEqual((state['quiet'], state['fall'], state['cloud'], state['alerts']), (True, True, False, True))
        self.assertEqual((state['vol'], state['rate'], state['obst'], state['contacts']), (2, 140, 'na', 2))
        self.assertEqual((state['ble'], state['gps'], state['clock'], state['last'], state['mic']),
                         (False, False, True, True, True))
        self.assertEqual(state['wifi'], -61)
        self.assertEqual(state['fw'], 'poc-0.6')
        self.assertEqual(state['rem'], 3)
        self.assertIn('loc', state)
        # §4.5 (16 Dec 2026): answer speed and the live loop
        self.assertIn(';spd=f;live=1;', header)
        self.assertIn('spd', state)
        self.assertIn('live', state)
        self.assertTrue(state['live'])
        # §4.17: the alarm numbers mean the same on both sides
        self.assertEqual((state['alm'], state['ring']), ((186210, 183360), True))
        self.assertTrue(state['nav'])        # YOL_TARIFI.md §3.1: a route is being followed
        keys = {pair.split('=')[0] for pair in header.split(';')}
        self.assertEqual(keys - set(state), set())   # nothing the firmware sends is dropped

    def test_every_renderable_action_reaches_the_device(self):
        singles = []
        for name in agent.ACTION_NAMES:
            values = agent.SETTING_VALUES.get(name, ()) or getattr(agent, 'FLOW_VALUES', {}).get(name, ())
            if name == 'rate':
                values = ('100', '165', '300')
            for value in (values or (None,)):
                singles.append([(name, value)])
        headers = [agent.render_actions(a) for a in singles]
        for actions, (skipped, got) in zip(singles, self.device_parse(headers)):
            with self.subTest(actions=actions):
                self.assertEqual(skipped, 0)
                self.assertEqual(got, self.expect(actions))

    def test_the_end_of_a_route_is_understood(self):
        text = subprocess.run([str(self.exe), 'arrived'], check=True, capture_output=True, text=True).stdout.strip()
        self.assertEqual(agent.match_intent(text, {'nav': False}), ('nav', {'kind': 'arrived', 'goal': None}))

    def test_key_menu_texts_reach_the_intended_agent_command(self):
        # firmware/poc/PocRuntime.h kAgentMenu: what a wristband without a mic sends as X-Agent-Text
        lines = subprocess.run([str(self.exe), 'menu'], check=True, capture_output=True, text=True).stdout.splitlines()
        texts = [line.split('\t', 1)[1] for line in lines]
        expected = {'Son kullanma tarihi ne?': ('ask_expiry', 'look'), 'Dozu ne?': ('ask_dosage', 'look'),
                    'Bu kaç lira?': ('money', 'look'), 'Bu ne renk?': ('color', 'look'),
                    'Önümde ne var?': ('describe', 'look'), 'Karekodu oku.': ('qr', 'look'),
                    'Özetle.': ('summary', ''), 'Yavaş tekrar et.': ('slow_repeat', ''),
                    'Bugün günlerden ne?': ('date', ''), 'Sessiz mod.': ('quiet', 'quiet=1'),
                    # §4.10: the live look; without the scene model the agent says so and sends no action
                    'canlı bak': ('live', ('live=look', ''))}
        self.assertEqual(sorted(texts), sorted(expected))
        assistant = make_agent()
        replies = [assistant.respond(t, make_ctx(state={'quiet': False})) for t in texts]
        parsed = self.device_parse([r.actions_header() for r in replies])
        for text, reply, (skipped, got) in zip(texts, replies, parsed):
            with self.subTest(text=text):
                want_intent, want_actions = expected[text]
                self.assertEqual(reply.source, 'fast')
                self.assertTrue(reply.intent == want_intent or reply.intent.startswith(want_intent + '_'))
                if isinstance(want_actions, tuple):
                    self.assertIn(reply.actions_header(), want_actions)
                else:
                    self.assertEqual(reply.actions_header(), want_actions)
                self.assertEqual(skipped, 0)

    def test_reminder_due_text_reaches_the_reminder_words(self):
        text = subprocess.run([str(self.exe), 'due'], check=True, capture_output=True, text=True).stdout.strip()
        self.assertEqual(agent.match_intent(text), ('remind', {'kind': 'due'}))
        assistant = make_agent()
        assistant.respond('1 dakika sonra ilacımı hatırlat', make_ctx())
        due = assistant.reminders.pending('k')[0].due
        assistant.reminders._clock = lambda: due + 1   # a minute later: the reminder is due
        reply = assistant.respond(text, make_ctx())
        self.assertEqual(reply.intent, 'remind_due')
        self.assertTrue(reply.speech.startswith('İlacımı hatırlatmamı istedin.'))

    def test_the_words_of_a_closed_alarm(self):
        text = subprocess.run([str(self.exe), 'closed'], check=True, capture_output=True, text=True).stdout.strip()
        assistant = make_agent()
        assistant.respond('her sabah sekize ilaç için alarm kur', make_ctx(state={'alm': (), 'clock': True}))
        self.assertEqual(assistant.respond(text, make_ctx()).speech, 'Bu alarmı ilaç için kurmuştun.')

    def test_limits_are_the_same_on_both_sides(self):
        source = (ROOT / 'firmware/poc/AlarmClock.h').read_text(encoding='utf-8') + \
            (ROOT / 'firmware/poc/AgentLink.h').read_text(encoding='utf-8')
        for name, value in (('kAlarmSlots', alarms.MAX_ALARMS), ('kSnoozeMinutes', alarms.SNOOZE_MIN),
                            ('kAlarmOnce', alarms.ONCE), ('kStateCap', agent.MAX_STATE_CHARS + 1)):
            self.assertRegex(source, rf'\b{name} = {value}\b')
        self.assertRegex(source, rf'kSnoozeMaxMinutes = {alarms.SNOOZE_MAX}\b')

    def test_fast_path_replies_parse_on_the_device(self):
        assistant = make_agent()
        replies = [assistant.respond(text, make_ctx(cloud_consent=False, state={'mic': True, 'obst': 1}))
                   for text in COMMANDS]
        parsed = self.device_parse([r.actions_header() for r in replies])
        with_actions = 0
        for text, reply, (skipped, got) in zip(COMMANDS, replies, parsed):
            with self.subTest(text=text):
                self.assertEqual(reply.source, 'fast')
                self.assertEqual(skipped, 0)
                self.assertEqual([name for name, _ in got], [a[0] for a in reply.actions])
                if reply.turn:
                    self.assertEqual(got[-1][0], 'look')
                with_actions += bool(got)
        self.assertGreaterEqual(with_actions, 28)


if __name__ == '__main__':
    unittest.main()
