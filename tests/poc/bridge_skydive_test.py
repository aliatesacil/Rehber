"""Masa köprüsünde ChatGPT Skydive özelliklerinin yerel karşılıkları (usb_read_bridge.py, 16 Ara 2026):
cevap hızı ve kalıcı talimatlar, onay sorusu ("evet / hayır"), "unut", canlı bakış, panel rehberi, bilgisayar denetimi.

Kart usb_read_bridge_test.FakeDevice ile, Gemma sahte bir ModelChannel ile taklit edilir; hiçbir test gerçek modele,
kullanıcının masaüstüne ya da ağa gitmez."""
import base64
import importlib.util
import io
import json
import queue
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('usb_read_bridge_test', ROOT / 'tests/poc/usb_read_bridge_test.py')
ubt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ubt)
ub = ubt.ub
sys.path.insert(0, str(ROOT / 'services/ocr'))
import desk_control  # noqa: E402


def _have_pil():
    try:
        import PIL  # noqa: F401
    except ImportError:
        return False
    return True


def noise_jpeg(seed):
    """A sharp 640x480 preview frame; another seed is a different scene."""
    import random
    from PIL import Image
    rnd = random.Random(seed)
    im = Image.new('L', (80, 60))
    im.putdata([rnd.randrange(256) for _ in range(80 * 60)])
    im = im.resize((640, 480), Image.NEAREST).convert('RGB')
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=85)
    return buf.getvalue()


class FakeChannel:
    """ModelChannel in Gemma's place: answers from a queue (the last answer repeats), records prompts and aborts.
    block=True: a call waits until abort() (a long model call the read has to cut)."""

    def __init__(self, *replies, block=False):
        self.replies, self.block = list(replies), block
        self.model = 'gemma4:e4b-it-q4_K_M'
        self.bodies, self.aborts = [], 0
        self.cut = threading.Event()
        self.inside = threading.Event()

    def generate(self, body):
        self.bodies.append(body)
        if self.block:
            self.inside.set()
            self.cut.wait(5)
            self.cut.clear()
            raise OSError('cut')
        if not self.replies:
            return {'response': json.dumps({'new': False, 'say': '', 'box': [0, 0, 0, 0], 'warn': False,
                                            'about_person': False})}
        r = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        return {'response': r if isinstance(r, str) else json.dumps(r)}

    def abort(self):
        self.aborts += 1
        self.cut.set()


class GemmaReader:
    """OllamaReader's face to the bridge: answers a read, links settings, offers a model channel."""

    def __init__(self, channel=None):
        self.model, self.settings, self.asked = 'gemma4:e4b-it-q4_K_M', None, []
        self._channel = channel

    def channel(self):
        return self._channel

    def __call__(self, jpeg, question=None):
        self.asked.append(question)
        return {'ok': True, 'answer': f'cevap: {question}' if question else 'okundu'}


def look(say, box=(0, 0, 0, 0), new=True, warn=False):
    return {'new': new, 'say': say, 'box': list(box), 'warn': warn, 'about_person': False}


