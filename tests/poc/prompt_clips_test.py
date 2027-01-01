"""scripts/firmware/poc_prompt_clips.py: the wristband's own sentences -> LittleFS clips.

Checks the clip numbering contract (append-only: PocAudio plays pack entry N for Prompt number N),
the synthesis pipeline with stand-in TTS/encoder programs on PATH, the one-file pack that the firmware's
own parser (firmware/poc/PromptPack.h) reads back, and the LittleFS image size.
"""
import contextlib
import importlib.util
import io
import os
import pathlib
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts' / 'firmware' / 'poc_prompt_clips.py'
spec = importlib.util.spec_from_file_location('poc_prompt_clips', SCRIPT)
clips = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clips)


def _fake_tool(directory, name, body):
    path = pathlib.Path(directory) / name
    path.write_text('#!/bin/sh\n' + body + '\n', encoding='utf-8')
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


class PromptClipsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prompts = clips.load_prompts()

    def test_numbering_is_append_only(self):
        by_n = {p['n']: p for p in self.prompts}
        self.assertEqual(sorted(by_n), list(range(1, len(self.prompts) + 1)))
        # existing clip numbers must never move (files on already flashed devices)
        self.assertEqual(by_n[1]['text'], 'Rehber hazır.')
        self.assertEqual(by_n[28]['text'], 'Acil yardım isteği telefona gönderildi.')
        self.assertIn('Çok parlak', by_n[34]['text'])
        self.assertEqual(by_n[35]['text'], 'Sesli asistan için bağlantı yok.')
        self.assertEqual(by_n[93]['text'], 'Hatırlatma zamanı.')
        self.assertEqual(by_n[119]['text'], 'Titreşim ayarı.')
        # live look (16 Dec 2026, TELEFONSUZ_AJAN.md §4.10): appended after 119
        self.assertEqual([by_n[n]['text'] for n in (120, 121, 122)],
                         ['Canlı bakış kapandı.', 'Canlı bakış durdu.', 'Canlı bak.'])
        self.assertEqual(by_n[121]['tone'], 'warn')
        self.assertTrue(all(p['tone'] in ('info', 'ok', 'warn', 'alarm') for p in self.prompts))
        self.assertTrue(all(p['text'].strip() and '\n' not in p['text'] for p in self.prompts))
        self.assertEqual(clips.clip_name(7), '07.mp3')

    def test_list_json_cli(self):
        out = subprocess.run([sys.executable, str(SCRIPT), '--list', '--json'], check=True, capture_output=True,
                             text=True).stdout
        self.assertIn('"Kurulum açık. Ayarları telefondan gönder."', out)

    def test_pipeline_with_stand_in_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            bin_dir = pathlib.Path(tmp) / 'bin'
            bin_dir.mkdir()
            log = pathlib.Path(tmp) / 'calls.log'
            # espeak-ng ... -f TEXT -w WAV : copy the text into the "wav"
            _fake_tool(bin_dir, 'espeak-ng', f'echo "espeak $*" >> {log}\n'
                       'while [ $# -gt 0 ]; do case "$1" in -f) t="$2"; shift;; -w) w="$2"; shift;; esac; shift; done\n'
                       'cp "$t" "$w"')
            _fake_tool(bin_dir, 'lame', f'echo "lame $*" >> {log}\n'
                       'for a; do last2="$last"; last="$a"; done\ncp "$last2" "$last"')
            env_path = os.environ.get('PATH', '')
            os.environ['PATH'] = f'{bin_dir}:/usr/bin:/bin'
            which = clips.shutil.which      # with or without an ffmpeg on this computer: the stand-ins are used
            try:
                out = pathlib.Path(tmp) / 'out'
                with mock.patch.object(clips.shutil, 'which', lambda name, *a, **k: None if name == 'ffmpeg' else which(name, *a, **k)):
                    clips.main(['--board', 'anakart14', '--out', str(out), '--rate', '140'])
            finally:
                os.environ['PATH'] = env_path
            # numeric order: from prompt 100 on the names have three digits ("100.mp3" < "11.mp3" as text)
            made = sorted((p.name for p in (out / 'p').iterdir()), key=lambda name: int(name.split('.')[0]))
            self.assertEqual(made, [clips.clip_name(p['n']) for p in self.prompts])
            self.assertEqual((out / 'p' / '35.mp3').read_text(encoding='utf-8'), 'Sesli asistan için bağlantı yok.')
            calls = log.read_text(encoding='utf-8')
            self.assertIn('-v tr -s 140', calls)
            self.assertIn('--resample 16 -m m -b 24', calls)
            self.assertTrue((out / 'prompts.json').is_file())
            packed = clips.read_pack((out / clips.PACK_NAME).read_bytes())
            self.assertEqual(sorted(packed), [p['n'] for p in self.prompts])
            self.assertEqual(packed[35].decode('utf-8'), 'Sesli asistan için bağlantı yok.')

    def test_only_makes_the_named_sentences_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            (out / 'p').mkdir()
            for p in self.prompts:
                (out / 'p' / clips.clip_name(p['n'])).write_bytes(b'eski')
            made = []

            def synthesize(text, mp3, seed=None, **_):
                made.append((text, seed))
                mp3.write_bytes(b'yeni ses')
            with mock.patch.object(clips, 'synthesize', synthesize), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(clips.main(['--board', 'anakart14', '--out', tmp, '--only', '48:3,121']), 0)
            self.assertEqual(made, [('Acil yardım iptal edildi.', 3), ('Canlı bakış durdu.', None)])
            pack = clips.read_pack((out / clips.PACK_NAME).read_bytes())
            self.assertEqual((len(pack), pack[47], pack[48], pack[121]), (len(self.prompts), b'eski', b'yeni ses', b'yeni ses'))
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                clips.main(['--out', tmp, '--only', '999'])

    def test_pack_layout(self):
        blob = clips.build_pack({1: b'aa', 3: b'ccc'})
        self.assertEqual(blob[:8], b'RPK1' + struct.pack('<HH', 3, 0))
        table = [struct.unpack_from('<II', blob, 8 + 8 * i) for i in range(3)]
        self.assertEqual(table, [(32, 2), (0, 0), (34, 3)])   # prompt 2 has no clip: its tone plays
        self.assertEqual(blob[32:], b'aaccc')
        self.assertEqual(clips.read_pack(blob), {1: b'aa', 3: b'ccc'})
        with self.assertRaises(ValueError):
            clips.build_pack({1: b'x' * (clips.PACK_MAX_CLIP + 1)})   # PocAudio reads one clip whole
        with self.assertRaises(ValueError):
            clips.build_pack({256: b'x'})
        with self.assertRaises(ValueError):
            clips.read_pack(b'RPK2' + blob[4:])

    def test_firmware_parser_reads_the_pack(self):
        """The C++ parser the wristband uses finds every clip where the Python writer put it."""
        with tempfile.TemporaryDirectory() as tmp:
            exe = pathlib.Path(tmp) / 'prompt_pack_test'
            subprocess.run(['g++', '-std=c++17', f'-I{ROOT}', str(ROOT / 'tests/poc/prompt_pack_test.cpp'), '-o',
                            str(exe)], check=True)
            data = {n: bytes([n]) * (100 + n) for n in (1, 2, 5, 93)}
            pack = pathlib.Path(tmp) / clips.PACK_NAME
            blob = clips.build_pack(data)
            pack.write_bytes(blob)
            out = subprocess.run([str(exe), '--dump', str(pack)], check=True, capture_output=True, text=True).stdout
            spans = {int(n): (int(off), int(size)) for n, off, size in (line.split() for line in out.splitlines())}
            self.assertEqual(sorted(spans), sorted(data))
            for n, (off, size) in spans.items():
                self.assertEqual(blob[off:off + size], data[n])

    def test_block_estimate_and_full_partition_is_an_error(self):
        self.assertEqual(clips.littlefs_blocks([1, 4096, 4097]), 1 + 1 + 2 + 0 + 4 + 4)
        tool = clips.find_mklittlefs()
        if not tool:
            self.skipTest('mklittlefs not installed')
        with tempfile.TemporaryDirectory() as tmp:
            data = pathlib.Path(tmp) / 'data'
            (data / 'p').mkdir(parents=True)
            (data / 'p' / 'big.bin').write_bytes(os.urandom(clips.LITTLEFS_SIZE + 4096))   # cannot fit
            with self.assertRaises(SystemExit):
                clips.build_image(data, pathlib.Path(tmp) / 'fs.bin', tool)

    def test_littlefs_image_fits_partition(self):
        tool = clips.find_mklittlefs()
        if not tool:
            self.skipTest('mklittlefs not installed')
        with tempfile.TemporaryDirectory() as tmp:
            data = pathlib.Path(tmp) / 'data'
            (data / 'p').mkdir(parents=True)
            (data / 'p' / '01.mp3').write_bytes(b'\xff\xf3' + b'\x00' * 500)
            image = pathlib.Path(tmp) / 'fs.bin'
            clips.build_image(data, image, tool)
            self.assertEqual(image.stat().st_size, clips.LITTLEFS_SIZE)


