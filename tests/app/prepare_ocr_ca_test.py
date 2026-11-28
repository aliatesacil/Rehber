import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('prepare_ca', ROOT / 'scripts/common/prepare_v10_ocr_ca.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CaPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix='rehber-ca-test-')
        cls.root = Path(cls.directory.name)
        cls.ca = cls.root / 'root.pem'
        subprocess.run(['openssl', 'req', '-new', '-x509', '-newkey', 'rsa:2048', '-nodes',
                        '-keyout', str(cls.root / 'key.pem'), '-out', str(cls.ca), '-days', '2',
                        '-subj', '/CN=Rehber Synthetic Test Root',
                        '-addext', 'basicConstraints=critical,CA:TRUE',
                        '-addext', 'keyUsage=critical,keyCertSign,cRLSign'],
                       check=True, capture_output=True)
        cls.raw = cls.ca.read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def test_canonical_macro_roundtrip(self):
        import json
        text = module.prepare(self.ca)
        self.assertTrue(text.startswith('#define REHBER_OCR_CA_PEM \\\n'))
        decoded = ''.join(json.loads(line.removesuffix(' \\')) for line in text.splitlines()[1:])
        self.assertEqual(decoded.encode(), self.raw)
        self.assertNotIn('PRIVATE KEY', text)

    def test_crlf_normalized(self):
        path = self.root / 'windows.pem'
        path.write_bytes(self.raw.replace(b'\n', b'\r\n'))
        self.assertEqual(module.prepare(path), module.prepare(self.ca))

    def test_reject_extra_input(self):
        path = self.root / 'bad.pem'
        for raw in [self.raw + self.raw, self.raw + b'junk', (self.root / 'key.pem').read_bytes(), b'x' * 16385,
                    b'-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n']:
            with self.subTest(length=len(raw)):
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    module.prepare(path)

    def test_reject_leaf(self):
        path = self.root / 'leaf.pem'
        subprocess.run(['openssl', 'req', '-new', '-x509', '-key', str(self.root / 'key.pem'),
                        '-out', str(path), '-days', '2', '-subj', '/CN=Untrusted Test Leaf',
                        '-addext', 'basicConstraints=critical,CA:FALSE'], check=True, capture_output=True)
        with self.assertRaises(ValueError):
            module.prepare(path)


if __name__ == '__main__':
    unittest.main()
