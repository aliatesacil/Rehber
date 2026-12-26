"""Kadraj koçu: Tesseract kelime kutularından "yazının sağı kesik, sağa çevir" önerisi."""
import io
import json
import sys
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services/ocr'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_fakes  # noqa: E402,F401  (model tiers off unless set; refuses the real model transport)
from app import (  # noqa: E402
    App,
    Engine,
    FRAMING_AIMS,
    analyze_framing,
    analyze_framing_hint,
    detect_small_text,
    no_text_hint,
    parse_tesseract_tsv,
)
from scene import SceneDescriber  # noqa: E402
FONT = next((p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                         '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf') if Path(p).exists()), None)
LABEL = ['PARODEX 500 mg film tablet', '20 film tablet', 'Lot: 24K311', 'ÜT: 03.2026', 'SKT: 03.2028',
         'Ağızdan kullanılır.', '8699123456789']


def label_gray(font_size, canvas=(1600, 1600), origin=(300, 500)):
    """A medicine label drawn with a real font, softened like a wrist-camera frame."""
    img = Image.new('L', canvas, 238)
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, font_size)
    y = origin[1]
    for line in LABEL:
        draw.text((origin[0], y), line, font=font, fill=25)
        y += int(font_size * 1.45)
    return img.filter(ImageFilter.GaussianBlur(0.6))

TSV_HEADER = 'level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext'


def tsv(rows):
    lines = [TSV_HEADER, '1\t1\t0\t0\t0\t0\t0\t0\t1000\t800\t-1\t']
    for i, (left, top, w, h, conf, text) in enumerate(rows, start=1):
        lines.append(f'5\t1\t1\t1\t1\t{i}\t{left}\t{top}\t{w}\t{h}\t{conf}\t{text}')
    return '\n'.join(lines) + '\n'


def text_jpeg(size=(320, 240)):
    img = Image.new('RGB', size, (230, 230, 230))
    draw = ImageDraw.Draw(img)
    for y in range(40, size[1] - 40, 22):
        draw.rectangle([(30, y), (size[0] - 30, y + 8)], fill=(20, 20, 20))
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=90)
    return buf.getvalue()


def write_silence_wav(path):
    with wave.open(str(path), 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b'\x00\x00' * 1600)


class ParseTsvTest(unittest.TestCase):
    def test_keeps_only_word_rows_with_text(self):
        raw = tsv([(10, 20, 50, 18, 91.5, 'İlaç'), (70, 20, 40, 18, 88, 'kutusu')])
        raw += '5\t1\t1\t1\t1\t9\t5\t5\t0\t0\t95\tbos\n'      # sıfır boyut: atılır
        raw += '5\t1\t1\t1\t1\t9\t5\t5\t9\t9\t95\t\n'         # metinsiz: atılır
        raw += 'bozuk satir\n'
        words = parse_tesseract_tsv(raw)
        self.assertEqual([w[5] for w in words], ['İlaç', 'kutusu'])
        self.assertEqual(words[0][:4], (10, 20, 50, 18))

    def test_empty_and_none(self):
        self.assertEqual(parse_tesseract_tsv(''), [])
        self.assertEqual(parse_tesseract_tsv(None), [])