class BoardTest(unittest.TestCase):
    """The pulse sentences only fit the v14 board's larger partition, and only that board can say them."""

    def test_the_older_boards_get_every_sentence_they_can_say(self):
        prompts = clips.load_prompts()
        old = {p['n']: p['text'] for p in clips.for_board(prompts, 'poc')}
        new = {p['n']: p['text'] for p in clips.for_board(prompts, 'anakart14')}
        self.assertEqual(len(new), len(prompts))
        left_out = [new[n] for n in new if n not in old]
        self.assertEqual(len(left_out), 24)
        self.assertEqual([t for t in left_out if len(t) < 7][:3], ['Bir.', 'İki.', 'Üç.'])
        self.assertIn('Pil doldu.', left_out)
        for said in ('Bu bileklikte nabız ölçer yok.', 'Konumunu bulamadım. Açık havada yeniden sor.', 'Şarj başladı.',
                     'Saat şarj olmuyor. Isınmış olabilir; istasyondan alın, soğusun, yeniden koyun.'):
            self.assertIn(said, old.values())

    def test_the_v14_partition(self):
        self.assertEqual((clips.BOARDS['anakart14'].offset, clips.BOARDS['anakart14'].size), (0x670000, 0x280000))
        self.assertEqual(clips.BOARDS['poc'].size, clips.LITTLEFS_SIZE)