class SkydiveBridgeTest(unittest.TestCase):
    def start(self, reader=None, jpeg=ubt.JPEG):
        self.dev = ubt.FakeDevice('ok', jpeg=jpeg)
        self.reader = reader or GemmaReader()
        b = ub.Bridge(self.dev, self.reader, log=lambda *a: None, read_timeout=3)
        b.steady_wait = 0
        b.speech = lambda text, **kw: b'RIFF' + text.encode('utf-8')
        threading.Thread(target=b.pump, daemon=True).start()
        self.addCleanup(b.stop.set)
        self.addCleanup(b.stop_live, True)
        with b.cond:
            self.assertTrue(b.cond.wait_for(lambda: b.live_n > 0, timeout=2))
        self.b = b
        return b

    def reads(self):
        return [c for c in self.dev.commands if c.startswith('READ ')]

    def preview(self, frames, every=0.03):
        stop = threading.Event()

        def run():
            i = 0
            while not stop.wait(every):
                self.dev.live(frames[i % len(frames)])
                i += 1
        threading.Thread(target=run, daemon=True).start()
        self.addCleanup(stop.set)

    # ---- settings, standing instructions, the confirmation question ------------------------------------------
    def test_speed_and_a_standing_instruction_need_the_users_yes(self):
        b = self.start()
        self.assertIs(self.reader.settings, b.settings)       # Gemma follows the bridge's settings
        r = b.ask('Hızlı cevap ver.')
        self.assertEqual((r['kind'], b.settings.speed, b.status()['settings']['speed']), ('settings', 'fast', 'fast'))
        self.assertIn('Hızlı kipe', r['answer'])
        r = b.ask('Bundan sonra önce son kullanma tarihini söyle.')
        self.assertEqual(r['answer'], 'Bu talimatı kaydedeyim mi: Önce son kullanma tarihini söyle. Evet ya da hayır '
                                      'deyin.')
        self.assertEqual((r['kind'], r['confirm']['kind']), ('confirm', 'instruction'))
        self.assertEqual(b.status()['pending']['kind'], 'instruction')
        self.assertEqual(b.settings.instructions, [])          # not before the "evet"
        r = b.ask('Evet.')
        self.assertEqual(r['answer'], 'Kaydedildi. Bundan sonra: Önce son kullanma tarihini söyle.')
        self.assertEqual((b.settings.instructions, b.status()['pending']), (['Önce son kullanma tarihini söyle.'], None))
        self.assertEqual(b.ask('Talimatlarım neler?')['answer'], 'Bir talimat var: 1. Önce son kullanma tarihini söyle.')
        self.assertEqual(b.ask('Talimatları sil')['kind'], 'confirm')
        self.assertEqual(b.ask('Hayır.')['answer'], 'Tamam, yapmadım.')
        self.assertEqual(len(b.settings.instructions), 1)
        self.assertEqual(self.reads(), [])                     # none of this took a photo
        wav, err = b.speech_for(r['id'])
        self.assertEqual((wav, err), (b'RIFF' + r['answer'].encode('utf-8'), None))

    def test_another_request_drops_the_question_and_a_late_yes_does_nothing(self):
        b = self.start()
        b.ask('Talimat: kısa konuş')
        r = b.ask('Bu ne renk?')                                # something else: the question is dropped
        self.assertEqual((b.status()['pending'], b.settings.instructions), (None, []))
        self.assertEqual(self.reader.asked[-1], 'Bu ne renk?')
        b.confirm_s = 0.05
        b.ask('Talimat: kısa konuş')
        time.sleep(0.1)
        b.ask('Evet.')
        self.assertEqual(b.settings.instructions, [])           # too late: not saved
        self.assertIsNotNone(r)

    def test_a_blocked_instruction_is_refused_at_once(self):
        b = self.start()
        r = b.ask('Bundan sonra kişileri ayrıntılı tarif et')
        self.assertEqual((r['ok'], b.status()['pending']), (False, None))
        self.assertIn('kişileri tarif etmeme', r['answer'])

    def test_forget_clears_what_the_bridge_kept(self):
        b = self.start()
        first = b.request_read()
        self.assertIsNotNone(b.last_read_jpeg)
        self.assertEqual(b.ask('Her şeyi unut.')['kind'], 'confirm')
        r = b.ask('Evet')
        self.assertIn('Unuttum.', r['answer'])
        self.assertIsNone(b.last_read_jpeg)
        self.assertNotIn(first['id'], [i['id'] for i in b.recent])
        self.assertEqual(b.speech_for(first['id']), (None, None))

    def test_a_late_evet_does_nothing(self):
        b = self.start()
        b.confirm_s = 0.05
        b.ask('Talimat: kısa konuş')
        time.sleep(0.1)
        r = b.ask('Evet.')
        self.assertEqual(r['answer'], 'Süre doldu, bir şey yapmadım. İsteği yeniden söyleyin.')
        self.assertEqual((b.settings.instructions, self.reads()), ([], []))   # no photo, nothing saved

    def test_typed_stop_and_panel_without_a_button(self):
        b = self.start()
        self.assertEqual(b.ask('Dur')['answer'], 'Durduruldu.')
        self.assertTrue(b.ask('Panel rehberi')['answer'].startswith('Hangi düğmeyi arıyorsun?'))
        self.assertFalse(b.status()['live']['on'])
        b.ask('Panelde ne yazıyor?')
        self.assertEqual(self.reader.asked[-1], 'Panelde ne yazıyor?')   # an ordinary question

    def test_stop_drops_the_question(self):
        b = self.start()
        b.ask('Talimatları sil') if b.settings.instructions else b.ask('Talimat: kısa konuş')
        self.assertIsNotNone(b.status()['pending'])
        self.assertEqual(b.cancel_read()['cancelled'], True)
        self.assertIsNone(b.status()['pending'])

    # ---- live look -------------------------------------------------------------------------------------------
    def test_live_look_needs_gemma_and_a_camera(self):
        b = self.start(reader=lambda jpeg, question=None: {'ok': True, 'answer': 'x'})
        r = b.ask('Canlı bak')
        self.assertEqual((r['ok'], b.status()['live']['on']), (False, False))
        self.assertIn('--vlm', r['answer'])
        b = self.start(reader=GemmaReader(FakeChannel()))
        b.live_at = time.monotonic() - 30
        self.assertEqual(b.ask('Canlı bak')['answer'], 'Kamera görüntüsü yok.')

    @unittest.skipUnless(_have_pil(), 'Pillow yok')
    def test_live_look_says_what_changes_until_stopped(self):
        ch = FakeChannel(look('Solunda açık bir kapı var.', box=(200, 30, 700, 250), warn=True),
                         look('', new=False))
        b = self.start(reader=GemmaReader(ch))
        b.settings.set_speed('fast')
        self.preview([noise_jpeg(1), noise_jpeg(2)])
        r = b.ask('Canlı bak.')
        self.assertTrue(r['answer'].startswith('Canlı bakış açık.'))
        self.assertEqual(b.status()['live']['mode'], 'look')
        got = b.live_since(0, timeout=5)
        self.assertTrue(got['on'])
        ev = got['events'][0]
        self.assertEqual((ev['answer'], ev['urgent'], ev['kind'], ev['live_mode']),
                         ('Solda: açık bir kapı var.', True, 'live', 'look'))
        self.assertEqual(b.speech_for(ev['id'])[0], b'RIFF' + ev['answer'].encode('utf-8'))
        body = ch.bodies[0]
        self.assertEqual((body['model'], body['options']['temperature']), ('gemma4:e4b-it-q4_K_M', 0))
        self.assertEqual(base64.b64decode(body['images'][0])[:2], b'\xff\xd8')   # the preview frame, no READ
        self.assertEqual(self.reads(), [])
        self.assertTrue(b.cancel_read()['live_stopped'])          # Durdur / Escape stops live look too
        self.assertFalse(b.status()['live']['on'])
        self.assertGreaterEqual(ch.aborts, 1)

    @unittest.skipUnless(_have_pil(), 'Pillow yok')
    def test_a_question_steers_live_look_and_instant_answers_stay_instant(self):
        ch = FakeChannel(look('Kapı görmüyorum.', new=False))
        b = self.start(reader=GemmaReader(ch))
        self.preview([noise_jpeg(3)])
        b.ask('Canlı bak')
        r = b.ask('Kapıyı arıyorum.')
        self.assertEqual((r['answer'], r['steer']), ('Bakıyorum.', True))
        self.assertTrue(b.ask('Saat kaç?')['answer'].startswith('Saat '))
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not any('"Kapıyı arıyorum."' in x['prompt'] for x in ch.bodies):
            time.sleep(0.02)
        self.assertTrue(any('"Kapıyı arıyorum."' in x['prompt'] for x in ch.bodies))
        got = b.live_since(0, timeout=5)
        self.assertEqual(got['events'][-1]['answer_to'], 'Kapıyı arıyorum.')
        self.assertEqual(self.reads(), [])
        self.assertEqual(b.ask('Canlı bakışı kapat')['answer'], 'Kapattım.')

    @unittest.skipUnless(_have_pil(), 'Pillow yok')
    def test_a_date_or_dose_question_takes_the_verified_read_even_in_live_look(self):
        b = self.start(reader=GemmaReader(FakeChannel()))
        self.preview([noise_jpeg(7)])
        b.ask('Canlı bak')
        r = b.ask('Son kullanma tarihi ne?')
        self.assertEqual(r['answer'], 'cevap: Son kullanma tarihi ne?')   # the reader (Tesseract-checked path)
        self.assertEqual(len(self.reads()), 1)
        self.assertNotIn('steer', r)
        self.assertTrue(b.status()['live']['on'])

    @unittest.skipUnless(_have_pil(), 'Pillow yok')
    def test_a_read_takes_the_gpu_and_live_look_goes_on(self):
        ch = FakeChannel(block=True)
        b = self.start(reader=GemmaReader(ch))
        self.preview([noise_jpeg(4), noise_jpeg(5)])
        b.ask('Canlı bak')
        self.assertTrue(ch.inside.wait(5))
        r = b.request_read()
        self.assertEqual((r['answer'], r['error']), ('okundu', None))
        self.assertGreaterEqual(ch.aborts, 1)                       # the live call was cut for the read
        self.assertTrue(b.status()['live']['on'])                   # ... and live look did not stop

    @unittest.skipUnless(_have_pil(), 'Pillow yok')
    def test_two_starts_leave_one_loop_and_an_old_loops_sentence_is_dropped(self):
        b = self.start(reader=GemmaReader(FakeChannel()))
        self.preview([noise_jpeg(8)])
        b.ask('Canlı bak')
        first = b.live
        b.ask('Canlı bak')
        second = b.live
        self.assertIsNot(first, second)
        self.assertTrue(first.stopped.is_set())
        n = len(b.live_events)
        b._live_emit({'text': 'eski döngü'}, first)          # a late sentence of the stopped loop
        self.assertEqual(len(b.live_events), n)
        b._live_emit({'text': 'yeni döngü'}, second)
        self.assertEqual(b.live_events[-1]['answer'], 'yeni döngü')
        self.assertTrue(b.ask('Dur')['live_stopped'])
        self.assertTrue(second.stopped.is_set())

    @unittest.skipUnless(_have_pil(), 'Pillow yok')
    def test_a_question_during_the_panel_guide_does_not_change_the_button(self):
        b = self.start(reader=GemmaReader(FakeChannel({'panel': False})))
        self.preview([noise_jpeg(9)])
        b.ask("3'e basmama yardım et")
        r = b.ask('Bu ne?')
        self.assertNotIn('steer', r)
        self.assertEqual((b.live.mode.goal, b.status()['live']['goal']), ('3', '3'))
        b.ask("TAMAM'a basmama yardım et")                      # a new button: the guide starts over
        self.assertEqual(b.status()['live']['goal'], 'TAMAM')

    # ---- panel guide -----------------------------------------------------------------------------------------
    @unittest.skipUnless(_have_pil(), 'Pillow yok')
    def test_panel_guide_from_speech_ends_on_the_button(self):
        on_3 = {'panel': True, 'target_seen': True, 'target_label': '3', 'target_box': [100, 625, 300, 765],
                'finger_seen': True, 'finger_box': [180, 660, 1000, 720], 'note': ''}
        ch = FakeChannel(on_3)
        b = self.start(reader=GemmaReader(ch))
        self.preview([noise_jpeg(6)])
        r = b.ask("Asansörde 3'e basmama yardım et.")
        self.assertTrue(r['answer'].startswith('Panel rehberi: 3.'))
        self.assertEqual((b.status()['live']['mode'], b.status()['live']['goal']), ('panel', '3'))
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline and b.status()['live']['on']:
            time.sleep(0.02)
        texts = [e['answer'] for e in b.live_since(0, timeout=0.1)['events']]
        self.assertEqual(texts[-1], 'Parmağın 3 üzerinde. Şimdi bas.')
        self.assertFalse(b.status()['live']['on'])                  # it ended by itself
        self.assertIn('wants to press "3"', ch.bodies[0]['prompt'])

    # ---- the computer ----------------------------------------------------------------------------------------
    def test_computer_actions_only_with_desk_on_and_after_yes(self):
        b = self.start()
        launched = []
        apps = {'firefox-esr': {'names': ['firefox esr', 'firefox'], 'label': 'Firefox ESR'}}
        b.ask("Firefox'u aç")
        self.assertEqual(launched, [])                              # --desk off: the computer is not touched
        b.desk = desk_control.DeskControl(atspi=lambda *a: {'ok': False, 'error': 'usage'}, apps=apps,
                                          launch=launched.append)
        r = b.ask("Firefox'u aç")
        self.assertEqual((r['kind'], r['answer']), ('confirm', 'Firefox ESR açılsın mı? Evet ya da hayır deyin.'))
        self.assertEqual(b.ask('Evet.')['answer'], 'Firefox ESR açılıyor.')
        b.ask("Firefox'u aç")
        b.ask('Hayır')
        self.assertEqual(launched, ['firefox-esr'])
        self.assertTrue(b.status()['desk']['on'])

    def desk_task(self, *plans):
        """--desk with a fake AT-SPI (a clinic's form) and a fake planner in Gemma's place."""
        form = {'ok': True, 'app': 'Firefox', 'window': 'Diş Kliniği - Randevu', 'enabled': True, 'elements': [
            {'i': 0, 'path': [0, 1, 0], 'role': 'entry', 'name': 'Ad Soyad', 'editable': True, 'enabled': True,
             'value': ''},
            {'i': 1, 'path': [0, 1, 1], 'role': 'entry', 'name': 'Telefon', 'editable': True, 'enabled': True,
             'value': ''},
            {'i': 2, 'path': [0, 1, 2], 'role': 'push button', 'name': 'Randevu Al', 'enabled': True}]}
        self.desk_calls, plans = [], list(plans)

        def atspi(*args):
            self.desk_calls.append(args)
            return form if args[0] == 'elements' else {'ok': True}

        def planner(jpeg, prompt, schema):
            return json.dumps(plans.pop(0) if len(plans) > 1 else plans[0], ensure_ascii=False)

        def screenshot():
            from PIL import Image
            buf = io.BytesIO()
            Image.new('RGB', (64, 48)).save(buf, 'PNG')
            return buf.getvalue()
        return desk_control.DeskControl(planner=planner, atspi=atspi, apps={}, screenshot=screenshot,
                                        open_url=lambda url: None, sleep=lambda s: None)

    def acted(self):
        return [c for c in self.desk_calls if c[0] in ('fill', 'press')]

    @unittest.skipUnless(_have_pil(), 'Pillow yok')
    def test_a_three_step_task_asks_each_step_through_the_one_confirmation_question(self):
        b = self.start()
        self.http()
        b.desk = self.desk_task({'action': 'type', 'element': 0, 'text': 'Ali Yılmaz'},
                                {'action': 'type', 'element': 1, 'text': '0532 123 45 67'},
                                {'action': 'press', 'element': 2}, {'action': 'done', 'summary': 'Randevu alındı.'})
        ask = 'Yapayım mı? Evet ya da hayır de.'
        r = b.ask('Dişçiden randevu al, adım Ali Yılmaz, telefonum 0532 123 45 67')
        self.assertEqual((r['kind'], r['confirm']['kind']), ('confirm', 'desk'))
        self.assertEqual(r['answer'], "Görevi başlatıyorum; her adımı önce soracağım. Sıradaki adım: 'Ad Soyad' "
                                      f"alanına 'Ali Yılmaz' yazmak. {ask}")
        self.assertEqual((b.status()['pending']['kind'], self.acted()), ('desk', []))   # nothing before "evet"
        r = b.ask('Evet.')
        self.assertEqual((r['kind'], r['confirmed'], r['confirm']['kind']), ('confirm', True, 'desk'))
        self.assertEqual(r['answer'], f"Yazıldı. Sıradaki adım: 'Telefon' alanına '0532 123 45 67' yazmak. {ask}")
        self.assertEqual(self.acted(), [('fill', '0/1/0', 'Ad Soyad', 'Ali Yılmaz', 'Firefox')])
        code, j = self.call('/confirm', {'answer': 'yes'})                 # the page's Evet button: same question
        self.assertEqual((code, j['answer'], j['confirm']['kind']),
                         (200, f"Yazıldı. Sıradaki adım: 'Randevu Al' düğmesine basmak. {ask}", 'desk'))
        self.assertEqual(b.status()['pending']['question'], j['answer'])
        r = b.ask('Evet')
        self.assertEqual(r['answer'], "'Randevu Al' basıldı. Görev bitti: Randevu alındı.")
        self.assertNotIn('confirm', r)
        self.assertEqual(self.acted(), [('fill', '0/1/0', 'Ad Soyad', 'Ali Yılmaz', 'Firefox'),
                                        ('fill', '0/1/1', 'Telefon', '0532 123 45 67', 'Firefox'),
                                        ('press', '0/1/2', 'Randevu Al', 'Firefox')])
        self.assertEqual((b.status()['pending'], b.desk.task_status(), self.reads()), (None, None, []))

    @unittest.skipUnless(_have_pil(), 'Pillow yok')
    def test_an_emergency_comes_before_a_task_a_waiting_yes_and_the_tools(self):
        b = self.start()
        b.desk = self.desk_task({'action': 'press', 'element': 2})
        b.ask('Randevu formunu doldur')
        b.ask('Hayır')                                          # "Ne yapayım?": the task takes the next sentence
        r = b.ask('Nefes alamıyorum')
        self.assertEqual((r['intent'], b.desk.task_status(), self.acted()), ('emergency', None, []))
        self.assertIn("112'yi ara", r['answer'])
        b.ask('Talimat: kısa konuş')
        self.assertEqual(b.ask('Yangın var!')['intent'], 'emergency')
        b.ask('Evet.')                                          # not an answer to the old question any more
        self.assertEqual((b.settings.instructions, b.status()['pending']), ([], None))
        b.router = object()                                     # tools on: never reached
        self.assertEqual(b.ask('Yakınlarıma haber ver')['intent'], 'emergency')

    @unittest.skipUnless(_have_pil(), 'Pillow yok')
    def test_a_tasks_step_no_late_yes_and_dur(self):
        b = self.start()
        b.desk = self.desk_task({'action': 'press', 'element': 2})
        b.ask('Randevu formunu doldur')
        r = b.ask('Hayır')
        self.assertTrue(r['answer'].startswith('Tamam, yapmadım. Ne yapayım?'))
        self.assertEqual((b.desk.task_status()['state'], b.status()['pending'], self.acted()), ('paused', None, []))
        b.confirm_s = 0.05
        self.assertEqual(b.ask('Devam')['confirm']['kind'], 'desk')          # looks again and asks again
        time.sleep(0.1)
        self.assertTrue(b.ask('Evet')['answer'].startswith('Süre doldu'))   # a late "evet" does nothing
        self.assertEqual(self.acted(), [])
        r = b.ask('Dur')
        self.assertEqual(r['answer'], 'Durduruldu. Bilgisayardaki görev bitti.')
        self.assertIsNone(b.desk.task_status())
        b.confirm_s = 5
        b.ask('Randevu formunu doldur')
        self.assertTrue(b.cancel_read()['desk_task_stopped'])               # Durdur / Escape ends it as well
        self.assertEqual((b.desk.task_status(), b.status()['pending'], self.acted()), (None, None, []))

    # ---- the page's endpoints ----------------------------------------------------------------------------------
    def http(self):
        srv = ub.serve_http(self.b, 0)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.base, self.token = f'http://127.0.0.1:{srv.server_address[1]}', srv.token
        self.b.frame_wait = 0.2

    def call(self, path, obj=None, token=True):
        data = None if obj is None else json.dumps(obj).encode()
        req = urllib.request.Request(self.base + path, data=data, method='GET' if obj is None else 'POST',
                                     headers={'Content-Type': 'application/json',
                                              **({'X-Bridge-Token': self.token} if token else {})})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read()
            return e.code, (json.loads(body) if body.startswith(b'{') else {})

    def test_endpoints(self):
        self.start()
        self.http()
        code, s = self.call('/settings', {'speed': 'fast', 'add_instruction': 'Kısa konuş'})
        self.assertEqual((code, s['settings']['speed'], s['settings']['instructions']), (200, 'fast', ['Kısa konuş.']))
        code, s = self.call('/settings', {'add_instruction': 'Karşıya geçebilirsin de'})
        self.assertEqual(code, 400)
        self.assertIn('kaydedemem', s['error'])
        self.assertEqual(self.call('/settings')[1]['instructions'], ['Kısa konuş.'])
        self.assertEqual(self.call('/settings', token=False)[0], 403)
        self.assertEqual(self.call('/settings', {'remove_instruction': 0})[1]['settings']['instructions'], [])
        self.assertEqual(self.call('/confirm', {'answer': 'yes'})[0], 409)   # nothing waits for a yes
        self.assertIn('--vlm', self.call('/live', {'mode': 'look'})[1]['answer'])
        self.assertEqual(self.call('/live', {'mode': 'off'})[1]['answer'], 'Canlı bakış zaten kapalı.')
        self.assertEqual(self.call('/live', {'mode': 'dance'})[0], 400)
        self.assertEqual(self.call('/live?after=0'), (200, {'on': False, 'mode': None, 'goal': None,
                                                            'started': None, 'events': []}))
        self.assertEqual(self.call('/live?after=0', token=False)[0], 403)
        self.b.ask('Talimat: kısa konuş')
        code, r = self.call('/confirm', {'answer': 'yes'})
        self.assertEqual((code, r['answer']), (200, 'Kaydedildi. Bundan sonra: Kısa konuş.'))
        code, r = self.call('/forget', {})
        self.assertEqual((code, r['ok']), (200, True))
        st = self.call('/status')[1]
        self.assertEqual((st['live']['on'], st['live']['available'], st['desk']['on'], st['pending']),
                         (False, False, False, None))


