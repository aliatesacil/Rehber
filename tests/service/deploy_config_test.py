"""services/ocr deployment files stay in step with the code (Dockerfile, compose.yaml, .env.example, README)."""
import ast
import re
import unittest
from pathlib import Path

OCR = Path(__file__).resolve().parents[2] / 'services' / 'ocr'
ENV_RE = re.compile(r"""['"](REHBER_[A-Z0-9_]+)['"]""")


def _env_names():
    names = set()
    for path in OCR.glob('*.py'):
        names |= set(ENV_RE.findall(path.read_text(encoding='utf-8')))
    return names


def _local_imports(module, seen=None):
    """Local services/ocr modules `module` imports, transitively (what the image must contain)."""
    seen = set() if seen is None else seen
    if module in seen:
        return seen
    seen.add(module)
    tree = ast.parse((OCR / f'{module}.py').read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [alias.name.split('.')[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names = [node.module.split('.')[0]]
        for name in names:
            if (OCR / f'{name}.py').is_file():
                _local_imports(name, seen)
    return seen


class DeployConfig(unittest.TestCase):
    def test_every_env_variable_is_passed_and_documented(self):
        names = _env_names()
        self.assertIn('REHBER_BUSY_WAIT_S', names)
        compose = (OCR / 'compose.yaml').read_text(encoding='utf-8')
        example = (OCR / '.env.example').read_text(encoding='utf-8')
        readme = (OCR / 'README.md').read_text(encoding='utf-8')
        for name in sorted(names):
            # compose passes an explicit list: a variable missing there never reaches the container.
            self.assertTrue(re.search(rf'\n\s+{name}: \$\{{{name}', compose), f'{name} missing in compose.yaml')
            self.assertTrue(re.search(rf'(?m)^{name}=', example), f'{name} missing in .env.example')
            self.assertTrue(f'`{name}`' in readme, f'{name} is not documented in services/ocr/README.md')

    def test_image_contains_every_module_the_server_imports(self):
        docker = (OCR / 'Dockerfile').read_text(encoding='utf-8')
        copied = set()
        for line in docker.splitlines():
            if line.startswith('COPY ') and line.rstrip().endswith('./'):
                copied |= {Path(p).stem for p in line.split()[1:-1] if p.endswith('.py')}
        needed = _local_imports('app') | _local_imports('service')      # gunicorn opens service.py
        self.assertIn('gs1', needed)  # qr.py -> gs1.py: without it the server does not start
        self.assertEqual(sorted(needed - copied), [])

    def test_health_check_and_thread_budget(self):
        docker = (OCR / 'Dockerfile').read_text(encoding='utf-8')
        compose = (OCR / 'compose.yaml').read_text(encoding='utf-8')
        self.assertIn("http://127.0.0.1:8000/health", docker)
        self.assertIn("http://127.0.0.1:8000/health", compose)
        threads = int(re.search(r'"--threads", "(\d+)"', docker).group(1))
        # OCR 1 + 1 waiting, agent 1, glass 1, fast checks 2, live look 1 (agent.Agent._live_slot):
        # /v1/sos must still find a free thread.
        self.assertGreaterEqual(threads, 1 + 1 + 1 + 1 + 2 + 1 + 1)

    def test_memory_limit_holds_whisper_the_voice_and_a_page(self):
        # 20 Dec 2026, whole server in one cgroup without swap: killed at 1536 MB while warming up, up to 2,1 GB in use
        # with a 15 s question and a dense page read aloud at the same time.
        compose = (OCR / 'compose.yaml').read_text(encoding='utf-8')
        example = (OCR / '.env.example').read_text(encoding='utf-8')
        limit = int(re.search(r'mem_limit: \$\{REHBER_MEM_LIMIT:-(\d+)m\}', compose).group(1))
        self.assertGreaterEqual(limit, 2300)
        self.assertEqual(re.search(r'(?m)^REHBER_MEM_LIMIT=(\d+)m$', example).group(1), str(limit))

    def test_whisper_defaults_match_the_code(self):
        import sys
        sys.path.insert(0, str(OCR))
        import stt
        compose = (OCR / 'compose.yaml').read_text(encoding='utf-8')
        example = (OCR / '.env.example').read_text(encoding='utf-8')
        cpus = int(re.search(r'\n\s+cpus: (\d+)', compose).group(1))
        self.assertEqual(stt.DEFAULT_THREADS, cpus)
        for name, default in (('DEVICE', stt.DEFAULT_DEVICE), ('THREADS', stt.DEFAULT_THREADS),
                              ('BEAM', stt.DEFAULT_BEAM), ('MODEL', stt.DEFAULT_MODEL)):
            self.assertIn(f'REHBER_WHISPER_{name}: ${{REHBER_WHISPER_{name}:-{default}}}', compose)
            self.assertRegex(example, rf'(?m)^REHBER_WHISPER_{name}={default}$')


class PiperVoice(unittest.TestCase):
    def test_image_pins_the_measured_voice(self):
        import hashlib
        docker = (OCR / 'Dockerfile').read_text(encoding='utf-8')
        self.assertIn('piper-tts==1.9.0', docker)
        self.assertIn('ENV REHBER_TTS_ENGINE=piper REHBER_PIPER_MODEL=/voices/tr_TR-dfki-medium.onnx', docker)
        pinned = {name: digest for digest, name in re.findall(r'([0-9a-f]{64}) /voices/(\S+)', docker)}
        self.assertEqual(set(pinned), {'tr_TR-dfki-medium.onnx', 'tr_TR-dfki-medium.onnx.json'})
        local = OCR.parents[1] / '.tools/piper-voices'
        if not (local / 'tr_TR-dfki-medium.onnx').is_file():
            self.skipTest('.tools/piper-voices yok')
        for name, digest in pinned.items():
            self.assertEqual(hashlib.sha256((local / name).read_bytes()).hexdigest(), digest, name)

    def test_a_failing_piper_falls_back_to_espeak(self):
        import sys
        import tempfile
        import wave
        from pathlib import Path as _P
        from unittest.mock import patch
        sys.path.insert(0, str(OCR))
        from app import Engine
        calls = []

        def run(cmd, **kwargs):
            calls.append(cmd[0])
            if cmd[0] == 'piper':
                raise FileNotFoundError('piper')
            if cmd[0] == 'espeak-ng':
                with wave.open(cmd[cmd.index('-w') + 1], 'wb') as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(16000)
                    w.writeframes(b'\0\0' * 160)
            if cmd[0] == 'ffmpeg':
                _P(cmd[-1]).write_bytes(b'mp3')
        with tempfile.TemporaryDirectory() as tmp:
            voice = _P(tmp) / 'v.onnx'
            voice.write_bytes(b'x')
            engine = Engine(tts_engine='piper', piper_model=str(voice), enable_cache=False)
            with patch('app.subprocess.run', side_effect=run), self.assertLogs('rehber.app', 'ERROR'):
                self.assertEqual(engine._synthesize_mp3('Merhaba.', _P(tmp)), b'mp3')
        self.assertEqual(calls, ['piper', 'espeak-ng', 'ffmpeg'])


if __name__ == '__main__':
    unittest.main()