class FitTest(unittest.TestCase):
    """The shared pack is nearly full (26 Dec 2026): a sentence too many must stop the script, not the wristband."""

    def _pack_of(self, spare):
        """main() with clips whose pack fills 90 % of the partition less `spare` blocks."""
        prompts = clips.for_board(clips.load_prompts(), 'poc')
        limit = int(clips.LITTLEFS_SIZE * 0.9) // clips.LITTLEFS_BLOCK
        size = (limit - spare - clips.littlefs_blocks([0])) * clips.LITTLEFS_BLOCK - 8 - 8 * prompts[-1]['n']
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            out = pathlib.Path(tmp)
            (out / 'p').mkdir()
            for i, p in enumerate(prompts):
                (out / 'p' / clips.clip_name(p['n'])).write_bytes(b'x' * (size // len(prompts) + (i < size % len(prompts))))
            with mock.patch.object(clips, 'synthesize', lambda *a, **k: None):
                return clips.main(['--out', tmp])

    def test_the_last_block_is_the_limit(self):
        self.assertEqual(self._pack_of(0), 0)
        with self.assertRaises(SystemExit):
            self._pack_of(-1)

    def test_the_guides_name_todays_count(self):
        prompts = clips.load_prompts()
        old, new = (len(clips.for_board(prompts, b)) for b in ('poc', 'anakart14'))
        guide = (ROOT / 'docs/guides/TELEFONSUZ_KULLANIM.md').read_text(encoding='utf-8')
        self.assertIn(f'({old} cümle; v14 anakartında {new})', guide)
        readme = (ROOT / 'firmware/esp32/RehberPoc/README.md').read_text(encoding='utf-8')
        self.assertIn(f'cümle sayısı {old} oldu', readme)
        self.assertIn(f'{new} ses oldu', readme)

    def test_the_made_pack_fits(self):
        """The real clips, where they are (release/ is not in git)."""
        prompts = clips.load_prompts()
        for board, name in (('poc', 'poc-prompts-{}'), ('anakart14', 'poc-prompts-v14-{}')):
            wanted = [p['n'] for p in clips.for_board(prompts, board)]
            pack = ROOT / 'release' / name.format(len(wanted)) / clips.PACK_NAME
            if not pack.is_file():
                self.skipTest(f'{pack} yok')
            blob = pack.read_bytes()
            self.assertEqual(sorted(clips.read_pack(blob)), wanted)
            self.assertLessEqual(clips.littlefs_blocks([len(blob)]) * clips.LITTLEFS_BLOCK, clips.BOARDS[board].size * 0.9)


class PartitionTest(unittest.TestCase):
    def test_one_image_fits_both_boards(self):
        self.assertEqual(clips.LITTLEFS_SIZE, clips.MODULE_SIZE)
        self.assertEqual((clips.LITTLEFS_OFFSET, clips.MODULE_OFFSET), (0x2B0000, 0x670000))


if __name__ == '__main__':
    unittest.main()
