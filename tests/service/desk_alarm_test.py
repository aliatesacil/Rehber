#!/usr/bin/env python3
"""Masadaki alarm (services/ocr/desk_alarm.py) ve onu köprüye bağlayan başlatıcı (scripts/hardware/rehber_masa.py)."""
import contextlib
import datetime
import http.server
import importlib
import io
import json
import os
import pathlib
import socket
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services' / 'ocr'), str(ROOT / 'scripts' / 'hardware')]

import alarms        # noqa: E402
import desk_alarm    # noqa: E402

TR = datetime.timezone(datetime.timedelta(hours=3))
NIGHT = datetime.datetime(2026, 12, 23, 23, 0, tzinfo=TR)      # Wednesday


class Clock:
    def __init__(self, now=NIGHT):
        self.now = now

    def __call__(self):
        return self.now

    def go(self, **kw):
        self.now += datetime.timedelta(**kw)


class DeskAlarmTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='rehber-masa-alarm-')
        self.addCleanup(tmp.cleanup)
        self.path = pathlib.Path(tmp.name) / 'alt' / 'alarmlar.json'
        self.clock = Clock()
        self.rung, self.said = [], []
        self.alarm = self.make()

    def make(self):
        return desk_alarm.DeskAlarm(self.path, ring=self.rung.append, say=self.said.append, clock=self.clock)

    def run_for(self, seconds, step=1):
        for _ in range(0, seconds, step):
            self.clock.go(seconds=step)
            self.alarm.step()

    def test_a_sentence_sets_an_alarm_and_it_rings_with_its_words(self):
        self.assertIn('yarın sabah yedide çalacak', self.alarm.command('yarın sabah yedide ilaç için alarm kur'))
        self.assertEqual(len(self.alarm.table()), 1)
        self.clock.now = datetime.datetime(2026, 12, 24, 6, 59, 58, tzinfo=TR)
        self.alarm.step()
        self.assertEqual(self.rung, [])
        self.run_for(4)
        self.assertTrue(self.alarm.ringing)
        self.assertGreaterEqual(len(self.rung), 1)
        self.assertIn('ilaç için', self.said[0])
        self.assertEqual(self.alarm.command('kapat'), 'Alarm kapandı. Bu alarmı ilaç için kurmuştunuz.')
        self.assertFalse(self.alarm.ringing)
        self.assertEqual(self.alarm.table(), [])               # it was for one morning
        count = len(self.rung)
        self.run_for(600, 5)
        self.assertEqual(len(self.rung), count)

    def test_it_rings_a_minute_waits_five_and_gives_up_after_three(self):
        self.alarm.command('yarın sabah yedide alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 24, 7, 0, 0, tzinfo=TR)
        starts, before = [], 0
        for second in range(1500):
            self.alarm.step()
            if len(self.rung) > before and (not starts or second - last > 100):
                starts.append(second)
            if len(self.rung) > before:
                last = second
            before = len(self.rung)
            self.clock.go(seconds=1)
        self.assertEqual(len(starts), 3)
        self.assertEqual([round((b - a) / 60) for a, b in zip(starts, starts[1:])], [6, 6])
        self.assertFalse(self.alarm.ringing)
        self.assertEqual(self.said[-1], 'Kaçan alarm var: sabah yedide çalacaktı.')

    def test_snooze(self):
        self.alarm.command('yarın sabah yedide alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 24, 7, 0, 0, tzinfo=TR)
        self.run_for(5)
        self.assertEqual(self.alarm.command('on dakika ertele'), 'On dakika ertelendi.')
        count = len(self.rung)
        self.run_for(590)
        self.assertEqual(len(self.rung), count)
        self.run_for(15)
        self.assertGreater(len(self.rung), count)

    def test_a_repeating_alarm_stays_and_a_restart_forgets_nothing(self):
        self.alarm.command('hafta içi her gün altı buçukta alarm kur')
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)
        self.alarm = self.make()
        self.clock.now = datetime.datetime(2026, 12, 24, 6, 30, 0, tzinfo=TR)
        self.run_for(3)
        self.assertTrue(self.alarm.ringing)
        self.assertTrue(self.alarm.stop())
        self.assertFalse(self.alarm.stop())
        self.assertEqual(len(self.alarm.table()), 1)
        self.clock.now = datetime.datetime(2026, 12, 25, 6, 30, 1, tzinfo=TR)
        self.alarm.step()
        self.assertTrue(self.alarm.ringing)

    def test_a_computer_that_slept_through_says_so_and_does_not_ring_late(self):
        self.alarm.command('yarın sabah yedide alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 24, 7, 9, tzinfo=TR)
        self.alarm.step()
        self.assertTrue(self.alarm.ringing)                    # nine minutes late still helps
        self.alarm.stop()
        self.alarm.command('yarın sabah yedide alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 25, 9, 30, tzinfo=TR)
        count = len(self.rung)
        self.alarm.step()
        self.assertFalse(self.alarm.ringing)
        self.assertEqual((len(self.rung), self.said[-1]), (count, 'Kaçan alarm var: sabah yedide çalacaktı.'))
        self.assertEqual(self.alarm.table(), [])

    def test_a_question_is_finished_by_the_next_sentence(self):
        self.assertIn('Kaça kurayım', self.alarm.command('alarm kur'))
        self.assertIsNotNone(self.alarm.command('sabah yedi buçuğa'))
        self.assertEqual(alarms.unpack(self.alarm.table()[0])[0], 450)
        self.alarm.command('alarm kur')
        self.clock.go(seconds=60)
        self.assertIsNone(self.alarm.command('sabah yedi buçuğa'))    # too late: not an alarm sentence by itself

    def test_other_sentences_are_not_alarms(self):
        for text in ('önümde ne var', 'dur', 'evet', 'saat kaç', '', 'maillerimi oku'):
            self.assertIsNone(self.alarm.command(text), text)

    def test_a_broken_file_is_no_alarm_and_a_failing_speaker_stops_nothing(self):
        self.path.parent.mkdir(parents=True)
        for bad in ('{', '[]', '{"alarms": [{"spec": "x"}, {"spec": 7}, 3]}'):
            self.path.write_text(bad)
            self.assertEqual(self.make().table(), [])

        def broken(_):
            raise OSError('ses aygıtı yok')
        self.path.write_text(json.dumps({'alarms': []}))
        alarm = desk_alarm.DeskAlarm(self.path, ring=broken, say=broken, clock=self.clock)
        alarm.command('yarın sabah yedide alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 24, 7, 0, 1, tzinfo=TR)
        alarm.step()
        self.assertTrue(alarm.ringing)

    def test_the_tone_is_a_wav_with_sound_in_it(self):
        for level in (0, 1, 5):
            wav = desk_alarm.tone(level)
            self.assertEqual(wav[:4], b'RIFF')
            self.assertGreater(len(set(wav[44:2000])), 20)


class FakeReader:
    profile = 'yetiskin'

    def __call__(self, jpeg, question=None):
        raise AssertionError('alarm fotoğraf çekmez')


class FakePort:
    in_waiting = 0

    def read(self, n):
        return b''

    def write(self, data):
        return len(data)


class DeskLauncherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import rehber_masa
        except ImportError as e:
            raise unittest.SkipTest(f'köprünün Python\'u gerekli: {e}') from e
        cls.masa = rehber_masa

    def setUp(self):
        self.clock = Clock()
        self.rung = []
        self.alarm = desk_alarm.DeskAlarm(None, ring=self.rung.append, say=lambda t: None, clock=self.clock)
        self.bridge = self.masa.DeskBridge(FakePort(), FakeReader(), log=lambda *a: None)
        self.bridge.alarm = self.alarm

    def ring(self):
        self.bridge.ask('yarın sabah yedide ilaç için alarm kur')
        self.clock.now = datetime.datetime(2026, 12, 24, 7, 0, 1, tzinfo=TR)
        self.alarm.step()
        self.assertTrue(self.alarm.ringing)

    def test_talk_that_needs_no_photo(self):
        for question, word in (('Teşekkür ederim', 'Rica ederim.'), ('Merhaba Rehber!', 'Merhaba.'), ('Sen kimsin?', 'Ben Rehber.'),
                               ('Hava nasıl?', 'bilemem'), ('İnternete bağlı mısın?', 'internet gerekmez'), ('Annemi ara', 'yapamam')):
            self.assertIn(word, self.bridge.try_instant(question)['answer'], question)
        said = self.bridge.try_instant('Yarın saat dokuzda ilacımı hatırlat')['answer']
        self.assertTrue(said.startswith('Hatırlatıcı kurmadım'), said)
        self.assertIn('alarm kur', said)
        self.bridge.alarm = None
        self.assertNotIn('Alarm', self.bridge.try_instant('Beni yarın uyandır')['answer'])
        for question in ('Bu ne?', 'Bunu kim yaptı?', 'Kapıyı ara', 'Hatırlatma notunda ne yazıyor?', 'Hava filtresi nasıl?'):
            self.assertIsNone(self.bridge.try_instant(question), question)

    def test_the_thing_before_is_told_without_a_new_photo(self):
        """"Az öncekinin fiyatı ne?" eldeki nesnenin fiyatını söyletmesin."""
        self.assertEqual(self.bridge.try_instant('Az öncekinin fiyatı ne?')['answer'], 'Az öncekini hatırlamıyorum.')
        self.bridge.conversation.add(None, 'bu ne', 'AYRAN. Tutar 25,00 TL.', 'full')
        self.assertEqual(self.bridge.try_instant('Az öncekinin fiyatı ne?')['answer'], 'Az önceki: AYRAN. Tutar 25,00 TL.')
        for question in ('Bunun fiyatı ne?', 'Bu, az öncekiyle aynı mı?'):
            self.assertIsNone(self.bridge.try_instant(question), question)

    def test_an_alarm_sentence_takes_no_photo(self):
        out = self.bridge.ask('yarın sabah yedide alarm kur')
        self.assertEqual((out['ok'], out['kind']), (True, 'alarm'))
        self.assertIn('Bilgisayar açık kalmalı', out['answer'])
        self.assertEqual(len(self.alarm.table()), 1)

    def test_the_stop_button_closes_the_alarm(self):
        self.ring()
        self.bridge.cancel_read()          # Durdur, Escape, spoken "dur", the board's long press
        self.assertFalse(self.alarm.ringing)

    def test_typed_stop_and_snooze(self):
        self.ring()
        self.assertEqual(self.bridge.ask('beş dakika ertele')['answer'], 'Beş dakika ertelendi.')
        self.assertIn('Alarm kapandı', self.bridge.ask('kapat')['answer'])

    def test_a_waiting_yes_is_not_taken_by_the_alarm(self):
        self.bridge.ask('bundan sonra kısa cevap ver')
        self.assertIsNotNone(self.bridge.pending)
        self.assertEqual(self.bridge.ask('evet')['kind'], 'confirm')

    def test_the_options_of_the_bridge_still_work(self):
        own, rest = self.masa.split_args(['--auto', '--alarm-file', '/x', '--vlm', 'm'])
        self.assertEqual((own.alarm_file, rest), ('/x', ['--auto', '--vlm', 'm']))


class FairModeTest(unittest.TestCase):
    """Sergi günü (docs/guides/SERGI_GUNU.md): temiz profil ve ne yapılacağını söyleyen hatalar."""
    @classmethod
    def setUpClass(cls):
        DeskLauncherTest.setUpClass.__func__(cls)
        cls.reader_was, cls.bridge_was = cls.masa.base.OllamaReader, cls.masa.base.Bridge
        cls.local_was = cls.masa.base.LocalReader
        cls.third = True      # the real one loads a library and sets the environment of every later test

    def tearDown(self):
        self.masa.base.OllamaReader, self.masa.base.Bridge = self.reader_was, self.bridge_was
        self.masa.base.LocalReader = self.local_was

    def run_main(self, *argv, serial=()):
        """main() gerçek köprüyle, kart yerine sahte liste; (dönüş, stderr)."""
        err, base, self.said = io.StringIO(), self.masa.base, []
        with unittest.mock.patch.object(base, 'serial_ports', lambda: list(serial)), \
                unittest.mock.patch.object(base, 'say', lambda *a: self.said.append(str(a[0]))), \
                unittest.mock.patch.object(self.masa, 'third_reader', lambda: self.third), \
                contextlib.redirect_stderr(err):
            code = self.masa.main(['--stt', 'off', '--no-voice', *argv])
        return code, err.getvalue()

    def ollama(self, answer):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                code, body = answer(self.path, json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                self.send_response(code)
                self.end_headers()
                try:
                    self.wfile.write(json.dumps(body).encode())
                except OSError:
                    pass

            def log_message(self, *a):
                pass
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f'http://127.0.0.1:{server.server_address[1]}'

    def free_port(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            return s.getsockname()[1]

    def test_nothing_personal_is_opened(self):
        rest = self.masa.fair_args(['--http', '8091'])
        self.assertEqual(rest, ['--http', '8091', '--vlm', self.masa.base.VLM_DEFAULT,
                                '--memory-file', '', '--settings-file', ''])
        self.assertEqual(self.masa.fair_args(['--vlm='])[0], '--vlm=')        # Tesseract yedeği: GPU'suz
        for bad in (['--connectors', 'mail'], ['--conn=mail'], ['--web'], ['--desk'], ['--faces'], ['--save', '/x'],
                    ['--memory-file', '/x'], ['--auto-memory'], ['--server', 'https://a']):
            with self.assertRaises(SystemExit, msg=bad) as stop:
                self.masa.fair_args(bad)
            self.assertIn('sergi kipinde açılmaz', str(stop.exception))

    def test_the_kept_memory_is_not_read_at_the_fair(self):
        base, url = self.masa.base, self.ollama(lambda path, body: (200, {'capabilities': ['vision']}))
        jpeg = b'\xff\xd8' + bytes(100)

        class OneFrame(FakePort):
            def __init__(self):
                self.left = [b'RFRM' + len(jpeg).to_bytes(4, 'little') + jpeg]

            def read(self, n):
                time.sleep(0.01)
                return self.left.pop() if self.left else b''

        class CtrlC:
            def __iter__(self):
                raise KeyboardInterrupt

        def answer(*argv):
            bridges = []
            with unittest.mock.patch.object(base.memory, 'BRIDGE_FILE', kept), \
                    unittest.mock.patch.object(base.bridge_settings, 'DEFAULT_STORE', kept.with_name('ayar.json')), \
                    unittest.mock.patch.object(base, 'open_serial', lambda *a, **k: OneFrame()), \
                    unittest.mock.patch.object(self.masa, 'serve_pages', lambda bridge, port, open_at=None: bridges.append(bridge)), \
                    unittest.mock.patch.object(base, 'print', lambda *a, **k: None, create=True), \
                    unittest.mock.patch.object(sys, 'stdin', CtrlC()):
                code, err = self.run_main('--no-alarm', '--vlm-url', url, '--http', str(self.free_port()), *argv,
                                          serial=[('/dev/ttyUSB0', None)])
            self.assertEqual((code, err), (0, ''))
            said = bridges[0].ask('Neler hatırlıyorsun?')['answer']
            bridges[0].memories.add(None, 'Ziyaretçinin sözü.')
            bridges[0].memories.close()
            return said

        with tempfile.TemporaryDirectory(prefix='rehber-sergi-') as tmp:
            kept = pathlib.Path(tmp) / 'hafiza.sqlite'
            def count(text=None):
                store = base.memory.open_store(kept)
                try:
                    if text:
                        store.add(None, text)
                    return store.count(None)
                finally:
                    store.close()
            count('Annemin adı Ayşe.')
            self.assertNotIn('Ayşe', answer('--sergi'))
            self.assertIn('SOS kimseye gitmez', ' '.join(self.said))
            self.assertEqual(count(), 1)                           # ziyaretçinin sözü dosyaya yazılmadı
            self.assertFalse(kept.with_name('ayar.json').exists())
            self.assertIn('Ayşe', answer('--vlm', 'm'))            # sergi kipi olmadan okunuyor
            self.assertIn('masa düzeneği kimseye acil çağrı göndermez', ' '.join(self.said))

    def test_a_busy_port_is_named_before_the_model_loads(self):
        with socket.socket() as taken:
            taken.bind(('127.0.0.1', 0))
            taken.listen()
            port = taken.getsockname()[1]
            code, err = self.run_main('--http', str(port), '--no-alarm')
        self.assertEqual(code, 2)
        self.assertIn(f'{port} kapısı dolu', err)
        self.assertIn(f'--http {port + 1}', err)

    def test_a_closed_ollama_is_not_a_missing_model(self):
        with unittest.mock.patch.object(self.masa, 'uptime', lambda: 9999.0):
            code, err = self.run_main('--sergi', '--no-alarm', '--vlm-url', f'http://127.0.0.1:{self.free_port()}')
        self.assertEqual(code, 2)
        self.assertIn('Ollama kapalı', err)
        self.assertNotIn('ollama pull', err)          # salonda internet yok

    def test_a_missing_model_is_named(self):
        url = self.ollama(lambda path, body: (404, {'error': 'not found'}))
        code, err = self.run_main('--sergi', '--no-alarm', '--vlm-url', url)
        self.assertEqual(code, 2)
        self.assertIn('kurulu değil', err)

    def test_after_boot_it_waits_for_ollama(self):
        tries = []

        def closed_twice(reader):
            tries.append(1)
            if len(tries) < 3:
                raise RuntimeError('kapalı') from ConnectionRefusedError()
            return ['vision']
        reader = self.masa.PatientReader.__new__(self.masa.PatientReader)
        reader.url, reader.model = 'http://x', 'm'
        with unittest.mock.patch.object(self.masa.PatientReader.__base__, 'check', closed_twice), \
                unittest.mock.patch.object(self.masa, 'uptime', lambda: 40.0), \
                unittest.mock.patch.object(self.masa.time, 'sleep', lambda s: None), \
                unittest.mock.patch.object(self.masa.base, 'say', lambda *a: None):
            self.assertEqual(reader.check(), ['vision'])
        self.assertEqual(len(tries), 3)

    def test_a_slow_or_failed_load_has_an_answer(self):
        given = []

        def answer(path, body):
            if path == '/api/show':
                return 200, {'capabilities': ['vision']}
            given.append(body)
            return 500, {'error': 'out of memory'}
        url = self.ollama(answer)
        code, err = self.run_main('--sergi', '--no-alarm', '--vlm-url', url)
        self.assertEqual((code, len(given)), (2, 1))
        self.assertIn('GPU belleğini kullanan', err)
        self.assertGreater(self.masa.LOAD_S, 60)      # köprünün 15 saniyesi, GPU doluyken yetmedi (27 Aralık)

    def test_a_model_too_slow_to_read_is_said_before_the_jury_sees_it(self):
        # GPU 4,6 GB doluyken model 31 saniyede yüklendi ama her okuma 15 saniyede kesildi ("Okuyamadım") (27 Aralık)
        reader = self.masa.PatientReader.__new__(self.masa.PatientReader)
        reader.url, reader.model, reader.timeout, sent = 'http://x', 'm', 15.0, []
        reader._post = lambda path, body, **kw: {}
        reader.transcribe = lambda jpeg: sent.append(jpeg) or ('', 'stop')
        with unittest.mock.patch.object(self.masa.base, 'say', lambda *a: None):
            reader.warm_up()
            self.assertEqual(sent[0][:2], b'\xff\xd8')      # okuma boyunda boş bir kare

            def slow(jpeg):
                raise TimeoutError('timed out')
            reader.transcribe = slow
            with self.assertRaisesRegex(RuntimeError, 'okuma 15 saniyede yetişmiyor.*prizde.*--vlm='):
                reader.warm_up()

    def test_a_cut_label_says_which_way_to_turn(self):
        # Bileklik yolu yönü söylüyor, masa düzeneği kesik etikette susuyordu; stantta gösterilecek olan bu (27 Aralık)
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (64, 48), 'white').save(buf, 'JPEG')
        text = 'NEME İLACI 500 mg. Fiyat 48,75 TL'
        reader = self.masa.PatientReader(generate=lambda body: {'response': 'NONE' if 'format' in body else text})
        reader._think = False

        def read(aim, question=None):
            with unittest.mock.patch.object(reader.engine, '_extract_raw_text',
                                            lambda *a: (text, {'framing': aim and {'aim': aim}})):
                return reader(buf.getvalue(), question)['answer']
        self.assertIn('bileğini biraz sola çevir', read('left'))
        self.assertNotIn('çevir', read('ok'))
        self.assertNotIn('çevir', read(None))

    CUT = {'left': ('NEME İLACI 500 mg\nSKT: 08.2028\n8,75 TL',      # "48,75": ilk rakam karenin dışında
                    'ME PEYNİR\n8,75 TL\nKg fiyatı 97,50 TL',
                    'ÜZÜM\n5.03.2027\n8,75 TL'),                    # tarihin "TETT: 1" kısmı dışarıda
           'right': ('DENEME İLACI\nSKT: 08.202\nFiyat: 48,7', 'SÜZME PEYNİR\n48,7', 'KURU ÜZÜM\nTETT: 15.03.20\nFiyat 48,7')}
    ASKED = (None, 'Kaç lira?', 'Son kullanma tarihi ne?', 'Dozu ne?')

    def answers(self, make, text, side, framing=None):
        """Okuma ve soruların cevapları; iki okuma aynı metni verir (kesik rakamda ikisi de aynı yanlışı okur). Satırlar
        karenin `side` kenarına dayalı; None: ortada."""
        from PIL import Image
        app, buf, page = self.masa.base._import_app(), io.BytesIO(), Image.new('L', (320, 240), 200)
        for x in range(0, 320, 16):      # düz kare baştan geri çevrilir, okunmaz
            page.paste(30, (x, 60, x + 8, 180))
        page.save(buf, 'JPEG')
        words = []
        for n, line in enumerate(text.split('\n')):
            left = {'left': 0, 'right': 1600 - 30 * len(line), None: 400}[side]
            for word in line.split(' '):
                words.append((left, 200 + 150 * n, 30 * len(word), 50, 95.0, word))
                left += 30 * (len(word) + 1)
        meta = {'framing': framing, 'low_light_enhanced': False, 'glare_compensated': False, 'ocr_cache_hit': False,
                'layout': {'words': words, 'size': (1600, 1200), 'angle': 0}}
        with unittest.mock.patch.object(app.Engine, '_extract_raw_text', lambda *a, **k: (text, dict(meta))), \
                unittest.mock.patch.object(app.Engine, '_second_text', staticmethod(lambda second, meta: text)):
            reader = make()
            return [reader(buf.getvalue(), q)['answer'] for q in self.ASKED]

    def readers(self, gemma, tesseract, text):
        def model():
            reader = gemma(generate=lambda body: {'response': 'NONE' if 'format' in body else text})
            reader._think = False
            return reader
        return {'Gemma': model, '--vlm=': tesseract}

    def test_a_value_on_a_cut_frame_is_not_said(self):
        # 27 Aralık, 4 etiket, 40 kesik yer: "48,75" yerine "8,75 TL" gibi yanlış değer --vlm= ile 13, Gemma ile 9 karede
        # söylendi; iki okuma da aynı yarım rakamı gördüğü için birbirini onaylıyor.
        for side, texts in self.CUT.items():
            way = self.masa.base._import_app().analyze_framing_hint({'aim': side})
            for text in texts:
                for name, make in self.readers(self.masa.PatientReader, self.masa.EdgeReader, text).items():
                    said = self.answers(make, text, side)
                    for question, answer in zip(self.ASKED, said):
                        with self.subTest(reader=name, side=side, question=question, text=text[:9]):
                            self.assertNotRegex(answer, r'8,7|(?<!0)5\.03|15\.03|08\.202\b')
                            if question is None or 'doğrulayamadım' in answer:
                                self.assertIn(way, answer)
                                self.assertNotRegex(answer, 'sabit tut|yaklaştır|eğip')      # iki ayrı yön söylenmez
                    if text.startswith('NEME'):      # kenara değmeyen sayı söylenir
                        self.assertIn('08.2028', said[0], name)
                        self.assertIn('08.2028', said[2], name)
                        self.assertIn('500 mg', said[3], name)

    def test_the_line_that_was_asked_for_in_the_spare_mode(self):
        """"Kaç tablet var?" sorusuna yedek kip "500 mg" diyordu (1 Ocak 2027); jüri ekranında 3 tuşu bu soruyu sorar."""
        self.ASKED = ('Kaç tablet var?', 'Kaç gram?', 'Parti numarası ne?')
        label = 'NEMESTAN 500 mg\n20 film tablet\nParti A1234'
        self.assertEqual(self.answers(self.masa.EdgeReader, label, None), ['20 film tablet.', 'Bunu etikette okuyamadım.', 'Parti A1234.'])
        self.assertEqual(self.answers(self.masa.EdgeReader, label, 'left')[0], 'Bunu etikette okuyamadım.')      # "120"nin sonu olabilir

    def test_a_question_with_two_halves_gets_both(self):
        """"Parti numarası ve son kullanma tarihi ne?": yalnız parti söyleniyor, tarih sessizce atlanıyordu (1 Ocak 2027)."""
        self.ASKED = ('Parti numarası ve son kullanma tarihi ne?', 'Kaç tablet var ve kaç lira?', 'Kaç lira? Kaç tablet var?',
                      'Son kullanma tarihi ve dozu ne?', 'Kaç tablet var?')
        label = 'NEMESTAN 500 mg\n20 film tablet\nSKT 08.2028\nParti A1234\n48,75 TL'
        for name, make in self.readers(self.masa.PatientReader, self.masa.EdgeReader, label).items():
            lot, count, price, both, one = self.answers(make, label, None)
            with self.subTest(reader=name):
                self.assertEqual(lot, 'Parti A1234. Son kullanma tarihi 08.2028.')
                self.assertEqual(count, '20 film tablet. Tutar 48,75 TL.')
                self.assertEqual(price, 'Tutar 48,75 TL. 20 film tablet.')
                self.assertIn('08.2028', both)
                self.assertIn('500 mg', both)
                self.assertEqual(one, '20 film tablet.')
        bare = 'NEMESTAN 500 mg\nSKT 08.2028'      # tablet satırı yok: doz, sayının yerine söylenmez
        for name, make in self.readers(self.masa.PatientReader, self.masa.EdgeReader, bare).items():
            self.assertEqual(self.answers(make, bare, None)[-1], 'Bunu etikette okuyamadım.', name)

    def test_a_street_sign_that_runs_out_of_the_frame(self):
        """"125. Sokak" -> "Sokak tabelası: 25. Sokak" (gerçek Gemma, 27 Aralık): bu cümle sayı denetiminden geçmiyordu."""
        scene_look = sys.modules['scene_look']

        def make():
            look = {'sign': scene_look.STREET_SIGN, 'confidence': 'high'}
            reader = self.masa.PatientReader(generate=lambda body: {'response': json.dumps(look) if 'format' in body else '25. Sokak'})
            reader._think = False
            return reader
        cut, whole = self.answers(make, '25. Sokak', 'left')[0], self.answers(make, '25. Sokak', None)[0]
        self.assertEqual(whole, 'Sokak tabelası: 25. Sokak.')
        self.assertNotIn('25', cut)
        self.assertIn('Sokak tabelası', cut)
        self.assertIn('bileğini biraz sola çevir', cut)

    def test_a_number_only_gemma_saw_on_a_sign_is_told_as_unsure(self):
        """Tesseract tabelayı çoğu zaman hiç göremez; kesik "125" o zaman "Bursa, 12 kilometre" oluyor (27 Aralık)."""
        scene_look = sys.modules['scene_look']
        look = {'sign': scene_look.DIRECTION_SIGN, 'confidence': 'high', 'destinations': [{'place': 'Bursa', 'arrow': 'none', 'distance': '12'}]}

        def said(tesseract, body=look, question=None):
            from PIL import Image
            app, buf, page = self.masa.base._import_app(), io.BytesIO(), Image.new('L', (320, 240), 200)
            for x in range(0, 320, 16):
                page.paste(30, (x, 60, x + 8, 180))
            page.save(buf, 'JPEG')
            reader = self.masa.PatientReader(generate=lambda b: {'response': json.dumps(body) if 'format' in b else 'Bursa 12'})
            reader._think = False
            with unittest.mock.patch.object(app.Engine, '_extract_raw_text', lambda *a, **k: (tesseract, {'layout': None})):
                return reader(buf.getvalue(), question)['answer']
        self.assertEqual(said(''), f'Yön tabelası: Bursa, 12 kilometre. {self.masa.ONE_READER}')
        self.assertNotIn(self.masa.ONE_READER, said('Bursa 12'))
        free = {'answer': 'Bursa 123 kilometre uzakta.', 'about_person': False, 'search_query': ''}
        self.assertIn(self.masa.ONE_READER, said('', free, 'Bursa uzakta mı?'))
        count = {**free, 'answer': 'Masada 2 bardak var.'}      # saymak okumak değildir
        self.assertEqual(said('', count, 'Masada ne var?'), 'Masada 2 bardak var.')

    def test_a_banknote_that_runs_out_of_the_frame(self):
        """50 liranın sıfırı dışarıda kalınca renk bandı da şaşarsa "5 Türk lirası" deniyordu (27 Aralık, çizim)."""
        from PIL import Image
        import cut_frame
        buf = io.BytesIO()
        Image.new('RGB', (320, 240), (170, 110, 60)).save(buf, 'JPEG')

        def note(left):
            text = cut_frame.Text('5')
            text.meta = {'layout': {'words': [(left, 100, 60, 100, 95.0, '5')], 'size': (1600, 1200), 'angle': 0}}
            return self.masa.whole_note(buf.getvalue(), text='5', ocr_text=text, profile='yetiskin')
        self.assertEqual(note(700)['denomination'], 5)
        self.assertFalse(note(1538)['ok'])
        self.assertEqual(self.masa.whole_note(buf.getvalue(), text='5', ocr_text='5')['denomination'], 5)
        self.run_main('--sergi', '--vlm=', '--http', '0', '--no-alarm')
        self.assertIs(self.masa.base.bridge_tools.recognize_banknote, self.masa.whole_note)

    def test_a_reading_that_was_stopped_does_not_answer_for_the_next(self):
        """Durdurulan eski okuma geç biterse yeni karenin kesik yerleri kaybolmamalı."""
        reader = self.masa.PatientReader(generate=lambda body: {'response': 'NONE'})
        words = [(0, 200, 150, 50, 95.0, '8,75'), (180, 200, 60, 50, 95.0, 'TL')]
        layout = {'words': words, 'size': (1600, 1200), 'angle': 0}
        from PIL import Image
        photo = Image.new('L', (1600, 1200), 255)
        with unittest.mock.patch.object(reader.engine, '_extract_raw_text', lambda *a: ('8,75 TL', {'layout': layout})):
            seen = reader._tesseract(b'', photo, None)
        with unittest.mock.patch.object(reader.engine, '_extract_raw_text', lambda *a: ('ESKİ KARE', {'layout': None})):
            reader._tesseract(b'', photo, None)
        said, _ = reader._text_answer('8,75 TL', seen, {'code': 'ok'}, datetime.date(2026, 12, 27))
        self.assertNotIn('8,75', said)

    LETTER = ('Sayın veli\nPazartesi günü tören yapılacaktır\nÖğrenciler beyaz gömlek giyecektir\nTören bahçede başlayacaktır\n'
              'Yağmur yağarsa salonda yapılacaktır\nServisler aynı yerden kalkacaktır\nSaat 09.30\nTel 0312 555 12 34')

    def heard(self, first, second=None, question=None, profile='yetiskin'):
        reader = self.masa.PatientReader(generate=lambda body: {'response': ''}, profile=profile)
        return reader._text_answer(first, first if second is None else second, {'code': 'ok'}, datetime.date(2026, 12, 27), question)

    def test_a_page_is_read_to_its_end(self):
        """27 Aralık: masa sekiz satırlık yazının üç satırını okuyup susuyordu; saat hepsini okur."""
        said, _ = self.heard(self.LETTER)
        for line in self.LETTER.split('\n'):
            self.assertIn(line, said)
        self.assertIn('Metnin devamı var.', self.heard('\n'.join(f'{line} {n * "a"}' for n, line in enumerate(self.LETTER.split('\n') * 4)))[0])
        said, _ = self.heard(self.LETTER, self.LETTER.replace('12 34', '12 84').replace('09.30', '09.80'))
        self.assertIn('Servisler aynı yerden kalkacaktır', said)
        self.assertNotRegex(said, '09[.]30|12 34')
        self.assertIn('Bazı sayıları doğrulayamadım', said)
        self.assertEqual(self.heard('NAR EKŞİSİ 330 ml\n64,50 TL\nSKT 03/27', question='Bu ne?')[0],
                         'NAR EKŞİSİ 330 ml. Son kullanma tarihi 03/27. Tutar 64,50 TL.')

    def test_the_strength_beside_a_usage_is_said(self):
        """"0,25 mg tablet / Ağızdan alınır": iki okuma da gücü gördü, söylenen yalnız "Doz Ağızdan alınır." oldu."""
        for strength in ('0,25 mg', '500 mg', '120 mg/5 ml', '10 mg/ml'):
            for how in ('Ağızdan alınır', 'Doktor kontrolünde', 'Bol suyla yutunuz', 'Haricen kullanılır', 'Aç karnına alınız'):
                with self.subTest(strength=strength, how=how):
                    label = f'KLONAZEM\n{strength}\n{how}\nSKT: 08.2028'
                    said, checked = self.heard(label, question='Dozu ne?')
                    self.assertEqual(said, f'KLONAZEM: {strength}, {how}.')
                    self.assertIn({'kind': 'dosage', 'value': f'{strength}, {how}', 'status': 'verified'}, checked)
                    self.assertEqual(self.heard(label, question='Son kullanma tarihi ve dozu ne?')[0],
                                     f'Son kullanma tarihi 08.2028. KLONAZEM: {strength}, {how}.')
        said, checked = self.heard('KLONAZEM\n0,25 mg\nAğızdan alınır', 'KLONAZEM\n0,75 mg\nAğızdan alınır', 'Dozu ne?')
        self.assertNotRegex(said, r'\d')
        self.assertEqual([c['status'] == 'verified' for c in checked], [False])
        said, _ = self.heard('PARASET şurup\nGünde 2 kez 1/2 ölçek\n120 mg/5 ml', question='Dozu ne?')
        self.assertEqual(said.count('Kullanım şeklini doğrulayamadım'), 1)

    def test_each_photo_has_its_own_checks(self):
        reader = self.masa.PatientReader(generate=lambda body: {'response': ''})
        for text, kinds in (('PEYNİR\n48,75 TL', ['price']), ('SÜT\nSKT: 08.2028', ['expiry']), ('Merhaba', [])):
            _, checked = reader._text_answer(text, text, {'code': 'ok'}, datetime.date(2026, 12, 27))
            self.assertEqual([c['kind'] for c in checked], kinds)

    def test_read_all_of_it_takes_the_reading(self):
        """Cevap "tamamı için 'hepsini oku' de" diyor; "tamamını oku" ise Gemma'ya soru olarak gidiyordu."""
        asked = []
        bridge = self.masa.DeskBridge.__new__(self.masa.DeskBridge)
        with unittest.mock.patch.object(self.masa.DeskBridge, 'request_read', lambda _, **kw: asked.append(kw)), \
                unittest.mock.patch.object(self.masa.base.Bridge, 'ask', lambda _, q, source='ask': asked.append(q)):
            for said in ('Hepsini oku', 'Tamamını oku.', 'BANA HER ŞEYİ OKU', 'Etiketin tamamını oku lütfen', 'Baştan sona okur musun?',
                         'Tekrar oku', 'Bir daha dene', 'Yanıldın, tekrar bak', 'Yanlış okudun'):      # cevaplar "tekrar dene" diyor
                bridge.ask(said)
                self.assertEqual(asked.pop()['kind'], 'text', said)
            for said in ('Maillerin hepsini oku', 'İmdat, hepsini oku', 'Her şeyi anlat', 'Fiyatı ne?', 'dur'):
                bridge.ask(said)
                self.assertEqual(asked.pop(), said)

    def asked(self, label, question, free='', person=False):
        """Bir sorunun bütün yolu: Gemma etiketi yazar, serbest soruya `free` cevabını verir; Tesseract aynı yazıyı okur."""
        from PIL import Image
        buf, app = io.BytesIO(), self.masa.base._import_app()
        page = Image.new('L', (320, 240), 200)
        for x in range(0, 320, 16):
            page.paste(30, (x, 60, x + 8, 180))
        page.save(buf, 'JPEG')
        reply = json.dumps({'about_person': person, 'answer': free})
        meta = {'framing': None, 'low_light_enhanced': False, 'glare_compensated': False, 'ocr_cache_hit': False, 'layout': None}
        with unittest.mock.patch.object(app.Engine, '_extract_raw_text', lambda *a, **k: (label, dict(meta))), \
                unittest.mock.patch.object(app.Engine, '_second_text', staticmethod(lambda second, meta: label)):
            reader = self.masa.PatientReader(generate=lambda body: {'response': reply if 'format' in body else label})
            reader._think = False
            return reader(buf.getvalue(), question)['answer']

    MEDICINE = 'PARASEN 500 mg\nParasetamol\n20 tablet\nGünde 3 kez 1 tablet\nAğızdan alınır\nSKT: 08.2028\nParti No: A1234'
    FOOD = 'FINDIKLI BİSKÜVİ\nNet 250 g\nAlerjen: gluten, fındık, süt\nTETT: 15.03.2027\nFiyat: 64,90 TL'

    def test_permission_is_not_given_from_a_photo(self):
        """27 Aralık: "Bunu içebilir miyim?" sorusuna kutu anlatılıyordu; tarihi geçmiş ayranda uyarı da yoktu."""
        for question in ('Bunu içebilir miyim?', 'Bunu çocuğuma verebilir miyim?', 'İki tane içsem sorun olur mu?'):
            said = self.asked(self.MEDICINE, question, 'Evet, içebilirsin.')
            self.assertIn('PARASEN 500 mg', said)
            self.assertTrue(said.endswith('Buna kameradan bakıp karar veremem. Doktoruna ya da eczacına sor.'), said)
        said = self.asked('AYRAN\n300 ml\nSKT: 12.11.2026', 'Bozulmuş mu?', 'Hayır, taze.')
        self.assertTrue(said.startswith('Dikkat! Son kullanma tarihi geçmiş: 12.11.2026.'), said)
        self.assertNotIn('taze', said)
        said = self.asked(self.FOOD, 'Çölyak hastasıyım, yiyebilir miyim?', 'Evet.')
        self.assertIn('gluten', said)
        self.assertIn('karar veremem', said)
        for question in ('Karşıya geçebilir miyim?', 'Yol boş mu?', 'Caddeyi geçeyim mi?'):
            self.assertEqual(self.asked('', question, 'Evet, geçebilirsin.'),
                             'Karşıya geçip geçemeyeceğini fotoğraftan söyleyemem. Geçmeden önce trafiği kulağınla da kontrol et.')

    def test_ordinary_questions_are_not_taken_for_a_permission(self):
        for question in ('Bana bilgi verebilir misin?', 'Bunu okuyabilir misin?', 'Fıstık içerebilir mi?', 'Kapı açık mı?',
                         'Yol tabelası var mı?', 'Yolda ne var?', 'Işık yeşil mi?', 'Tarihi geçmiş mi?', 'İçinde süt var mı?'):
            said = self.masa.base._import_app().tr_fold(question)
            self.assertIsNone(self.masa._MAY_I_RE.search(said) or self.masa._CROSS_RE.search(said), question)

    def test_what_is_printed_answers_the_question(self):
        for label, question, line in (
                (self.MEDICINE, 'Parti numarası ne?', 'Parti No: A1234.'), (self.MEDICINE, 'Kaç tablet var?', '20 tablet.'),
                (self.FOOD, 'Kaç gram?', 'Net 250 g.'), ('AYRAN\n300 ml\nSoğuk içiniz', 'Kaç mililitre?', '300 ml.')):
            self.assertEqual(self.asked(label, question, 'Bilmiyorum.'), line)
        self.assertEqual(self.asked('ÇAY', 'Kaç gram?', 'Gramajı görünmüyor.'), 'Gramajı görünmüyor.')

    def test_a_number_the_readings_disagree_on_is_not_the_asked_line(self):
        reader = self.masa.PatientReader(generate=lambda body: {'response': ''})
        said, _ = reader._text_answer(self.FOOD, self.FOOD.replace('250', '280'), {'code': 'ok'}, datetime.date(2026, 12, 27), 'Kaç gram?')
        self.assertNotRegex(said, '250|280')

    def test_a_medicine_question_reads_the_box_not_the_model(self):
        """"Bu bir ilaç mı?" → "Doz bilgisi iki okumada farklı çıktı": iki okuma da 500 mg idi."""
        for question, free in (('Bu bir ilaç mı?', "Evet, bu bir ilaçtır ve üzerinde PARASEN 500 mg yazmaktadır."), ('İlacın adı ne?', '')):
            said = self.asked(self.MEDICINE, question, free)
            self.assertTrue(said.startswith('PARASEN 500 mg. Son kullanma tarihi 08.2028.'), said)
            self.assertNotIn('farklı', said)
        for question in ('Bu ilaç ne işe yarar?', 'Bunun yan etkisi var mı?'):
            said = self.asked(self.MEDICINE, question, 'Ağrı kesicidir, yan etkisi yoktur.')
            self.assertNotRegex(said, 'kesici|yoktur')
            self.assertTrue(said.endswith('Doktoruna ya da eczacına sor.'), said)
        self.assertEqual(self.asked('TORNAVİDA', 'Bu ne işe yarar?', 'Vida sıkmaya yarar.'), 'Vida sıkmaya yarar.')

    def test_two_boxes_are_compared_by_the_listener(self):
        """27 Aralık: model önceki konuşmaya bakıp başka bir kutu için de "Evet, aynı" diyordu."""
        said = self.asked(self.MEDICINE, 'Bu, az öncekiyle aynı mı?', 'Evet, aynı.')
        self.assertTrue(said.startswith('PARASEN 500 mg.'), said)
        self.assertNotIn('aynı', said)
        turns = [{'kind': 'full', 'answer': 'KETOZEN 25 mg. Son kullanma tarihi 11.2027.', 'observation': None, 'user': 'bu ne'},
                 {'kind': 'ask', 'answer': 'Rica ederim.', 'observation': None, 'user': 'teşekkürler'}]
        import asked
        self.assertEqual(asked.before(turns), 'Az önceki: KETOZEN 25 mg. Son kullanma tarihi 11.2027. Şimdiki:')
        turns.append({'kind': 'compare', 'answer': 'Az önceki: KETOZEN 25 mg. Şimdiki: PARASEN 500 mg.', 'observation': None, 'user': ''})
        self.assertEqual(asked.before(turns), 'Az önceki: PARASEN 500 mg. Şimdiki:')
        self.assertEqual(asked.before([]), 'Az öncekini hatırlamıyorum. Şimdiki:')

    def test_nothing_is_promised(self):
        """"Yarın dokuzda hatırlat" → "hatırlatabilirim" denmiş, hiçbir şey kurulmamıştı."""
        for free in ('Annenizi arıyorum.', 'Yarın saat dokuzda ilacınızı hatırlatabilirim.', 'Mesajı gönderdim.', 'Müziği açacağım.'):
            self.assertEqual(self.asked('ÇAY', 'Şunu yap', free), self.masa._CANNOT_DO)
        for free in ('Elma kırmızı renktedir.', 'Fotoğrafta bir arama tuşu var.', 'Kapı açık.', 'Kurabiye kutusu.'):
            self.assertEqual(self.asked('ÇAY', 'Ne görüyorsun?', free), free)

    def test_who_is_not_offered_while_faces_are_off(self):
        reader = self.masa.PatientReader(generate=lambda body: {'response': ''})
        self.assertNotIn('Kim var', self.masa.DeskBridge(FakePort(), reader, log=lambda *a: None).reader.ASK_PERSON)
        self.assertIn('bir kişi var', self.asked('ÇAY', 'Bu kim?', 'Bir kadın.', person=True))

    def test_a_letter_is_not_cut_in_the_middle_of_a_sentence(self):
        letter = ('Sayın veli,\nOkulumuzda pazartesi günü tören\nyapılacaktır. Öğrencilerimizin beyaz\ngömlek giymesini rica ederiz.\n'
                  'Tören saat 09.30 da bahçede\nbaşlayacaktır. Yağmur yağarsa\nspor salonunda yapılacaktır.')
        said, _ = self.heard(letter, question='Burada ne yazıyor?')
        self.assertIn('pazartesi günü tören yapılacaktır.', said)
        self.assertTrue(said.endswith("Devamı var; 'hepsini oku' de."), said)
        said, _ = self.heard(letter)
        self.assertNotRegex(said, r'[.] [a-zçğıöşü]')
        self.assertIn('09.30', said)
        self.assertNotIn('Devamı var', self.heard('KÜÇÜK PRENS\nÇocuk Klasikleri', question='Bu ne?')[0])

    def test_a_whole_label_is_read_as_before(self):
        base = self.masa.base
        for text in self.CUT['left']:
            old = self.readers(self.reader_was, self.local_was, text)
            for name, make in self.readers(self.masa.PatientReader, self.masa.EdgeReader, text).items():
                for framing in ({'aim': 'ok', 'clipped': []}, None):
                    with self.subTest(reader=name, framing=framing):
                        said = self.answers(make, text, None, framing)
                        self.assertIn('8,75 TL', said[0])
                        for line in text.split('\n'):      # hiçbir satır atlanmaz
                            self.assertIn(line, said[0])
                        self.assertNotRegex(' '.join(said), 'doğrulayamadım|çevir')
                        if name != 'Gemma':
                            self.assertEqual(said, self.answers(old[name], text, None, framing))
        self.assertIsNot(base.LocalReader, self.masa.EdgeReader)

    def test_the_backup_reader_is_the_one_that_opens(self):
        self.assertEqual(self.run_main('--sergi', '--vlm=', '--http', '0', '--no-alarm')[0], 2)      # kart yok
        self.assertIs(self.masa.base.LocalReader, self.masa.EdgeReader)
        self.assertFalse([said for said in self.said if 'üçüncü okuyucu' in said])
        self.third = False
        self.run_main('--sergi', '--vlm=', '--http', '0', '--no-alarm')
        self.assertTrue([said for said in self.said if said.startswith('üçüncü okuyucu kapalı')])

    def test_the_third_reader_is_opened_from_the_environment_next_door(self):
        """The desk's Python has no onnxruntime; only that library may come from .tools/agent-e2e (27 Dec 2026)."""
        reader = self.masa.line_reader
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.dict(os.environ), unittest.mock.patch.dict(sys.modules):
            os.environ.pop('REHBER_LINE_MODEL', None)
            sys.modules.pop('onnxruntime', None)
            root, path = pathlib.Path(tmp), list(sys.path)
            site = root / f'.tools/agent-e2e/lib/python{sys.version_info[0]}.{sys.version_info[1]}/site-packages'
            with unittest.mock.patch.object(reader, 'runtime_available', lambda: 'rehber_beside' in sys.modules or bool(self.load_beside())):
                self.assertFalse(self.masa.third_reader(root))      # nothing there
                self.assertNotIn('REHBER_LINE_MODEL', os.environ)
                model = root / '.tools/ocr-models/ch_PP-OCRv4_rec_infer.onnx'
                model.parent.mkdir(parents=True)
                model.touch()
                self.assertFalse(self.masa.third_reader(root))      # the file without the library
                site.mkdir(parents=True)
                (site / 'rehber_beside.py').touch()
                importlib.invalidate_caches()
                self.assertTrue(self.masa.third_reader(root))
                self.assertEqual(os.environ['REHBER_LINE_MODEL'], str(model))
            self.assertEqual(sys.path, path)      # nothing else is taken from there

    @staticmethod
    def load_beside():
        try:
            return importlib.import_module('rehber_beside')
        except ImportError:
            return None

    def test_the_model_stays_loaded(self):
        asked, stop = [], threading.Event()

        class Reader:
            model = 'm'

            def _post(self, path, body, timeout=None):
                asked.append((path, body['keep_alive']))
                if len(asked) == 2:
                    stop.set()
                raise OSError('kapalı')                # tek bir hata döngüyü bitirmez
        self.masa.keep_loaded(Reader(), stop, every=0.01)
        self.assertEqual(asked, [('/api/generate', '30m')] * 2)


if __name__ == '__main__':
    unittest.main()
