"""Sound Recognition in the wristband agent (docs/architecture/SES_TANIMA.md §3, §4.2):
the `sounds` setting action, `snd` / `heard` device state, the Turkish fast-path commands, the
near misses they must not steal, the safety rule (a safety sound is switched off only by the user's
own explicit words, never by a model proposal) and the model prompt / guard (local Gemma; a FakeOllama
`post` stands in for it). No network, no SDK."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/service'))
sys.path.insert(0, str(ROOT / 'services/ocr'))
import agent  # noqa: E402
from agent import (  # noqa: E402
    AGENT_SCHEMA,
    SAFETY_SOUNDS,
    SOUND_BITS,
    SOUND_ENABLE_EXAMPLE,
    SOUND_LABELS,
    SOUND_NAMES,
    match_intent,
    normalize_action,
    parse_actions,
    parse_device_state,
    render_actions,
    sound_mask,
)
from agent_test import HttpBase, llm_payload, llm_reply, make_agent, make_ctx  # noqa: E402
from ollama_fakes import FakeOllama, system_text, user_text  # noqa: E402

GRAMMAR = re.compile(r'[a-z]{1,12}(=[a-z0-9+-]{1,16})?(,[a-z]{1,12}(=[a-z0-9+-]{1,16})?)*')
ON = {'mic': True, 'alerts': True, 'snd': 0x3F}    # a mic wristband with the default mask
UNSAFE = re.compile(r'guvende|guvenli|kimse\s+(?:yok|gelmedi)|alarm\s+yok|tehlike\s+yok')


def bits(*names):
    return sum(SOUND_BITS[n] for n in names)


class SoundGrammarTest(unittest.TestCase):
    def test_sound_table_matches_the_design(self):
        # SES_TANIMA.md §3: bit = SoundAlert value - 1
        self.assertEqual(SOUND_NAMES, ('smoke', 'siren', 'horn', 'bell', 'glass', 'knock', 'cough', 'baby', 'dog',
                                       'cat', 'water', 'beep', 'kettle'))
        self.assertEqual([SOUND_BITS[n] for n in SOUND_NAMES], [1 << i for i in range(13)])
        self.assertEqual((agent.SOUNDS_ALL, agent.SOUNDS_DEFAULT, agent.SOUNDS_SAFETY), (0x1FFF, 0x003F, 0x0017))
        self.assertEqual(SAFETY_SOUNDS, ('smoke', 'siren', 'horn', 'glass'))
        self.assertEqual(SOUND_LABELS['knock'], 'kapı tıklatma')
        self.assertEqual(set(SOUND_LABELS), set(SOUND_NAMES))
        self.assertIn('sounds', AGENT_SCHEMA['properties']['actions']['items']['properties']['name']['enum'])

    def test_sounds_action_values(self):
        for value, expected in (('3f', '3f'), ('003F', '3f'), ('1fff', '1fff'), ('0', '0'), ('0000', '0'),
                                ('17', '17'), (127, '7f'), (0x1FFF, '1fff'), (' 7F ', '7f')):
            with self.subTest(value=value):
                self.assertEqual(normalize_action('sounds', value), ('sounds', expected))
        for value in ('2000', 'ffff', '12345', 'xyz', '', None, '-1', '+baby', 'baby', '3f;x', -1, 0x2000, True):
            with self.subTest(value=value):
                self.assertIsNone(normalize_action('sounds', value))
        for value in agent.SETTING_VALUES['sounds']:   # the examples are valid values themselves
            self.assertEqual(normalize_action('sounds', value), ('sounds', value))
        self.assertIn('7f', agent.SETTING_VALUES['sounds'])
        self.assertNotIn('2000', agent.SETTING_VALUES['sounds'])

    def test_render_and_parse(self):
        header = render_actions([('sounds', '7F'), ('alerts', '1'), ('sounds', 'zz')])
        self.assertEqual(header, 'sounds=7f,alerts=1')
        self.assertTrue(GRAMMAR.fullmatch(header))
        self.assertEqual(parse_actions('sounds=1fff,sounds=2000,sounds,alerts=1'), [('sounds', '1fff'), ('alerts', '1')])

    def test_device_state(self):
        state = parse_device_state('bat=3820;alerts=1;mic=1;snd=7F;heard=knock:12')
        self.assertEqual((state['snd'], state['heard']), (0x7F, {'name': 'knock', 'age_s': 12}))
        self.assertEqual(parse_device_state('snd=1fff')['snd'], 0x1FFF)
        self.assertEqual(parse_device_state('snd=0')['snd'], 0)
        self.assertEqual(parse_device_state('heard=KETTLE:0')['heard'], {'name': 'kettle', 'age_s': 0})
        for bad in ('snd=2000', 'snd=zz', 'snd=12345', 'snd=', 'snd=-1', 'heard=door:5', 'heard=knock:',
                    'heard=knock:-1', 'heard=knock:999999', 'heard=knock:1:2', 'heard=knock', 'heard=:5',
                    'heard=knock:1.5'):
            with self.subTest(bad=bad):
                self.assertEqual(parse_device_state(bad), {})
        # absent -> the design default, applied where the mask is used
        self.assertEqual(sound_mask({}), 0x3F)
        self.assertEqual(sound_mask(None), 0x3F)
        self.assertEqual(sound_mask({'snd': 0}), 0)
        self.assertEqual(sound_mask({'snd': True}), 0x3F)


class SoundFastPathTest(unittest.TestCase):
    def setUp(self):
        self.fake = FakeOllama(llm_reply())
        self.agent = make_agent(self.fake)

    def reply(self, text, state=None, **kw):
        kw.setdefault('cloud_consent', False)
        return self.agent.respond(text, make_ctx(state=dict(ON if state is None else state), **kw))

    def check(self, text, intent, actions='', speech=None, state=None, **kw):
        reply = self.reply(text, state, **kw)
        with self.subTest(text=text):
            self.assertEqual(reply.source, 'fast')
            self.assertEqual(reply.intent, intent)
            self.assertEqual(reply.actions_header(), actions)
            if speech is not None:
                self.assertIn(speech, reply.speech)
        self.assertEqual(self.fake.calls, [])   # never the model
        return reply

    def test_enable_one_sound(self):
        cases = {
            'öksürüğü de bildir': 'cough', 'Öksürük sesini de bildir.': 'cough', 'öksürünce haber ver': 'cough',
            'kapı tıklatınca haber ver': 'knock', 'kapıyı tıklatırlarsa söyle': 'knock',
            'bebek ağlarsa söyle': 'baby', 'bebeğin ağlamasını bildir': 'baby', 'bebek ağlayınca uyar': 'baby',
            'köpek havlamasını aç': 'dog', 'köpek havlarsa haber ver': 'dog', 'kopek havlamasini ac': 'dog',
            'kedi sesini bildir': 'cat', 'kedi miyavlarsa söyler misin': 'cat',
            'su sesini bildir': 'water', 'su akarsa haber ver': 'water', 'musluk açık kalırsa haber ver': 'water',
            'bip sesini bildir': 'beep', 'çalar saat çalınca haber ver': 'beep',
            'çaydanlık düdüğünü bildir': 'kettle', 'çay kaynayınca söyle': 'kettle',
        }
        alarms_only = dict(ON, snd=0x17)
        for text, name in cases.items():
            reply = self.check(text, 'sounds', f'sounds={0x17 | SOUND_BITS[name]:x}', state=alarms_only)
            self.assertEqual(reply.speech, f'{agent.tr_capitalize(SOUND_LABELS[name])} bildirimi açık.', text)

    def test_disable_one_sound(self):
        everything = dict(ON, snd=0x1FFF)
        for text, name in (('kedi sesini bildirme', 'cat'), ('su sesini kapat', 'water'),
                           ('kedi sesini duymak istemiyorum', 'cat'), ('köpek havlamasını kapat', 'dog'),
                           ('öksürüğü bildirmeyin', 'cough'), ('bebek ağlarsa haber verme', 'baby'),
                           ('çaydanlık düdüğünü bildirmeyi bırak', 'kettle'), ('kapı tıklatmasını kapat', 'knock')):
            reply = self.check(text, 'sounds', f'sounds={0x1FFF & ~SOUND_BITS[name]:x}', state=everything)
            self.assertEqual(reply.speech, f'{agent.tr_capitalize(SOUND_LABELS[name])} bildirimi kapalı.', text)
        # "su sesini kapat" is the water sound, not the volume; plain "sesi kapat" still is the volume
        self.check('sesi kapat', 'quiet', 'quiet=1', state=everything)

    def test_several_sounds_in_one_sentence(self):
        self.check('öksürük, bebek ağlaması ve köpek havlamasını bildir', 'sounds',
                   f'sounds={0x3F | bits("cough", "baby", "dog"):x}',
                   speech='Öksürük, bebek ağlaması ve köpek havlaması bildirimleri açık.')
        self.check('kedi ve köpek seslerini kapat', 'sounds', f'sounds={0x1FFF & ~bits("cat", "dog"):x}',
                   state=dict(ON, snd=0x1FFF), speech='Köpek havlaması ve kedi miyavlaması bildirimleri kapalı.')
        reply = self.check('kedi sesini kapat ama öksürüğü bildir', 'sounds',
                           f'sounds={(0x3F | bits("cat")) & ~bits("cat") | bits("cough"):x}', state=dict(ON, snd=0x3F | bits('cat')))
        self.assertEqual(reply.speech, 'Öksürük bildirimi açık. Kedi miyavlaması bildirimi kapalı.')
        # one clause, two opposite verbs: ask again, change nothing
        self.check('kedi sesini kapat öksürüğü bildir', 'sounds_unclear', speech='Tek tek söyle')

    def test_all_and_alarms_only(self):
        self.check('bütün sesleri dinle', 'sounds', 'sounds=1fff', speech='tanıdığım on üç sesi')
        self.check('tüm sesleri aç', 'sounds', 'sounds=1fff')
        reply = self.check('yalnız alarmları dinle', 'sounds', 'sounds=17', state=dict(ON, snd=0x1FFF))
        self.assertEqual(reply.speech,
                         'Yalnız alarmları dinliyorum: duman alarmı, siren, araç kornası ve cam kırılması.')
        self.check('sadece alarmları bildir', 'sounds', 'sounds=17')
        self.check('yalnızca güvenlik seslerini dinle', 'sounds', 'sounds=17')
        self.check('bütün sesler açık mı', 'sound_list')

    def test_list(self):
        reply = self.check('hangi sesleri dinliyorsun', 'sound_list', state=ON)
        self.assertTrue(reply.speech.startswith('Dinlediğim sesler: duman alarmı, siren, araç kornası, kapı zili, '
                                                'cam kırılması ve kapı tıklatma.'), reply.speech)
        self.assertIn("'öksürüğü de bildir'", reply.speech)            # how to add one
        self.assertNotIn('öksürüğü', self.reply('hangi sesleri dinliyorsun', profile='uzman').speech)
        reply = self.check('neleri dinliyorsun', 'sound_list', state=dict(ON, snd=0x1FFF))
        self.assertTrue(reply.speech.startswith('Tanıdığım on üç sesin hepsi açık: duman alarmı'), reply.speech)
        self.assertNotIn("'", reply.speech)
        self.check('hangi sesler açık', 'sound_list', state=dict(ON, snd=0), speech='Hiçbir ses bildirimi açık değil.')
        self.check('hangi sesleri tanıyorsun', 'sound_list', state=dict(ON, alerts=False),
                   speech='Çevre sesi dinleme kapalı. Açınca bildireceğim sesler: duman alarmı')
        self.check('hangi sesleri dinliyorsun', 'sound_list', state={}, speech='Dinlediğim sesler: duman alarmı')
        self.check('ses listesi', 'sound_list')

    def test_questions_about_a_sound_change_nothing(self):
        state = dict(ON, snd=0x3F | bits('cough'))
        self.check('öksürüğü bildiriyor musun', 'sounds_question', state=state, speech='Öksürük bildirimi açık.')
        self.check('kedi sesi açık mı', 'sounds_question', state=state, speech='Kedi miyavlaması bildirimi kapalı.')
        self.check('duman alarmını kapattın mı', 'sounds_question', state=state, speech='Duman alarmı bildirimi açık.')
        self.check('duman alarmını sakın kapatma', 'sounds_question', state=state)
        self.check('duman alarmını kapatmak istemiyorum', 'sounds_question', state=state)
        self.check('bebek sesini açma', 'sounds_question', state=state)
        reply = self.check('köpek havlaması açık mı', 'sounds_question', state=dict(state, alerts=False))
        self.assertEqual(reply.speech, 'Köpek havlaması bildirimi kapalı. Çevre sesi dinleme kapalı.')

    def test_enabling_turns_the_sound_watch_on(self):
        off = dict(ON, alerts=False)
        reply = self.check('öksürüğü de bildir', 'sounds', 'sounds=7f,alerts=1', state=off)
        self.assertEqual(reply.speech, 'Öksürük bildirimi açık. Çevre sesi dinleme de açıldı.')
        self.check('bütün sesleri dinle', 'sounds', 'sounds=1fff,alerts=1', state=off)
        self.check('yalnız alarmları dinle', 'sounds', 'sounds=17,alerts=1', state=off)
        # already on in the mask: only the watch is switched on
        self.check('kapı tıklatınca haber ver', 'sounds', 'alerts=1', state=off, speech='zaten açık')
        # unknown watch state: switched on silently; unknown mask: the default plus the new sound is sent
        reply = self.check('öksürüğü de bildir', 'sounds', 'sounds=7f,alerts=1', state={})
        self.assertEqual(reply.speech, 'Öksürük bildirimi açık.')
        # turning a sound off never touches the watch
        self.check('kedi sesini bildirme', 'sounds', 'sounds=3f', state={'mic': True, 'alerts': False})
        self.check('kapı tıklatmasını kapat', 'sounds', 'sounds=1f', state=off)
        # already as asked and known: nothing is sent
        self.check('kedi sesini bildirme', 'sounds', '', state=ON, speech='zaten kapalı')
        self.check('öksürüğü de bildir', 'sounds', '', state=dict(ON, snd=0x7F), speech='Öksürük bildirimi zaten açık.')

    def test_wristband_without_a_microphone(self):
        no_mic = {'mic': False, 'alerts': False}
        for text in ('öksürüğü de bildir', 'kedi sesini bildirme', 'bütün sesleri dinle', 'yalnız alarmları dinle',
                     'hangi sesleri dinliyorsun', 'ne duydun', 'kapı mı çaldı', 'öksürüğü bildiriyor musun',
                     'duman alarmını kapat'):
            reply = self.check(text, 'sounds_no_mic', '', state=no_mic)
            self.assertEqual(reply.speech, 'Bu bileklikte çevre sesini dinleyecek mikrofon yok.')

    def test_what_did_you_hear(self):
        knock = dict(ON, heard={'name': 'knock', 'age_s': 12})
        for text in ('ne duydun', 'Az önce ne sesi vardı?', 'kapı mı çaldı', 'kapı çaldı mı', 'kapıyı çalan oldu mu',
                     'neler duydun', 'bir ses duydun mu', 'hangi sesi duydun', 'son duyduğun ses ne',
                     'ses geldi mi', 'zil mi çaldı', 'kapi mi caldi'):
            reply = self.check(text, 'sound_heard', state=knock)
            self.assertEqual(reply.speech, 'Yaklaşık 12 saniye önce kapı tıklatma sesi duydum.', text)
        for age, when in ((0, 'Az önce'), (4, 'Az önce'), (59, 'Yaklaşık 59 saniye önce'),
                          (60, 'Yaklaşık 1 dakika önce'), (125, 'Yaklaşık 2 dakika önce'),
                          (600, 'Yaklaşık 10 dakika önce')):
            reply = self.check('ne duydun', 'sound_heard', state=dict(ON, heard={'name': 'baby', 'age_s': age}))
            self.assertEqual(reply.speech, f'{when} bebek ağlaması sesi duydum.')
        # nothing heard: never "safe", never "nobody came"
        for state in (ON, dict(ON, heard={'name': 'dog', 'age_s': 700}), {}):
            reply = self.check('kapı mı çaldı', 'sound_heard', state=state)
            self.assertEqual(reply.speech, 'Son on dakikada tanıdığım bir ses olmadı. Bazı sesleri kaçırabilirim.')
            self.assertIsNone(UNSAFE.search(agent.tr_fold(reply.speech)))
        self.assertEqual(self.reply('ne duydun', profile='uzman').speech, 'Son on dakikada tanıdığım bir ses olmadı.')
        # the watch is off: say so instead of "nothing"
        self.check('ne duydun', 'sound_heard', state=dict(ON, alerts=False),
                   speech='Çevre sesi dinleme kapalı; şu an sesleri dinlemiyorum.')
        reply = self.check('ne duydun', 'sound_heard', state=dict(ON, alerts=False, heard={'name': 'cat', 'age_s': 30}))
        self.assertEqual(reply.speech, 'Yaklaşık 30 saniye önce kedi miyavlaması sesi duydum. '
                                       'Çevre sesi dinleme şu an kapalı.')
        # the sound asked about is switched off: tell the user it would not have been reported
        reply = self.check('bebek ağladı mı', 'sound_heard', state=ON)
        self.assertTrue(reply.speech.endswith('Bebek ağlaması bildirimi kapalı.'), reply.speech)
        reply = self.check('kapı mı çaldı', 'sound_heard', state=dict(ON, snd=0x17))
        self.assertTrue(reply.speech.endswith('Kapı zili ve kapı tıklatma bildirimleri kapalı.'), reply.speech)

    def test_safety_sounds_need_the_users_explicit_words(self):
        everything = dict(ON, snd=0x1FFF)
        for text, name in (('duman alarmını kapat', 'smoke'), ('yangın alarmını bildirme', 'smoke'),
                           ('siren sesini kapat', 'siren'), ('korna sesini istemiyorum', 'horn'),
                           ('cam kırılma sesini bildirme', 'glass'), ('duman alarmını kapatır mısın', 'smoke')):
            reply = self.check(text, 'sounds', f'sounds={0x1FFF & ~SOUND_BITS[name]:x}', state=everything)
            self.assertIn('Bu güvenlik sesini artık bildirmem.', reply.speech)
            self.assertIn(f"'{SOUND_ENABLE_EXAMPLE[name]}'", reply.speech)
        reply = self.check('siren ve korna seslerini kapat', 'sounds', f'sounds={0x1FFF & ~bits("siren", "horn"):x}',
                           state=everything)
        self.assertIn('Bu güvenlik seslerini artık bildirmem.', reply.speech)
        # a safety sound only mentioned next to another order is never switched off
        self.check('duman alarmı çalıyor kedi sesini kapat', 'sounds', f'sounds={0x1FFF & ~bits("cat"):x}',
                   state=everything, speech='Kedi miyavlaması bildirimi kapalı.')
        self.check('siren duydum, köpek sesini kapat', 'sounds', f'sounds={0x1FFF & ~bits("dog"):x}', state=everything)
        reply = self.check('korna çalarsa sesini kapat', 'sounds', '', state=everything)
        self.assertEqual(reply.speech, "Araç kornası bir güvenlik sesi. Kapatmamı istiyorsan "
                                       "'araç kornası bildirimini kapat' de.")
        # an emergency is never a sound command
        self.check('imdat yangın alarmı çalıyor', 'sos', 'sos')
        self.check('yangın alarmı çalıyor yakınıma haber ver', 'sos', 'sos')

    def test_spoken_hints_are_real_commands(self):
        # every "say '…'" the agent speaks must do what it promises
        for name, phrase in SOUND_ENABLE_EXAMPLE.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(self.reply(phrase, dict(ON, snd=0)).actions_header(), f'sounds={SOUND_BITS[name]:x}')
        for name in SAFETY_SOUNDS:
            phrase = f'{SOUND_LABELS[name]} bildirimini kapat'
            with self.subTest(phrase=phrase):
                self.assertEqual(self.reply(phrase, dict(ON, snd=0x1FFF)).actions_header(),
                                 f'sounds={0x1FFF & ~SOUND_BITS[name]:x}')
        self.assertEqual(self.reply('bütün sesleri dinle', dict(ON, snd=0)).actions_header(), 'sounds=1fff')

    def test_near_misses_keep_their_intent(self):
        yes = {'cloud_consent': True}
        cases = [
            ('kapıyı oku', 'read'), ('su şişesinin son kullanma tarihi ne', 'ask_expiry'), ('saat kaç', 'time'),
            ('köpek mamasının fiyatı ne', 'ask_price'), ('kedi mamasının son kullanma tarihi ne', 'ask_expiry'),
            ('öksürük şurubunun dozu ne', 'ask_dosage'), ('bebek bezinin fiyatı ne', 'ask_price'),
            ('alarm dinle', 'alerts'), ('ses tanımayı aç', 'alerts'), ('çevre sesi dinlemeyi kapat', 'alerts'),
            ('kırık cam uyarısını dinle alarm dinle', 'alerts'), ('sesi aç', 'volume'), ('sesi kapat', 'quiet'),
            ('cam kırıldı', 'glass'), ('cam kırılma sesi duydum', 'glass'), ('kırık cam', 'glass'),
            ('cam kırıldı mı', 'glass'), ('cam mı kırıldı', 'glass'), ('bardak kırıldı mı', 'glass'),
            ('ne dedin', 'repeat'), ('tekrar et', 'repeat'), ('imdat', 'sos'), ('ambulans çağır', 'call112'),
            ('önümde ne var', 'describe'), ('şu yazıyı okur musun', 'read'), ('sessiz saat', 'clock'),
        ]
        for text, intent in cases:
            reply = self.reply(text, dict(ON), **yes)
            self.assertEqual(reply.intent, intent, text)
        for text in ('bu köpeğin cinsini söyle', 'musluğu aç', 'beni duydun mu', 'bebek ağlıyor', 'kapı açık mı',
                     'geceleri bebeği duymak istiyorum', 'çamaşır makinesi nerede', 'yangın merdiveni nerede',
                     'kapı zilinin rengi ne', 'cam kapıyı oku', 'sesimi duydun mu', 'sesim geldi mi',
                     'tüm gün sesi açık tut', 'hangi ses düzeyi açık', 'köpek var mı', 'kapı zili çalışıyor mu',
                     'sadece acil durumda alarmı aç', 'her seferinde sesi aç', 'alarm çalacak mı'):
            intent = (match_intent(text) or ('none',))[0]
            self.assertNotIn(intent, ('sounds', 'sound_list', 'sound_heard'), text)

    def test_sound_watch_reply_counts_the_sounds(self):
        reply = self.check('alarm dinle', 'alerts', 'alerts=1', state={'mic': True, 'alerts': False})
        self.assertEqual(reply.speech,
                         'Çevre sesi dinleme açık. Altı sesi bildiririm; okurken dinleme birkaç saniye duraklar.')
        self.check('alarm dinle', 'alerts', 'alerts=1', state={'mic': True, 'snd': 0x1FFF}, speech='On üç sesi')
        self.check('alarm dinle', 'alerts', 'alerts=1', state={'mic': True, 'snd': 0},
                   speech="hiçbir ses seçili değil; 'bütün sesleri dinle'")


class SoundLlmTest(unittest.TestCase):
    def run_model(self, text, actions, state=None, profile='yetiskin', speech='Tamam.'):
        data = llm_payload(actions=[{'name': 'sounds', 'value': v} if isinstance(v, str) else v for v in actions],
                           speech=speech)
        return agent.validate_agent_output(data, text, profile, dict(ON if state is None else state))

    def test_model_may_enable_named_sounds(self):
        out = self.run_model('geceleri bebeği duymak istiyorum', ['+baby'])
        self.assertEqual(out['actions'], [('sounds', 'bf')])
        self.assertEqual(out['speech'], 'Tamam.')
        out = self.run_model('geceleri bebeği duymak istiyorum', ['+baby'], state=dict(ON, alerts=False))
        self.assertEqual(out['actions'], [('sounds', 'bf'), ('alerts', '1')])
        # only the sounds the user named change, whatever the model proposes
        self.assertEqual(self.run_model('geceleri bebeği duymak istiyorum', ['+all'])['actions'], [('sounds', 'bf')])
        self.assertEqual(self.run_model('geceleri bebeği duymak istiyorum', ['+baby+cough+dog'])['actions'],
                         [('sounds', 'bf')])
        self.assertEqual(self.run_model('evde bütün sesleri duymak isterim', ['+all'])['actions'], [('sounds', '1fff')])
        # the hex form is accepted and checked the same way
        self.assertEqual(self.run_model('bebeğimi duymak isterim', ['ff'])['actions'], [('sounds', 'bf')])
        # an info sound the user names may also be switched off
        out = self.run_model('kedimin miyavlaması beni uyutmuyor', ['-cat'], state=dict(ON, snd=0x3F | bits('cat')))
        self.assertEqual(out['actions'], [('sounds', '3f')])

    def test_model_never_switches_a_safety_sound_off(self):
        for name in SAFETY_SOUNDS:
            label = SOUND_LABELS[name]
            with self.subTest(name=name):
                out = self.run_model(f'{label} beni çok rahatsız ediyor, bir şey yap', [f'-{name}'],
                                     speech=f'{label} bildirimini kapattım.')
                self.assertEqual(out['actions'], [])
                self.assertEqual(out['speech'], f"{agent.tr_capitalize(label)} bir güvenlik sesi; onu ancak sen açıkça "
                                                f"istersen kapatırım. '{label} bildirimini kapat' diyebilirsin.")
                # ... and the phrase it suggests is a fast-path command that does it
                self.assertEqual(match_intent(f'{label} bildirimini kapat')[1]['off'], [name])
        out = self.run_model('duman alarmı çok hassas', ['3e'], profile='yasli')   # hex mask without smoke
        self.assertEqual(out['actions'], [])
        self.assertIn('diyebilirsiniz', out['speech'])
        # mixed: the info change is applied, the safety change refused
        out = self.run_model('bebeği duymak istiyorum ama siren sesi gereksiz', ['+baby-siren'])
        self.assertEqual(out['actions'], [('sounds', 'bf')])
        self.assertTrue(out['speech'].startswith('Siren bir güvenlik sesi'))
        # a safety sound the user never named is dropped silently
        out = self.run_model('bebeği duymak istiyorum', ['+baby-smoke-glass'])
        self.assertEqual((out['actions'], out['speech']), ([('sounds', 'bf')], 'Tamam.'))
        out = self.run_model('bütün sesler gereksiz', ['-all'], state=dict(ON, snd=0x1FFF))
        self.assertEqual(out['actions'], [('sounds', '17')])   # info sounds off, the four safety ones stay

    def test_model_sounds_need_the_users_own_words(self):
        dropped = [('bunu özetle', ['+cough']), ('bebek sesi açık mı', ['+baby']),
                   ('bebeği dinliyor musun', ['+baby']), ('bebeği duymak istiyorum', ['+unicorn']),
                   ('bebeği duymak istiyorum', ['baby']), ('bebeği duymak istiyorum', ['2000']),
                   ('bebeği duymak istiyorum', ['+baby;x']), ('bebeği duymak istiyorum', ['']),
                   ('öksürüğü de duymak isterim', ['+cough'], {'mic': False}),
                   ('bebeği duymak istiyorum', ['+baby'], dict(ON, snd=0x3F | bits('baby')))]
        for text, actions, *state in dropped:
            with self.subTest(text=text, actions=actions):
                self.assertEqual(self.run_model(text, actions, *state)['actions'], [])
        # the model's other actions are untouched; one `sounds` proposal is used
        out = self.run_model('öksürüğü de duymak isterim, sesi de aç', ['+cough', '+dog', {'name': 'volume', 'value': 'up'}])
        self.assertEqual(out['actions'], [('volume', 'up'), ('sounds', '7f')])

    def test_prompt_device_line_and_end_to_end(self):
        fake = FakeOllama(llm_reply(actions=[{'name': 'sounds', 'value': '+baby'}],
                                    speech='Bebek ağlarsa haber vereceğim.'))
        assistant = make_agent(fake)
        self.addCleanup(assistant.llm.close)
        state = parse_device_state('bat=3820;alerts=0;mic=1;snd=3f;heard=knock:12')
        reply = assistant.respond('geceleri bebeği duymak istiyorum', make_ctx(cloud_consent=True, state=state))
        self.assertEqual((reply.source, reply.actions_header()), ('llm', 'sounds=bf,alerts=1'))
        self.assertEqual(reply.speech, 'Bebek ağlarsa haber vereceğim.')
        system = system_text(fake.calls[0])
        for needle in ('sounds', '+baby', 'smoke duman alarmı', 'kettle çaydanlık düdüğü', 'asla - ile yazma',
                       'mikrofon yok'):
            self.assertIn(needle, system)
        user = user_text(fake.calls[0])
        self.assertIn('çevre sesi dinleme hayır', user)
        self.assertIn('bildirilen sesler smoke siren horn bell glass knock', user)
        self.assertIn('son duyulan ses knock 12 saniye önce', user)
        self.assertIn('mikrofon yok', agent.build_agent_user_text('x', make_ctx(state={'mic': False})))


class SoundHttpTest(HttpBase):
    def test_actions_and_state_over_http(self):
        app = self.make_app()
        status, headers, body = self.say(app, 'öksürüğü de bildir',
                                         **{'X-Device-State': 'mic=1;alerts=0;snd=3f;heard=knock:12'})
        self.assertEqual(status, '200 OK')
        self.assertEqual(headers['X-Agent-Actions'], 'sounds=7f,alerts=1')
        self.assertEqual((headers['X-Agent-Source'], headers['X-Agent-Intent']), ('fast', 'sounds'))
        self.assertEqual(body, 'mp3:Öksürük bildirimi açık. Çevre sesi dinleme de açıldı.'.encode('utf-8'))
        status, headers, body = self.say(app, 'Ne duydun?', **{'X-Device-State': 'mic=1;alerts=1;snd=3f;heard=knock:12'})
        self.assertEqual(status, '200 OK')
        self.assertEqual(body, 'mp3:Yaklaşık 12 saniye önce kapı tıklatma sesi duydum.'.encode('utf-8'))
        self.assertNotIn('X-Agent-Actions', headers)


if __name__ == '__main__':
    unittest.main()
