"""Bounded JPEG -> Turkish OCR -> MP3 service. Run behind an HTTPS proxy."""
import hmac
import io
import json
import os
import re
import subprocess
import tempfile
import wave
import threading
from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_JPEG = 2 * 1024 * 1024
MAX_AUDIO = 256000
Image.MAX_IMAGE_PIXELS = 8_000_000


class EngineError(Exception):
    pass


class Engine:
    def convert(self, jpeg):
        try:
            with Image.open(io.BytesIO(jpeg)) as source:
                if source.format != 'JPEG' or source.width * source.height > 8_000_000:
                    raise ValueError('image')
                source.load()
                image = ImageOps.exif_transpose(source).convert('RGB')
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
                Image.DecompressionBombWarning) as error:
            raise ValueError('image') from error
        with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
            root = Path(directory)
            image.save(root / 'input.png')
            try:
                subprocess.run(
                    ['tesseract', str(root / 'input.png'), str(root / 'ocr'), '-l', 'tur+eng', '--psm', '3'],
                    check=True, timeout=25, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    env={**os.environ, 'OMP_THREAD_LIMIT': '1'})
                text = (root / 'ocr.txt').read_text(encoding='utf-8')
                text = ' '.join(text.split())
                if not text:
                    raise ValueError('no_text')
                # Mark truncation audibly instead of silently losing the rest of a page.
                if len(text) > 800:
                    text = text[:800].rsplit(' ', 1)[0] + '. Metnin devamı var. Yaklaştırıp tekrar okutun.'
                (root / 'speech.txt').write_text(text, encoding='utf-8')
                subprocess.run(['espeak-ng', '-v', 'tr', '-s', '155', '-f', str(root / 'speech.txt'),
                                '-w', str(root / 'speech.wav')], check=True, timeout=10,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                with wave.open(str(root / 'speech.wav'), 'rb') as wav:
                    if wav.getnframes() / wav.getframerate() > 60:
                        raise ValueError('text_too_long')
                # One thread each: the container caps PIDs at 64 and ffmpeg otherwise sizes its
                # filter/codec pools from the host's CPU count, not the container's 2-CPU limit.
                subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-filter_threads', '1',
                                '-i', str(root / 'speech.wav'), '-threads', '1',
                                '-ar', '16000', '-ac', '1', '-codec:a', 'libmp3lame', '-b:a', '32k',
                                '-af', 'volume=0.25', '-write_xing', '0', '-id3v2_version', '0', str(root / 'speech.mp3')],
                               check=True, timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                audio = (root / 'speech.mp3').read_bytes()
                if not 0 < len(audio) <= MAX_AUDIO:
                    raise ValueError('text_too_long')
                return audio
            except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                raise EngineError() from error


class App:
    def __init__(self, token, engine=None):
        if len(token) < 32 or not token.isascii() or any(c.isspace() for c in token):
            raise ValueError('REHBER_TOKEN must be a random ASCII token of at least 32 characters')
        self.authorization = ('Bearer ' + token).encode('ascii')
        self.engine = engine or Engine()
        self.slot = threading.BoundedSemaphore(1)

    def __call__(self, env, start_response):
        def respond(code, body, content_type='application/json', extra=()):
            headers = [('Content-Type', content_type), ('Content-Length', str(len(body))),
                       ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff')]
            start_response(code, headers + list(extra))
            return [body]

        def error(code, reason):
            return respond(code, json.dumps({'error': reason}).encode('ascii'))

        if env.get('PATH_INFO') != '/v1/read' or env.get('REQUEST_METHOD') != 'POST':
            return error('404 Not Found', 'endpoint')
        auth = env.get('HTTP_AUTHORIZATION', '').encode('utf-8')
        if not hmac.compare_digest(auth, self.authorization):
            return error('401 Unauthorized', 'authorization')
        request_id = env.get('HTTP_X_REQUEST_ID', '')
        if not re.fullmatch('[a-f0-9]{32}', request_id):
            return error('400 Bad Request', 'request_id')
        # Media type only; parameters such as "; charset=..." are allowed (RFC 9110 §8.3).
        if env.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower() != 'image/jpeg':
            return error('415 Unsupported Media Type', 'jpeg_required')
        try:
            length = int(env.get('CONTENT_LENGTH', ''))
        except ValueError:
            return error('411 Length Required', 'length')
        if not 0 < length <= MAX_JPEG:
            return error('413 Payload Too Large', 'length')
        # Read the body before taking the single OCR slot: a slow cellular upload must not make
        # every other client see "busy" while no OCR is running.
        jpeg = env['wsgi.input'].read(length)
        if len(jpeg) != length:
            return error('400 Bad Request', 'incomplete')
        if not self.slot.acquire(blocking=False):
            return error('503 Service Unavailable', 'busy')
        try:
            try:
                audio = self.engine.convert(jpeg)
            except ValueError as exc:
                reason = str(exc)
                if reason not in ('image', 'no_text', 'text_too_long'):
                    reason = 'image'
                return error('422 Unprocessable Entity', reason)
            except EngineError:
                return error('503 Service Unavailable', 'engine')
            return respond('200 OK', audio, 'audio/mpeg',
                           [('X-Audio-Format', 'mp3_16000_mono'), ('X-Request-Id', request_id)])
        finally:
            self.slot.release()


def create_app():
    return App(os.environ.get('REHBER_TOKEN', ''))
