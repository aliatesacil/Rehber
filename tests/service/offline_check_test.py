"""Offline agreement check (app.py): without the cloud reader a critical number needs two OCR channels."""
import datetime
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ocr_fakes  # noqa: E402  (both OCR channels go through the faked app.subprocess.run)
import app as app_module  # noqa: E402
from app import (  # noqa: E402
    MAX_OCR_EDGE,
    OFFLINE_SECOND_SCALE,
    App,
    Engine,
    apply_offline_check,
    offline_agreement,
    second_ocr_image,
)

TOKEN = 'x' * 40
TODAY = datetime.date(2026, 12, 11)


def page_jpeg(size=(240, 180)):
    image = Image.new('RGB', size, (225, 225, 225))
    draw = ImageDraw.Draw(image)
    for y in range(20, size[1] - 20, 18):
        draw.rectangle((20, y, size[0] - 30, y + 6), fill=(30, 30, 30))
    buf = io.BytesIO()
    image.save(buf, 'JPEG', quality=90)
    return buf.getvalue()


def silence(path):
    with wave.open(path, 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b'\0\0' * 1600)


class Pieces(unittest.TestCase):
    def test_second_channel_image(self):
        small = second_ocr_image(Image.new('RGB', (200, 100), (90, 90, 90)))
        self.assertEqual((small.mode, small.size), ('L', (300, 150)))
        big = second_ocr_image(Image.new('RGB', (3200, 1600)))
        self.assertEqual(big.size, (round(MAX_OCR_EDGE * OFFLINE_SECOND_SCALE), round(800 * OFFLINE_SECOND_SCALE)))

    def test_agreement(self):
        cases = [
            ('expiry', '08.2028', 'SKT: 08/2028', 'agree'),
            ('expiry', '08.2028', 'SKT: 09.2028', 'differ'),
            ('dosage', '500 mg', 'PAROL 500mg tablet', 'agree'),
            ('dosage', '500 mg', 'PAROL 50 mg tablet', 'differ'),
            ('price', '89,50 TL', 'Fiyat: 89.50 TL', 'agree'),
            ('price', '89,50 TL', 'Fiyat: 39,50 TL', 'differ'),
            ('price', '89,50 TL', '', 'missing'),
            ('expiry', '08.2028', 'okunaksız satır', 'missing'),
        ]
        for kind, first, second_text, verdict in cases:
            self.assertEqual(offline_agreement(kind, first, second_text, TODAY), verdict, (kind, second_text))

    def test_how_often_is_part_of_the_dose(self):
        # Until 21 Dec 2026 only "500 mg" was compared: "Günde 2 kez" was spoken although the second channel read 3.
        cases = [
            ('500 mg, Günde 2 kez', 'PAROL 500 mg\nGünde 2 kez', 'agree'),
            ('500 mg, Günde 2 kez', 'PAROL 500 mg\nGünde 3 kez', 'differ'),
            ('500 mg, Günde 2 kez', 'PAROL 500 mg', 'differ'),
            ('500 mg, Günde iki defa', 'PAROL 500 mg\nGünde 2 kez', 'agree'),
            ('500 mg, 2x1', 'PAROL 500 mg\n2 x 1', 'agree'),
            ('500 mg, 2x1', 'PAROL 500 mg\n3x1', 'differ'),
            ('8 saatte bir', '8 saatte bir', 'agree'),
            ('8 saatte bir', '6 saatte bir', 'differ'),
            # no number at all: the same words in both readings
            ('tok karnına', 'tok karnına', 'agree'),
            ('tok karnına', 'aç karnına', 'differ'),
        ]
        for first, second_text, verdict in cases:
            self.assertEqual(offline_agreement('dosage', first, second_text, TODAY), verdict, (first, second_text))

    def test_pack_size_is_not_a_dose(self):
        # The one wrong value that passed the offline check on seed 43 was "10 kapsül" read as the dose.
        from app import extract_smart_highlights
        self.assertNotIn('dosage', extract_smart_highlights('ASPİFEN\n10 kapsül\nLot: 24K311'))
        self.assertNotIn('dosage', extract_smart_highlights('20 film tablet'))
        self.assertEqual(extract_smart_highlights('PAROL 500 mg\n20 film tablet\nGünde 2 kez 1 tablet')['dosage'],
                         '500 mg, Günde 2 kez 1 tablet')
        self.assertEqual(extract_smart_highlights('Günde 3 kez 2 tablet')['dosage'], 'Günde 3 kez 2 tablet')
        self.assertEqual(extract_smart_highlights('Her seferde 5 damla')['dosage'], 'Her seferde 5 damla')

    def test_unconfirmed_numbers_are_not_spoken(self):
        qa = {'intent': 'dosage', 'answer': 'PAROL: 500 mg.', 'first_sentence': 'PAROL: 500 mg.'}
        self.assertEqual(apply_offline_check(qa, 'dosage', '500 mg', 'agree')['answer'], 'PAROL: 500 mg.')
        for kind, value, answer in (('dosage', '500 mg', 'PAROL: 500 mg.'),
                                    ('expiry', '08.2028', 'Son kullanma tarihi 08.2028.'),
                                    ('price', '89,50 TL', 'Tutar 89,50 TL.')):
            for verdict in ('differ', 'missing'):
                for profile in ('cocuk', 'yetiskin', 'yasli', 'uzman'):
                    out = apply_offline_check({'intent': kind, 'answer': answer}, kind, value, verdict, profile)
                    digits = ''.join(ch for ch in value if ch.isdigit())
                    self.assertNotIn(digits[:2], ''.join(ch for ch in out['answer'] if ch.isdigit()),
                                     (kind, verdict, profile, out['answer']))
                    self.assertFalse(out['verified'])
                    self.assertEqual(out['offline_check'], verdict)
        out = apply_offline_check({'intent': 'expiry'}, 'expiry', '08.2028', 'differ')
        self.assertEqual(out['answer'], 'Son kullanma tarihi iki okumada farklı çıktı; doğrulayamadım. '
                                        'Bileğini bir saniye sabit tutup tekrar dene.')


