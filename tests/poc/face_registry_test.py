"""Masa köprüsünün yüz tanıması (scripts/hardware/face_registry.py).

Yüzler gerçek fotoğraf yerine 128 sayılık sentetik şablonlarla temsil edilir (depoda kimsenin yüzü yok). Gerçek
modeller (.tools/face-models) varsa yüklenip yüzsüz bir karede denenir.
"""
import datetime
import importlib.util
import io
import json
import shutil
import stat
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('face_registry', ROOT / 'scripts/hardware/face_registry.py')
fr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fr)
_bt = importlib.util.spec_from_file_location('usb_read_bridge_test', ROOT / 'tests/poc/usb_read_bridge_test.py')
bt = importlib.util.module_from_spec(_bt)   # FakeDevice and the bridge module (ub)
_bt.loader.exec_module(bt)
ub = bt.ub

try:
    import numpy as np
except ImportError:
    np = None


def _have_cv2():
    try:
        import cv2  # noqa: F401
    except ImportError:
        return False
    return all((fr.MODEL_DIR / name).exists() for name in fr.MODEL_SHA256)


@unittest.skipIf(np is None, 'numpy yok')
class _Faces(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(23)
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.store = self.tmp / 'rehber-yuz/kayitli.json'

    def person(self):
        return fr.unit(self.rng.normal(size=128))

    def samples(self, base, n=5, noise=0.08):
        return [fr.unit(base + noise * self.rng.normal(size=128)) for _ in range(n)]

    def at_cosine(self, base, c):
        """A unit vector with exactly cosine c to base."""
        other = self.rng.normal(size=128)
        other = fr.unit(other - np.dot(other, base) * base)
        return fr.unit(c * base + (1 - c * c) ** 0.5 * other)


class RegistryTest(_Faces):
    def test_no_consent_no_record(self):
        reg = fr.FaceRegistry(self.store)
        for consent in (False, None, 'evet', 1):
            with self.assertRaises(ValueError):
                reg.enroll('Ayşe', self.samples(self.person()), consent=consent)
        self.assertFalse(self.store.exists())

    def test_names_are_checked(self):
        reg = fr.FaceRegistry(self.store)
        for bad in ('', '   ', '123', 'a' * 41, '<script>', 'Ali/Veli'):
            with self.assertRaises(ValueError):
                reg.enroll(bad, self.samples(self.person()), consent=True)
        self.assertEqual(reg.enroll('  Ayşe   Nur ', self.samples(self.person()), consent=True), 'Ayşe Nur')

    def test_samples_must_be_one_person(self):
        reg = fr.FaceRegistry(self.store)
        with self.assertRaises(ValueError):
            reg.enroll('Ayşe', self.samples(self.person(), n=2), consent=True)
        mixed = self.samples(self.person(), n=3) + self.samples(self.person(), n=2)
        with self.assertRaises(ValueError):
            reg.enroll('Ayşe', mixed, consent=True)

    def test_file_is_private_has_no_images_and_survives_restart(self):
        a = self.person()
        fr.FaceRegistry(self.store).enroll('Ayşe', self.samples(a), consent=True,
                                           now=datetime.datetime(2026, 12, 8, 17, 0))
        self.assertEqual(stat.S_IMODE(self.store.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.store.parent.stat().st_mode), 0o700)
        data = json.loads(self.store.read_text(encoding='utf-8'))
        rec = data['people']['Ayşe']
        self.assertEqual(set(rec), {'template', 'samples', 'consent'})   # no photo, no frame
        self.assertEqual(len(rec['template']), 128)
        self.assertEqual(rec['consent'], {'explicit': True, 'recorded_at': '2026-12-08T17:00:00', 'source': 'masa sayfası'})
        name, score, sure = fr.FaceRegistry(self.store).identify(self.samples(a, n=1)[0])
        self.assertEqual((name, sure), ('Ayşe', True))

    def test_same_face_under_another_name_is_refused(self):
        reg = fr.FaceRegistry(self.store)
        a = self.person()
        reg.enroll('Ayşe', self.samples(a), consent=True)
        with self.assertRaises(ValueError):
            reg.enroll('Fatma', self.samples(a), consent=True)
        reg.enroll('Ayşe', self.samples(a), consent=True)   # re-enrolling the same name replaces it
        self.assertEqual([p['name'] for p in reg.names()], ['Ayşe'])

    def test_delete_and_clear(self):
        reg = fr.FaceRegistry(self.store)
        reg.enroll('Ayşe', self.samples(self.person()), consent=True)
        reg.enroll('Mehmet', self.samples(self.person()), consent=True)
        self.assertTrue(reg.delete('Ayşe'))
        self.assertFalse(reg.delete('Ayşe'))
        self.assertEqual([p['name'] for p in fr.FaceRegistry(self.store).names()], ['Mehmet'])
        reg.clear()
        self.assertEqual(fr.FaceRegistry(self.store).names(), [])

    def test_strangers_and_borderline_faces(self):
        reg = fr.FaceRegistry(self.store)
        a = self.person()
        reg.enroll('Ayşe', self.samples(a, noise=0.0), consent=True)
        self.assertEqual(reg.identify(self.person())[0], None)                       # stranger: no name
        self.assertEqual(reg.identify(self.at_cosine(a, 0.30))[0], None)             # below 0.363
        name, _, sure = reg.identify(self.at_cosine(a, 0.40))                         # 0.363..0.45
        self.assertEqual((name, sure), ('Ayşe', False))
        self.assertEqual(reg.identify(self.at_cosine(a, 0.60))[0::2], ('Ayşe', True))            # clear match

    def test_two_similar_people_make_it_unsure(self):
        reg = fr.FaceRegistry(self.store)
        a = self.person()
        b = self.at_cosine(a, 0.40)   # enrollable: below the "already enrolled" limit
        reg.enroll('Ayşe', [a, a, a], consent=True)
        reg.enroll('Fatma', [b, b, b], consent=True)
        between = fr.unit(a + b)      # equally like both
        name, score, sure = reg.identify(between)
        self.assertIn(name, ('Ayşe', 'Fatma'))
        self.assertGreater(score, fr.SURE)
        self.assertFalse(sure)


class DescribeTest(unittest.TestCase):
    def item(self, name=None, sure=True, small=False, position='önünüzde'):
        return {'name': name, 'sure': sure, 'small': small, 'position': position}

    def test_sentences(self):
        self.assertEqual(fr.describe([]), 'Karşınızda bir yüz görmüyorum.')
        self.assertEqual(fr.describe([self.item('Ayşe')]), 'Önünüzde Ayşe var.')
        self.assertEqual(fr.describe([self.item('Ayşe', sure=False)]), 'Önünüzde Ayşe olabilir, emin değilim.')
        self.assertEqual(fr.describe([self.item()]), 'Önünüzde tanımadığım biri var.')
        self.assertEqual(fr.describe([self.item('Ayşe', position='solda')]), 'Solda Ayşe var.')
        self.assertEqual(fr.describe([self.item(small=True, position='sağda')]),
                         'Sağda uzakta biri var; tanımak için daha yakından bakın.')
        self.assertEqual(fr.describe([self.item('Ayşe', position='solda'), self.item(position='sağda')]),
                         'İki kişi var: solda Ayşe, sağda tanımadığım biri.')
        self.assertEqual(fr.describe([self.item('Ayşe', sure=False, position='solda'), self.item('Mehmet')]),
                         'İki kişi var: solda Ayşe olabilir, önünüzde Mehmet, emin değilim.')
        crowd = [self.item(position='solda')] * 6
        self.assertTrue(fr.describe(crowd).startswith('Altı kişi var: '))
        self.assertTrue(fr.describe(crowd).endswith(' ve 2 kişi daha.'))

    def test_position(self):
        self.assertEqual(fr.position((0, 0, 100, 100), 640), 'solda')
        self.assertEqual(fr.position((270, 0, 100, 100), 640), 'önünüzde')
        self.assertEqual(fr.position((540, 0, 100, 100), 640), 'sağda')


class FakeEngine:
    def __init__(self, frames):
        self.frames = list(frames)   # one list of faces per call; ValueError instances are raised

    def faces(self, jpeg):
        item = self.frames.pop(0) if self.frames else []
        if isinstance(item, Exception):
            raise item
        return item


class ReaderAndEnrollTest(_Faces):
    def face(self, feature, x=270):
        return {'box': (x, 100, 100, 100), 'score': 0.95, 'feature': feature, 'width': 640}

    def test_reader_names_enrolled_people_only(self):
        reg = fr.FaceRegistry(self.store)
        a = self.person()
        reg.enroll('Ayşe', self.samples(a), consent=True)
        reader = fr.FaceReader(FakeEngine([[self.face(self.samples(a, n=1)[0], x=20), self.face(self.person(), x=520),
                                            self.face(None, x=300)]]), reg)
        out = reader(b'jpeg')
        self.assertTrue(out['ok'])
        self.assertEqual(out['answer'], 'Üç kişi var: solda Ayşe, sağda tanımadığım biri, önünüzde uzakta biri.')
        self.assertEqual([f['name'] for f in out['faces']], ['Ayşe', None, None])
        self.assertNotIn('feature', json.dumps(out, default=str))   # nothing biometric leaves the reader

    def test_reader_without_faces_or_with_a_bad_frame(self):
        reg = fr.FaceRegistry(self.store)
        out = fr.FaceReader(FakeEngine([[]]), reg)(b'jpeg')
        self.assertEqual((out['ok'], out['answer'], out['diagnosis']),
                         (False, 'Karşınızda bir yüz görmüyorum.', 'no_face'))
        out = fr.FaceReader(FakeEngine([ValueError('bozuk')]), reg)(b'x')
        self.assertEqual(out['diagnosis'], 'bad_jpeg')

    def test_collect_needs_one_close_face_per_frame(self):
        a = self.person()
        good = [[self.face(f)] for f in self.samples(a)]
        frames = [[], [self.face(a), self.face(a, x=500)], [self.face(None)]] + good
        features = fr.collect_samples(lambda: b'jpeg', FakeEngine(frames), n=5, timeout=5)
        self.assertEqual(len(features), 5)

    def test_collect_says_why_it_failed(self):
        t = [0.0]

        def clock():
            t[0] += 0.5
            return t[0]

        a = self.person()
        crowded = [[self.face(a), self.face(a, x=500)]] * 20
        with self.assertRaisesRegex(ValueError, 'birden çok yüz'):
            fr.collect_samples(lambda: b'jpeg', FakeEngine(crowded), n=5, timeout=5, clock=clock)
        t[0] = 0.0
        with self.assertRaisesRegex(ValueError, 'çok küçük'):
            fr.collect_samples(lambda: b'jpeg', FakeEngine([[self.face(None)]] * 20), n=5, timeout=5, clock=clock)


class BridgeFacesTest(_Faces):
    """The bridge with face recognition: a fake device on the cable, a fake detector, a real registry on disk."""

    def bridge(self, frames, faces_on=True, save_dir=None):
        self.registry = fr.FaceRegistry(self.store)
        self.engine = FakeEngine(frames)
        dev = bt.FakeDevice('ok')
        b = ub.Bridge(dev, lambda jpeg: {'ok': True, 'answer': 'yazı'}, log=lambda *a: None, save_dir=save_dir,
                      faces=fr.FaceReader(self.engine, self.registry) if faces_on else None)
        threading.Thread(target=b.pump, daemon=True).start()
        self.addCleanup(b.stop.set)
        srv = ub.serve_http(b, 0)
        self.addCleanup(srv.server_close)   # cleanups run last-in first-out: shutdown, then close
        self.addCleanup(srv.shutdown)
        self.base, self.token = f'http://127.0.0.1:{srv.server_address[1]}', srv.token
        with b.cond:
            self.assertTrue(b.cond.wait_for(lambda: b.live_n > 0, timeout=2))
        return b, dev

    def post(self, path, obj=None, token=True, headers=None, raw=None):
        h = {'Content-Type': 'application/json', **({'X-Bridge-Token': self.token} if token else {}), **(headers or {})}
        data = raw if raw is not None else json.dumps(obj or {}).encode()
        req = urllib.request.Request(self.base + path, data=data, method='POST', headers=h)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read()
            return e.code, (json.loads(body) if body.startswith(b'{') else None)

    def test_who_goes_to_the_device_and_is_never_saved(self):
        a = self.person()
        save = self.tmp / 'saved'
        b, dev = self.bridge([[{'box': (270, 100, 100, 100), 'score': 0.9, 'feature': self.samples(a, n=1)[0],
                                'width': 640}]], save_dir=save)
        self.registry.enroll('Ayşe', self.samples(a), consent=True)
        status, r = self.post('/who')
        self.assertEqual(status, 200)
        self.assertEqual((r['reader'], r['answer'], r['acked']), ('faces', 'Önünüzde Ayşe var.', True))
        self.assertEqual(dev.texts[r['id']], 'Önünüzde Ayşe var.')   # spoken on the wrist like a read
        self.assertEqual(list(save.iterdir()), [])                    # --save writes no face frames
        b.request_read()                                              # a text read is still saved
        self.assertEqual(len(list(save.glob('*.jpg'))), 1)

    def test_other_sites_cannot_enroll_delete_or_read_the_camera(self):
        a = self.person()
        frames = [[{'box': (270, 100, 120, 120), 'score': 0.9, 'feature': f, 'width': 640}] for f in self.samples(a)]
        b, dev = self.bridge(list(frames))
        # a cross-site form or fetch: no token, text/plain body (no CORS preflight)
        status, _ = self.post('/faces/enroll', token=False, raw=b'{"name": "Ayse", "consent": true}',
                              headers={'Content-Type': 'text/plain', 'Origin': 'https://evil.example'})
        self.assertEqual(status, 403)
        self.assertEqual(self.post('/faces/enroll', {'name': 'Ayşe', 'consent': True}, token=False)[0], 403)
        self.assertEqual(self.post('/faces/clear', token=False)[0], 403)
        self.assertEqual(self.post('/who', token=False)[0], 403)
        self.assertEqual(self.post('/read', token=False)[0], 403)
        # even with the token, another site's Origin is refused
        self.assertEqual(self.post('/faces/clear', headers={'Origin': 'https://evil.example'})[0], 403)
        self.assertEqual(len(self.engine.frames), 5)   # the camera was never looked at
        self.assertFalse(self.store.exists())
        # DNS rebinding: a foreign Host reaches neither the camera nor the page with the token
        for path in ('/snap', '/', '/faces', '/status'):
            req = urllib.request.Request(self.base + path, headers={'Host': 'evil.example:8090'})
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(req, timeout=5)
            self.assertEqual(cm.exception.code, 403)
        # the bridge's own page carries the token, and the same-origin request is accepted
        with urllib.request.urlopen(self.base + '/', timeout=5) as r:
            self.assertIn(self.token, r.read().decode())
        self.assertEqual(self.post('/faces/clear', headers={'Origin': self.base})[0], 200)

    def test_face_endpoints_do_not_exist_when_off(self):
        self.bridge([], faces_on=False)
        for path in ('/who', '/faces/enroll', '/faces/clear'):
            self.assertEqual(self.post(path, {'name': 'Ayşe', 'consent': True})[0], 404)
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(self.base + '/faces', timeout=5)

    def test_enrollment_needs_consent_before_any_frame_is_looked_at(self):
        a = self.person()
        frames = [[{'box': (270, 100, 120, 120), 'score': 0.9, 'feature': f, 'width': 640}] for f in self.samples(a)]
        b, dev = self.bridge(list(frames))
        status, r = self.post('/faces/enroll', {'name': 'Ayşe'})
        self.assertEqual((status, r['ok']), (400, False))
        self.assertIn('rıza', r['error'])
        self.assertEqual(len(self.engine.frames), 5)   # no frame was examined
        self.assertFalse(self.store.exists())

        def feed():   # the board keeps sending previews while the page enrolls
            for _ in range(60):
                dev.live(bt.JPEG)
                time.sleep(0.03)
        threading.Thread(target=feed, daemon=True).start()
        status, r = self.post('/faces/enroll', {'name': 'Ayşe', 'consent': True})
        self.assertEqual((status, r['ok'], r['name']), (200, True, 'Ayşe'))
        with urllib.request.urlopen(self.base + '/faces', timeout=5) as resp:
            self.assertEqual([p['name'] for p in json.loads(resp.read())['people']], ['Ayşe'])
        self.assertEqual(self.post('/faces/delete', {'name': 'Ayşe'})[1]['people'], [])


class EngineTest(unittest.TestCase):
    def test_missing_or_altered_model_is_refused(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        with self.assertRaisesRegex(RuntimeError, 'indirin'):
            fr.FaceEngine(tmp)
        for name in fr.MODEL_SHA256:
            (tmp / name).write_bytes(b'not the model')
        with self.assertRaisesRegex(RuntimeError, 'SHA-256'):
            fr.FaceEngine(tmp)

    @unittest.skipUnless(_have_cv2(), 'OpenCV ya da .tools/face-models yok')
    def test_real_models_find_no_face_on_a_blank_page(self):
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (640, 480), (200, 200, 200)).save(buf, 'JPEG')
        engine = fr.FaceEngine()
        self.assertEqual(engine.faces(buf.getvalue()), [])
        with self.assertRaises(ValueError):
            engine.faces(b'not a jpeg')


if __name__ == '__main__':
    unittest.main()
