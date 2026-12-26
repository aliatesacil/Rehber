"""photo_enhance: okuma karesini telefon tarzı işleme (parlaklık, yerel kontrast, hafif keskinlik)."""
import io
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))

try:
    import cv2
    import numpy as np
except ImportError:   # OpenCV lives in .tools/placement-python, not in the system python
    cv2 = None
else:
    import photo_enhance as pe


def jpeg_of(gray, size=(1600, 1200)):
    """A page: light paper with dark text lines, scaled to the given mean brightness."""
    w, h = size
    im = np.full((h, w, 3), 235, np.uint8)
    for i, y in enumerate(range(150, h - 150, 90)):
        cv2.putText(im, f'PAROL 500 mg film tablet {i}', (120, y), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (40, 40, 40), 3)
    im = np.clip(im.astype(np.float32) * (gray / im.mean()), 0, 255).astype(np.uint8)
    return cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()


def decode(jpeg):
    return cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)


@unittest.skipIf(cv2 is None, 'OpenCV yok')
class EnhanceTest(unittest.TestCase):
    def test_a_dim_frame_is_brought_up(self):
        out, info = pe.enhance(jpeg_of(50))
        self.assertTrue(info['ok'])
        self.assertLess(info['gamma'], 1.0)
        self.assertGreater(info['mean_after'], info['mean_before'] + 30)

    def test_a_bright_frame_is_not_blown_out(self):
        src = jpeg_of(215)   # paper near white already
        out, info = pe.enhance(src)
        self.assertEqual(info['gamma'], 1.0)   # no lift when it is bright enough

        def clipped(jpeg):
            return float((cv2.cvtColor(decode(jpeg), cv2.COLOR_BGR2GRAY) >= 254).mean())
        self.assertLessEqual(clipped(out) - clipped(src), 0.01)   # at most 1 % more pure-white pixels

    def test_nothing_to_do_returns_the_very_same_bytes(self):
        src = jpeg_of(200)   # bright already, and contrast/sharpening switched off: no re-encoding noise
        out, info = pe.enhance(src, clahe_clip=0, sharpen=0)
        self.assertIs(out, src)
        self.assertTrue(info['ok'])
        self.assertEqual(info['gamma'], 1.0)
        dim_out, _ = pe.enhance(jpeg_of(50), clahe_clip=0, sharpen=0)
        self.assertNotEqual(dim_out, jpeg_of(50))

    def test_same_size_and_decodable(self):
        out, _ = pe.enhance(jpeg_of(90, size=(640, 480)))
        self.assertEqual(decode(out).shape, (480, 640, 3))

    def test_faded_text_gets_more_local_contrast(self):
        src = decode(jpeg_of(120))
        flat = cv2.addWeighted(src, 0.45, np.full_like(src, 128), 0.55, 0)   # a washed-out page
        jpeg = cv2.imencode('.jpg', flat, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()
        out, _ = pe.enhance(jpeg)

        def contrast(img):
            return cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        self.assertGreater(contrast(decode(out)), contrast(flat) * 1.3)

    def test_a_broken_jpeg_is_passed_through(self):
        for bad in (b'', b'not a jpeg', b'\xff\xd8\xff' + b'\x00' * 50):
            out, info = pe.enhance(bad)
            self.assertEqual(out, bad)
            self.assertFalse(info['ok'])
            self.assertIn('error', info)

    def test_fast_enough_for_the_half_second_budget(self):
        src = jpeg_of(80)
        best = min(self._timed(src) for _ in range(3))
        self.assertLess(best, 0.15)

    @staticmethod
    def _timed(src):
        t = time.perf_counter()
        pe.enhance(src)
        return time.perf_counter() - t


if __name__ == '__main__':
    unittest.main()
