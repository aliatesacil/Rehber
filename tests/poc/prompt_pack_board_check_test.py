"""Ses paketi kart testi değerlendiricisi (scripts/hardware/prompt_pack_board_check.py).

Kartın satırları, küçük bir sentetik paketten üretilen sahte bir seri çıktıyla taklit edilir. Gerçek kart
çıktısı (firmware/esp32/RehberSesPaketiTest/kart-olcumu-2026-12-09.txt) depodaki paketle değil, o günkü
release/poc-prompts paketiyle eşleşir; o yüzden burada yalnız ayrıştırılır.
"""
import importlib.util
import struct
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('prompt_pack_board_check',
                                              ROOT / 'scripts/hardware/prompt_pack_board_check.py')
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)

BOARD_LOG = ROOT / 'firmware/esp32/RehberSesPaketiTest/kart-olcumu-2026-12-09.txt'


def frame(pad=0):
    """One MPEG-2 Layer III frame, 16 kHz mono, 24 kbit/s: 72 * 24000 / 16000 = 108 bytes."""
    h = 0xFFE00000 | (2 << 19) | (1 << 17) | (1 << 16) | (3 << 12) | (2 << 10) | (pad << 9) | (3 << 6)
    return struct.pack('>I', h) + bytes(108 + pad - 4)


def make_pack(clips):
    """RPK1 pack; a None clip is an entry with no sound."""
    count = len(clips)
    data_at = pc.HEADER + count * pc.ENTRY
    table, body = b'', b''
    for c in clips:
        if c is None:
            table += struct.pack('<II', 0, 0)
        else:
            table += struct.pack('<II', data_at + len(body), len(c))
            body += c
    return b'RPK1' + struct.pack('<HH', count, 0) + table + body


def board_log(pack, exp, *, frames_off=0, crc_flip=None, dec_us=None, play_over=15, missing_play=None, err=0):
    lines = ['BOOT sketch=RehberSesPaketiTest psram=1 free_psram=4000000 heap=300000 cpu_mhz=240',
             f'PACK fs=1 file=1 size={len(pack)} entries={len(exp)} fw={len(exp)} used=1 total=2']
    for n, e in sorted(exp.items()):
        crc = e['crc'] ^ (1 if n == crc_flip else 0)
        out = (e['frames'] - frames_off) * 576
        us = dec_us if dec_us is not None else int(out / 16 * 1000 / 20)
        lines.append(f"CLIP n={n} off={e['off']} len={e['len']} crc={crc:08x} frames={e['frames'] - frames_off} "
                     f"out={out} sr=16000 ch=1 peak=20000 err={err} under=0 read_us=8000 dec_us={us}")
    lines.append(f'DECODED ok={len(exp)} entries={len(exp)}')
    for n, e in sorted(exp.items()):
        if n != missing_play:
            lines.append(f"PLAY n={n} ms={int((e['frames'] - frames_off) * 36 + play_over)}")
    lines += [f'PLAYDONE audio=1 count={len(exp)}', 'END']
    return '\n'.join(lines)


class PackTest(unittest.TestCase):
    def setUp(self):
        self.pack = make_pack([frame() * 10, frame(1) + frame() * 4, frame() * 3])
        self.count, self.exp = pc.expected(self.pack, [{'n': 1, 'text': 'Rehber hazır.'}])

    def test_expected_reads_entries_and_frames(self):
        self.assertEqual(self.count, 3)
        self.assertEqual([self.exp[n]['frames'] for n in (1, 2, 3)], [10, 5, 3])
        self.assertEqual(self.exp[1]['sr'], 16000)
        self.assertAlmostEqual(self.exp[1]['ms'], 360.0)
        self.assertEqual(self.exp[1]['text'], 'Rehber hazır.')
        off, length = self.exp[2]['off'], self.exp[2]['len']
        self.assertEqual(self.exp[2]['crc'], zlib.crc32(self.pack[off:off + length]))

    def test_entry_without_clip_is_not_expected(self):
        count, exp = pc.expected(make_pack([frame() * 2, None]))
        self.assertEqual((count, sorted(exp)), (2, [1]))

    def test_id3_tag_is_skipped(self):
        tag = b'ID3\x04\x00\x00\x00\x00\x00\x05' + b'xxxxx'
        self.assertEqual(pc.mp3_frames(tag + frame() * 4)[0], 4)

    def test_damaged_pack_is_refused(self):
        with self.assertRaises(ValueError):
            pc.read_pack(b'RPK2' + bytes(20))
        bad = bytearray(make_pack([frame()]))
        struct.pack_into('<I', bad, pc.HEADER, 9999)
        with self.assertRaises(ValueError):
            pc.read_pack(bytes(bad))

    def test_good_board_passes(self):
        rows, summary, problems = pc.judge(pc.parse_log(board_log(self.pack, self.exp)), self.count, self.exp)
        self.assertEqual(problems, [])
        self.assertEqual(summary['ok'], 3)
        self.assertEqual(summary['play_over_ms_max'], 15)
        self.assertGreaterEqual(summary['realtime_min'], 19)

    def test_two_missing_frames_are_tolerated_three_are_not(self):
        _, _, ok = pc.judge(pc.parse_log(board_log(self.pack, self.exp, frames_off=2)), self.count, self.exp)
        self.assertEqual([p for p in ok if 'çerçeve' in p], [])
        _, _, bad = pc.judge(pc.parse_log(board_log(self.pack, self.exp, frames_off=3)), self.count, self.exp)
        self.assertTrue(any('çerçeve' in p for p in bad))

    def test_failures_are_named(self):
        cases = {
            'paket baytları farklı': dict(crc_flip=2),
            'gerçek zamanın': dict(dec_us=10**7),
            'çalma': dict(play_over=900),
            'çalınmadı': dict(missing_play=3),
            'çözme hatası': dict(err=2),
        }
        for words, kw in cases.items():
            with self.subTest(words):
                _, _, problems = pc.judge(pc.parse_log(board_log(self.pack, self.exp, **kw)), self.count, self.exp)
                self.assertTrue(any(words in p for p in problems), problems)

    def test_missing_file_system_and_reboot(self):
        _, _, problems = pc.judge(pc.parse_log('BOOT sketch=x\nPACK fs=0\nEND'), self.count, self.exp)
        self.assertTrue(any('LittleFS' in p for p in problems))
        # A reboot in the middle starts the record over: only the second run counts.
        text = 'BOOT a=1\nCLIP n=1 read=0\n' + board_log(self.pack, self.exp)
        self.assertEqual(pc.judge(pc.parse_log(text), self.count, self.exp)[2], [])

    def test_saved_board_log_parses(self):
        log = pc.parse_log(BOARD_LOG.read_text(encoding='utf-8'))
        self.assertEqual(log['pack']['entries'], '93')
        self.assertEqual(len(log['clips']), 93)
        self.assertEqual(len(log['plays']), 93)
        self.assertTrue(all(c['err'] == '0' for c in log['clips'].values()))
        self.assertTrue(log['end'])


if __name__ == '__main__':
    unittest.main()