class EndToEnd(unittest.TestCase):
    def ask(self, first, second, question='Son kullanma tarihi ne?', engine=None, path='/v1/ask'):
        app = App(TOKEN, engine or Engine(enable_cache=False))
        calls = []

        def run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                calls.append(Path(cmd[2]).name)
                Path(cmd[2] + '.txt').write_text(second if cmd[2].endswith('ocr_second') else first,
                                                 encoding='utf-8')
            elif cmd[0] == 'espeak-ng':
                silence(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3')
        env = {'PATH_INFO': path, 'REQUEST_METHOD': 'POST', 'HTTP_AUTHORIZATION': 'Bearer ' + TOKEN,
               'HTTP_X_REQUEST_ID': '01' * 16, 'CONTENT_TYPE': 'image/jpeg', 'HTTP_X_QUESTION': question}
        body = page_jpeg()
        env.update({'CONTENT_LENGTH': str(len(body)), 'wsgi.input': io.BytesIO(body)})
        captured = []
        with patch('app.subprocess.run', side_effect=run):
            data = b''.join(app(env, lambda status, headers: captured.append(status)))
        self.assertEqual(captured, ['200 OK'])
        if path.endswith('/stream'):
            return [json.loads(line) for line in data.decode('utf-8').splitlines() if line.strip()], calls
        return json.loads(data), calls

    @staticmethod
    def waited_for(calls):
        """The second read gets a head start and is ended when the answer does not need it; on a busy machine it has
        already begun by then. Whether it began is chance; that the answer was not checked against it is the rule."""
        return [name for name in calls if name != 'ocr_second']

    def test_agreeing_channels_speak_the_value(self):
        out, calls = self.ask('PAROL\nSKT: 08.2028', 'PAROL\nSKT: 08/2028')
        self.assertEqual(out['offline_check'], 'agree')
        self.assertIn('08.2028', out['answer'])
        self.assertEqual(sorted(calls), ['ocr', 'ocr_second'])

    def test_disagreeing_channels_withhold_the_value(self):
        out, _ = self.ask('PAROL\nSKT: 08.2028', 'PAROL\nSKT: 06.2028')
        self.assertEqual(out['offline_check'], 'differ')
        self.assertNotIn('2028', out['answer'])
        self.assertIn('iki okumada farklı', out['answer'])
        out, _ = self.ask('Doz: 500 mg', 'Doz: 50 mg', question='Dozu ne?')
        self.assertEqual(out['offline_check'], 'differ')
        self.assertNotIn('500', out['answer'])

    def test_stream_answers_are_checked_too(self):
        events, calls = self.ask('PAROL\nSKT: 08.2028', 'PAROL\nSKT: 06.2028', path='/v1/ask/stream')
        first = next(e for e in events if e['stage'] == 'first_answer')
        self.assertEqual(first['offline_check'], 'differ')
        self.assertNotIn('2028', first['answer'])
        self.assertEqual(sorted(calls), ['ocr', 'ocr_second'])
        events, _ = self.ask('PAROL\nSKT: 08.2028', 'SKT 08/2028', path='/v1/ask/stream')
        first = next(e for e in events if e['stage'] == 'first_answer')
        self.assertEqual((first['offline_check'], '08.2028' in first['answer']), ('agree', True))
        events, calls = self.ask('İçindekiler: süt', 'x', question='Süt var mı?', path='/v1/ask/stream')
        self.assertNotIn('offline_check', next(e for e in events if e['stage'] == 'first_answer'))
        self.assertEqual(self.waited_for(calls), ['ocr'])

    def test_second_channel_without_the_value_withholds_it(self):
        out, _ = self.ask('Fiyat: 89,50 TL', '', question='Fiyatı ne?')
        self.assertEqual(out['offline_check'], 'missing')
        self.assertNotIn('89', out['answer'])

    def test_other_questions_and_absent_values_are_untouched(self):
        out, calls = self.ask('İçindekiler: süt, şeker', 'İçindekiler: süt', question='Süt var mı?')
        self.assertNotIn('offline_check', out)
        self.assertEqual(self.waited_for(calls), ['ocr'])
        out, _ = self.ask('PAROL tablet', 'PAROL tablet')
        self.assertNotIn('offline_check', out)  # "Son kullanma tarihi görünmedi" needs no check
        out, calls = self.ask('SKT: 08.2028', 'SKT: 06.2028', engine=Engine(enable_cache=False, offline_check=False))
        self.assertNotIn('offline_check', out)
        self.assertEqual(calls, ['ocr'])


class StoppableSecondRead(unittest.TestCase):
    """Real processes: a `tesseract` script on PATH stands in for the program."""

    def setUp(self):
        self.enterContext(patch.object(app_module._StoppableChild, 'run', ocr_fakes.REAL_CHILD_RUN))

    def test_stop_ends_a_running_process(self):
        child, ended = app_module._StoppableChild(), []

        def run():
            try:
                child.run(['sleep', '20'], timeout=30)
            except subprocess.SubprocessError as error:
                ended.append(error)
        thread, t0 = threading.Thread(target=run), time.monotonic()
        thread.start()
        while child._process is None:
            time.sleep(0.01)
        child.stop()
        thread.join(5)
        self.assertLess(time.monotonic() - t0, 5)
        self.assertIsInstance(ended[0], subprocess.CalledProcessError)
        with self.assertRaises(subprocess.SubprocessError):
            child.run(['true'], timeout=5)            # stopped before it started: never starts

    def test_a_child_that_ends_or_hangs_behaves_like_subprocess_run(self):
        app_module._StoppableChild().run(['true'], timeout=5)
        with self.assertRaises(subprocess.CalledProcessError):
            app_module._StoppableChild().run(['false'], timeout=5)
        hung = app_module._StoppableChild()
        with self.assertRaises(subprocess.TimeoutExpired):
            hung.run(['sleep', '20'], timeout=0.05)
        self.assertIsNotNone(hung._process.poll())    # killed, not left behind

    def fake_tesseract(self, directory, first, second_sleeps):
        script = Path(directory) / 'tesseract'
        script.write_text('#!/bin/sh\ncase "$2" in\n'
                          f'*ocr_second) echo $$ > {directory}/second.pid; exec sleep {second_sleeps};;\n'
                          f'*) while [ ! -f {directory}/second.pid ]; do sleep 0.01; done; printf "{first}" > "$2.txt";;\n'
                          'esac\n', encoding='utf-8')
        script.chmod(0o755)
        return patch.dict(os.environ, {'PATH': f'{directory}:{os.environ["PATH"]}'})

    def test_early_exits_do_not_wait_for_the_second_channel(self):
        # Until 21 Dec 2026 a frame without text waited up to 30 s for a reading nobody needed.
        for first, question in (('', 'Dozu ne?'), ('Sayfa', 'Oku'), ('PAROL tablet', 'Son kullanma tarihi ne?')):
            with self.subTest(first=first), tempfile.TemporaryDirectory() as d, self.fake_tesseract(d, first, 20):
                engine, t0 = Engine(enable_cache=False, auto_rotate=False), time.monotonic()
                try:
                    engine.ask(page_jpeg(), question=question)
                except app_module.NoTextError:
                    self.assertEqual(first, '')
                self.assertLess(time.monotonic() - t0, 8)
                pid = int(Path(d, 'second.pid').read_text())
                self.assertFalse(Path(f'/proc/{pid}').exists(), 'the second Tesseract is still running')


class SecondChannelAngle(unittest.TestCase):
    def test_the_second_channel_reads_at_the_angle_the_first_one_found(self):
        seen = []

        def run(cmd, **kwargs):
            tag = Path(cmd[2]).name
            with Image.open(cmd[1]) as image:
                size = image.size
            if tag == 'ocr_second':
                seen.append(size)
            upright = size[1] > size[0]                    # the page is legible only when the frame stands on its side
            ocr_fakes.write_reading(cmd, 'PAROL\nSKT: 08.2028' if tag == 'ocr_90' or (tag == 'ocr_second' and upright)
                                    else 'xoy ewsiueg', conf=94 if tag == 'ocr_90' else 40)
        engine = Engine()
        with patch('app.subprocess.run', side_effect=run):
            out = engine.ask(page_jpeg(), question='Son kullanma tarihi ne?', today=TODAY)
            self.assertEqual((out['offline_check'], '08.2028' in out['answer']), ('agree', True))
            self.assertEqual(seen[-1], (270, 360))         # 240 x 180 enlarged 1.5 times and turned
            reads = seen.count((270, 360))                 # the upright head start may or may not have begun
            again = engine.ask(page_jpeg(), question='SKT?', today=TODAY)   # both readings come from the cache
        self.assertEqual((again['offline_check'], seen.count((270, 360))), ('agree', reads))


class FakeLineReader:
    def __init__(self, text='', conf=0.97, available=True):
        self.text, self.conf, self.on, self.lines = text, conf, available, []

    def available(self):
        return self.on

    def read(self, image):
        self.lines.append(image)
        return self.text, self.conf


class ThirdReader(unittest.TestCase):
    """line_reader.py in the engine: it takes back what two Tesseract channels agree on, and can do nothing else."""
    LABEL = 'NORVISAN\n2,9 mg tablet\nSKT: 08.2028\nFİYAT: 45,50 TL'

    def ask(self, reader, question='Dozu ne?', label=None, second=None, engine=None, conf=95, tsv=True, **kw):
        label = label or self.LABEL

        def run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                text = (second if second is not None else label) if cmd[2].endswith('ocr_second') else label
                ocr_fakes.write_reading(cmd if tsv else cmd[:3], text, conf=conf)
        engine = engine or Engine(critical_line_reader=reader)
        with patch('app.subprocess.run', side_effect=run):
            return engine.ask(page_jpeg(), question=question, today=TODAY, **kw), engine

    def test_a_dose_both_tesseract_channels_misread_is_taken_back(self):
        # benchmark_dual_reader.py seed 46, image 780: the label says 2,5 mg
        reader = FakeLineReader(' 2,5 mg tablet ')
        out, engine = self.ask(reader)
        self.assertEqual((out['offline_check'], out['verified']), ('differ', False))
        self.assertNotRegex(out['answer'], r'\d')
        self.assertEqual(engine.last_read_checks['unverified'], {'dosage': 'conflict'})
        self.assertEqual(len(reader.lines), 3)                 # the date and the price of the page are compared as well
        self.assertEqual(reader.lines[0].mode, 'RGB')          # the photo's own pixels, not the filtered copy

    def test_it_never_supplies_or_confirms_a_value(self):
        out, _ = self.ask(FakeLineReader('2,9 mg tablet'), second='NORVISAN\n2,5 mg tablet')
        self.assertEqual(out['offline_check'], 'differ')       # the channels differ: its vote for one changes nothing
        reader = FakeLineReader('2,9 mg tablet')
        out, _ = self.ask(reader, second='okunaksız')
        self.assertEqual((out['offline_check'], reader.lines), ('missing', []))   # not even asked

    def test_without_a_sure_contradiction_the_answer_is_as_before(self):
        plain, _ = self.ask(FakeLineReader(available=False))
        self.assertEqual((plain['offline_check'], '2,9 mg' in plain['answer']), ('agree', True))
        for reader in (FakeLineReader('2,9 mg tablet'), FakeLineReader('2,5 mg tablet', conf=0.85), FakeLineReader(''),
                       FakeLineReader('NORVISAN')):
            out, _ = self.ask(reader)
            self.assertEqual(out['answer'], plain['answer'])
        reader = FakeLineReader('2,5 mg tablet')
        out, _ = self.ask(reader, tsv=False)                   # no word boxes: the line cannot be found
        self.assertEqual((out['answer'], reader.lines), (plain['answer'], []))

    def test_a_cached_reading_is_checked_too(self):
        reader = FakeLineReader('2,9 mg tablet')
        first, engine = self.ask(reader)
        self.assertEqual((first['offline_check'], first['cache_hit']), ('agree', False))
        reader.text = 'SKT: 03.2028'
        out, _ = self.ask(reader, question='Son kullanma tarihi ne?', engine=engine)
        self.assertEqual((out['offline_check'], out['cache_hit']), ('differ', True))
        self.assertEqual(len(reader.lines), 6)

    def test_the_other_part_of_a_dose_needs_no_reading(self):
        reader = FakeLineReader('Gunde 3 kez')
        label = 'PAROL\nGünde 2 kez'
        out, _ = self.ask(reader, label=label)
        self.assertEqual((out['offline_check'], reader.lines), ('agree', []))

    def test_what_gemma_and_tesseract_agree_on(self):
        from scene import SceneDescriber
        from ollama_fakes import FakeOllama, ollama_reply
        scene = {'hazards': [], 'visible_text': 'NORVISAN 2,9 mg', 'confidence': 'high', 'retake_advice': 'none',
                 'critical_values': [{'kind': 'dosage', 'value': '2,9 mg'}], 'speech': 'Bir ilaç kutusu: NORVISAN.'}
        for line, spoken in (('2,9 mg tablet', True), ('2,5 mg tablet', False)):
            describer = SceneDescriber(url='http://127.0.0.1:9', enabled=True,
                                       post=FakeOllama(ollama_reply(scene)))
            self.addCleanup(describer.close)
            engine = Engine(enable_cache=False, scene_describer=describer, critical_line_reader=FakeLineReader(line))

            def run(cmd, **kwargs):
                ocr_fakes.write_reading(cmd, self.LABEL)
            with patch('app.subprocess.run', side_effect=run):
                out = engine.describe(page_jpeg(), question='Bu ne?', cloud_consent=True, today=TODAY)
            self.assertEqual(out['source'], 'vlm+ocr', out)
            self.assertEqual('2,9' in out['speech'], spoken, out['speech'])
            value = out['critical_values'][0]
            self.assertEqual((value['verified'], value['status'] == 'conflict'), (spoken, not spoken))
            self.assertEqual(engine.last_read_checks['unverified'], {} if spoken else {'dosage': 'conflict'})


class LongerTexts(unittest.TestCase):
    """A summary, a whole page or an expired-date warning names the same numbers: one reading is not enough there."""
    LABEL = 'PAROL tablet\n500 mg\nGünde 2 kez\nSKT: 08.2028\nLot 25K1\nFİYAT: 89,50 TL'

    def engine(self, first=None, second=None, **kw):
        self.spoken = []

        def run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                ocr_fakes.write_reading(cmd, (self.LABEL if second is None else second)
                                        if cmd[2].endswith('ocr_second') else (first or self.LABEL))
            elif cmd[0] == 'espeak-ng':
                silence(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3')
        self.enterContext(patch('app.subprocess.run', side_effect=run))
        engine = Engine(critical_line_reader=FakeLineReader(available=False), **kw)
        real = engine._synthesize_mp3

        def speak(text, root, *args):
            self.spoken.append(text)
            return real(text, root, *args)
        engine._synthesize_mp3 = speak
        return engine

    def test_a_confirmed_page_is_read_as_before(self):
        for mode in ('full', 'smart', 'summary'):
            engine = self.engine()
            engine.convert(page_jpeg(), read_mode=mode, today=TODAY)
            self.assertEqual(self.spoken, [app_module.format_speech_text(self.LABEL, mode=mode, today=TODAY)])
            self.assertEqual(engine.last_read_checks['verified'],
                             {'expiry': '08.2028', 'dosage': '500 mg, Günde 2 kez', 'price': '89,50 TL'})

    def test_an_unconfirmed_value_is_left_out_of_every_reading_mode(self):
        second = self.LABEL.replace('08.2028', '03.2028')
        for mode in ('full', 'smart', 'summary'):
            with self.subTest(mode=mode):
                engine = self.engine(second=second)
                engine.convert(page_jpeg(), read_mode=mode, today=TODAY)
                self.assertNotIn('2028', self.spoken[0])
                self.assertIn('89,50 TL', self.spoken[0])
                self.assertIn('500 mg', self.spoken[0])
                self.assertTrue(self.spoken[0].endswith('Son kullanma tarihi iki okumada farklı çıktı; doğrulayamadım. '
                                                        'Bileğini bir saniye sabit tutup tekrar dene.'), self.spoken)
                self.assertEqual(engine.last_read_checks['unverified'], {'expiry': 'conflict'})
        self.assertIn('SKT: (emin değilim).', self.speech_of('full', second))

    def speech_of(self, mode, second, first=None):
        self.engine(first, second).convert(page_jpeg(), read_mode=mode, today=TODAY)
        return self.spoken[0]

    def test_dose_and_price_that_the_second_channel_missed(self):
        speech = self.speech_of('summary', 'PAROL tablet\nSKT: 08.2028')
        self.assertNotRegex(speech, r'500|89|Günde')
        self.assertIn('08.2028', speech)
        self.assertEqual(speech.count('Bileğini bir saniye sabit tutup'), 1)
        # a dose line may repeat ("500 mg", "500mg") and another strength may surface once the first is gone
        speech = self.speech_of('full', 'x', first='A 500 mg\nB 500mg\nC 250 mg\nD 125 mg')
        self.assertNotRegex(speech, r'\d')

    def test_a_spoken_reading_reports_its_verdict_in_a_header(self):
        conflict = self.LABEL.replace('08.2028', '03.2028')
        for second, question, expected in ((None, '', 'agree'), (conflict, '', 'differ'), ('x', '', 'missing'),
                                           (conflict, 'SKT ne?', 'differ'), (conflict, 'Dozu ne?', 'agree')):
            engine = self.engine(second=second)
            app = app_module.App('x' * 40, engine)
            engine.convert(page_jpeg(), question=question, today=TODAY)
            self.assertIn(('X-Offline-Check', expected), app._telemetry_headers(), question)
            engine.convert_stream(page_jpeg(), question=question, today=TODAY)   # also the kept reading
            self.assertEqual([v for k, v in app._telemetry_headers() if k == 'X-Offline-Check'], [expected])
        engine = self.engine(first='Bir varmış bir yokmuş.')
        engine.convert(page_jpeg(), today=TODAY)
        self.assertNotIn('X-Offline-Check', dict(app_module.App('x' * 40, engine)._telemetry_headers()))
        engine = self.engine(second=conflict)       # /v1/ask gives it from the answer: once, not twice
        result = engine.ask(page_jpeg(), question='SKT ne?', today=TODAY)
        app = app_module.App('x' * 40, engine)
        self.assertEqual([k for k, _ in app._scene_headers(result) + app._telemetry_headers()].count('X-Offline-Check'), 1)

    def test_only_the_total_of_a_receipt_is_withheld(self):
        receipt = 'MARKET\nEkmek 12,50 TL\nSüt 40,00 TL\nTOPLAM: 52,50 TL'
        speech = self.speech_of('smart', receipt.replace('52,50', '92,50'), first=receipt)
        self.assertNotIn('52,50', speech)
        self.assertNotIn('Tutar 12,50', speech)               # another amount never takes the total's place
        self.assertIn('Ekmek 12,50 TL', speech)

    def test_a_page_without_critical_values_is_untouched(self):
        page = 'Bir varmış bir yokmuş.\nEvvel zaman içinde.'
        self.assertEqual(self.speech_of('full', 'x', first=page), 'Bir varmış bir yokmuş. Evvel zaman içinde.')

    def test_the_stream_and_the_agents_look_read_the_checked_text(self):
        second = self.LABEL.replace('500 mg', '50 mg')
        engine = self.engine(second=second)
        first, rest = engine.convert_stream(page_jpeg(), read_mode='full', today=TODAY)
        self.assertTrue(first and all(rest))
        self.assertNotRegex(' '.join(self.spoken), r'500|beş yüz')
        application = App(TOKEN, self.engine(second=second))
        application._look_audio('read', '', page_jpeg(), 'yetiskin', None, False)
        self.assertNotIn('500', self.spoken[0])

    def test_the_same_page_again_keeps_its_verdicts(self):
        engine = self.engine(second=self.LABEL.replace('08.2028', '03.2028'))
        for read in (engine.convert, engine.convert, engine.convert_stream):
            read(page_jpeg(), read_mode='full', today=TODAY)
            self.assertEqual(engine.last_read_text, self.LABEL)
            self.assertEqual(engine.last_read_checks['unverified'], {'expiry': 'conflict'})
            self.assertEqual(engine.last_read_checks['verified']['price'], '89,50 TL')

    def test_ask_summary_and_whole_page(self):
        for question in ('Bu ne?', 'Oku'):
            out = self.engine(second=self.LABEL.replace('89,50', '39,50')).ask(page_jpeg(), question=question, today=TODAY)
            self.assertEqual((out['offline_check'], out['verified']), ('differ', False))
            self.assertNotIn('89,50', out['answer'])
            self.assertNotIn('89,50', json.dumps(out, ensure_ascii=False))      # nor in any field of the JSON
            out = self.engine().ask(page_jpeg(), question=question, today=TODAY)
            self.assertEqual(out['offline_check'], 'agree')

    def test_an_expired_date_in_front_of_a_dose(self):
        label = 'PAROL\n500 mg\nSKT: 08.2024'
        out = self.engine(label, label).ask(page_jpeg(), question='Dozu ne?', today=TODAY)
        self.assertIn('geçmiş: 08.2024', out['answer'])
        out = self.engine(label, label.replace('2024', '2029')).ask(page_jpeg(), question='Dozu ne?', today=TODAY)
        self.assertNotIn('2024', out['answer'])
        self.assertIn('500 mg', out['answer'])
        self.assertIn('Son kullanma tarihi iki okumada farklı', out['answer'])

    def test_a_product_line_with_a_dose(self):
        out = self.engine('PAROL 500 mg', 'PAROL 50 mg').ask(page_jpeg(), question='Son kullanma tarihi ne?', today=TODAY)
        self.assertNotIn('500', out['answer'])
        self.assertIn('Son kullanma tarihi görünmedi', out['answer'])

    def test_the_description_without_gemma(self):
        engine = self.engine(second=self.LABEL.replace('500 mg', '50 mg'))
        out = engine.describe(page_jpeg(), question='Bu ne?', today=TODAY)
        self.assertEqual((out['source'], out['offline_check']), ('ocr-fallback', 'differ'))
        self.assertNotIn('500', out['speech'])

    def test_switched_off(self):
        engine = self.engine(second='x', offline_check=False)
        engine.convert(page_jpeg(), read_mode='summary', today=TODAY)
        self.assertIn('08.2028', self.spoken[0])


if __name__ == '__main__':
    unittest.main()
