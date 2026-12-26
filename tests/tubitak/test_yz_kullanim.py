"""Yapay zekâ beyanındaki model ve tarihler oturum kayıtlarından çıkar; betik kayıt içeriğini göstermez."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'tubitak'))
import yz_kullanim as yz  # noqa: E402


def satir(model, zaman, arac=None, dosya=None, metin='GİZLİ METİN'):
    icerik = [{'type': 'text', 'text': metin}]
    if arac:
        icerik.append({'type': 'tool_use', 'name': arac, 'input': {'file_path': dosya}})
    return json.dumps({'timestamp': zaman, 'message': {'model': model, 'content': icerik}})


class YzKullanimTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        (self.d / 'alt').mkdir()
        (self.d / 'a.jsonl').write_text('\n'.join([
            satir('claude-opus-5-5', '2026-11-01T09:00:00.000Z', 'Edit', '/x/a.py'),
            satir('claude-opus-5-5', '2026-12-20T20:59:00.000Z'),
            satir('claude-opus-5-6', '2026-12-20T21:01:00.000Z', 'Write', '/x/b.py'),       # yerel saatle 21 Aralık
            satir('<synthetic>', '2026-12-20T21:01:00.000Z'), '{"model" bozuk', json.dumps({'timestamp': 'x', 'message': 'model'})]), encoding='utf-8')
        (self.d / 'alt' / 'b.jsonl').write_text(satir('claude-haiku-5-5', '2026-12-22T10:00:00.000Z'), encoding='utf-8')

    def test_gunler_yerel_saatle_ve_alt_oturumlarla(self):
        k = yz.kullanim(self.d)
        self.assertEqual(k['claude-opus-5-5'], {'gunler': ['2026-11-01', '2026-12-20'], 'yazdigi_dosya': 1})
        self.assertEqual(k['claude-opus-5-6'], {'gunler': ['2026-12-21'], 'yazdigi_dosya': 1})
        self.assertEqual(k['claude-haiku-5-5'], {'gunler': ['2026-12-22'], 'yazdigi_dosya': 0})
        self.assertEqual(len(k), 3)

    def test_beyanda_eksik_model_ve_eski_tarih_yakalanir(self):
        k = yz.kullanim(self.d)
        tam = 'Claude Opus 5.5 (1 Kasım–20 Aralık 2026), Claude Opus 5.6 (21 Aralık 2026), Claude Haiku 5.5 (22 Aralık 2026)'
        self.assertEqual(yz.eksikler(k, tam), [])
        self.assertEqual(len(yz.eksikler(k, tam.replace('Claude Haiku 5.5', 'x'))), 1)
        k['claude-opus-5-6']['gunler'].append('2026-12-24')
        self.assertIn('24 Aralık', yz.eksikler(k, tam)[0])

    def test_kayit_icerigi_yazilmaz(self):
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            yz.main(['--kayit', str(self.d)])
        self.assertIn('Claude Opus 5.5', cikti.getvalue())
        self.assertNotIn('GİZLİ', cikti.getvalue())
        self.assertNotIn('a.py', cikti.getvalue())

    def test_kayit_yoksa_uydurmaz(self):
        with contextlib.redirect_stdout(io.StringIO()) as cikti:
            self.assertEqual(yz.main(['--kayit', str(self.d / 'yok')]), 2)
        self.assertIn('kayıt bulunamadı', cikti.getvalue())


if __name__ == '__main__':
    unittest.main()
