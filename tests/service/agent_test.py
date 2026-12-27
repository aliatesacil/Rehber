"""Phone-free wristband agent (/v1/agent, /v1/agent/look): §5 action grammar, X-Device-State,
look turns, the §4.4 read memory, the Turkish fast path, the model tier (local Gemma via Ollama),
Whisper audio validation and the WSGI contract. No network, no real model (a FakeOllama `post` from
ollama_fakes.py stands in for the Ollama transport), no real SDKs, no real TTS."""
import datetime
import io
import json
import re
import sys
import time
import unittest
import urllib.error
import wave
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote

from PIL import Image, ImageDraw

SERVICE_DIR = Path(__file__).resolve().parents[2] / 'services/ocr'
sys.path.insert(0, str(SERVICE_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_fakes  # noqa: E402  (also refuses the real model transport for the whole test process)
import agent  # noqa: E402
import local_vlm  # noqa: E402
import qr  # noqa: E402
import stt  # noqa: E402
from agent import (  # noqa: E402
    AGENT_SCHEMA,
    AGENT_SYSTEM_PROMPT,
    Agent,
    AgentContext,
    AgentLlm,
    NominatimGeocoder,
    ReadMemory,
    TurnStore,
    format_address,
    match_intent,
    normalize_action,
    parse_actions,
    parse_device_state,
    render_actions,
)
from app import App, Engine, EngineError, PROFILES, answer_question, format_speech_text  # noqa: E402
from dialogue import DialogueMemory  # noqa: E402
from ollama_fakes import GEMMA, FakeOllama, ollama_reply, system_text, user_text  # noqa: E402
from reminders import ReminderStore  # noqa: E402
from sos import TransportError, istanbul_now  # noqa: E402

TOKEN = 'c3' * 32
REQUEST_ID = '0b' * 16
NOW = datetime.datetime(2026, 12, 7, 11, 35, tzinfo=datetime.timezone.utc)  # 14:35 in İstanbul
TEST_URL = 'http://gemma.test:11434'   # never resolved: every tier here gets a FakeOllama post
UNSAFE_FOLDED = re.compile(r'guvenle|yol\s+bos|gecebilirsin|tehlike\s+yok')
MEMORY_TEXT = 'PAROL 500 mg\nSKT: 12.03.2099\nTOPLAM: 45,50 TL\nGluten içerir.'
FIRMWARE_STATE = ('bat=3820;usb=0;low=0;prof=senior;quiet=1;vol=2;rate=140;obst=na;fall=1;cloud=0;ble=0;'
                  'gps=0;clock=1;last=1;mic=1;contacts=2;fw=poc;wifi=-61;loc=41.012345,28.976543,25')


# --- fakes ------------------------------------------------------------------------------------
class FakeClock:
    def __init__(self, now=1000.0):
        self.now = now

    def __call__(self):
        return self.now


def llm_payload(**overrides):
    data = {'actions': [], 'look_mode': 'none', 'look_question': '', 'speech': 'Ankara Türkiye’nin başkentidir.'}
    data.update(overrides)
    return data


def llm_reply(**overrides):
    """A good Ollama /api/chat reply carrying the agent JSON."""
    return ollama_reply(llm_payload(**overrides))


class FakeEngine:
    """Records calls; speaks `mp3:<text>` so tests can read what would be heard."""
    def __init__(self, read_text=MEMORY_TEXT):
        self.read_text = read_text
        self.calls = []
        self.spoken = []
        self.fail_tts = False
        self.last_read_text = ''
        self.last_telemetry = {'luma': 120.0, 'quality_code': 'ok', 'aim': 'ok'}
        self.last_timing = {'total': 5.0}

    def speak(self, text, speech_rate=165):
        if self.fail_tts:
            raise EngineError()
        self.spoken.append((text, speech_rate))
        return b'mp3:' + text.encode('utf-8')

    def convert(self, jpeg, **kwargs):
        self.calls.append(('convert', kwargs))
        self.last_read_text = self.read_text
        return b'mp3-read'

    def ask(self, jpeg, **kwargs):
        self.calls.append(('ask', kwargs))
        self.last_read_text = self.read_text
        return {'ok': True, 'answer': 'Tutar 45,50 TL.', 'audio': b'mp3-ask'}

    def describe(self, jpeg, **kwargs):
        self.calls.append(('describe', kwargs))
        self.last_read_text = self.read_text
        return {'ok': True, 'speech': 'Masa.', 'audio': b'mp3-describe'}

    def detect_color(self, jpeg, **kwargs):
        self.calls.append(('color', kwargs))
        return {'primary': 'mavi', 'audio': b'mp3-color'}

    def detect_light(self, jpeg, **kwargs):
        self.calls.append(('light', kwargs))
        return {'level': 'dim', 'audio': b'mp3-light'}


class FakeTranscriber:
    def __init__(self, text='saat kaç', status='ok', error=None):
        self.text = text
        self._status = status
        self.error = error
        self.calls = []

    def status(self):
        return self._status

    def transcribe(self, pcm):
        self.calls.append(len(pcm))
        if self.error is not None:
            raise self.error
        return self.text


class FakeGeocoder:
    def __init__(self, address='Moda Caddesi, Caferağa Mahallesi, Kadıköy'):
        self.address = address
        self.calls = []

    def reverse(self, lat, lon):
        self.calls.append((lat, lon))
        return self.address


class FakeTransport:
    def __init__(self, status=200, data=None, error=None):
        self.status, self.data, self.error = status, data, error
        self.calls = []

    def request(self, method, url, payload=None, headers=None, timeout=6.0):
        self.calls.append({'method': method, 'url': url, 'payload': payload, 'headers': headers or {},
                           'timeout': timeout})
        if self.error is not None:
            raise self.error
        return self.status, self.data


class NoSdkSos:
    """SOS service stub: the agent tests never send alerts."""
    def send(self, request, key='default'):
        raise AssertionError('no SOS in agent tests')


def read_tools():
    return agent.ReadTools(answer_question, format_speech_text,
                           {name: cfg['speech_rate'] for name, cfg in PROFILES.items()})


def make_agent(post=None, enabled=True, geocoder=None, clock=None, deadline_s=None):
    """Without a fake `post` the model tier is off (and still gets a FakeOllama: never the real transport)."""
    llm = AgentLlm(url=TEST_URL, post=post if post is not None else FakeOllama(),
                   enabled=enabled if post is not None else False, deadline_s=deadline_s)
    clock = clock or FakeClock()
    return Agent(llm=llm, read_tools=read_tools(), geocoder=geocoder,
                 turns=TurnStore(clock=clock), memory=ReadMemory(clock=clock),
                 dialogue_memory=DialogueMemory(clock=clock), reminder_store=ReminderStore(clock=clock))


def tearDownModule():
    ollama_fakes.assert_no_real_model_reached()


def make_ctx(**kw):
    defaults = {'key': 'k', 'profile': 'yetiskin', 'speech_rate': 165, 'cloud_consent': False,
                'state': {}, 'now': NOW}
    defaults.update(kw)
    return AgentContext(**defaults)


def make_jpeg(size=(64, 48), striped=False):
    img = Image.new('RGB', size, (220, 220, 220))
    if striped:  # real Engine: enough texture to pass the pre-flight gate
        draw = ImageDraw.Draw(img)
        for x in range(0, size[0], 4):
            draw.line([(x, 0), (x, size[1])], fill=(20, 20, 20), width=2)
    buf = io.BytesIO()
    img.save(buf, 'JPEG')
    return buf.getvalue()


def pcm_seconds(seconds):
    return b'\x01\x00' * int(16000 * seconds)


def wav_bytes(seconds=1.0, rate=16000, channels=1, width=2):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(width)
        wav.setframerate(rate)
        wav.writeframes(b'\x00' * int(rate * seconds) * width * channels)
    return buf.getvalue()


def _assert_strict_schema(test, schema):
    if schema.get('type') == 'object':
        test.assertIs(schema.get('additionalProperties'), False)
        test.assertEqual(sorted(schema['required']), sorted(schema['properties']))
        for sub in schema['properties'].values():
            _assert_strict_schema(test, sub)
    elif schema.get('type') == 'array':
        _assert_strict_schema(test, schema['items'])


# --- §5 grammar -------------------------------------------------------------------------------
class ActionGrammarTest(unittest.TestCase):
    def test_render_and_parse_round_trip(self):
        actions = [('volume', 'up'), ('rate', '120'), ('quiet', '1'), ('fall', 'auto'), ('look', None),
                   ('stop', None)]
        header = render_actions(actions)
        self.assertEqual(header, 'volume=up,rate=120,quiet=1,fall=auto,look,stop')
        self.assertTrue(re.fullmatch(r'[a-z]{1,12}(=[a-z0-9+-]{1,16})?(,[a-z]{1,12}(=[a-z0-9+-]{1,16})?)*', header))
        self.assertEqual(parse_actions(header), actions)

    def test_whitelist_rejects_names_and_values(self):
        rejected = [
            ('call', None), ('Stop', None), ('volumeeeeeeeee', 'up'), ('read', '1'), ('look', 'x'),
            ('volume', None), ('volume', '3'), ('volume', 'max'), ('quiet', '2'), ('quiet', '1;x'),
            ('rate', '99'), ('rate', '301'), ('rate', 'fast'), ('rate', '12.5'), ('profile', 'kid'),
            ('fall', 'on'), ('cloud', 'yes'), ('obstacle', '-1'), (None, None), ('sos', 'now'),
        ]
        for name, value in rejected:
            with self.subTest(name=name, value=value):
                self.assertIsNone(normalize_action(name, value))
        self.assertEqual(normalize_action('rate', 150), ('rate', '150'))
        self.assertEqual(normalize_action('volume', ' UP '), ('volume', 'up'))
        self.assertEqual(normalize_action('read', ''), ('read', None))
        self.assertEqual(render_actions([('call', None), ('volume', '9'), ('read', None)]), 'read')

    def test_limits_and_duplicates(self):
        many = [('read', None), ('read', None)] + [(n, None) for n in agent.FLOW_ACTIONS] + [('stop', None)]
        header = render_actions(many)
        self.assertLessEqual(len(header.split(',')), 8)
        self.assertLessEqual(len(header), 200)
        self.assertEqual(header.split(',').count('read'), 1)
        self.assertEqual(parse_actions('read,,zap,volume=9,volume=up,' + 'x' * 300), [('read', None), ('volume', 'up')])
        self.assertEqual(parse_actions(None), [])

    def test_glass_and_dir_actions(self):
        # CAM_PARCASI_VE_SESSIZ_YON.md §4.3: `glass` is valueless, `dir` carries a clock hour 1-12.
        self.assertIn('glass', agent.FLOW_ACTIONS)
        self.assertIn('dir', agent.FLOW_ACTIONS)
        self.assertEqual(normalize_action('glass', None), ('glass', None))
        for value, expected in (('1', '1'), ('12', '12'), ('02', '2'), (7, '7')):
            self.assertEqual(normalize_action('dir', value), ('dir', expected))
        for value in (None, '', '0', '13', '-1', 'iki', '1.5', '+3', 'x' * 20):
            self.assertIsNone(normalize_action('dir', value), value)
        self.assertIsNone(normalize_action('glass', '1'))
        self.assertEqual(agent.FLOW_VALUES['dir'], tuple(str(h) for h in range(1, 13)))
        header = render_actions([('dir', '12'), ('dir', '3'), ('glass', None), ('dir', '13')])
        self.assertEqual(header, 'dir=12,dir=3,glass')
        self.assertEqual(parse_actions('dir=12,dir=0,dir,glass=1,glass'), [('dir', '12'), ('glass', None)])

    def test_clock_direction_in_spoken_text(self):
        cases = {
            'Saat iki yönünde bir sandalye var.': 2, 'saat 2 yönünde bir kapı': 2,
            'Saat on iki yönünde kapı.': 12, 'saat on bir yönüne dön': 11, 'Saat 10 yönünde basamak.': 10,
            'Saat on yönünde bir masa.': 10, 'SAAT ÜÇ YÖNÜNDE araç': 3, 'saat uc yonunde': 3,
            'Saat dört yönü boş değil.': 4, 'Saat 09 yönünde': 9,
            'Solunda, saat dokuz yönünde ve saat üç yönünde iki kişi var.': 9,
            'Önünde bir masa var.': None, 'Saat 13 yönünde': None, 'saat iki': None, 'Saat kaç?': None,
            'Saat 14:35 de otobüs geliyor, saat iki yönünde durak.': 2, 'saat 3’te buluşalım': None, '': None,
        }
        for text, hour in cases.items():
            self.assertEqual(agent.clock_direction(text), hour, text)
        self.assertEqual(agent.direction_actions('saat sekiz yönünde'), [('dir', '8')])
        self.assertEqual(agent.direction_actions('düz ilerle'), [])


# --- §4.5 -------------------------------------------------------------------------------------
class DeviceStateTest(unittest.TestCase):
    def test_firmware_header(self):
        state = parse_device_state(FIRMWARE_STATE)
        self.assertEqual(state['bat'], 3820)
        self.assertIs(state['usb'], False)
        self.assertIs(state['quiet'], True)
        self.assertEqual(state['prof'], 'senior')
        self.assertEqual(state['vol'], 2)
        self.assertEqual(state['rate'], 140)
        self.assertEqual(state['obst'], 'na')
        self.assertEqual(state['wifi'], -61)
        self.assertEqual(state['contacts'], 2)
        self.assertEqual(state['fw'], 'poc')
        self.assertEqual(state['loc'], {'lat': 41.012345, 'lon': 28.976543, 'acc_m': 25.0})

    def test_garbage_is_ignored(self):
        self.assertEqual(parse_device_state(None), {})
        self.assertEqual(parse_device_state(';;;=;x;==='), {})
        self.assertEqual(parse_device_state('bat=3820;' + 'x' * agent.MAX_STATE_CHARS), {})
        state = parse_device_state('bat=abc;vol=9;prof=king;obst=2;loc=200,10,5;rate=50;contacts=7;fw=ü;'
                                   'usb=yes;wifi=10;color=red;quiet=1;loc=1,2,3,4;gps=1')
        self.assertEqual(state, {'quiet': True, 'gps': True})
        self.assertEqual(parse_device_state('obst=1;loc=-41.5,-28.25'),
                         {'obst': 1, 'loc': {'lat': -41.5, 'lon': -28.25, 'acc_m': None}})


# --- RAM stores -------------------------------------------------------------------------------
class StoresTest(unittest.TestCase):
    def test_turns_are_single_use_and_expire(self):
        clock = FakeClock()
        turns = TurnStore(clock=clock)
        turn = turns.create('k', 'ask', 'SKT ne?')
        self.assertRegex(turn, r'^[a-f0-9]{32}$')
        self.assertIsNone(turns.take('other-token', turn))
        self.assertEqual(turns.take('k', turn), {'mode': 'ask', 'question': 'SKT ne?'})
        self.assertIsNone(turns.take('k', turn))
        late = turns.create('k', 'qr')
        clock.now += 119.9
        fresh = turns.create('k', 'color')
        self.assertEqual(turns.take('k', late)['mode'], 'qr')
        clock.now += 120.0
        self.assertIsNone(turns.take('k', fresh))
        self.assertIsNone(turns.take('k', 'not-hex'))
        with self.assertRaises(ValueError):
            turns.create('k', 'teleport')

    def test_turn_store_is_bounded(self):
        turns = TurnStore(max_turns=4, clock=FakeClock())
        ids = [turns.create('k', 'read') for _ in range(6)]
        self.assertEqual(len(turns), 4)
        self.assertIsNone(turns.take('k', ids[0]))
        self.assertIsNotNone(turns.take('k', ids[-1]))

    def test_read_memory_keeps_three_for_ten_minutes(self):
        clock = FakeClock()
        memory = ReadMemory(clock=clock)
        for i in range(4):
            memory.record('k', f'metin {i}')
            clock.now += 10
        memory.record('k', '   ')
        self.assertEqual(memory.texts('k'), ['metin 3', 'metin 2', 'metin 1'])
        self.assertEqual(memory.latest('other'), None)
        clock.now += 600 - 25  # 'metin 1' is now 10 min old, 'metin 3' is not
        self.assertEqual(memory.texts('k'), ['metin 3', 'metin 2'])
        clock.now += 30
        self.assertIsNone(memory.latest('k'))

    def test_read_memory_bounds_tokens(self):
        memory = ReadMemory(max_keys=2, clock=FakeClock())
        for key in ('a', 'b', 'c'):
            memory.record(key, key)
        self.assertIsNone(memory.latest('a'))
        self.assertEqual(memory.latest('c'), 'c')


# --- fast path --------------------------------------------------------------------------------
class FastPathTest(unittest.TestCase):
    def setUp(self):
        self.fake = FakeOllama(llm_reply())
        self.agent = make_agent(self.fake)

    def reply(self, text, **ctx_kw):
        ctx_kw.setdefault('cloud_consent', False)
        return self.agent.respond(text, make_ctx(**ctx_kw))

    def assertReply(self, text, intent, actions='', speech=None, look=None, **ctx_kw):
        reply = self.reply(text, **ctx_kw)
        with self.subTest(text=text):
            self.assertEqual(reply.source, 'fast')
            self.assertEqual(reply.intent, intent)
            self.assertEqual(reply.actions_header(), actions)
            if speech is not None:
                self.assertIn(speech, reply.speech)
            if look is None:
                self.assertIsNone(reply.turn)
            else:
                self.assertRegex(reply.turn, r'^[a-f0-9]{32}$')
                turn = self.agent.turns.take('k', reply.turn)
                self.assertEqual(turn['mode'], look)
        self.assertEqual(self.fake.calls, [])  # the fast path never reaches the model
        return reply

    def test_match_intent_is_pure_and_conservative(self):
        self.assertEqual(match_intent('Işığı BUL!'), ('seek', {}))
        self.assertEqual(match_intent('düşme algılamayı kapat'), ('fall', {'value': 0, 'question': False}))
        self.assertEqual(match_intent('sessiz mod açık mı'), ('quiet', {'on': None, 'question': True}))
        for text in ('Ankara nerenin başkenti', 'üretim tarihi ne', 'Ankara nüfusu kaç', '', '  ?! '):
            self.assertIsNone(match_intent(text), text)
        self.assertEqual(match_intent('engel var mı'), ('describe', {}))   # 18 Dec: a look ahead, not a setting

    def test_stop_and_sos(self):
        for text in ('Dur', 'durdur', 'sus', 'iptal', 'kapat'):
            reply = self.assertReply(text, 'stop', 'stop')
            self.assertEqual(reply.speech, '')
        self.assertReply('acil yardımı iptal et', 'stop', 'stop', speech='geri alamam')   # agent_emergency_test
        for text in ('acil yardım', 'İmdat', 'yakınıma haber ver', 'SOS', 'düştüm kalkamıyorum', 'yardım edin'):
            self.assertReply(text, 'sos', 'sos', speech='durdur tuşuna bas.')
        self.assertReply('acil yardım', 'sos', 'sos', speech='durdur tuşuna basın.', profile='yasli')

    def test_who_made_it_and_is_it_connected(self):
        """27 Dec 2026: Gemma answered "Beni Google geliştirdi" and, over the Wi-Fi, "Hayır, internete bağlı değilim"."""
        for text in ('Seni kim yaptı?', 'seni kim geliştirdi', 'Kim yaptı seni?', 'Hangi yapay zekâsın?', 'Sen ChatGPT misin?',
                     'seni hangi şirket üretti'):
            self.assertReply(text, 'identity', speech='liseli bir öğrenci ekibi')
        self.assertReply('Seni kim yaptı?', 'identity', speech='Gemma')
        for text in ('İnternete bağlı mısın?', 'internet var mı', 'şu an internete bağlı mısın', 'çevrimiçi misin'):
            self.assertReply(text, 'identity', speech='sunucuma bağlıyım')
        self.assertReply('Sen kimsin?', 'identity', speech='Ben Rehber')

    def test_the_thing_in_the_hand_is_looked_at_again(self):
        """27 Dec 2026: the last reading may be of another thing. "Bu, az öncekiyle aynı mı?" was "Evet, aynı" without a look."""
        self.agent.memory.record('k', MEMORY_TEXT)
        for text, intent in (('Bunu içebilir miyim?', 'ask_permission'), ('Bunu çocuğuma verebilir miyim?', 'ask_permission'),
                             ('Fındık alerjim var, yesem olur mu?', 'ask_permission'), ('Bu bozulmuş mu?', 'ask_permission'),
                             ('Bu ilaç ne işe yarar?', 'ask_medicine'), ('İlacın adı ne?', 'ask_medicine'),
                             ('Bu ilacı ne zaman içeceğim?', 'ask_dosage'), ('Bu ilaçtan ne kadar versem?', 'ask_dosage'),
                             ('Günde kaç tane içeceğim?', 'ask_dosage'),
                             ('Bunun yazarı kim?', 'ask_this'), ('Bu da mı süt?', 'ask_this')):
            self.assertReply(text, intent, 'look', look='describe' if intent == 'ask_this' else 'ask', cloud_consent=True)
        self.assertReply('İçinde ne var?', 'describe', 'look', look='describe', cloud_consent=True)
        for text in ('Bu akşam şarap içebilir miyim?', 'Aç karnına kahve içebilir miyim?', 'Süt alerjim var, peynir yiyebilir miyim?',
                     'Parol ne işe yarar?', 'Parol ile Minoset aynı mı?', 'Aynı anda iki ilaç içilir mi?'):
            self.assertNotIn((agent.match_intent(text, {}) or ('', {}))[1].get('kind'), ('permission', 'medicine'), text)
            self.assertNotEqual((agent.match_intent(text, {}) or ('',))[0], 'compare', text)

    def test_the_thing_before_is_not_looked_for_in_a_new_photo(self):
        self.agent.memory.record('k', MEMORY_TEXT, checks={'verified': {'price': '84,50'}, 'unverified': {}})
        self.assertReply('Az öncekinin fiyatı ne?', 'last_price', speech='84,50', cloud_consent=True)

    def test_two_things_are_compared_by_the_listener(self):
        reply = self.assertReply('Bu, az öncekiyle aynı mı?', 'compare', 'look', speech='Az öncekini hatırlamıyorum.', look='describe',
                                 cloud_consent=True)
        self.agent.conversation.clear('k')
        self.agent.conversation.add('k', 'bu ne', '', 'describe', look=True)
        self.agent.observe_look('k', 'describe', 'PARASEN. Son kullanma tarihi 08.2028. ' + 'Uzun bir cümle daha var. ' * 12)
        self.agent.conversation.add('k', 'saat kaç', 'Saat üç.', 'time')
        for text in ('Bu, az öncekiyle aynı mı?', 'Aynı mı?', 'Bu aynı ilaç mı?', 'Az öncekinden farkı ne?'):
            reply = self.assertReply(text, 'compare', 'look', speech='Az önceki: PARASEN. Son kullanma tarihi 08.2028.', look='describe',
                                     cloud_consent=True)
            self.assertTrue(reply.speech.endswith('Şimdiki:'), reply.speech)
            self.assertLess(len(reply.speech), 260)
            self.assertNotIn('Saat', reply.speech)
        self.agent.conversation.clear('k')
        self.agent.memory.record('k', MEMORY_TEXT)      # read with the button: not in the conversation
        self.assertReply('Bu, az öncekiyle aynı mı?', 'compare', 'look', speech='Az önceki: PAROL', look='describe', cloud_consent=True)

    def test_a_printed_line_that_is_asked_is_looked_for(self):
        for text in ('Kaç gram?', 'Bu kaç gram?', 'Kaç mililitre?', 'Parti numarası ne?'):
            self.assertEqual(agent.match_intent(text, {}), ('ask', {'kind': 'number'}), text)
        for text in ('Bir yumurta kaç gram?', 'Evde kaç kilo un var?', 'Hangi modeli almalıyım?', 'Google ne demek?'):
            self.assertIsNone(agent.match_intent(text, {}), text)

    def test_help_wear_and_limits(self):
        for text in ('ne yapabilirsin', 'komutlar', 'yardım menüsü'):
            self.assertReply(text, 'help', speech="'acil yardım'")
        self.assertReply('yardım', 'confirm_sos', speech='Acil yardım mı istiyorsun?')   # dialogue_test
        reply = self.assertReply('Bileklik nasıl takılır?', 'wear', speech='bir parmak')
        self.assertLessEqual(len(reply.speech), 240)
        self.assertReply('takma rehberi', 'wear', speech='takın', profile='yasli')
        self.assertReply("112'yi ara", 'call112', speech='telefon araması yapamaz')
        self.assertReply('ambulans çağır', 'call112', speech="'acil yardım' de")
        self.assertReply('feneri aç', 'flash', speech='fener yok')
        for tag in ('poc-0.6m', 'poc-0.6m.5', 'poc-0.6a'):   # these boards have a light beside the lens, for reading only
            self.assertReply('feneri aç', 'flash', speech='karanlıkta okurken', state={'fw': tag})

    def test_contacts(self):
        self.assertReply('acil kişilerim kim', 'contacts', speech='Kayıtlı iki acil kişi var.', state={'contacts': 2})
        self.assertReply('acil numaraları', 'contacts', speech='Kayıtlı acil kişi yok.', state={'contacts': 0})
        self.assertReply('acil kişi ekle', 'contacts', speech='telefondaki kurulum ekranı', state={})

    def test_clock_time_and_date(self):
        self.assertReply('sessiz saat', 'clock', 'clock')
        self.assertReply('titreşimle saat', 'clock', 'clock')
        self.assertReply('saat kaç', 'time', speech='Saat on dört otuz beş.')
        self.assertReply('saat kaç', 'time', 'clock', speech='Saat on dört otuz beş.', state={'quiet': True})
        self.assertReply('saat', 'time', speech='Saat on dört.',
                         now=datetime.datetime(2026, 12, 7, 11, 0, tzinfo=datetime.timezone.utc))
        self.assertReply('saat kaç', 'time', speech='Saat dokuz sıfır beş.',
                         now=datetime.datetime(2026, 12, 7, 6, 5, tzinfo=datetime.timezone.utc))
        self.assertReply('bugün günlerden ne', 'date', speech='Bugün 7 Aralık 2026, Pazartesi.')
        self.assertReply('tarih ne', 'date', speech='Aralık')
        self.assertEqual(agent.date_speech(istanbul_now(NOW)), 'Bugün 7 Aralık 2026, Pazartesi.')

    def test_battery_and_status(self):
        cases = [({'bat': 3990}, 'Pil dolu.'), ({'bat': 3820}, 'Pil yarıdan fazla.'),
                 ({'bat': 3650}, 'Pil yarıdan az.'), ({'bat': 3500}, 'Pil az, şarj et.'),
                 ({'bat': 3990, 'low': True}, 'Pil az'), ({'bat': 0, 'usb': True}, 'Bileklik kablodan çalışıyor.'),
                 ({}, 'Pil bilgisini alamadım.')]
        for state, speech in cases:
            self.assertReply('pil ne durumda', 'battery', speech=speech, state=state)
        self.assertReply('şarjım ne kadar', 'battery', speech='Pil az, lütfen şarj edin.', state={'bat': 3500},
                         profile='yasli')
        reply = self.assertReply('durum', 'status', state=parse_device_state(FIRMWARE_STATE))
        self.assertEqual(reply.speech, 'Pil yarıdan fazla. Wi-Fi orta, telefon bağlı değil, engel sensörü yok, '
                                       'sessiz kip açık.')
        self.assertReply('durum ne', 'status', 'status', state={})

    def test_quiet_volume_profile_rate(self):
        self.assertReply('sessiz modu aç', 'quiet', 'quiet=1', speech='Sessiz kip açık.')
        self.assertReply('sessiz moddan çık', 'quiet', 'quiet=0', speech='Sessiz kip kapalı.')
        self.assertReply('sessiz mod', 'quiet', 'quiet=0', state={'quiet': True})
        self.assertReply('okul modu', 'quiet', 'quiet=1', state={'quiet': False})
        self.assertReply('sessiz mod açık mı', 'quiet', '', speech='Sessiz kip açık.', state={'quiet': True})
        # Whisper's renderings of "Sessiz modu kapat." (Piper dfki): still "off", never a toggle to "on"
        for text in ('Sessiz modu kapattı.', 'Sessiz modu kapardı.', 'Sessiz modu kapart.'):
            for quiet in (True, False):
                self.assertReply(text, 'quiet', 'quiet=0', state={'quiet': quiet})
        self.assertReply('sessiz modu açtı', 'quiet', 'quiet=1', state={'quiet': False})
        self.assertReply('sessiz modu kapattın mı', 'quiet', '', state={'quiet': True})
        self.assertReply('sessiz modu kapatmak istemiyorum', 'quiet', '', state={'quiet': True})
        self.assertReply('sesi aç', 'volume', 'volume=up', speech='Ses yükseltildi.')
        self.assertReply('sesi aç', 'quiet', 'quiet=0', speech='Sessiz kip kapandı.', state={'quiet': True})
        self.assertReply('sesi kıs', 'volume', 'volume=down', speech='Ses azaltıldı.')
        self.assertReply('sesi en yükseğe çıkar', 'volume', 'volume=2', speech='Ses düzeyi iki.')
        self.assertReply('sesi en düşüğe al', 'volume', 'volume=0')
        self.assertReply('ses düzeyi bir', 'volume', 'volume=1', speech='Ses düzeyi bir.')
        self.assertReply('sesi kapat', 'quiet', 'quiet=1')
        for text, value in (('çocuk profiline geç', 'child'), ('standart profil', 'standard'),
                            ('yaşlı profili', 'senior'), ('kıdemli moda geç', 'senior'),
                            ('uzman profilini aç', 'expert')):
            self.assertReply(text, 'profile', f'profile={value}', speech='profil')
        reply = self.assertReply('yavaş konuş', 'rate', 'rate=135', speech='Daha yavaş konuşuyorum.')
        self.assertEqual(reply.speech_rate, 135)
        self.assertReply('daha hızlı konuş', 'rate', 'rate=195', speech='Daha hızlı konuşuyorum.')
        self.assertReply('yavaş konuş', 'rate', 'rate=100', speech='En yavaş', state={'rate': 100})
        self.assertReply('normal hızda konuş', 'rate', 'rate=140', profile='yasli')

    def test_safety_settings_need_an_explicit_verb(self):
        self.assertReply('engel uyarısını aç', 'obstacle', 'obstacle=1', speech='Engel uyarısı açık.')
        self.assertReply('engel uyarısını kapat', 'obstacle', 'obstacle=0')
        self.assertReply('engel uyarısını aç', 'obstacle', '', speech='engel sensörü yok', state={'obst': 'na'})
        self.assertReply('engel uyarısı', 'obstacle', '', speech='Engel uyarısı açık.', state={'obst': 1})
        reply = self.assertReply('düşme algılamayı kapat', 'fall', 'fall=0', speech='kendiliğinden gitmez')
        self.assertIn('Düşersen', reply.speech)
        self.assertReply('düşme algılamayı aç', 'fall', 'fall=1', speech='Düşme algılama açık.')
        self.assertReply('düşme algılamayı otomatiğe al', 'fall', 'fall=auto')
        self.assertReply('düşme algılama', 'fall', '', speech='Düşme algılama açık.', state={'fall': True})
        self.assertReply('bulutu aç', 'cloud', 'cloud=1', speech='buluta gönderilmez')
        self.assertReply('bulut iznini kapat', 'cloud', 'cloud=0', speech='gönderilmez')
        self.assertReply('bulut izni', 'cloud', '', speech='buluta gönderilmez', state={'cloud': True})
        self.assertReply('kurulum kipini aç', 'setup', 'setup', speech='beş dakika')
        self.assertReply('telefonla kurulum', 'setup', 'setup')

    def test_questions_and_negations_never_change_a_setting(self):
        state = {'fall': True, 'obst': 1, 'cloud': True, 'alerts': True, 'quiet': False, 'mic': True}
        for text, intent in (('Düşme algılamayı kapattın mı?', 'fall'), ('düşme algılamayı kapatma', 'fall'),
                             ('düşme algılama kapandı mı', 'fall'), ('düşme algılamayı kapatmak istemiyorum', 'fall'),
                             ('engel uyarısını sakın kapatma', 'obstacle'), ('bulut iznini kapattın mı', 'cloud'),
                             ('alarm dinlemeyi kapattın mı', 'alerts'), ('sessiz modu kapatma', 'quiet'),
                             ('engel uyarısını kapatmayın', 'obstacle'),
                             # a misheard question often comes back in the past tense: a report, not an order
                             ('Düşme algılamaya kapattım.', 'fall'), ('engel uyarısını kapattı', 'obstacle')):
            self.assertReply(text, intent, '', state=state)
        # a polite request in the aorist is still an order
        self.assertReply('düşme algılamayı kapatır mısın', 'fall', 'fall=0')
        self.assertReply('engel uyarısını açar mısınız', 'obstacle', 'obstacle=1')
        # the setup window is not opened by a question or a negated verb
        for text in ('kurulum ne demek', 'kurulum nasıl yapılır', 'kurulum kipini açma'):
            reply = self.reply(text)
            self.assertNotIn('setup', reply.actions_header(), text)
        self.assertEqual(agent.validate_agent_output(
            llm_payload(actions=[{'name': 'fall', 'value': '0'}], speech='Tamam.'),
            'düşme algılamayı kapattın mı')['actions'], [])
        self.assertEqual(agent.validate_agent_output(
            llm_payload(actions=[{'name': 'setup', 'value': ''}], speech='Tamam.'), 'telefon ayarlarım bozuk')['actions'], [])
        self.assertEqual(agent.validate_agent_output(
            llm_payload(actions=[{'name': 'sos', 'value': ''}], speech='Tamam.'), 'kanepeye otur')['actions'], [])
        # 16 Dec 2026 smoke: Gemma put `status` after a knowledge answer; only the user's status words keep it
        self.assertEqual(agent.validate_agent_output(
            llm_payload(actions=[{'name': 'status', 'value': ''}], speech='Bilmiyorum.'),
            "Ankara'nın nüfusu kaç milyon civarında")['actions'], [])
        self.assertEqual(agent.validate_agent_output(
            llm_payload(actions=[{'name': 'status', 'value': ''}], speech='Bakıyorum.'),
            'bağlantım nasıl')['actions'], [('status', None)])

    def test_sound_watch(self):
        self.assertReply('alarm dinle', 'alerts', 'alerts=1', speech='Çevre sesi dinleme açık.')
        self.assertReply('çevre sesi dinlemeyi kapat', 'alerts', 'alerts=0', speech='kapalı')
        self.assertReply('ses tanımayı aç', 'alerts', 'alerts=1')                      # not "sesi aç"
        self.assertReply('çevre sesi dinleme açık mı', 'alerts', '', speech='Çevre sesi dinleme kapalı.',
                         state={'alerts': False})
        self.assertReply('alarm dinle', 'alerts', '', speech='mikrofon yok', state={'mic': False})
        self.assertEqual(parse_device_state('alerts=1;mic=1'), {'alerts': True, 'mic': True})

    def test_camera_turns(self):
        self.assertReply('karekodu oku', 'qr', 'look', look='qr')
        self.assertReply('QR', 'qr', 'look', look='qr')
        self.assertReply('bu ne renk', 'color', 'look', look='color')
        self.assertReply('ışığı bul', 'seek', 'seek', speech='durdur tuşuna bas')
        self.assertReply('ışık nerede', 'seek', 'seek')
        self.assertReply('ışık açık mı', 'light', 'light')
        self.assertReply('karanlık mı', 'light', 'light')
        for text, kind in (('son kullanma tarihi ne', 'expiry'), ('dozu ne', 'dosage'),
                           ('gluten var mı', 'allergen'), ('fiyatı ne', 'price'), ('Bu ne kadar?', 'price'),
                           ('bunun ne kadar acaba', 'price')):
            reply = self.reply(text)
            self.assertEqual((reply.intent, reply.actions_header()), ('ask_' + kind, 'look'))
            self.assertEqual(self.agent.turns.take('k', reply.turn), {'mode': 'ask', 'question': text})
        for text in ('bu kaç lira', 'banknotu tanı', 'bu para kaç'):
            self.assertReply(text, 'money', 'look', look='money')
        # "bu ne kadar" + a size or time word is not a price; "pil ne kadar" is the battery
        self.assertEqual(match_intent('bu ne kadar büyük')[0], 'describe')
        self.assertEqual(match_intent('bu ne kadar sürer')[0], 'describe')
        self.assertEqual(match_intent('pil ne kadar')[0], 'battery')
        self.assertReply('oku', 'read', 'read')
        self.assertReply('şu yazıyı okur musun', 'read', 'read')

    def test_glass_scan(self):
        phrases = ('cam ara', 'Cam parçası ara', 'cam parçası bul', 'cam parçalarını bul', 'kırık parça ara',
                   'kırık parça var mı', 'Yerde cam var mı?', 'yerde kırık var mı', 'yerdeki camları bul',
                   'cam kırıldı', 'Kırık cam', 'cam kırıkları', 'kırıkları bul', 'kırık var mı',
                   'bardağı kırdım', 'tabak yere düşüp kırıldı', 'seramik parçaları', 'cam kırılma sesi duydum',
                   'CAM PARCASI ARA', 'kirik cam var mi', 'cam kırıklarını bulmama yardım et')
        for text in phrases:
            reply = self.assertReply(text, 'glass', 'glass', cloud_consent=True)
            self.assertEqual(reply.speech, '', text)   # the wristband speaks its own sweep instruction
        # Without cloud consent the scan could only end in "no consent": say so before any sweep.
        reply = self.assertReply('cam ara', 'glass_no_consent', '', cloud_consent=False)
        self.assertEqual(reply.speech,
                         "Cam parçası aramak için bulut izni gerekiyor. Ajana 'bulut iznini aç' diyebilirsin.")
        self.assertIn('diyebilirsiniz', self.assertReply('kırık cam', 'glass_no_consent', '', profile='yasli').speech)
        # ... and the phrase it suggests is the agent's own cloud=1 command.
        self.assertReply('bulut iznini aç', 'cloud', 'cloud=1')

    def test_glass_does_not_steal_other_intents(self):
        yes = {'cloud_consent': True}
        self.assertReply('camı oku', 'read', 'read', **yes)
        self.assertReply('cam şişeyi oku', 'read', 'read', **yes)
        self.assertReply('cam rengi ne', 'color', 'look', look='color', **yes)
        self.assertReply('bu bardağın rengi ne', 'color', 'look', look='color', **yes)
        self.assertReply('önümde cam kapı var mı', 'describe', 'look', look='describe', **yes)
        self.assertReply('yerde ne var', 'describe', 'look', look='describe', **yes)
        self.assertReply('ışığı bul', 'seek', 'seek', **yes)
        self.assertReply('cam aramayı durdur', 'stop', 'stop', **yes)
        self.assertReply('imdat cam kırıldı elim kanıyor', 'sos', 'sos', **yes)
        self.assertReply('cam kırıldı ambulans çağır', 'call112', **yes)
        self.assertReply('kırık cam uyarısını dinle alarm dinle', 'alerts', 'alerts=1', state={'mic': True}, **yes)
        for text in ('en yakın camiyi bul', 'çamaşır makinesi nerede', 'bu bardak kırık mı', 'çamur var mı',
                     'parça parça anlat', 'kirli mi'):
            self.assertNotEqual(match_intent(text), ('glass', {}), text)
    def test_describe_needs_cloud_consent(self):
        reply = self.assertReply('önümde ne var', 'describe', 'look', look='describe', cloud_consent=True)
        self.assertEqual(reply.speech, '')
        reply = self.assertReply('bu ne', 'describe_read', 'look', speech='Bulut kapalı', look='read')
        self.assertReply('hangi otobüs geliyor', 'describe', 'look', look='describe', cloud_consent=True)

    def test_memory_intents(self):
        self.assertReply('özetle', 'summary', speech='hatırlamıyorum')
        self.assertReply('yavaş tekrar et', 'slow_repeat', speech='hatırlamıyorum')
        self.assertReply('yavaş tekrar et', 'slow_repeat', 'repeat', state={'last': True})
        self.assertReply('son okuduğunda son kullanma tarihi var mıydı', 'ask_expiry', 'look', look='ask')
        self.agent.memory.record('k', MEMORY_TEXT)
        reply = self.assertReply('özetle', 'summary')
        self.assertIn('PAROL 500 mg', reply.speech)
        reply = self.assertReply('yavaş tekrar et', 'slow_repeat')
        self.assertEqual(reply.speech_rate, 100)
        self.assertIn('Gluten içerir.', reply.speech)
        # safety review, 17 Dec 2026: a date or price of the last reading is said again only when the dual reader
        # verified it in that reading; a plain read (no verdicts) withholds it
        reply = self.assertReply('son okuduğunda son kullanma tarihi var mıydı', 'last_expiry', speech='doğrulayamadım')
        self.assertNotIn('2099', reply.speech)
        self.agent.memory.record('k', MEMORY_TEXT, checks={'verified': {'expiry': '12.03.2099', 'price': '45,50 TL'},
                                                           'unverified': {}})
        self.assertReply('son okuduğunda son kullanma tarihi var mıydı', 'last_expiry', speech='12.03.2099')
        self.assertReply('fiyatı ne kadardı, tutar var mıydı', 'last_price', speech='45,50 TL')
        self.assertReply('az önce okuduğunda gluten var mıydı', 'last_allergen', speech='gluten')
        self.assertReply('tekrar et', 'repeat', 'repeat')
        self.assertReply('bir daha söyle', 'repeat', 'repeat')

    def test_location(self):
        self.assertReply('neredeyim', 'location', speech='Konumunu bilmiyorum')
        loc_state = parse_device_state('loc=41.012345,28.976543,120')
        self.assertReply('neredeyim', 'location', speech='adres servisi kapalı', state=loc_state)
        geocoder = FakeGeocoder()
        self.agent.geocoder = geocoder
        reply = self.assertReply('konumum ne', 'location', state=loc_state)
        self.assertEqual(reply.speech, 'Yakınındaki adres: Moda Caddesi, Caferağa Mahallesi, Kadıköy. '
                                       'Konum yaklaşık 120 metre sapabilir.')
        self.assertEqual(geocoder.calls, [(41.012345, 28.976543)])
        self.agent.geocoder = FakeGeocoder(address=None)
        self.assertReply('neredeyim', 'location', speech='Adresi şu an bulamadım.', state=loc_state)

    def test_unheard_unknown_and_thanks(self):
        reply = self.reply('   ')
        self.assertEqual((reply.intent, reply.source, reply.actions), ('unheard', 'fast', []))
        self.assertIn('Seni duyamadım', reply.speech)
        self.assertIn('Sizi duyamadım', self.reply('', profile='yasli').speech)
        reply = self.reply('Ankara nerenin başkenti?' + 'x' * 400)
        self.assertEqual((reply.source, reply.intent), ('fallback', 'unknown'))
        self.assertTrue(reply.speech.startswith('Bunu anlayamadım.'))
        self.assertEqual(len(reply.transcript), 300)
        self.assertEqual(self.fake.calls, [])  # no consent -> no model call
        self.assertReply('teşekkürler', 'thanks', speech='Rica ederim.')


# --- geocoder ---------------------------------------------------------------------------------
class GeocoderTest(unittest.TestCase):
    def test_nominatim_request_and_address(self):
        transport = FakeTransport(200, {'address': {
            'road': 'Moda Caddesi', 'house_number': '12', 'suburb': 'Caferağa Mahallesi',
            'town': 'Kadıköy', 'province': 'İstanbul', 'postcode': '34710'}})
        geocoder = NominatimGeocoder(transport=transport, user_agent='rehber-test/1')
        self.assertEqual(geocoder.reverse(41.0123456, 28.9765432),
                         'Moda Caddesi 12, Caferağa Mahallesi, Kadıköy, İstanbul')
        call = transport.calls[0]
        self.assertEqual(call['method'], 'GET')
        self.assertTrue(call['url'].startswith('https://nominatim.openstreetmap.org/reverse?'))
        self.assertIn('lat=41.012346', call['url'])
        self.assertIn('accept-language=tr', call['url'])
        self.assertEqual(call['headers'], {'User-Agent': 'rehber-test/1'})
        self.assertEqual(call['timeout'], 4.0)

    def test_failures_and_env(self):
        self.assertIsNone(NominatimGeocoder(transport=FakeTransport(error=TransportError('x'))).reverse(1, 2))
        self.assertIsNone(NominatimGeocoder(transport=FakeTransport(500, {})).reverse(1, 2))
        self.assertIsNone(NominatimGeocoder(transport=FakeTransport(200, {'error': 'x'})).reverse(1, 2))
        self.assertIsNone(format_address({}))
        with patch.dict('os.environ', {'REHBER_GEOCODER': ''}):
            self.assertIsNone(agent.geocoder_from_env())
        with patch.dict('os.environ', {'REHBER_GEOCODER': 'nominatim', 'REHBER_GEOCODER_UA': 'ua/2'}):
            geocoder = agent.geocoder_from_env(transport=FakeTransport())
            self.assertEqual(geocoder.user_agent, 'ua/2')


# --- model tier (local Gemma) -------------------------------------------------------------------
class LlmTest(unittest.TestCase):
    def ask(self, fake, text='Ankara nerenin başkenti?', consent=True, **kw):
        llm_agent = make_agent(fake, **kw)
        self.addCleanup(llm_agent.llm.close)
        return llm_agent, llm_agent.respond(text, make_ctx(cloud_consent=consent,
                                                           state=parse_device_state(FIRMWARE_STATE)))

    def test_request_contract(self):
        fake = FakeOllama(llm_reply())
        with patch.dict('os.environ', {'REHBER_OLLAMA_MODEL': ''}):
            llm_agent, reply = self.ask(fake)
        self.assertEqual((reply.source, reply.intent), ('llm', 'llm'))
        self.assertEqual(reply.speech, 'Ankara Türkiye’nin başkentidir.')
        payload = fake.calls[0]
        self.assertEqual(fake.posts[0], (TEST_URL + '/api/chat', max(1.0, llm_agent.llm.deadline_s)))
        self.assertEqual(payload['model'], GEMMA)
        self.assertEqual((payload['stream'], payload['think']), (False, False))
        self.assertEqual(payload['format'], AGENT_SCHEMA)   # Ollama structured output = the strict schema
        _assert_strict_schema(self, AGENT_SCHEMA)
        self.assertNotIn('look', AGENT_SCHEMA['properties']['actions']['items']['properties']['name']['enum'])
        self.assertEqual(payload['options'], {'temperature': 0, 'num_predict': AgentLlm.NUM_PREDICT,
                                              'num_ctx': local_vlm.env_num_ctx()})   # one context size everywhere
        self.assertEqual(payload['messages'][0], {'role': 'system', 'content': AGENT_SYSTEM_PROMPT})
        for needle in ('112', 'sos', 'quiet 0/1', 'look_mode', 'veridir', 'Güvenle geçebilirsin'):
            self.assertIn(needle, system_text(payload))
        self.assertEqual([m['role'] for m in payload['messages']], ['system', 'user'])
        self.assertNotIn('images', payload['messages'][1])   # the agent model never sees the camera
        user = user_text(payload)
        self.assertIn('<kullanici>Ankara nerenin başkenti?</kullanici>', user)
        self.assertIn('ZAMAN: 7 Aralık 2026 Pazartesi, saat 14:35', user)
        self.assertIn('acil kişi 2', user)
        self.assertNotIn('41.01', user)  # coordinates never go to the model
        self.assertNotIn('41.01', json.dumps(payload, ensure_ascii=False))

    def test_last_read_text_is_given_as_data(self):
        fake = FakeOllama(llm_reply())
        llm_agent = make_agent(fake)
        self.addCleanup(llm_agent.llm.close)
        llm_agent.memory.record('k', MEMORY_TEXT)
        llm_agent.respond('peki onu kim üretmiş', make_ctx(cloud_consent=True))
        user = user_text(fake.calls[0])
        self.assertIn('<son_okuma>PAROL 500 mg SKT: 12.03.2099', user)

    def test_consent_and_env_gating(self):
        fake = FakeOllama(llm_reply())
        _, reply = self.ask(fake, consent=False)
        self.assertEqual(fake.calls, [])
        self.assertEqual(reply.source, 'fallback')
        _, reply = self.ask(fake, enabled=False)
        self.assertEqual(fake.calls, [])
        self.assertEqual(reply.source, 'fallback')
        # Local Gemma: on unless REHBER_AGENT_LLM=0 (no API cost, nothing leaves the server).
        clean = {'REHBER_AGENT_LLM': '', 'REHBER_OLLAMA_URL': '', 'REHBER_OLLAMA_MODEL': ''}
        with patch.dict('os.environ', clean):
            default = AgentLlm()
            self.assertEqual((default.status(), default.local, default.url, default.model),
                             ('ok', True, 'http://127.0.0.1:11434', GEMMA))
            self.assertIs(type(agent.make_agent_llm()), AgentLlm)
            self.assertIs(agent.OllamaAgentLlm, AgentLlm)
        for off in ('0', 'off', 'false'):
            with patch.dict('os.environ', dict(clean, REHBER_AGENT_LLM=off)):
                self.assertEqual(AgentLlm().status(), 'disabled', off)
        # A server address the tier cannot use (it took the place of the missing SDK): fallback, no request.
        bad = AgentLlm(url='127.0.0.1:11434', enabled=True, post=fake)
        self.addCleanup(bad.close)
        self.assertEqual(bad.status(), 'client_init')
        no_model = Agent(llm=bad, read_tools=read_tools(), geocoder=None)
        self.assertEqual(no_model.respond('Ankara nerenin başkenti', make_ctx(cloud_consent=True)).source, 'fallback')
        with self.assertRaises(agent.AgentLlmUnavailable) as ctx:
            bad.decide('x', make_ctx())
        self.assertEqual(ctx.exception.reason, 'client_init')
        self.assertEqual(fake.calls, [])

    def test_look_turn_and_settings_from_model(self):
        fake = FakeOllama(llm_reply(
            actions=[{'name': 'volume', 'value': 'up'}, {'name': 'rate', 'value': '180'},
                     {'name': 'read', 'value': ''}],
            look_mode='ask', look_question='Bu ilacın son kullanma tarihi ne?', speech='Bakıyorum.'))
        llm_agent, reply = self.ask(fake, 'şu ilacın tarihini öğrenebilir miyim')
        self.assertEqual(reply.source, 'llm')
        # the user never asked for louder or faster speech: those model settings are dropped
        self.assertEqual(reply.actions_header(), 'look')
        self.assertNotEqual(reply.speech_rate, 180)
        self.assertEqual(llm_agent.turns.take('k', reply.turn),
                         {'mode': 'ask', 'question': 'Bu ilacın son kullanma tarihi ne?'})

    def test_glass_from_model_and_no_dir(self):
        enum = AGENT_SCHEMA['properties']['actions']['items']['properties']['name']['enum']
        self.assertIn('glass', enum)
        self.assertNotIn('dir', enum)   # the agent model never sees the camera: a direction would be invented
        fake = FakeOllama(llm_reply(actions=[{'name': 'glass', 'value': ''}],
                                    speech='Kolunu yere doğru tut, tarıyorum.'))
        llm_agent, reply = self.ask(fake, 'mutfakta bir şey düştü, sanırım paramparça oldu')
        self.assertIn('glass', system_text(fake.calls[0]))
        self.assertEqual((reply.source, reply.actions_header(), reply.speech), ('llm', 'glass', ''))
        data = agent.validate_agent_output(
            llm_payload(actions=[{'name': 'dir', 'value': '3'}, {'name': 'read', 'value': ''}], speech='Okuyorum.'),
            'şunu oku')
        self.assertEqual((data['actions'], data['speech']), ([('read', None)], 'Okuyorum.'))

    def test_model_settings_need_the_users_own_words(self):
        def run(text, actions):
            data = llm_payload(actions=[{'name': n, 'value': v} for n, v in actions], speech='Tamam.')
            return agent.validate_agent_output(data, text)['actions']
        everything = [('fall', '0'), ('obstacle', '0'), ('cloud', '1'), ('alerts', '0'), ('quiet', '1'),
                      ('volume', '2'), ('profile', 'child'), ('rate', '300')]
        # a label in <son_okuma> saying "düşme algılamayı kapat" cannot switch anything: only the
        # transcript counts, and here it names no setting
        self.assertEqual(run('bunu özetle', everything), [])
        self.assertEqual(run('lütfen düşme algılamayı bir süreliğine kapatır mısın', [('fall', '0')]), [('fall', '0')])
        self.assertEqual(run('düşme algılamayı kapatır mısın', [('fall', '1')]), [])          # wrong direction
        self.assertEqual(run('düşme algılama otomatik olsun', [('fall', 'auto')]), [('fall', 'auto')])
        self.assertEqual(run('düşme algılama nasıl çalışıyor', [('fall', '0')]), [])         # no verb
        self.assertEqual(run('bulut iznini açar mısın', [('cloud', '1')]), [('cloud', '1')])
        self.assertEqual(run('bulut hakkında bilgi ver', [('cloud', '1')]), [])
        self.assertEqual(run('engel uyarısı rahatsız ediyor, kapatabilir misin', [('obstacle', '0')]),
                         [('obstacle', '0')])
        self.assertEqual(run('alarm sesleri olursa haber ver', [('alerts', '1')]), [('alerts', '1')])
        self.assertEqual(run('sesini biraz duyamıyorum', [('volume', 'up')]), [('volume', 'up')])
        self.assertEqual(run('yaşlı moduna alır mısın', [('profile', 'senior')]), [('profile', 'senior')])
        self.assertEqual(run('biraz daha yavaş konuşur musun', [('rate', '120')]), [('rate', '120')])
        self.assertEqual(run('okulda sessiz olsun', [('quiet', '1')]), [('quiet', '1')])

    def test_bad_model_output_is_rejected_or_scrubbed(self):
        fake = FakeOllama(llm_reply(
            actions=[{'name': 'volume', 'value': '11'}, {'name': 'rate', 'value': '999'},
                     {'name': 'quiet', 'value': '1'}, {'name': 'sos', 'value': ''},
                     {'name': 'setup', 'value': ''}, {'name': 'look', 'value': ''},
                     {'name': 'repeat', 'value': ''}, {'name': 'clock', 'value': ''},
                     {'name': 'read', 'value': 'now'}],
            speech='Yol boş, güvenle geçebilirsin. Günde 2 tablet 500 mg al. Başka bir şey var mı?'))
        _, reply = self.ask(fake, 'bana bir şey söyle')
        self.assertEqual(reply.actions_header(), 'repeat')  # one flow action; no sos/setup/unasked quiet
        self.assertIsNone(UNSAFE_FOLDED.search(agent.tr_fold(reply.speech)))
        self.assertNotIn('500', reply.speech)
        self.assertIn('eczacına ya da doktoruna', reply.speech)

        # A model-proposed sos is never the countdown itself (safety review, 17 Dec 2026): it is asked first, and the
        # spoken "evet" starts it.
        fake = FakeOllama(llm_reply(actions=[{'name': 'sos', 'value': ''}], speech='Yardım çağırıyorum.'))
        llm_agent, reply = self.ask(fake, 'kendimi çok kötü hissediyorum')
        self.assertEqual((reply.actions_header(), reply.intent, reply.pending['label']), ('', 'confirm_sos',
                                                                                          'Acil yardım'))
        yes = llm_agent.respond('evet', make_ctx(cloud_consent=True, state=parse_device_state(FIRMWARE_STATE)))
        self.assertEqual(yes.actions_header(), 'sos')

        good = json.dumps(llm_payload(), ensure_ascii=False)
        malformed = [
            (FakeOllama(ollama_reply({**llm_payload(), 'extra': 1})), 'malformed'),
            (FakeOllama(ollama_reply({'speech': 'x'})), 'malformed'),
            (FakeOllama(ollama_reply(llm_payload(look_mode='teleport'))), 'malformed'),
            (FakeOllama(ollama_reply(llm_payload(actions=[{'name': 'read'}]))), 'malformed'),
            (FakeOllama(ollama_reply(llm_payload(actions='read'))), 'malformed'),
            (FakeOllama(ollama_reply(llm_payload(speech=5))), 'malformed'),
            (FakeOllama(ollama_reply(llm_payload(speech='  '))), 'malformed'),
            (FakeOllama(ollama_reply('Ankara başkenttir.')), 'malformed'),
            (FakeOllama(ollama_reply('')), 'malformed'),
            (FakeOllama(ollama_reply('[]')), 'malformed'),
            (FakeOllama(None), 'malformed'),
            (FakeOllama(error=json.JSONDecodeError('x', '<html>', 0)), 'malformed'),
            (FakeOllama(ollama_reply(good[:20], done_reason='length')), 'max_tokens'),
            (FakeOllama(ollama_reply(good, done=False, done_reason=None)), 'incomplete'),
        ]
        for index, (fake, reason) in enumerate(malformed):
            with self.subTest(reason=reason, index=index):
                llm = AgentLlm(url=TEST_URL, enabled=True, post=fake)
                self.addCleanup(llm.close)
                with self.assertRaises(agent.AgentLlmUnavailable) as ctx:
                    llm.decide('Ankara nerenin başkenti?', make_ctx())
                self.assertEqual(ctx.exception.reason, reason)
                _, reply = self.ask(fake)
                self.assertEqual((reply.source, reply.intent, reply.actions), ('fallback', 'unknown', []))
                self.assertTrue(reply.speech.startswith('Bunu anlayamadım.'))

    def test_transport_errors_degrade_without_5xx(self):
        cases = [(TimeoutError('timed out'), 'timeout'),
                 (ConnectionRefusedError(111, 'Connection refused'), 'connection'),
                 (urllib.error.URLError(ConnectionRefusedError(111, 'Connection refused')), 'connection'),
                 (urllib.error.HTTPError(TEST_URL + '/api/chat', 500, 'Internal Server Error', {}, None), 'api_error'),
                 (urllib.error.HTTPError(TEST_URL + '/api/chat', 404, 'model not found', {}, None), 'api_error'),
                 (RuntimeError('boom'), 'client_error')]
        for error, reason in cases:
            with self.subTest(error=type(error).__name__, reason=reason):
                fake = FakeOllama(error=error)
                llm = AgentLlm(url=TEST_URL, enabled=True, post=fake)
                self.addCleanup(llm.close)
                with self.assertRaises(agent.AgentLlmUnavailable) as ctx:
                    llm.decide('Ankara nerenin başkenti?', make_ctx())
                self.assertEqual(ctx.exception.reason, reason)
                fake = FakeOllama(error=error)
                _, reply = self.ask(fake)
                self.assertEqual(len(fake.calls), 1)
                self.assertEqual(reply.source, 'fallback')
                self.assertTrue(reply.speech.startswith('Yapay zekâ şu an cevap vermiyor. Bunu anlayamadım.'))

    def test_wall_clock_deadline(self):
        fake = FakeOllama(llm_reply(), delay=0.6)
        started = time.perf_counter()
        _, reply = self.ask(fake, deadline_s=0.1)
        self.assertLess(time.perf_counter() - started, 0.5)
        self.assertEqual(reply.source, 'fallback')
        self.assertTrue(reply.speech.startswith('Yapay zekâ şu an cevap vermiyor.'))


# --- speech-to-text ---------------------------------------------------------------------------
class FakeSegment:
    def __init__(self, text, no_speech_prob=0.1, avg_logprob=-0.2, compression_ratio=1.0):
        self.text = text
        self.no_speech_prob = no_speech_prob
        self.avg_logprob = avg_logprob
        self.compression_ratio = compression_ratio


class FakeWhisperModel:
    def __init__(self, segments):
        self.segments = segments
        self.calls = []

    def transcribe(self, audio, **kwargs):
        self.calls.append((audio, kwargs))
        return iter(self.segments), None


class SttTest(unittest.TestCase):
    def test_content_types(self):
        self.assertEqual(stt.audio_kind('audio/L16;rate=16000;channels=1'), 'l16')
        self.assertEqual(stt.audio_kind('audio/l16; rate=16000'), 'l16')
        self.assertIsNone(stt.audio_kind('audio/L16;rate=8000;channels=1'))
        self.assertIsNone(stt.audio_kind('audio/L16;rate=16000;channels=2'))
        self.assertIsNone(stt.audio_kind('audio/L16'))
        self.assertEqual(stt.audio_kind('audio/wav'), 'wav')
        self.assertEqual(stt.audio_kind('audio/x-wav; codecs=1'), 'wav')
        self.assertIsNone(stt.audio_kind('audio/mpeg'))
        self.assertIsNone(stt.audio_kind(''))

    def test_pcm_and_wav_validation(self):
        self.assertEqual(len(stt.decode_audio('l16', pcm_seconds(0.3))), 9600)
        self.assertEqual(len(stt.decode_audio('l16', pcm_seconds(15))), 480000)
        cases = [
            ('l16', pcm_seconds(0.29), 400, 'audio_short'),
            ('l16', pcm_seconds(15) + b'\x00\x00', 413, 'audio_long'),
            ('l16', pcm_seconds(1) + b'\x00', 400, 'audio_format'),
            ('wav', b'not a riff file at all', 400, 'audio_format'),
            ('wav', wav_bytes(1)[:60], 400, 'audio_format'),
            ('wav', wav_bytes(1, rate=8000), 415, 'audio_type'),
            ('wav', wav_bytes(1, channels=2), 415, 'audio_type'),
            ('wav', wav_bytes(1, width=1), 415, 'audio_type'),
            ('wav', wav_bytes(0.1), 400, 'audio_short'),
            ('wav', b'RIFF\x00\x00\x00\x00WAVEdata\x04\x00\x00\x00abcd', 400, 'audio_format'),
            ('mp3', b'ID3', 415, 'audio_type'),
        ]
        for kind, body, status, reason in cases:
            with self.subTest(reason=reason, status=status, size=len(body)):
                with self.assertRaises(stt.AudioError) as ctx:
                    stt.decode_audio(kind, body)
                self.assertEqual((ctx.exception.status, ctx.exception.reason), (status, reason))
        self.assertEqual(len(stt.decode_audio('wav', wav_bytes(1))), 32000)

    def test_whisper_transcriber(self):
        model = FakeWhisperModel([FakeSegment(' Saat'), FakeSegment('ııı', no_speech_prob=0.9),
                                  FakeSegment(' kaç? ')])
        transcriber = stt.WhisperTranscriber(engine='whisper', model_factory=lambda: model,
                                             to_array=lambda pcm: ('array', len(pcm)))
        self.assertEqual(transcriber.status(), 'ok')
        self.assertEqual(transcriber.transcribe(pcm_seconds(1)), 'Saat kaç?')
        audio, kwargs = model.calls[0]
        self.assertEqual(audio, ('array', 32000))
        self.assertEqual(kwargs['language'], 'tr')
        # deterministic (one temperature, no sampling fallback) and biased to the wristband's commands
        self.assertEqual(kwargs['beam_size'], 5)
        self.assertEqual(kwargs['temperature'], 0.0)
        self.assertIs(kwargs['vad_filter'], True)
        self.assertIs(kwargs['condition_on_previous_text'], False)
        for phrase in ('Saat kaç?', 'Sesi aç.', 'Alarm dinle.', 'İmdat!'):
            self.assertIn(phrase, kwargs['initial_prompt'])
        silent = stt.WhisperTranscriber(engine='whisper', model_factory=lambda: FakeWhisperModel(
            [FakeSegment('Altyazı M.K.')]), to_array=lambda pcm: pcm)
        self.assertEqual(silent.transcribe(pcm_seconds(1)), '')

    def test_confidence_and_repetition_loops(self):
        def detail(*segments):
            return stt.WhisperTranscriber(engine='whisper', model_factory=lambda: FakeWhisperModel(list(segments)),
                                          to_array=lambda pcm: pcm).transcribe_detail(pcm_seconds(1))
        got = detail(FakeSegment(' Saat', avg_logprob=-0.3), FakeSegment(' kaç?', avg_logprob=-0.9),
                     FakeSegment('ııı', no_speech_prob=0.9, avg_logprob=-3.0))
        self.assertEqual(got, {'text': 'Saat kaç?', 'logprob': -0.9})   # the dropped segment does not count
        # a repetition loop on noise is not a command
        loop = ' '.join(['Geri al.'] * 6)
        self.assertEqual(detail(FakeSegment(loop, compression_ratio=3.1)), {'text': '', 'logprob': None})
        self.assertEqual(detail(FakeSegment(' Oku.', avg_logprob=None)), {'text': 'Oku.', 'logprob': None})

    def test_whisper_status_and_failures(self):
        with patch.dict('os.environ', {'REHBER_STT_ENGINE': 'none'}):
            self.assertEqual(stt.WhisperTranscriber().status(), 'disabled')
        with patch.dict('os.environ', {'REHBER_STT_ENGINE': '', 'REHBER_WHISPER_MODEL': ''}), \
                patch.dict(sys.modules, {'faster_whisper': None}):
            transcriber = stt.WhisperTranscriber()
            self.assertEqual((transcriber.engine, transcriber.model_name), ('whisper', 'small'))
            self.assertEqual(transcriber.status(), 'sdk_missing')
            with self.assertRaises(stt.SttUnavailable) as ctx:
                transcriber.transcribe(pcm_seconds(1))
            self.assertEqual(ctx.exception.reason, 'sdk_missing')
        with patch.dict('os.environ', {'REHBER_WHISPER_MODEL': '/models/whisper-small-ct2'}):
            self.assertEqual(stt.WhisperTranscriber().model_name, '/models/whisper-small-ct2')

        def broken():
            raise OSError('download blocked')
        with self.assertRaises(stt.SttUnavailable) as ctx:
            stt.WhisperTranscriber(engine='whisper', model_factory=broken).transcribe(pcm_seconds(1))
        self.assertEqual(ctx.exception.reason, 'model_load')

        class Exploding:
            def transcribe(self, audio, **kwargs):
                raise RuntimeError('ctranslate2')
        with self.assertRaises(stt.SttUnavailable) as ctx:
            stt.WhisperTranscriber(engine='whisper', model_factory=Exploding,
                                   to_array=lambda pcm: pcm).transcribe(pcm_seconds(1))
        self.assertEqual(ctx.exception.reason, 'error')


# --- WSGI -------------------------------------------------------------------------------------
class HttpBase(unittest.TestCase):
    def make_app(self, engine=None, transcriber=None, post=None, geocoder=None, qr_decoder=None):
        self.engine = engine or FakeEngine()
        self.transcriber = transcriber or FakeTranscriber()
        self.agent = make_agent(post, geocoder=geocoder)
        self.addCleanup(self.agent.llm.close)
        return App(TOKEN, self.engine, agent=self.agent, transcriber=self.transcriber,
                   sos_service=NoSdkSos(), qr_decoder=qr_decoder)

    def call(self, app, path='/v1/agent', body=b'', content_type='', headers=None, length=None, **env_over):
        env = {
            'PATH_INFO': path,
            'REQUEST_METHOD': 'POST',
            'HTTP_AUTHORIZATION': 'Bearer ' + TOKEN,
            'HTTP_X_REQUEST_ID': REQUEST_ID,
            'CONTENT_TYPE': content_type,
            'CONTENT_LENGTH': str(len(body) if length is None else length),
            'wsgi.input': io.BytesIO(body),
        }
        for key, value in (headers or {}).items():
            env['HTTP_' + key.upper().replace('-', '_')] = value
        env.update(env_over)
        captured = []
        result = app(env, lambda status, hdrs: captured.extend([status, dict(hdrs)]))
        data = b''.join(result)
        return captured[0], captured[1], data

    def say(self, app, text, **headers):
        return self.call(app, headers={'X-Agent-Text': quote(text), **headers})

    def look(self, app, turn=None, **headers):
        if turn is not None:
            headers['X-Agent-Turn'] = turn
        return self.call(app, '/v1/agent/look', make_jpeg(), 'image/jpeg', headers=headers)


class AgentHttpTest(HttpBase):
    def test_text_request_returns_mp3_with_agent_headers(self):
        app = self.make_app()
        status, headers, body = self.say(app, 'saat kaç')
        self.assertEqual(status, '200 OK')
        self.assertEqual(headers['Content-Type'], 'audio/mpeg')
        self.assertEqual(headers['X-Audio-Format'], 'mp3_16000_mono')
        self.assertEqual(headers['X-Request-Id'], REQUEST_ID)
        self.assertEqual((headers['X-Agent-Source'], headers['X-Agent-Intent']), ('fast', 'time'))
        self.assertNotIn('X-Agent-Actions', headers)
        self.assertNotIn('X-Agent-Turn', headers)
        self.assertTrue(body.startswith('mp3:Saat '.encode('utf-8')))
        self.assertEqual(headers['Content-Length'], str(len(body)))
        self.assertEqual(self.transcriber.calls, [])

    def test_action_only_reply_has_empty_body(self):
        app = self.make_app()
        status, headers, body = self.say(app, 'oku')
        self.assertEqual(status, '200 OK')
        self.assertEqual((headers['Content-Length'], body), ('0', b''))
        self.assertEqual(headers['X-Agent-Actions'], 'read')
        self.assertEqual(headers['X-Audio-Format'], 'mp3_16000_mono')

    def test_json_negotiation(self):
        app = self.make_app()
        status, headers, body = self.say(app, 'sesi aç', Accept='application/json')
        self.assertEqual(status, '200 OK')
        self.assertTrue(headers['Content-Type'].startswith('application/json'))
        self.assertEqual(json.loads(body), {
            'transcript': 'sesi aç', 'speech': 'Ses yükseltildi.',
            'actions': [{'name': 'volume', 'value': 'up'}], 'turn': None, 'source': 'fast', 'intent': 'volume'})
        self.assertEqual(self.engine.spoken, [])  # no TTS for JSON
        _, headers, body = self.say(app, 'karekodu oku', Accept='application/json')
        data = json.loads(body)
        self.assertEqual(data['actions'], [{'name': 'look', 'value': None}])
        self.assertEqual(data['turn'], headers['X-Agent-Turn'])

    def test_audio_bodies_are_transcribed(self):
        app = self.make_app(transcriber=FakeTranscriber('Saat kaç?'))
        status, headers, _ = self.call(app, body=pcm_seconds(1), content_type='audio/L16;rate=16000;channels=1')
        self.assertEqual((status, headers['X-Agent-Intent']), ('200 OK', 'time'))
        self.assertEqual(self.transcriber.calls, [32000])
        status, headers, _ = self.call(app, body=wav_bytes(2), content_type='audio/wav')
        self.assertEqual(status, '200 OK')
        self.assertEqual(self.transcriber.calls, [32000, 64000])

    def test_silence_is_not_heard(self):
        app = self.make_app(transcriber=FakeTranscriber(''))
        status, headers, body = self.call(app, body=pcm_seconds(1), content_type='audio/L16;rate=16000;channels=1')
        self.assertEqual((status, headers['X-Agent-Intent']), ('200 OK', 'unheard'))
        self.assertNotIn('X-Agent-Actions', headers)
        self.assertIn('Seni duyamadım'.encode('utf-8'), body)

    def test_request_errors(self):
        app = self.make_app()
        l16 = 'audio/L16;rate=16000;channels=1'
        cases = [
            ({'HTTP_AUTHORIZATION': 'Bearer ' + 'x' * 64}, b'', '', None, '401 Unauthorized', 'authorization'),
            ({'HTTP_X_REQUEST_ID': 'ABC'}, b'', '', None, '400 Bad Request', 'request_id'),
            ({}, b'', '', None, '400 Bad Request', 'empty'),
            ({'HTTP_X_AGENT_TEXT': 'a' * 301}, b'', '', None, '400 Bad Request', 'agent_text'),
            ({'HTTP_X_AGENT_TEXT': '%FF%FE'}, b'', '', None, '400 Bad Request', 'agent_text'),
            ({'HTTP_X_AGENT_TEXT': 'a%0Ab'}, b'', '', None, '400 Bad Request', 'agent_text'),
            ({}, b'abc', '', 'x', '400 Bad Request', 'length'),
            ({}, pcm_seconds(1), 'audio/mpeg', None, '415 Unsupported Media Type', 'audio_required'),
            ({}, pcm_seconds(1), 'audio/L16;rate=8000;channels=1', None, '415 Unsupported Media Type',
             'audio_required'),
            ({}, pcm_seconds(1), l16, 480002, '413 Payload Too Large', 'length'),
            ({}, pcm_seconds(0.2), l16, None, '400 Bad Request', 'audio_short'),
            ({}, pcm_seconds(1), l16, 64000, '400 Bad Request', 'incomplete'),
            ({}, wav_bytes(1, rate=44100), 'audio/wav', None, '415 Unsupported Media Type', 'audio_type'),
            ({'REQUEST_METHOD': 'GET'}, b'', '', None, '404 Not Found', 'endpoint'),
        ]
        for env_over, body, ctype, length, status, reason in cases:
            with self.subTest(reason=reason, status=status):
                got_status, headers, data = self.call(app, body=body, content_type=ctype, length=length, **env_over)
                self.assertEqual(got_status, status)
                self.assertEqual(json.loads(data), {'error': reason})
        self.assertEqual(self.transcriber.calls, [])

    def test_stt_unavailable_is_503(self):
        for transcriber in (FakeTranscriber(status='sdk_missing'), FakeTranscriber(status='disabled'),
                            FakeTranscriber(error=stt.SttUnavailable('error'))):
            app = self.make_app(transcriber=transcriber)
            status, _, data = self.call(app, body=pcm_seconds(1), content_type='audio/L16;rate=16000;channels=1')
            self.assertEqual((status, json.loads(data)), ('503 Service Unavailable', {'error': 'stt_unavailable'}))
        # Text requests skip speech recognition entirely.
        status, _, _ = self.say(self.make_app(transcriber=FakeTranscriber(status='sdk_missing')), 'saat kaç')
        self.assertEqual(status, '200 OK')

    def test_tts_failure(self):
        engine = FakeEngine()
        engine.fail_tts = True
        app = self.make_app(engine=engine)
        status, _, data = self.say(app, 'saat kaç')
        self.assertEqual((status, json.loads(data)), ('503 Service Unavailable', {'error': 'engine'}))
        status, headers, body = self.say(app, 'acil yardım')
        self.assertEqual((status, body, headers['X-Agent-Actions']), ('200 OK', b'', 'sos'))

    def test_busy_agent_slot_and_rate_override(self):
        app = self.make_app()
        app._agent_slot.acquire()
        try:
            status, _, data = self.say(app, 'saat kaç')
            self.assertEqual((status, json.loads(data)), ('503 Service Unavailable', {'error': 'busy'}))
        finally:
            app._agent_slot.release()
        self.say(app, 'yavaş konuş', **{'X-Speech-Rate': '200', 'X-Profile': 'expert'})
        self.assertEqual(self.engine.spoken[-1], ('Daha yavaş konuşuyorum.', 170))
        self.say(app, 'saat kaç', **{'X-Profile': 'senior'})
        self.assertEqual(self.engine.spoken[-1][1], 140)

    def test_device_state_and_consent_headers(self):
        fake = FakeOllama(llm_reply(speech='Bilmiyorum.'))
        app = self.make_app(post=fake)
        _, headers, body = self.say(app, 'durum', **{'X-Device-State': FIRMWARE_STATE})
        self.assertIn('telefon bağlı değil'.encode('utf-8'), body)
        _, headers, _ = self.say(app, 'Ankara nüfusu kaç', **{'X-Cloud-Consent': '0'})
        self.assertEqual(headers['X-Agent-Source'], 'fallback')
        self.assertEqual(fake.calls, [])
        _, headers, body = self.say(app, 'en sevdiğin renk', **{'X-Cloud-Consent': '1'})
        self.assertEqual(headers['X-Agent-Source'], 'fast')  # "renk" is a fast-path camera turn
        _, headers, body = self.say(app, 'Ankara nüfusu kaç', **{'X-Cloud-Consent': '1'})
        self.assertEqual((headers['X-Agent-Source'], body), ('llm', 'mp3:Bilmiyorum.'.encode('utf-8')))
        self.assertEqual(len(fake.calls), 1)

    def test_llm_failure_over_http_is_200(self):
        app = self.make_app(post=FakeOllama(error=RuntimeError('down')))
        status, headers, body = self.say(app, 'Ankara nüfusu kaç', **{'X-Cloud-Consent': '1'})
        self.assertEqual((status, headers['X-Agent-Source']), ('200 OK', 'fallback'))
        self.assertIn('Yapay zekâ şu an cevap vermiyor.'.encode('utf-8'), body)

    def test_agent_bug_is_spoken_not_500(self):
        app = self.make_app()
        with patch.object(Agent, 'respond', side_effect=KeyError('gizli metin')), \
                self.assertLogs('rehber.app', 'ERROR') as logs:
            status, headers, body = self.say(app, 'saat kaç')
        self.assertEqual((status, headers['X-Agent-Intent']), ('200 OK', 'error'))
        self.assertNotIn('gizli', ''.join(logs.output))
        self.assertNotIn('saat', ''.join(logs.output))


class LookHttpTest(HttpBase):
    def turn_for(self, app, text, **headers):
        _, headers_out, _ = self.say(app, text, **headers)
        self.assertEqual(headers_out['X-Agent-Actions'].split(',')[-1], 'look')
        return headers_out['X-Agent-Turn']

    def test_ask_turn_is_single_use_then_plain_read(self):
        app = self.make_app()
        turn = self.turn_for(app, 'son kullanma tarihi ne')
        status, headers, body = self.look(app, turn, **{'X-Cloud-Consent': '1', 'X-Profile': 'senior'})
        self.assertEqual((status, body), ('200 OK', b'mp3-ask'))
        self.assertEqual(headers['X-Audio-Format'], 'mp3_16000_mono')
        self.assertEqual(headers['X-Request-Id'], REQUEST_ID)
        self.assertEqual(headers['X-Aim'], 'ok')
        name, kwargs = self.engine.calls[-1]
        self.assertEqual(name, 'ask')
        self.assertEqual(kwargs['question'], 'son kullanma tarihi ne')
        self.assertEqual((kwargs['profile'], kwargs['cloud_consent'], kwargs['guidance_audio']), ('yasli', True, True))
        status, _, body = self.look(app, turn)  # consumed: falls back to a plain read
        self.assertEqual((status, body), ('200 OK', b'mp3-read'))
        self.assertEqual(self.engine.calls[-1][1]['guidance_audio'], True)
        self.assertEqual(self.look(app, 'f' * 32)[2], b'mp3-read')
        self.assertEqual(self.look(app)[2], b'mp3-read')

    def test_expired_turn_is_plain_read(self):
        app = self.make_app()
        turn = self.turn_for(app, 'bu ne renk')
        self.agent.turns._clock.now += 121
        self.assertEqual(self.look(app, turn)[2], b'mp3-read')

    def test_each_mode(self):
        app = self.make_app(post=None, qr_decoder=lambda image: ['https://www.ornek.com.tr/a?token=gizli'])
        self.assertEqual(self.look(app, self.turn_for(app, 'bu ne renk'))[2], b'mp3-color')
        self.assertEqual(self.look(app, self.turn_for(app, 'bu kaç lira'))[2], b'mp3-ask')
        self.assertEqual(self.engine.calls[-1][1]['question'], 'bu kaç lira')
        self.assertNotIn('cloud_consent', self.engine.calls[-1][1])
        turn = self.turn_for(app, 'önümde ne var', **{'X-Cloud-Consent': '1'})
        self.assertEqual(self.look(app, turn, **{'X-Cloud-Consent': '1'})[2], b'mp3-describe')
        self.assertEqual(self.engine.calls[-1][1]['question'], 'önümde ne var')
        turn = self.turn_for(app, 'önümde ne var')  # no consent: OCR read
        self.assertEqual(self.look(app, turn)[2], b'mp3-read')
        status, _, body = self.look(app, self.turn_for(app, 'karekodu oku'))
        self.assertEqual(status, '200 OK')
        speech = body.decode('utf-8')
        self.assertEqual(speech, 'mp3:Bağlantı: ornek.com.tr. Bağlantı açılmadı.')
        self.assertNotIn('gizli', speech)
        turn = app.agent.turns.create(app.token_key, 'light')  # the fast path uses local light
        self.assertEqual(self.look(app, turn)[2], b'mp3-light')

    def test_spoken_clock_direction_becomes_a_dir_action(self):
        engine = FakeEngine()
        engine.describe = lambda jpeg, **kw: {'ok': True, 'speech': 'Saat on iki yönünde bir kapı var. '
                                                                     'Saat iki yönünde bir sandalye.',
                                              'audio': b'mp3-describe'}
        engine.ask = lambda jpeg, **kw: {'ok': True, 'answer': 'Fiyat etiketi saat 3 yönünde.', 'audio': b'mp3-ask'}
        app = self.make_app(engine=engine, qr_decoder=lambda image: [])
        status, headers, body = self.look(app, self.turn_for(app, 'önümde ne var', **{'X-Cloud-Consent': '1'}),
                                          **{'X-Cloud-Consent': '1'})
        self.assertEqual((status, body, headers['X-Agent-Actions']), ('200 OK', b'mp3-describe', 'dir=12'))
        self.assertEqual(agent.parse_actions(headers['X-Agent-Actions']), [('dir', '12')])
        _, headers, _ = self.look(app, self.turn_for(app, 'fiyatı ne'))
        self.assertEqual(headers['X-Agent-Actions'], 'dir=3')
        _, headers, _ = self.look(app, self.turn_for(app, 'bu kaç lira'))
        self.assertEqual(headers['X-Agent-Actions'], 'dir=3')
        # Only describe / ask / money speech; read, color, qr and answers without a direction: no header.
        for text in ('bu ne renk', 'karekodu oku'):
            _, headers, _ = self.look(app, self.turn_for(app, text))
            self.assertNotIn('X-Agent-Actions', headers, text)
        _, headers, _ = self.look(app)
        self.assertNotIn('X-Agent-Actions', headers)
        engine.describe = lambda jpeg, **kw: {'ok': True, 'speech': 'Önünde bir masa var.', 'audio': b'mp3'}
        _, headers, _ = self.look(app, self.turn_for(app, 'önümde ne var', **{'X-Cloud-Consent': '1'}),
                                  **{'X-Cloud-Consent': '1'})
        self.assertNotIn('X-Agent-Actions', headers)

    def test_qr_without_decoder_or_code(self):
        def missing(image):
            raise qr.QrUnavailable()
        app = self.make_app(qr_decoder=missing)
        body = self.look(app, self.turn_for(app, 'QR'))[2]
        self.assertEqual(body.decode('utf-8'), 'mp3:Karekod okuyucu sunucuda kurulu değil.')
        app = self.make_app(qr_decoder=lambda image: [])
        body = self.look(app, self.turn_for(app, 'karekod'))[2]
        self.assertIn('Karekod bulamadım', body.decode('utf-8'))
        with patch.dict(sys.modules, {'zxingcpp': None}):
            self.assertEqual(qr.status(), 'sdk_missing')
            with self.assertRaises(qr.QrUnavailable):
                qr.read_qr_codes(Image.new('L', (8, 8)))
        self.assertEqual(self.call(app, '/v1/agent/look', b'not jpeg', 'image/jpeg',
                                   headers={'X-Agent-Turn': app.agent.turns.create(app.token_key, 'qr')})[0],
                         '422 Unprocessable Entity')

    def test_look_errors(self):
        app = self.make_app()
        self.assertEqual(self.call(app, '/v1/agent/look', make_jpeg(), 'image/png')[0], '415 Unsupported Media Type')
        self.assertEqual(self.call(app, '/v1/agent/look', make_jpeg(), 'image/jpeg',
                                   HTTP_AUTHORIZATION='Bearer nope')[0], '401 Unauthorized')

        def broken(jpeg, **kwargs):
            raise EngineError()
        self.engine.convert = broken
        self.assertEqual(self.look(app)[0], '503 Service Unavailable')

    def test_reads_feed_the_short_lived_memory(self):
        app = self.make_app()
        self.say(app, 'özetle')
        self.assertIn('hatırlamıyorum', self.engine.spoken[-1][0])
        self.look(app)  # plain read through the look turn
        self.assertEqual(self.agent.memory.latest(app.token_key), MEMORY_TEXT)
        _, _, body = self.say(app, 'son okuduğunda son kullanma tarihi var mıydı')
        self.assertNotIn('12.03.2099', body.decode('utf-8'))   # a plain read verified nothing: withheld
        self.assertIn('doğrulayamadım', body.decode('utf-8'))
        self.agent.memory = ReadMemory()
        self.engine.read_text = 'İkinci okuma metni burada.'
        self.call(app, '/v1/read', make_jpeg(), 'image/jpeg')
        self.assertEqual(self.agent.memory.latest(app.token_key), 'İkinci okuma metni burada.')
        self.engine.read_text = 'Üçüncü: soru cevabı metni.'
        self.call(app, '/v1/ask', make_jpeg(), 'image/jpeg', headers={'Accept': 'audio/mpeg'})
        self.assertEqual(self.agent.memory.texts(app.token_key)[:2],
                         ['Üçüncü: soru cevabı metni.', 'İkinci okuma metni burada.'])
        self.engine.read_text = '|'
        self.look(app)
        self.assertEqual(self.agent.memory.latest(app.token_key), 'Üçüncü: soru cevabı metni.')

    def test_streamed_reads_feed_the_memory_too(self):
        engine = FakeEngine()

        def convert_stream(jpeg, **kwargs):
            engine.last_read_text = 'Akışlı okuma metni burada.'
            return b'mp3-1', iter([b'mp3-2'])

        def ask_stream(jpeg, **kwargs):
            def events():  # the OCR stage runs inside the stream, as in the real engine
                engine.last_read_text = 'Akışlı soru metni burada.'
                yield {'stage': 'ocr_done'}
                yield {'stage': 'final'}
            return {}, 'expiry', events()
        engine.convert_stream = convert_stream
        engine.ask_stream = ask_stream
        app = self.make_app(engine=engine)
        status, _, body = self.call(app, '/v1/read/stream', make_jpeg(), 'image/jpeg')
        self.assertEqual((status, body), ('200 OK', b'mp3-1mp3-2'))
        self.assertEqual(self.agent.memory.latest(app.token_key), 'Akışlı okuma metni burada.')
        status, _, body = self.call(app, '/v1/ask/stream', make_jpeg(), 'image/jpeg')
        self.assertEqual(status, '200 OK')
        self.assertEqual(self.agent.memory.latest(app.token_key), 'Akışlı soru metni burada.')
        self.assertTrue(app.slot.acquire(blocking=False))  # the slot was released after recording
        app.slot.release()


class RealEngineTest(unittest.TestCase):
    """The real Engine with patched subprocesses: speak() and last_read_text feed the agent."""

    @staticmethod
    def fake_run(ocr_text):
        def run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                Path(cmd[2] + '.txt').write_text(ocr_text, encoding='utf-8')
            elif cmd[0] == 'espeak-ng':
                with wave.open(cmd[cmd.index('-w') + 1], 'wb') as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(16000)
                    wav.writeframes(b'\x00\x00' * 1600)
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3-real')
        return run

    def test_speak_and_memory_from_real_read(self):
        engine = Engine(enable_cache=True, offline_check=False)   # one channel here: with the check nothing is confirmed
        test_agent = make_agent()
        app = App(TOKEN, engine, agent=test_agent, transcriber=FakeTranscriber(), sos_service=NoSdkSos())
        jpeg = make_jpeg((160, 120), striped=True)
        with patch('app.subprocess.run', side_effect=self.fake_run('PAROL 500 mg\nSKT: 12.03.2099')):
            self.assertEqual(engine.speak('Merhaba'), b'mp3-real')
            env = {'PATH_INFO': '/v1/read', 'REQUEST_METHOD': 'POST', 'HTTP_AUTHORIZATION': 'Bearer ' + TOKEN,
                   'HTTP_X_REQUEST_ID': REQUEST_ID, 'CONTENT_TYPE': 'image/jpeg',
                   'CONTENT_LENGTH': str(len(jpeg)), 'wsgi.input': io.BytesIO(jpeg)}
            captured = []
            body = b''.join(app(env, lambda status, headers: captured.append(status)))
            self.assertEqual((captured[0], body), ('200 OK', b'mp3-real'))
            self.assertEqual(test_agent.memory.latest(app.token_key), 'PAROL 500 mg\nSKT: 12.03.2099')
            # Read-cache hit: the text still comes back from the OCR cache.
            test_agent.memory = ReadMemory()
            env['wsgi.input'] = io.BytesIO(jpeg)
            b''.join(app(env, lambda status, headers: None))
            self.assertEqual(test_agent.memory.latest(app.token_key), 'PAROL 500 mg\nSKT: 12.03.2099')
        with patch('app.subprocess.run', side_effect=OSError('no espeak')):
            with self.assertRaises(EngineError):
                engine.speak('Bu metin önbellekte yok.')


if __name__ == '__main__':
    unittest.main()
