#!/usr/bin/env python3
"""firmware/poc/FrameSharpness.h, PIL ile üretilmiş karelerde (20 Aralık 2026).

Birim testi (check.sh): başlık g++ ile derlenir; parlaklık, 1/8 ölçekli resim ve beyaz kırpılma PIL'in çözdüğüyle
karşılaştırılır; aynı sahnenin iki karesinden hangisinin net olduğu bulanık, gürültülü ve parlak karelerde denenir.

Ölçüm (elle): iki karelik çekimde hangi ölçü doğru kareyi seçer? Kareler OV3660 kartının niceleme tablosuyla ve 4:2:2
renk örneklemesiyle sıkıştırılır; iki kare arasında sayfa ±30 piksel ve ±1,5° kayar, pozlama ±%6 oynar.
  .tools/placement-python/bin/python tests/poc/frame_sharpness_test.py --eval 40 --seed 3000
  … --ocr     : her çiftte iki kare Tesseract'tan geçer, seçilen karenin okunan sözcük oranı da yazılır
Sınır: gürültü ve bulanıklık benzetimdir; kartta iki karelik çekim henüz denenmedi.
"""
import argparse
import ctypes
import io
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    np = None

ROOT = Path(__file__).resolve().parents[2]
# Kartın kendi karelerindeki tablolar (jpeg_quality 12), zikzak sırasıyla.
Q_LUMA = [12, 8, 9, 11, 9, 8, 12, 11, 10, 11, 14, 13, 12, 14, 18, 30, 20, 18, 17, 17, 18, 37, 26, 28, 22, 30, 44, 38, 46,
          45, 43, 38, 42, 41, 48, 54, 69, 59, 48, 51, 65, 52, 41, 42, 60, 82, 61, 65, 71, 74, 77, 78, 77, 47, 58, 85, 91,
          84, 75, 90, 69, 76, 77, 74]