class AnalyzeFramingTest(unittest.TestCase):
    W, H = 1000, 800

    def centered(self, n=6, h=30):
        return [(300 + (i % 3) * 120, 300 + (i // 3) * 50, 100, h, 90, f'kelime{i}') for i in range(n)]

    def test_centered_text_is_ok_and_silent(self):
        f = analyze_framing(self.centered(), self.W, self.H)
        self.assertEqual(f['aim'], 'ok')
        self.assertEqual(f['clipped'], [])
        self.assertEqual(f['hint'], '')

    def test_text_cut_on_the_right_says_turn_right(self):
        words = self.centered() + [(900, 300, 99, 30, 90, 'devamı'), (905, 350, 95, 30, 85, 'kesik')]
        f = analyze_framing(words, self.W, self.H)
        self.assertEqual(f['aim'], 'right')
        self.assertIn('right', f['clipped'])
        self.assertIn('sağa', f['hint'])

    def test_text_cut_at_top_says_raise(self):
        words = self.centered() + [(300, 0, 100, 30, 90, 'üst'), (420, 3, 100, 30, 90, 'satır')]
        f = analyze_framing(words, self.W, self.H)
        self.assertEqual(f['aim'], 'up')
        self.assertIn('yukarı', f['hint'])

    def test_cut_on_both_sides_says_move_farther(self):
        words = self.centered() + [(0, 300, 80, 30, 90, 'sol'), (2, 350, 80, 30, 90, 'sol2'),
                                   (920, 300, 80, 30, 90, 'sağ'), (921, 350, 79, 30, 90, 'sağ2')]
        f = analyze_framing(words, self.W, self.H)
        self.assertEqual(f['aim'], 'farther')
        self.assertEqual(sorted(f['clipped']), ['left', 'right'])

    def test_reports_text_block_centre_and_extent(self):
        # Words span x 300..640 and y 300..380 of 1000 x 800: the band re-aims its camera at this point.
        f = analyze_framing(self.centered(), self.W, self.H)
        self.assertAlmostEqual(f['center'][0], 0.47, places=4)
        self.assertAlmostEqual(f['center'][1], 0.425, places=4)
        self.assertAlmostEqual(f['extent'][0], 0.34, places=4)
        self.assertAlmostEqual(f['extent'][1], 0.1, places=4)

    def test_centre_ignores_unreliable_words(self):
        words = self.centered() + [(950, 750, 40, 30, 20, 'gürültü'), (10, 10, 40, 30, 95, 'x')]
        f = analyze_framing(words, self.W, self.H)
        self.assertAlmostEqual(f['center'][0], 0.47, places=4)
        self.assertAlmostEqual(f['center'][1], 0.425, places=4)

    def test_tiny_text_says_move_closer(self):
        f = analyze_framing(self.centered(h=6), self.W, self.H)
        self.assertEqual(f['aim'], 'closer')
        self.assertIn('yaklaştır', f['hint'])

    def test_single_noisy_edge_word_does_not_trigger_in_a_full_frame(self):
        words = self.centered() + [(995, 300, 5, 30, 90, 'xx')]
        self.assertEqual(analyze_framing(words, self.W, self.H)['aim'], 'ok')

    def test_low_confidence_words_are_ignored(self):
        words = [(0, 300, 80, 30, 20, 'gürültü'), (2, 350, 80, 30, 30, 'leke')]
        self.assertIsNone(analyze_framing(words, self.W, self.H))

    def test_profiles_change_wording_not_direction(self):
        words = self.centered() + [(900, 300, 99, 30, 90, 'a1'), (905, 350, 95, 30, 85, 'b2')]
        hints = {p: analyze_framing(words, self.W, self.H, profile=p)['hint']
                 for p in ('cocuk', 'yetiskin', 'yasli', 'uzman')}
        self.assertIn('deneyin', hints['yasli'])          # kibar "siz"
        self.assertLess(len(hints['uzman']), len(hints['yetiskin']))
        self.assertEqual(len(set(hints.values())), 4)
        for aim in FRAMING_AIMS:
            if aim != 'ok':
                self.assertTrue(analyze_framing_hint({'aim': aim}, 'yetiskin'))
        self.assertEqual(analyze_framing_hint({'aim': 'ok'}, 'yetiskin'), '')
        self.assertEqual(analyze_framing_hint(None, 'yetiskin'), '')


class HorizontalCutTest(unittest.TestCase):
    """Ölçümde (benchmark_framing.py) üst kesik %5 yakalanıyordu: Tesseract yarım harfi kelime saymaz."""

    W, H = 1000, 800

    def lines(self):
        return [(300 + (i % 3) * 120, 300 + (i // 3) * 50, 100, 30, 90, f'kelime{i}') for i in range(6)]

    def test_single_low_confidence_fragment_at_top_means_up(self):
        words = self.lines() + [(320, 0, 140, 12, 22, 'rindgik')]
        self.assertEqual(analyze_framing(words, self.W, self.H)['aim'], 'up')

    def test_ink_of_half_cut_letters_at_bottom_means_down(self):
        img = Image.new('L', (self.W, self.H), 245)
        draw = ImageDraw.Draw(img)
        for x in range(300, 660, 9):           # alt kenarda yarım harf sapları
            draw.rectangle([(x, self.H - 14), (x + 3, self.H - 1)], fill=20)
        self.assertEqual(analyze_framing(self.lines(), self.W, self.H, gray=img)['aim'], 'down')

    def test_solid_shadow_at_edge_is_not_text(self):
        img = Image.new('L', (self.W, self.H), 245)
        ImageDraw.Draw(img).rectangle([(0, 0), (self.W, 12)], fill=30)   # düz gölge / kenar
        self.assertEqual(analyze_framing(self.lines(), self.W, self.H, gray=img)['aim'], 'ok')


class EngineFramingTest(unittest.TestCase):
    def _fake_run(self, tsv_text, spoken):
        def fake_run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                base = cmd[2]
                Path(base + '.txt').write_text('Son kullanma tarihi 12.2027 Parti', encoding='utf-8')
                if 'tsv' in cmd:
                    Path(base + '.tsv').write_text(tsv_text, encoding='utf-8')
            elif cmd[0] == 'espeak-ng':
                spoken.append(Path(cmd[cmd.index('-f') + 1]).read_text(encoding='utf-8'))
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3')
        return fake_run

    def test_clipped_read_appends_hint_and_sets_aim(self):
        # prepare_for_ocr küçük görüntüyü büyütmez: kutular 320x240 uzayında.
        rows = [(40, 60, 60, 14, 90, 'Son'), (110, 60, 90, 14, 90, 'kullanma'),
                (210, 60, 108, 14, 90, 'tarihi'), (215, 100, 105, 14, 88, '12.2027')]
        spoken = []
        engine = Engine(enable_cache=False)
        with patch('app.subprocess.run', side_effect=self._fake_run(tsv(rows), spoken)):
            audio = engine.convert(text_jpeg(), read_mode='full')
        self.assertEqual(audio, b'mp3')
        self.assertEqual(engine.last_telemetry.get('aim'), 'right')
        self.assertTrue(spoken and 'sağa çevir' in spoken[-1])

    def test_centered_read_is_unchanged(self):
        rows = [(100, 100, 60, 14, 90, 'Son'), (170, 100, 60, 14, 90, 'kullanma')]
        spoken = []
        engine = Engine(enable_cache=False)
        with patch('app.subprocess.run', side_effect=self._fake_run(tsv(rows), spoken)):
            engine.convert(text_jpeg(), read_mode='full')
        self.assertEqual(engine.last_telemetry.get('aim'), 'ok')
        self.assertNotIn('çevir', spoken[-1])

    def test_aim_header_on_read_endpoint(self):
        rows = [(40, 60, 60, 14, 90, 'Son'), (110, 60, 90, 14, 90, 'kullanma'),
                (210, 60, 108, 14, 90, 'tarihi'), (215, 100, 105, 14, 88, '12.2027')]
        spoken = []
        app = App('t' * 40, Engine(enable_cache=False))
        jpeg = text_jpeg()
        env = {
            'PATH_INFO': '/v1/read', 'REQUEST_METHOD': 'POST',
            'HTTP_AUTHORIZATION': 'Bearer ' + 't' * 40, 'HTTP_X_REQUEST_ID': 'a' * 32,
            'CONTENT_TYPE': 'image/jpeg', 'CONTENT_LENGTH': str(len(jpeg)),
            'wsgi.input': io.BytesIO(jpeg),
        }
        captured = {}

        def start_response(status, headers):
            captured['status'] = status
            captured['headers'] = dict(headers)

        with patch('app.subprocess.run', side_effect=self._fake_run(tsv(rows), spoken)):
            body = b''.join(app(env, start_response))
        self.assertTrue(captured['status'].startswith('200'), captured)
        self.assertEqual(captured['headers'].get('X-Aim'), 'right')
        self.assertEqual(body, b'mp3')


    def test_aim_center_header_on_read_endpoint(self):
        # Boxes live in the 320 x 240 space (prepare_for_ocr does not upscale): x 40..320, y 60..114.
        rows = [(40, 60, 60, 14, 90, 'Son'), (110, 60, 90, 14, 90, 'kullanma'),
                (210, 60, 108, 14, 90, 'tarihi'), (215, 100, 105, 14, 88, '12.2027')]
        spoken = []
        engine = Engine(enable_cache=False)
        app = App('t' * 40, engine)
        jpeg = text_jpeg()
        env = {
            'PATH_INFO': '/v1/read', 'REQUEST_METHOD': 'POST',
            'HTTP_AUTHORIZATION': 'Bearer ' + 't' * 40, 'HTTP_X_REQUEST_ID': 'a' * 32,
            'CONTENT_TYPE': 'image/jpeg', 'CONTENT_LENGTH': str(len(jpeg)),
            'wsgi.input': io.BytesIO(jpeg),
        }
        captured = {}

        def start_response(status, headers):
            captured['status'] = status
            captured['headers'] = dict(headers)

        with patch('app.subprocess.run', side_effect=self._fake_run(tsv(rows), spoken)):
            b''.join(app(env, start_response))
        self.assertTrue(captured['status'].startswith('200'), captured)
        raw = captured['headers'].get('X-Aim-Center')
        self.assertIsNotNone(raw)
        cx, cy = (float(v) for v in raw.split(','))
        self.assertAlmostEqual(cx, 180 / 320, delta=0.001)
        self.assertAlmostEqual(cy, 87 / 240, delta=0.001)
        self.assertRegex(raw, r'^0\.\d{3},0\.\d{3}$')
        self.assertEqual(engine.last_telemetry['framing']['center'], [round(180 / 320, 4), round(87 / 240, 4)])

    def test_no_aim_center_header_without_text(self):
        spoken = []
        engine = Engine(enable_cache=False)
        app = App('t' * 40, engine)
        jpeg = text_jpeg()
        env = {
            'PATH_INFO': '/v1/read', 'REQUEST_METHOD': 'POST',
            'HTTP_AUTHORIZATION': 'Bearer ' + 't' * 40, 'HTTP_X_REQUEST_ID': 'b' * 32,
            'CONTENT_TYPE': 'image/jpeg', 'CONTENT_LENGTH': str(len(jpeg)),
            'wsgi.input': io.BytesIO(jpeg),
        }
        captured = {}

        def start_response(status, headers):
            captured['headers'] = dict(headers)

        with patch('app.subprocess.run', side_effect=self._fake_run(tsv([]), spoken)):
            b''.join(app(env, start_response))
        self.assertNotIn('X-Aim-Center', captured['headers'])

@unittest.skipUnless(FONT, 'DejaVu/Liberation yazı tipi yok')
class SmallTextDetectorTest(unittest.TestCase):
    """detect_small_text: OCR found no words; are there lines of text too small to read?"""

    def test_tiny_label_says_closer_with_its_position(self):
        out = detect_small_text(label_gray(14))
        self.assertIsNotNone(out)
        self.assertEqual((out['aim'], out['source'], out['words']), ('closer', 'lines', 0))
        self.assertLess(out['text_height_ratio'], 0.012)
        cx, cy = out['center']
        self.assertTrue(0.15 < cx < 0.6 and 0.25 < cy < 0.55, out)
        self.assertIn('yaklaştır', out['hint'])

    def test_readable_sized_text_is_not_a_closer_problem(self):
        self.assertIsNone(detect_small_text(label_gray(44, origin=(150, 300))))

    def test_frames_without_text(self):
        plain = Image.new('L', (1400, 1400), 236)
        self.assertIsNone(detect_small_text(plain))
        checker = Image.new('L', (1400, 1400), 230)
        draw = ImageDraw.Draw(checker)
        for y in range(0, 1400, 12):
            for x in range((y // 12) % 2 * 12, 1400, 24):
                draw.rectangle((x, y, x + 11, y + 11), fill=60)
        self.assertIsNone(detect_small_text(checker))
        barcode = Image.new('L', (1400, 1400), 240)
        draw = ImageDraw.Draw(barcode)
        for i, x in enumerate(range(300, 1100, 7)):
            draw.rectangle((x, 400, x + 2 + i % 3, 900), fill=20)
        self.assertIsNone(detect_small_text(barcode))
        grid = Image.new('L', (1400, 1400), 240)
        draw = ImageDraw.Draw(grid)
        for v in range(0, 1400, 18):
            draw.line((v, 0, v, 1400), fill=120)
            draw.line((0, v, 1400, v), fill=120)
        self.assertIsNone(detect_small_text(grid))
        self.assertIsNone(detect_small_text(Image.new('L', (80, 80), 200)))

    def test_hint_for_no_text(self):
        closer = {'aim': 'closer', 'source': 'lines'}
        self.assertIn('yaklaştır', no_text_hint('no_text', 'yetiskin', closer))
        self.assertIn('yaklaştır', no_text_hint('no_text', 'cocuk', closer))
        self.assertEqual(no_text_hint('no_text', 'yasli', None), 'Yazı görünmedi. Kâğıdı yaklaşık bir karış uzaklıkta düz tutun.')
        self.assertNotIn('yaklaştır', no_text_hint('dark', 'yetiskin', closer))  # darkness wins
        # Tiny print on an empty page reads as "blurry", whose hint says "farther": closer wins there.
        self.assertIn('yaklaştır', no_text_hint('blurry', 'yetiskin', closer))
        self.assertIn('uzaklaştır', no_text_hint('blurry', 'yetiskin', None))
        self.assertIn('yaklaştır', no_text_hint('overexposed', 'yasli', closer))  # a big white page
        self.assertNotIn('yaklaştır', no_text_hint('glare', 'yetiskin', closer))
        self.assertNotIn('yaklaştır', no_text_hint('covered', 'yetiskin', closer))

    def test_read_without_words_says_closer_and_sends_the_aim(self):
        img = label_gray(14).convert('RGB')
        buf = io.BytesIO()
        img.save(buf, 'JPEG', quality=90)
        jpeg = buf.getvalue()
        # The scene model is off here (OCR pre-flight under test): "Bu ne?" would otherwise go to local Gemma.
        app = App('t' * 40, Engine(enable_cache=False, scene_describer=SceneDescriber(enabled=False)))
        env = {
            'PATH_INFO': '/v1/ask', 'REQUEST_METHOD': 'POST',
            'HTTP_AUTHORIZATION': 'Bearer ' + 't' * 40, 'HTTP_X_REQUEST_ID': 'c' * 32,
            'CONTENT_TYPE': 'image/jpeg', 'CONTENT_LENGTH': str(len(jpeg)), 'HTTP_X_QUESTION': 'Bu ne?',
            'wsgi.input': io.BytesIO(jpeg),
        }
        captured, tesseract = {}, []

        def run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                tesseract.append(cmd[2])
                Path(cmd[2] + '.txt').write_text('', encoding='utf-8')
                if 'tsv' in cmd:
                    Path(cmd[2] + '.tsv').write_text(tsv([]), encoding='utf-8')

        def start_response(status, headers):
            captured.update(status=status, headers=dict(headers))
        with patch('app.subprocess.run', side_effect=run):
            body = b''.join(app(env, start_response))
        self.assertEqual(captured['status'], '422 Unprocessable Entity')
        self.assertEqual(captured['headers'].get('X-Aim'), 'closer')
        payload = json.loads(body)
        self.assertEqual(payload['diagnosis'], 'blurry')  # an almost empty page: the pre-flight's view
        self.assertIn('yaklaştır', payload['hint'])
        self.assertLessEqual(len(tesseract), 1)  # tiny text: no rotated retries (here not even OCR)
        # With some texture the frame is not "empty blur": OCR runs once, finds nothing, still "closer".
        noisy = Image.blend(label_gray(14), Image.effect_noise((1600, 1600), 40), 0.12).convert('RGB')
        buf = io.BytesIO()
        noisy.save(buf, 'JPEG', quality=90)
        env.update({'CONTENT_LENGTH': str(len(buf.getvalue())), 'wsgi.input': io.BytesIO(buf.getvalue())})
        tesseract.clear()
        with patch('app.subprocess.run', side_effect=run):
            body = b''.join(app(env, start_response))
        self.assertEqual(captured['headers'].get('X-Aim'), 'closer')
        self.assertIn('yaklaştır', json.loads(body)['hint'])
        self.assertEqual(len(tesseract), 1)


if __name__ == '__main__':
    unittest.main()
