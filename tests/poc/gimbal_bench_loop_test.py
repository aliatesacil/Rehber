"""Masa prototipi OCR köprüsü (scripts/hardware/gimbal_bench_loop.py).

Cihaz (firmware/esp32/RehberGimbalTest) ve REHBER sunucusu gerçek HTTP üzerinden sahte sunucularla taklit edilir.
Yerel yol, PIL ve Tesseract (sistemde ya da .tools/ocr-debs) varsa çizilmiş bir etiketle uçtan uca denenir.
"""
import importlib.util
import io
import json
import shutil
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('gimbal_bench_loop', ROOT / 'scripts/hardware/gimbal_bench_loop.py')
loop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loop)


class FakeServer:
    """Records requests; `reply(handler)` writes the response."""

    def __init__(self, reply):
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def _serve(self):
                n = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(n) if n else b''
                outer.requests.append({'method': self.command, 'path': self.path, 'headers': dict(self.headers),
                                       'body': body})
                reply(self)

            do_GET = _serve
            do_POST = _serve

            def log_message(self, *args):
                pass

        self.httpd = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.base = f'http://127.0.0.1:{self.httpd.server_address[1]}'
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def device_reply(frame_headers):
    def reply(h):
        u = urlparse(h.path)
        if u.path == '/frame.jpg':
            body = b'\xff\xd8fake-jpeg\xff\xd9'
            h.send_response(200)
            h.send_header('Content-Type', 'image/jpeg')
            for k, v in frame_headers.items():
                h.send_header(k, v)
        elif u.path == '/aim':
            body = json.dumps({'result': 'hedeflendi'}).encode()
            h.send_response(200)
            h.send_header('Content-Type', 'application/json')
        else:
            body = b'?'
            h.send_response(404)
        h.send_header('Content-Length', str(len(body)))
        h.end_headers()
        h.wfile.write(body)
    return reply


class ParseAimCenterTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(loop.parse_aim_center('0.512,0.430'), (0.512, 0.43))
        self.assertEqual(loop.parse_aim_center(' 0,1 '), (0.0, 1.0))

    def test_rejects_bad_values(self):
        for raw in (None, '', '0.5', '0.5,0.5,0.5', 'a,b', '1.2,0.5', '0.5,-0.1', 'nan,0.5', 'inf,0.2'):
            self.assertIsNone(loop.parse_aim_center(raw), raw)


class StepTest(unittest.TestCase):
    def setUp(self):
        self.dev = FakeServer(device_reply({'X-Frame-Id': '7', 'X-Steady': '1'}))
        self.addCleanup(self.dev.close)

    def test_text_centre_goes_back_with_the_frame_id(self):
        seen = []

        def locate(jpeg):
            seen.append(jpeg)
            return (0.6, 0.4)

        info = loop.step(loop.Device(self.dev.base), locate)
        self.assertEqual(info['result'], 'hedeflendi')
        self.assertEqual(info['frame'], 7)
        self.assertTrue(info['steady'])
        self.assertEqual(seen, [b'\xff\xd8fake-jpeg\xff\xd9'])
        frame_req, aim_req = self.dev.requests
        self.assertEqual(parse_qs(urlparse(frame_req['path']).query)['steady'], ['1'])
        q = parse_qs(urlparse(aim_req['path']).query)
        self.assertEqual((q['f'], q['x'], q['y']), (['7'], ['0.6000'], ['0.4000']))

    def test_no_text_sends_nothing(self):
        info = loop.step(loop.Device(self.dev.base), lambda jpeg: None)
        self.assertEqual(info['result'], 'yazi-yok')
        self.assertEqual(len(self.dev.requests), 1)

    def test_frame_without_id_is_not_used(self):
        bad = FakeServer(device_reply({'X-Steady': '1'}))
        self.addCleanup(bad.close)
        info = loop.step(loop.Device(bad.base), lambda jpeg: (0.5, 0.5))
        self.assertEqual(info['result'], 'kare-kimligi-yok')
        self.assertEqual(len(bad.requests), 1)


class RemoteLocatorTest(unittest.TestCase):
    def test_reads_x_aim_center_from_v1_read(self):
        def reply(h):
            body = b'mp3'
            h.send_response(200)
            h.send_header('Content-Type', 'audio/mpeg')
            h.send_header('X-Request-Id', h.headers.get('X-Request-Id', ''))
            h.send_header('X-Aim-Center', '0.250,0.750')
            h.send_header('Content-Length', str(len(body)))
            h.end_headers()
            h.wfile.write(body)

        srv = FakeServer(reply)
        self.addCleanup(srv.close)
        locate = loop.RemoteLocator(srv.base, 't' * 40)
        self.assertEqual(locate(b'\xff\xd8jpeg'), (0.25, 0.75))
        req = srv.requests[0]
        self.assertEqual((req['method'], urlparse(req['path']).path), ('POST', '/v1/read'))
        self.assertEqual(req['headers']['Authorization'], 'Bearer ' + 't' * 40)
        self.assertEqual(req['headers']['Content-Type'], 'image/jpeg')
        self.assertRegex(req['headers']['X-Request-Id'], r'^[0-9a-f]{32}$')
        self.assertEqual(req['body'], b'\xff\xd8jpeg')

    def test_no_header_means_no_text(self):
        def reply(h):
            h.send_response(200)
            h.send_header('Content-Length', '0')
            h.end_headers()

        srv = FakeServer(reply)
        self.addCleanup(srv.close)
        self.assertIsNone(loop.RemoteLocator(srv.base, 't' * 40)(b'\xff\xd8jpeg'))


def _have_local_ocr():
    try:
        import PIL  # noqa: F401
    except ImportError:
        return False
    return bool(shutil.which('tesseract') or (ROOT / '.tools/ocr-debs/root/usr/bin/tesseract').exists())


def _font(size):
    from PIL import ImageFont
    for path in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
                 '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return None


@unittest.skipUnless(_have_local_ocr(), 'PIL ya da Tesseract yok')
class LocalLocatorTest(unittest.TestCase):
    def test_finds_label_text_off_centre(self):
        from PIL import Image, ImageDraw
        font = _font(30)
        if font is None:
            self.skipTest('TTF yazı tipi yok')
        img = Image.new('RGB', (640, 480), (235, 235, 230))
        d = ImageDraw.Draw(img)
        for i, line in enumerate(('SON KULLANMA', 'TARIHI 12.2027', 'PARTI 4471')):
            d.text((360, 250 + i * 42), line, fill=(15, 15, 15), font=font)
        buf = io.BytesIO()
        img.save(buf, 'JPEG', quality=92)
        centre = loop.LocalLocator()(buf.getvalue())
        self.assertIsNotNone(centre)
        cx, cy = centre
        self.assertGreater(cx, 0.6)   # text block on the right half ...
        self.assertGreater(cy, 0.55)  # ... and in the lower half
        self.assertLess(cx, 0.95)
        self.assertLess(cy, 0.9)

    def test_blank_frame_has_no_text(self):
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (640, 480), (235, 235, 230)).save(buf, 'JPEG')
        self.assertIsNone(loop.LocalLocator()(buf.getvalue()))


if __name__ == '__main__':
    unittest.main()