Q_CHROMA = [13, 14, 14, 18, 16, 18, 35, 20, 20, 35, 74, 50, 42, 50] + [74] * 50
ZIGZAG = sorted(range(64), key=lambda i: (i // 8 + i % 8, i // 8 if (i // 8 + i % 8) % 2 else i % 8))
FONTS = [p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                     '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
                     '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf') if Path(p).exists()]
WORDS = ('Ağızdan kullanılır SKT 03/2028 Lot 24B517 500 mg film tablet Üretim 05/2025 çocukların ulaşamayacağı '
         'yerlerde saklayınız Net 250 g Fiyat 42,90 TL İçindekiler buğday unu süt tozu şeker aroma verici').split()
CPP = '''
#include "firmware/poc/FrameSharpness.h"
extern "C" int probe(const uint8_t* jpeg, size_t len, uint32_t* out, uint8_t* map, size_t cap) {
  rehber::poc::frame::JpegProbe p;
  rehber::poc::frame::FrameStats s;
  if (!p.run(jpeg, len, s, map, cap)) return 0;
  out[0] = s.width; out[1] = s.height; out[2] = s.meanLuma; out[3] = s.clippedWhitePermille; out[4] = s.sharpness;
  return 1;
}
'''


class Probe:
    def __init__(self, directory):
        src, lib = Path(directory) / 'probe.cpp', Path(directory) / 'probe.so'
        src.write_text(CPP, encoding='utf-8')
        subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', '-shared', '-fPIC', f'-I{ROOT}',
                        str(src), '-o', str(lib)], check=True)
        self.fn = ctypes.CDLL(str(lib)).probe
        self.fn.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]

    def __call__(self, jpeg, size):
        """({width, height, luma, clip, sharp}, 1/8 haritası) ya da (None, None)."""
        out = (ctypes.c_uint32 * 5)()
        grid = np.zeros(((size[1] + 7) // 8, (size[0] + 7) // 8), np.uint8)
        if not self.fn(jpeg, len(jpeg), out, grid.ctypes.data, grid.size):
            return None, None
        return dict(zip(('width', 'height', 'luma', 'clip', 'sharp'), out)), grid


def label(rng, size):
    """(luma resmi, yazılan sözcükler): zemin, kâğıt ve satırlar."""
    w, h = size
    bg = rng.randint(40, 120)
    im = Image.new('L', size, bg)
    d = ImageDraw.Draw(im)
    for _ in range(rng.randint(0, 4)):
        x, y = rng.randint(0, w), rng.randint(0, h)
        d.rectangle([x, y, x + rng.randint(w // 30, w // 3), y + rng.randint(h // 20, h // 3)], fill=rng.randint(20, 200))
    pw, ph = rng.randint(w // 2, w * 3 // 4), rng.randint(h * 2 // 5, h * 3 // 4)
    x0, y0 = rng.randint(40, w - pw - 40), rng.randint(40, h - ph - 40)
    d.rectangle([x0, y0, x0 + pw, y0 + ph], fill=rng.randint(170, 235))
    px, ink = rng.choice([20, 24, 28, 34, 44, 60, 90]), rng.randint(15, 70)
    font = ImageFont.truetype(rng.choice(FONTS), px)
    y, words = y0 + 16, []
    while y < y0 + ph - px * 1.4:
        line = []
        while True:
            word = rng.choice(WORDS)
            if font.getlength(' '.join(line + [word])) > pw - 40:
                break
            line.append(word)
        if not line:
            break
        d.text((x0 + 20, y), ' '.join(line), fill=ink, font=font)
        words += line
        y += int(px * rng.uniform(1.3, 1.7))
    return np.asarray(im, np.float32), words


def _filter(a, freq):
    return np.fft.irfft2(np.fft.rfft2(a) * freq, a.shape).astype(np.float32)


def _freqs(shape):
    return np.fft.fftfreq(shape[0])[:, None], np.fft.rfftfreq(shape[1])[None]


def move(a, dx, dy, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    cx, cy = a.shape[1] / 2, a.shape[0] / 2
    return np.asarray(Image.fromarray(a).transform(
        (a.shape[1], a.shape[0]), Image.Transform.AFFINE,
        (c, s, cx - c * cx - s * cy + dx, -s, c, cy + s * cx - c * cy + dy), resample=Image.Resampling.BICUBIC))


def shoot(a, smear=0.0, angle=0.0, focus=0.8, noise=0.0, gain=1.0, rng=None):
    """Sensör karesi: mercek/odak (gauss σ), kol hareketi (piksel), koyuda artan gürültü, JPEG."""
    fy, fx = _freqs(a.shape)
    b = _filter(a, np.exp(-2 * (math.pi * focus) ** 2 * (fx ** 2 + fy ** 2)) *
                np.sinc((fx * math.cos(angle) + fy * math.sin(angle)) * smear))
    b = np.clip(b * gain, 0, 255)
    if noise:
        n = _filter(rng.normal(0, 1, b.shape).astype(np.float32), np.exp(-2 * (math.pi * 0.6) ** 2 * (fx ** 2 + fy ** 2)))
        b = b + n / n.std() * noise * (1.6 - 1.2 * b / 255)
    g = Image.fromarray(np.clip(b + 0.5, 0, 255).astype(np.uint8))
    buf = io.BytesIO()
    natural = [[table[ZIGZAG.index(i)] for i in range(64)] for table in (Q_LUMA, Q_CHROMA)]
    Image.merge('RGB', [g] * 3).save(buf, 'JPEG', qtables=natural, subsampling=1)
    return buf.getvalue()


def small_map_edges(grid):
    """Raporun önerdiği ölçü: 1/8 ölçekli resimde en güçlü %2 kenarın ortalaması."""
    m = grid.astype(np.float32)
    d = np.sort(np.abs(np.concatenate([np.diff(m, axis=1).ravel(), np.diff(m, axis=0).ravel()])))
    return float(d[int(d.size * 0.98):].mean())


@unittest.skipUnless(np is not None and FONTS, 'numpy, Pillow ve bir TrueType yazı tipi gerekir')
class FrameSharpnessTest(unittest.TestCase):
    SIZE = (800, 600)

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='rehber-probe-')
        cls.probe = Probe(cls.tmp.name)
        cls.scenes = [label(random.Random(seed), cls.SIZE)[0] for seed in range(50, 56)]
        cls.noise = np.random.default_rng(7)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def stats(self, jpeg, size=None):
        s, grid = self.probe(jpeg, size or self.SIZE)
        self.assertIsNotNone(s)
        return s, grid

    def test_matches_the_pictures_pil_decodes(self):
        for k, scene in enumerate(self.scenes[:3]):
            jpeg = shoot(scene, noise=(0, 4, 12)[k], rng=self.noise)
            s, grid = self.stats(jpeg)
            full = np.asarray(Image.open(io.BytesIO(jpeg)).convert('L'), np.float32)
            self.assertLess(abs(s['luma'] - full.mean()), 1.0)
            blocks = full.reshape(75, 8, 100, 8).mean(axis=(1, 3))
            self.assertLess(np.abs(blocks - grid).max(), 2.5)   # PIL kırpar ve yuvarlar

    def test_frames_of_the_real_board(self):
        """Kartın OV3660 kareleri (git dışı veri; yoksa atlanır): aynı parlaklık, hiçbiri reddedilmez."""
        paths = sorted((ROOT / '.tools/datasets/deney-a-on').glob('*/*.jpg'))
        if not paths:
            self.skipTest('.tools/datasets/deney-a-on yok')
        for path in paths[:12]:
            jpeg = path.read_bytes()
            full = Image.open(io.BytesIO(jpeg))
            s, _ = self.stats(jpeg, full.size)
            self.assertLess(abs(s['luma'] - np.asarray(full.convert('L'), np.float32).mean()), 1.0, path.name)

    def test_other_layouts(self):
        rgb = Image.fromarray(np.clip(self.scenes[0], 0, 255).astype(np.uint8)).crop((100, 60, 741, 543)).convert('RGB')
        for mode, options in (('RGB', {'subsampling': 0}), ('RGB', {'subsampling': 1}), ('RGB', {'subsampling': 2}),
                              ('L', {}), ('RGB', {'optimize': True}), ('RGB', {'quality': 95}), ('RGB', {'quality': 20})):
            buf = io.BytesIO()
            rgb.convert(mode).save(buf, 'JPEG', **options)
            s, grid = self.stats(buf.getvalue(), rgb.size)
            self.assertEqual((s['width'], s['height']), rgb.size)
            mean = np.asarray(Image.open(io.BytesIO(buf.getvalue())).convert('L'), np.float32).mean()
            self.assertLess(abs(s['luma'] - mean), 2.0, (mode, options))
        buf = io.BytesIO()
        rgb.save(buf, 'JPEG', progressive=True)
        self.assertEqual(self.probe(buf.getvalue(), rgb.size), (None, None))   # desteklenmez: esp_jpeg'e düşer

    def test_blown_out_share(self):
        scene = self.scenes[0].copy()
        scene[:] = 120
        scene[200:360, 400:600] = 255   # 160 × 200 piksel = karenin %6,67'si
        s, _ = self.stats(shoot(scene, focus=0.3))
        self.assertAlmostEqual(s['clip'], 67, delta=4)
        self.assertEqual(self.stats(shoot(np.full_like(scene, 254)))[0]['clip'], 1000)
        self.assertEqual(self.stats(shoot(np.full_like(scene, 235)))[0]['clip'], 0)   # beyaz kâğıt patlamış sayılmaz

    def test_the_sharper_frame_of_two(self):
        """Sayfa iki kare arasında kayar; 2 px ile 8 px kol hareketi, dört gürültü düzeyi."""
        for noise in (0, 3, 7, 12):
            for k, scene in enumerate(self.scenes[:4]):
                a = shoot(move(scene, 11 + k, -7, 0.6), smear=2, angle=k, noise=noise, gain=0.97, rng=self.noise)
                b = shoot(move(scene, -9, 13 - k, -0.8), smear=8, angle=k, noise=noise, gain=1.03, rng=self.noise)
                self.assertGreater(self.stats(a)[0]['sharp'], self.stats(b)[0]['sharp'], (noise, k))

    def test_noise_is_not_sharpness(self):
        """Yüksek kazançlı bulanık kare, temiz net kareden büyük dosyadır; seçilmemeli (raporun uyarısı doğru)."""
        for k, scene in enumerate(self.scenes):
            sharp = shoot(scene, smear=1, noise=2, rng=self.noise)
            blurred = shoot(move(scene, 5, 9, 0.5), smear=10, angle=k, noise=7, rng=self.noise)
            self.assertGreater(len(blurred), len(sharp))
            self.assertGreater(self.stats(sharp)[0]['sharp'], self.stats(blurred)[0]['sharp'], k)
        flat = np.full_like(self.scenes[0], 60)
        self.assertLessEqual(self.stats(shoot(flat, noise=8, rng=self.noise))[0]['sharp'], 3)   # kenarsız, gürültülü

    def test_damaged_frames(self):
        jpeg = shoot(self.scenes[1], noise=3, rng=self.noise)
        for cut in (3, 100, 700, len(jpeg) // 2, len(jpeg) - 400):
            self.assertEqual(self.probe(jpeg[:cut], self.SIZE), (None, None))
            self.assertEqual(self.probe(jpeg[:cut] + b'\xff\xd9', self.SIZE), (None, None))   # EOI var, veri yarım


# ---------------- elle ölçüm ----------------
def _recall(text, words):
    norm = lambda s: re.sub(r'[^0-9a-zçğıöşü/,]', '', s.replace('İ', 'i').replace('I', 'ı').lower())
    have = {}
    for w in map(norm, text.split()):
        have[w] = have.get(w, 0) + 1
    hit = 0
    for w in map(norm, words):
        if have.get(w, 0) > 0:
            have[w] -= 1
            hit += 1
    return hit / max(1, len(words))


def _pair(args):
    seed, ocr = args
    rng, noise_rng = random.Random(seed), np.random.default_rng(seed)
    scene, words = label(rng, (1600, 1200))
    scene = scene * rng.uniform(0.4, 1.0)
    noise = rng.choice([0, 3, 7, 12])
    angle = rng.uniform(0, math.pi)
    frames = []
    for _ in range(2):
        smear = min(20.0, rng.expovariate(1 / 4.0))
        moved = move(scene, rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(-1.5, 1.5))
        frames.append((smear, shoot(moved, smear=smear, angle=angle + rng.uniform(-.3, .3), noise=noise * rng.uniform(1, 1.25),
                                    gain=rng.uniform(.94, 1.06), rng=noise_rng)))
    out = {'seed': seed, 'noise': noise, 'smear': [f[0] for f in frames], 'bytes': [len(f[1]) for f in frames]}
    with tempfile.TemporaryDirectory() as tmp:
        probe = Probe(tmp)
        got = [probe(f[1], (1600, 1200)) for f in frames]
        out['sharp'] = [g[0]['sharp'] for g in got]
        out['map'] = [small_map_edges(g[1]) for g in got]
        if ocr:
            out['recall'] = []
            for k, (_, jpeg) in enumerate(frames):
                path = Path(tmp) / f'{k}.bmp'
                Image.open(io.BytesIO(jpeg)).convert('L').save(path, dpi=(0, 0))
                text = subprocess.run(['tesseract', str(path), '-', '-l', 'tur', '--psm', '3'], capture_output=True,
                                      env={**os.environ, 'OMP_THREAD_LIMIT': '1'}, check=True).stdout.decode()
                out['recall'].append(_recall(text, words))
    return out


def evaluate(count, seed, ocr, out):
    from concurrent.futures import ProcessPoolExecutor
    if ocr:
        root = ROOT / '.tools/ocr-debs/root'
        os.environ['PATH'] = f"{root / 'usr/bin'}{os.pathsep}{os.environ['PATH']}"
        os.environ['LD_LIBRARY_PATH'] = str(root / 'usr/lib/x86_64-linux-gnu')
        os.environ['TESSDATA_PREFIX'] = str(next((root / 'usr/share/tesseract-ocr').glob('*/tessdata')))
    with ProcessPoolExecutor(6) as pool:
        rows = list(pool.map(_pair, [(seed + i, ocr) for i in range(count)]))
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(rows), encoding='utf-8')
    summarize(rows)


def summarize(rows):
    pick = {'ilk kare': lambda r: 0, 'bayt boyu': lambda r: int(r['bytes'][1] > r['bytes'][0]),
            '1/8 resim kenarı': lambda r: int(r['map'][1] > r['map'][0]),
            'FrameSharpness.h': lambda r: int(r['sharp'][1] > r['sharp'][0]),
            'kusursuz': lambda r: int(r['smear'][1] < r['smear'][0])}
    clear = [r for r in rows if abs(r['smear'][0] - r['smear'][1]) >= 2]
    print(f'{len(rows)} çift; {len(clear)} çiftte hareket farkı ≥ 2 piksel')
    for name, f in pick.items():
        line = f"{name:18s} doğru seçim {100 * sum(f(r) == pick['kusursuz'](r) for r in clear) / max(1, len(clear)):5.1f}%"
        for noise in (0, 3, 7, 12):
            part = [r for r in clear if r['noise'] == noise]
            if part:
                line += f"  g{noise}: {100 * sum(f(r) == pick['kusursuz'](r) for r in part) / len(part):3.0f}%"
        if 'recall' in rows[0]:
            line += f"  | okunan sözcük {100 * sum(r['recall'][f(r)] for r in rows) / len(rows):5.1f}%"
        print(line)
    if 'recall' in rows[0]:
        print(f"{'iki kareden iyisi':18s} {'':20s} okunan sözcük {100 * sum(max(r['recall']) for r in rows) / len(rows):5.1f}%")


if __name__ == '__main__':
    if '--eval' in sys.argv:
        ap = argparse.ArgumentParser()
        ap.add_argument('--eval', type=int, required=True)
        ap.add_argument('--seed', type=int, default=3000)
        ap.add_argument('--ocr', action='store_true')
        ap.add_argument('--out')
        a = ap.parse_args()
        evaluate(a.eval, a.seed, a.ocr, a.out)
    else:
        unittest.main()