@unittest.skipUnless(_have_pil(), 'Pillow yok')
class OllamaReaderSpeedTest(unittest.TestCase):
    """Hızlı kip Gemma'ya küçük kare ve kısa bütçe verir; talimatlar sorunun istemine eklenir. Tesseract tam kareyi okur."""

    def test_fast_mode_and_instructions_reach_gemma_only(self):
        from PIL import Image
        import bridge_settings
        calls, ocr_sizes = [], []

        def generate(body):
            calls.append(body)
            if 'format' in body:
                return {'response': json.dumps({'about_person': False, 'answer': 'Mavi bir kupa.'}),
                        'done_reason': 'stop'}
            return {'response': 'YAZI', 'done_reason': 'stop'}

        def ocr(jpeg, image, diag):
            ocr_sizes.append(Image.open(io.BytesIO(jpeg)).size)
            return ''
        r = ub.OllamaReader(generate=generate, ocr=ocr)
        r.settings = bridge_settings.Settings()
        buf = io.BytesIO()
        Image.new('RGB', (1600, 1200), (200, 200, 200)).save(buf, 'JPEG')
        uxga = buf.getvalue()
        r(uxga)
        self.assertEqual(calls[0]['options']['num_predict'], 600)            # careful: as before
        self.assertEqual(Image.open(io.BytesIO(base64.b64decode(calls[0]['images'][0]))).size, (1600, 1200))
        calls.clear()
        r.settings.set_speed('fast')
        r.settings.add_instruction('Renkleri önce söyle')
        r(uxga)
        self.assertEqual(calls[0]['options']['num_predict'], 300)
        self.assertEqual(Image.open(io.BytesIO(base64.b64decode(calls[0]['images'][0]))).size, (1024, 768))
        self.assertEqual(ocr_sizes, [(1600, 1200), (1600, 1200)])             # Tesseract keeps the whole frame
        calls.clear()
        out = r(uxga, question='Bu ne renk?')
        asked = [c for c in calls if 'format' in c]
        self.assertIn('"Renkleri önce söyle."', asked[0]['prompt'])
        self.assertNotIn('Renkleri', calls[0]['prompt'] if calls[0] is not asked[0] else '')   # not in transcription
        self.assertEqual(out['answer'], 'Mavi bir kupa.')


if __name__ == '__main__':
    unittest.main()
