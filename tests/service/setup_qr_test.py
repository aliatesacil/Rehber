"""Kurulum karekodu (services/ocr/setup_qr.py): metin biçimi telefonun SetupQr.java ayrıştırıcısıyla aynıdır;
belirteç ekrana düz metin olarak yazılmaz."""
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1].parent
sys.path.insert(0, str(ROOT / 'services/ocr'))
import setup_qr  # noqa: E402

TOKEN = '0123456789abcdef0123456789abcdef+/;='
# apps/android/app/src/test/java/org/rehber/bileklik/SetupQrTest.java SAMPLE
JAVA_SAMPLE = 'REHBER1?u=https%3A%2F%2Frehber.ornek.org&t=0123456789abcdef0123456789abcdef%2B%2F%3B%3D&c=le'


class SetupQrTest(unittest.TestCase):
    def test_payload_matches_the_phone(self):
        self.assertEqual(setup_qr.payload('https://rehber.ornek.org/', TOKEN), JAVA_SAMPLE)
        self.assertFalse(setup_qr.payload('https://rehber.ornek.org', TOKEN, letsencrypt=False).endswith('&c=le'))
        java = (ROOT / 'apps/android/app/src/test/java/org/rehber/bileklik/SetupQrTest.java').read_text('utf-8')
        self.assertIn(JAVA_SAMPLE, java)

    def test_the_wristband_rules(self):
        for url, token in (('http://r.ornek.org', TOKEN), ('https://', TOKEN), ('https://r.ornek.org', 'kisa'),
                           ('https://r ornek.org', TOKEN), ('https://r.ornek.org', 'a' * 129),
                           ('https://şirket.org', TOKEN), ('https://r.ornek.org', 'boşluk ' * 6)):
            with self.subTest(url=url):
                with self.assertRaises(ValueError) as ctx:
                    setup_qr.payload(url, token)
                self.assertNotIn(token, str(ctx.exception))

    def test_address_sources(self):
        self.assertEqual(setup_qr.server_url(None, {'REHBER_DOMAIN': 'r.ornek.org'}), 'https://r.ornek.org')
        self.assertEqual(setup_qr.server_url(None, {'REHBER_DOMAIN': 'x', 'REHBER_PUBLIC_URL': 'https://y:8443'}),
                         'https://y:8443')
        self.assertEqual(setup_qr.server_url('https://z', {'REHBER_DOMAIN': 'x'}), 'https://z')

    def test_terminal_output_never_shows_the_token(self):
        try:
            import segno  # noqa: F401, PLC0415
        except ImportError:
            self.skipTest('segno yok')
        out = io.StringIO()
        code = setup_qr.main([], env={'REHBER_DOMAIN': 'rehber.ornek.org', 'REHBER_TOKEN': TOKEN}, out=out)
        text = out.getvalue()
        self.assertEqual(code, 0)
        self.assertIn('https://rehber.ornek.org', text)
        self.assertNotIn(TOKEN, text)
        self.assertGreater(text.count('\n'), 15)   # the QR itself

    def test_terminal_colours_are_explicit(self):
        # a light terminal theme must not invert the code: every cell sets both colours
        import re  # noqa: PLC0415
        matrix = [[0, 0, 1], [1, 0, 1], [0, 1, 1]]
        lines = setup_qr.terminal_lines(matrix)
        self.assertEqual(len(lines), 2)                          # two module rows per line, odd row padded light
        cells = re.findall(r'\x1b\[(\d+);(\d+)m\u2580', lines[0])
        self.assertEqual(cells, [('97', '40'), ('97', '107'), ('30', '40')])
        self.assertEqual(re.findall(r'\x1b\[(\d+);(\d+)m\u2580', lines[1]), [('97', '107'), ('30', '107'), ('30', '107')])
        self.assertTrue(all(line.endswith('\x1b[0m') for line in lines))

    def test_token_only_from_the_environment(self):
        import contextlib  # noqa: PLC0415
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            setup_qr.main(['--url', 'https://r.ornek.org'], env={}, out=io.StringIO())
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):   # no --token option at all:
            setup_qr.main(['--token', TOKEN], env={'REHBER_DOMAIN': 'r'}, out=io.StringIO())   # no shell history


if __name__ == '__main__':
    unittest.main()
