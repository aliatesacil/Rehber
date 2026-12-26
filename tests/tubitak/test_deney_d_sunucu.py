"""Deney D sunucusu: kadraj koçu kapalıyken (B0) yalnız yön ve uzaklık cümlesi susar, kalan her bayt B1 ile aynıdır."""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / d) for d in ('scripts/tubitak', 'scripts/hardware', 'services/ocr', 'tests/service')]
try:
    from PIL import Image
except ImportError:
    raise unittest.SkipTest('Pillow yok; .tools/placement-python/bin/python ile çalıştırın') from None
import app  # noqa: E402
import deney_d_sunucu as d  # noqa: E402
import framing_test as ft  # noqa: E402
import ocr_fakes  # noqa: E402,F401  (ikinci okuma da sahte subprocess.run'dan geçer)
import ollama_fakes  # noqa: E402
import run_server  # noqa: E402
import scene  # noqa: E402

BELIRTEC = 'd' * 40
PROFILLER = ('cocuk', 'yetiskin', 'yasli', 'uzman')
ORTA = [(100 + (i % 3) * 60, 80 + (i // 3) * 24, 50, 14, 90, w) for i, w in
        enumerate(('Son', 'kullanma', 'tarihi', '12.2027', 'Parti', 'A12'))]
KENAR = {'left': [(0, 80, 40, 14, 90, 'yarım'), (1, 104, 40, 14, 90, 'kesik')],
         'right': [(280, 80, 40, 14, 90, 'yarım'), (279, 104, 41, 14, 90, 'kesik')],
         'up': [(120, 0, 60, 12, 40, 'yarım')], 'down': [(120, 228, 60, 12, 40, 'yarım')]}
KARELER = {**{yon: ORTA + ek for yon, ek in KENAR.items()}, 'farther': ORTA + KENAR['left'] + KENAR['right'],
           'closer': [(l, t, w, 2, c, m) for l, t, w, _h, c, m in ORTA], 'ok': ORTA}
METIN = 'Son kullanma tarihi 12.2027 Parti A12'


def jpeg(resim):
    t = io.BytesIO()
    resim.convert('RGB').save(t, 'JPEG', quality=90)
    return t.getvalue()


def istek(uygulama, govde, yol='/v1/read', kelimeler=(), metin=METIN, soru='', profil='yetiskin', sesli='1'):
    """(durum, başlıklar, gövde). Sahte ses, söylenen sözün kendisidir: gövdeyi karşılaştırmak sözü karşılaştırmaktır."""
    def kos(cmd, **_):
        if cmd[0] == 'tesseract':
            Path(cmd[2] + '.txt').write_text(metin, encoding='utf-8')
            if 'tsv' in cmd:
                Path(cmd[2] + '.tsv').write_text(ft.tsv(list(kelimeler)), encoding='utf-8')
        elif cmd[0] == 'espeak-ng':
            soz.append(Path(cmd[cmd.index('-f') + 1]).read_text(encoding='utf-8'))
            ft.write_silence_wav(cmd[cmd.index('-w') + 1])
        elif cmd[0] == 'ffmpeg':
            Path(cmd[-1]).write_bytes(soz[-1].encode())
    soz, gelen = [], {}
    env = {'PATH_INFO': yol, 'REQUEST_METHOD': 'POST', 'HTTP_AUTHORIZATION': f'Bearer {BELIRTEC}', 'HTTP_X_REQUEST_ID': 'a' * 32,
           'CONTENT_TYPE': 'image/jpeg', 'CONTENT_LENGTH': str(len(govde)), 'wsgi.input': io.BytesIO(govde), 'HTTP_X_PROFILE': profil,
           'HTTP_X_GUIDANCE_AUDIO': sesli, 'HTTP_X_CLOUD_CONSENT': '1'}
    if soru:
        env['HTTP_X_QUESTION'] = soru
    with mock.patch('app.subprocess.run', side_effect=kos):
        cevap = b''.join(uygulama(env, lambda durum, basliklar: gelen.update(durum=durum, basliklar=dict(basliklar))))
    return gelen['durum'], gelen['basliklar'], cevap


def suresiz(durum, basliklar, govde):
    """Ölçülen süreler her istekte değişir; değeri değil, varlığı karşılaştırılır."""
    b = {k: re.sub(r'\d+(?:\.\d+)?', '#', v) if re.search(r'timing|-ms$', k, re.I) else v for k, v in basliklar.items()}
    if govde[:1] == b'{':
        veri = json.loads(govde)
        for k in [k for k in veri if 'timing' in k or k.endswith('_ms')]:
            veri[k] = '#'
        govde = json.dumps(veri, ensure_ascii=False).encode()
        b.pop('Content-Length', None)
    return durum, b, govde


class IkiKosul(unittest.TestCase):
    def ikisi(self, govde, model=None, **kw):
        """Aynı istek iki koşulda, her seferinde yeni sunucuyla: (B1, B0, susan cümle sayısı)."""
        cevap = []
        for kapali in (False, True):
            sahne = scene.SceneDescriber(enabled=model is not None, post=model) if model else scene.SceneDescriber(enabled=False)
            uygulama = app.App(BELIRTEC, app.Engine(enable_cache=False, scene_describer=sahne))
            koc = d.Koc(app, scene)
            if kapali:
                koc.kapat()
            try:
                cevap.append(suresiz(*istek(uygulama, govde, **kw)))
            finally:
                koc.ac()
        return (*cevap, koc.susan)

    def test_yalniz_koc_cumlesi_susar(self):
        kare = ft.text_jpeg()
        for yon, kelimeler in KARELER.items():
            for profil in PROFILLER:
                with self.subTest(yon=yon, profil=profil):
                    acik, kapali, susan = self.ikisi(kare, kelimeler=kelimeler, profil=profil)
                    self.assertEqual(acik[1]['X-Aim'], yon)          # başlık iki koşulda da kalır: kayıt için
                    cumle = app._FRAMING_HINTS[profil].get(yon, '')
                    ek = (' ' + app.tr_speech.normalize(cumle)).encode() if cumle else b''
                    self.assertTrue(acik[2].endswith(ek))
                    self.assertEqual(kapali[2], acik[2][:len(acik[2]) - len(ek)])
                    self.assertIn('bin yirmi yedi', kapali[2].decode())
                    for c in (acik, kapali):
                        c[1].pop('Content-Length', None)
                    self.assertEqual(kapali[:2], acik[:2])
                    self.assertEqual(susan, 1 if cumle else 0)

    def test_sorularda_ve_oteki_yollarda_bayt_bayt_ayni(self):
        kare = ft.text_jpeg()
        for yol, soru in (('/v1/read', 'Son kullanma tarihi ne?'), ('/v1/ask', 'Son kullanma tarihi ne?'),
                          ('/v1/ask', 'Fiyatı ne kadar?'), ('/v1/ask', 'Ne renk?'), ('/v1/light', ''), ('/v1/color', '')):
            for kelimeler in (KARELER['right'], KARELER['ok']):
                with self.subTest(yol=yol, soru=soru):
                    acik, kapali, _ = self.ikisi(kare, yol=yol, soru=soru, kelimeler=kelimeler)
                    self.assertEqual(kapali, acik)

    def test_genel_ipuclari_iki_kosulda_da_ayni(self):
        kareler = {'dark': Image.new('L', (640, 480), 4), 'overexposed': Image.new('L', (640, 480), 255),
                   'blurry': Image.linear_gradient('L').resize((640, 480)).point(lambda v: 100 + v // 6)}
        gorulen = set()
        for resim in kareler.values():
            for sesli in ('0', '1'):
                acik, kapali, susan = self.ikisi(jpeg(resim), metin='', sesli=sesli)
                self.assertEqual(kapali, acik)
                self.assertEqual(susan, 0)
                if sesli == '0':
                    gorulen.add(json.loads(kapali[2])['hint'])
        self.assertLessEqual({app.GUIDANCE_HINTS['dark'], app.GUIDANCE_HINTS['blurry']}, gorulen)

    @unittest.skipUnless(ft.FONT, 'DejaVu/Liberation yazı tipi yok')
    def test_yaklas_yerine_genel_ipucu(self):
        kare = jpeg(ft.label_gray(14))
        acik, kapali, susan = self.ikisi(kare, metin='', sesli='0')
        self.assertIn('yaklaştır', json.loads(acik[2])['hint'])
        self.assertIn(json.loads(kapali[2])['hint'], app.GUIDANCE_HINTS.values())
        self.assertEqual(susan, 1)
        a, k = json.loads(acik[2]), json.loads(kapali[2])
        a.pop('hint'), k.pop('hint')
        self.assertEqual(k, a)

    def test_modelin_yon_onerisi_de_susar_isik_onerisi_kalir(self):
        for oneri, susar in (('closer', True), ('farther', True), ('center_object', True), ('more_light', False),
                             ('hold_steady', False), ('remove_glare', False)):
            with self.subTest(oneri=oneri):
                sahne = {'hazards': [], 'visible_text': '', 'critical_values': [], 'confidence': 'low', 'retake_advice': oneri,
                         'speech': 'Masada bir kutu var.'}
                model = ollama_fakes.FakeOllama(ollama_fakes.ollama_reply(sahne))
                acik, kapali, _ = self.ikisi(ft.text_jpeg(), model=model, yol='/v1/describe', metin='')
                a, k = json.loads(acik[2]), json.loads(kapali[2])
                cumle = scene.RETAKE_HINTS[oneri]['yetiskin']
                self.assertIn(cumle, a['speech'])
                if susar:
                    a = {alan: v.replace(f' {cumle}', '') if isinstance(v, str) else v for alan, v in a.items()}
                self.assertEqual(k, a)

    def test_ac_ozgun_islevleri_geri_koyar(self):
        once = (app.analyze_framing_hint, app.no_text_hint, scene.retake_hint)
        koc = d.Koc(app, scene)
        koc.kapat()
        self.assertNotEqual((app.analyze_framing_hint, app.no_text_hint, scene.retake_hint), once)
        koc.ac()
        self.assertEqual((app.analyze_framing_hint, app.no_text_hint, scene.retake_hint), once)


class Baslatici(unittest.TestCase):
    def kos(self, *arg):
        """Gerçek run_server.make ile, gerçek kapıda; serve_forever yerine tek bakış."""
        gorulen = {}

        def sunucu_ana(argv):
            srv = run_server.make(lambda env, basla: [], int(argv[argv.index('--port') + 1]))
            gorulen['koc_sesi'] = app.analyze_framing_hint({'aim': 'right'})
            srv.server_close()
            return 0
        with tempfile.TemporaryDirectory() as t, mock.patch.object(run_server, 'main', sunucu_ana):
            kayit, cikti = Path(t) / 'deney-d/sunucu.jsonl', io.StringIO()
            with contextlib.redirect_stdout(cikti):
                self.assertEqual(d.main([*arg, '--port', '0'], kayit=kayit), 0)
            return gorulen['koc_sesi'], cikti.getvalue(), [json.loads(s) for s in kayit.read_text(encoding='utf-8').splitlines()]

    def test_kosulu_acilista_ve_kayitta_soyler(self):
        asil = run_server.make
        for koc, kosul, sozcuk in (('kapali', 'B0', 'KAPALI'), ('acik', 'B1', 'AÇIK')):
            ses, cikti, kayit = self.kos('--koc', koc)
            self.assertEqual(bool(ses), koc == 'acik')
            self.assertIn(f'KOŞUL {kosul} · KADRAJ KOÇU {sozcuk}', cikti)
            self.assertEqual([(s['olay'], s['kosul'], s['koc']) for s in kayit], [('acildi', kosul, koc), ('kapandi', kosul, koc)])
            self.assertRegex(kayit[0]['kod_ozeti'], r'^[0-9a-f]{64}$')
            self.assertLessEqual(set(kayit[0]) | set(kayit[1]),
                                 {'zaman', 'olay', 'kosul', 'koc', 'port', 'surum', 'kod_ozeti', 'susan_koc_cumlesi'})
            self.assertTrue(app.analyze_framing_hint({'aim': 'right'}))       # kapanınca her şey eski hâlinde
            self.assertIs(run_server.make, asil)

    def test_kosul_verilmeden_acilmaz(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            d.main([])


if __name__ == '__main__':
    unittest.main()
