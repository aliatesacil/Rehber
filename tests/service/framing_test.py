"""Kadraj koçu: Tesseract kelime kutularından "yazının sağı kesik, sağa çevir" önerisi."""
import io
import sys
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services/ocr'))
from app import (  # noqa: E402
    App,
    Engine,
    FRAMING_AIMS,
    analyze_framing,
    analyze_framing_hint,
    parse_tesseract_tsv,
)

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


if __name__ == '__main__':
    unittest.main()
