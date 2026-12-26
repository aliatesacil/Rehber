"""Yazdırılabilir eşya etiketleri (scripts/android/esya_etiketi.py): her karekod okunur, hiçbiri yinelenmez, sayfa
dışarıdan hiçbir şey yüklemez; metin telefonun LabelBook.java dosyasındaki önekle aynıdır."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/android'))
import esya_etiketi  # noqa: E402


class ThingLabelsTest(unittest.TestCase):
    def test_codes_are_new_every_time(self):
        a, b = esya_etiketi.codes(200), esya_etiketi.codes(200)
        self.assertEqual(len(set(a + b)), 400)
        for c in a:
            self.assertRegex(c, r'^REHBER ETIKET [A-Z2-7]{8}$')
        java = (ROOT / 'apps/android/app/src/main/java/org/rehber/bileklik/LabelBook.java').read_text('utf-8')
        self.assertIn('"%s"' % esya_etiketi.PREFIX, java)

    def test_a_printed_label_is_readable(self):
        for code in esya_etiketi.codes(5):
            m = np.array([[0 if d else 255 for d in row] for row in esya_etiketi.matrix(code)], np.uint8)
            text, _, _ = cv2.QRCodeDetector().detectAndDecode(np.kron(m, np.ones((8, 8), np.uint8)))
            self.assertEqual(text, code)

    def test_the_sheet(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'e.html'
            self.assertEqual(esya_etiketi.main(['--adet', '30', '--cikti', str(out)]), 0)
            html = out.read_text('utf-8')
            self.assertEqual(html.count('<svg'), 30)
            self.assertEqual(len(set(re.findall(r'REHBER ETIKET ([A-Z2-7]{8})', html))), 30)
            self.assertIn('lang="tr"', html)
            self.assertNotRegex(html, r'(src|href)=')
            with self.assertRaises(SystemExit):      # var olan dosyanın üzerine yazmaz: etiketler yapıştırılmış olabilir
                esya_etiketi.main(['--adet', '1', '--cikti', str(out)])
            with self.assertRaises(SystemExit):
                esya_etiketi.main(['--adet', '0', '--cikti', str(Path(d) / 'x.html')])


if __name__ == '__main__':
    unittest.main()
