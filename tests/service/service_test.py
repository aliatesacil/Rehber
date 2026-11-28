"""HTTP contract and actual JPEG validation; engine subprocesses mocked only in contract tests."""
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services/ocr'))
from app import App, Engine, EngineError, MAX_JPEG
TOKEN = 'a1' * 32

class ServiceTest(unittest.TestCase):
    def setUp(self):
        self.engine = Mock(convert=Mock(return_value=b'fake-mp3'))
        self.app = App(TOKEN, self.engine)
    def request(self, **change):
        env = dict(PATH_INFO='/v1/read', REQUEST_METHOD='POST', HTTP_AUTHORIZATION='Bearer ' + TOKEN,
                   HTTP_X_REQUEST_ID='01'*16, CONTENT_TYPE='image/jpeg', CONTENT_LENGTH='4')
        env['wsgi.input'] = io.BytesIO(b'jpeg')
        env.update(change)
        response = []
        body = b''.join(self.app(env, lambda status, headers: response.extend([status, dict(headers)])))
        return response[0], response[1], body
    def test_success(self):
        status, headers, body = self.request()
        self.assertEqual(status, '200 OK'); self.assertEqual(body, b'fake-mp3')
        self.assertEqual(headers['X-Request-Id'], '01'*16)
        self.assertEqual(headers['X-Audio-Format'], 'mp3_16000_mono')
        self.assertEqual(headers['Cache-Control'], 'no-store')
    def test_auth_before_body(self):
        source = Mock(); self.assertTrue(self.request(HTTP_AUTHORIZATION='Bearer wrong', **{'wsgi.input':source})[0].startswith('401'))
        source.read.assert_not_called(); self.engine.convert.assert_not_called()
    def test_bounds(self):
        for changes, expected in [({'CONTENT_LENGTH':str(MAX_JPEG+1)},'413'), ({'CONTENT_LENGTH':'invalid'},'411'),
                ({'CONTENT_TYPE':'image/png'},'415'), ({'HTTP_X_REQUEST_ID':'bad'},'400'),
                ({'CONTENT_LENGTH':'5'},'400'), ({'REQUEST_METHOD':'GET'},'404')]:
            with self.subTest(changes=changes): self.assertTrue(self.request(**changes)[0].startswith(expected))
        self.engine.convert.assert_not_called()
    def test_busy(self):
        self.app.slot.acquire()
        try: self.assertTrue(self.request()[0].startswith('503'))
        finally: self.app.slot.release()
    def test_busy_after_body(self):
        # The upload is consumed before the slot is checked, so a slow upload never holds it.
        source = io.BytesIO(b'jpeg'); self.app.slot.acquire()
        try: self.assertTrue(self.request(**{'wsgi.input': source})[0].startswith('503'))
        finally: self.app.slot.release()
        self.assertEqual(source.tell(), 4); self.engine.convert.assert_not_called()
    def test_content_type_parameters(self):
        for value in ['image/jpeg; charset=binary', 'Image/JPEG', 'image/jpeg ;q=1']:
            with self.subTest(value=value): self.assertEqual(self.request(CONTENT_TYPE=value)[0], '200 OK')
        for value in ['image/jpegx', 'image/png; x=image/jpeg', '']:
            with self.subTest(value=value): self.assertTrue(self.request(CONTENT_TYPE=value)[0].startswith('415'))
    def test_failure_releases_slot(self):
        for error, expected in [(ValueError('no_text'),'422'), (EngineError(),'503')]:
            self.engine.convert.side_effect=error
            self.assertTrue(self.request()[0].startswith(expected))
            self.assertTrue(self.app.slot.acquire(blocking=False)); self.app.slot.release()
    def test_config(self):
        for token in ['', 'short', 'x '*32, 'ü'*32]:
            with self.assertRaises(ValueError): App(token)
    def test_real_image_validation(self):
        image = io.BytesIO(); Image.new('RGB',(20,20)).save(image,'PNG')
        for data in [b'broken-jpeg',image.getvalue()]:
            with self.assertRaises(ValueError), patch('app.subprocess.run') as process:
                Engine().convert(data)
            process.assert_not_called()
    def test_temp_cleanup_on_engine_failure(self):
        import tempfile
        image=io.BytesIO();Image.new('RGB',(20,20)).save(image,'JPEG')
        with tempfile.TemporaryDirectory() as root, patch('app.tempfile.tempdir',root), patch('app.subprocess.run',side_effect=OSError('missing')):
            with self.assertRaises(EngineError):Engine().convert(image.getvalue())
            self.assertEqual(list(Path(root).iterdir()),[])
    def test_non_utf8_ocr_output_is_engine_error(self):
        import tempfile
        image = io.BytesIO(); Image.new('RGB', (20, 20)).save(image, 'JPEG')
        def fake_run(cmd, **kwargs):
            Path(cmd[2] + '.txt').write_bytes(b'\xff\xfe')
        with tempfile.TemporaryDirectory() as root, patch('app.tempfile.tempdir', root), patch('app.subprocess.run', side_effect=fake_run):
            with self.assertRaises(EngineError):
                Engine().convert(image.getvalue())
        self.engine.convert.side_effect = EngineError()
        status, _, body = self.request()
        self.assertTrue(status.startswith('503'))
        self.assertIn(b'engine', body)

if __name__ == '__main__': unittest.main()
