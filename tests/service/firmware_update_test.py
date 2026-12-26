#!/usr/bin/env python3
"""Kablosuz güncelleme (§4.19): paketi yapan araç, paketi veren sunucu, "saati güncelle" cümlesi. Saat tarafı
tests/poc/firmware_update_test.cpp'de. İmzalar gerçek openssl anahtarıyla, geçici klasörde."""
import hashlib
import io
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services' / 'ocr'), str(ROOT / 'tests' / 'service'), str(ROOT / 'scripts' / 'firmware')]

import agent as agent_module  # noqa: E402
import firmware_release  # noqa: E402
import firmware_update  # noqa: E402
from agent_test import make_agent, make_ctx  # noqa: E402

IMAGE = b'\xe9' + bytes(range(256)) * 40
RID = 'ab' * 16


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        self.key = self.dir / 'anahtar.pem'
        firmware_release.make_key(self.key)
        self.out = self.dir / 'yazilim'
        self.out.mkdir()

    def package(self, build=7, image=IMAGE):
        data = firmware_release.pack(image, build, self.key)
        (self.out / firmware_update.FILE).write_bytes(data)
        return data


class ReleaseTest(Case):
    def test_the_key_is_private_and_never_replaced(self):
        self.assertEqual(self.key.stat().st_mode & 0o777, 0o600)
        before = self.key.read_bytes()
        with self.assertRaises(SystemExit):
            firmware_release.make_key(self.key)
        self.assertEqual(self.key.read_bytes(), before)

    def test_the_package_is_what_the_watch_reads(self):
        data = self.package()
        self.assertEqual(data[:6], b'RHFW\x01\x01')
        self.assertEqual(struct.unpack('<II', data[8:16]), (7, len(IMAGE)))
        self.assertEqual(data[16:48], hashlib.sha256(IMAGE).digest())
        self.assertEqual(data[128:], IMAGE)
        self.assertEqual(data[56 + data[48]:128], bytes(72 - data[48]))

    def test_openssl_accepts_the_signature_and_not_another_build(self):
        data = self.package()
        public, sig, msg = self.dir / 'pub.pem', self.dir / 'sig', self.dir / 'msg'
        subprocess.run(['openssl', 'ec', '-in', self.key, '-pubout', '-out', public], check=True, capture_output=True)
        sig.write_bytes(data[56:56 + data[48]])

        def good(head):
            msg.write_bytes(head)
            return subprocess.run(['openssl', 'dgst', '-sha256', '-verify', public, '-signature', sig, msg],
                                  capture_output=True).returncode == 0
        self.assertTrue(good(data[:48]))
        self.assertFalse(good(data[:8] + struct.pack('<I', 8) + data[12:48]))

    def test_the_public_key_goes_into_the_program_as_one_word(self):
        point = firmware_release.public_point(self.key)
        self.assertRegex(point, r'^04[0-9a-f]{128}$')

    def test_the_watch_builds_the_same_key_from_it(self):
        source = (ROOT / 'firmware/esp32/RehberPoc/PocUpdate.cpp').read_text(encoding='utf-8')
        head = source.split('uint8_t der[91] = {', 1)[1].split('}', 1)[0]
        der = subprocess.run(['openssl', 'ec', '-in', self.key, '-pubout', '-outform', 'DER'], check=True, capture_output=True).stdout
        self.assertEqual(bytes(int(b, 16) for b in head.replace('\n', ' ').split(',')), der[:26])
        self.assertEqual(bytes.fromhex(firmware_release.public_point(self.key)), der[26:])

    def test_the_slots_are_as_big_as_the_tool_and_the_server_think(self):
        rows = [[c.strip() for c in line.split(',')] for line in
                (ROOT / 'firmware/esp32/RehberPoc/partitions_8mb.csv').read_text().splitlines() if line[:1] not in ('#', '')]
        table = {r[0]: (int(r[3], 16), int(r[4], 16)) for r in rows}
        self.assertEqual({table['app0'][1], table['app1'][1]}, {firmware_release.SLOT})
        self.assertEqual(firmware_update.MAX_BYTES, firmware_release.SLOT + firmware_update.HEADER)
        end = 0x9000
        for start, size in sorted(table.values()):
            self.assertGreaterEqual(start, end)
            end = start + size
        self.assertLessEqual(end, 8 << 20)

    def test_not_a_program_or_too_big_is_refused(self):
        for image in (b'', b'PK' + IMAGE, b'\xe9' * (firmware_release.SLOT + 1)):
            with self.assertRaises(SystemExit):
                firmware_release.pack(image, 7, self.key)
        with self.assertRaises(SystemExit):
            firmware_release.pack(IMAGE, 0, self.key)


class ServerTest(Case):
    def setUp(self):
        super().setUp()
        self.plain = []

        class App:
            agent = make_agent()

            def _authorize(self, header):
                return 'k' if header == b'Bearer good' else None

            def _dispatch(app, env, start_response):
                self.plain.append(env['PATH_INFO'])
                start_response('200 OK', [])
                return [b'']
        self.app = firmware_update.install(App(), str(self.out))

    def post(self, path='/v1/firmware', token='good', method='POST', **headers):
        env = {'PATH_INFO': path, 'REQUEST_METHOD': method, 'HTTP_AUTHORIZATION': f'Bearer {token}',
               'HTTP_X_REQUEST_ID': RID, 'HTTP_X_FIRMWARE': '1 5', 'wsgi.input': io.BytesIO(), **headers}
        seen = {}
        body = b''.join(self.app._dispatch(env, lambda s, h: seen.update(status=int(s[:3]), headers=dict(h))))
        return seen['status'], seen['headers'], body

    def test_a_newer_package_is_handed_out_whole(self):
        data = self.package()
        status, headers, body = self.post()
        self.assertEqual((status, body), (200, data))
        self.assertEqual(headers['Content-Length'], str(len(data)))
        self.assertEqual(headers['X-Request-Id'], RID)

    def test_nothing_newer_is_an_empty_answer(self):
        self.assertEqual(self.post()[0], 204)
        self.package(build=5)
        self.assertEqual(self.post()[0], 204)
        self.package(build=9)
        self.assertEqual(self.post(HTTP_X_FIRMWARE='2 5')[0], 204)      # another board

    def test_only_with_the_token_and_a_whole_request(self):
        self.package()
        self.assertEqual(self.post(token='bad')[0], 401)
        self.assertEqual(self.post(method='GET')[0], 404)
        self.assertEqual(self.post(HTTP_X_REQUEST_ID='x')[0], 400)
        for value in ('', '1', '1 x', '1 5 6', '1 -1', '1 99999999999'):
            self.assertEqual(self.post(HTTP_X_FIRMWARE=value)[0], 400, value)

    def test_every_other_path_goes_on_as_before(self):
        self.post('/v1/ping')
        self.assertEqual(self.plain, ['/v1/ping'])

    def test_a_broken_file_is_no_package(self):
        data = self.package()
        for bad in (data[:100], b'X' + data[1:], data[:-1], b''):
            (self.out / firmware_update.FILE).write_bytes(bad)
            self.assertIsNone(self.app.agent.firmware.build())
            self.assertEqual(self.post()[0], 204)

    def test_off_without_a_folder(self):
        class App:
            agent = make_agent()
        app = App()
        self.assertIs(firmware_update.install(app, ''), app)
        self.assertNotIn('_dispatch', vars(app))
        self.assertIsNone(app.agent.firmware)


class SentenceTest(Case):
    STATE = {'usb': True, 'fw': 'poc-0.6m.5', 'rem': 0}

    def ask(self, text, folder=True, **state):
        agent = make_agent()
        agent.firmware = firmware_update.Store(str(self.out)) if folder else None
        reply = agent.respond(text, make_ctx(state={**self.STATE, **state}))
        return reply.speech, reply.actions

    def test_update_in_the_station(self):
        self.package()
        for text in ('Saati güncelle.', 'Yazılımı güncelle', 'saatin yazılımını günceller misin', 'Bilekliği güncelle',
                     'Güncellemeyi kur', 'Kendini güncelle.', 'güncelleme yap'):
            speech, actions = self.ask(text)
            self.assertEqual(actions, [('update', None)], text)
            self.assertIn('yeniden başla', speech)

    def test_asked_only(self):
        self.package()
        for text in ('Güncelleme var mı?', 'Yeni yazılım var mı', 'Yazılımın güncel mi?'):
            speech, actions = self.ask(text)
            self.assertEqual(actions, [], text)
            self.assertIn('Yeni yazılım var', speech)
        self.package(build=5)
        self.assertIn('güncel', self.ask('Güncelleme var mı?')[0])

    def test_when_it_cannot_be_done_it_says_why(self):
        self.package()
        for state, word in (({'usb': False}, 'istasyon'), ({'rem': 1}, 'hatırlat'), ({'fw': 'poc-0.6m'}, 'kablo'),
                            ({'fw': 'poc-0.6v'}, 'kablo')):
            speech, actions = self.ask('Saati güncelle', **state)
            self.assertEqual(actions, [], state)
            self.assertIn(word, speech.casefold())
        speech, actions = self.ask('Saati güncelle', folder=False)
        self.assertEqual(actions, [])
        self.package(build=5)
        self.assertEqual(self.ask('Saati güncelle')[1], [])

    def test_without_a_package_it_does_not_say_up_to_date(self):
        """No folder, an empty folder or a broken file: the server cannot know, and "güncel" would be a false assurance."""
        for folder in (False, True):
            for text in ('Güncelleme var mı?', 'Yazılımın güncel mi?', 'Saati güncelle'):
                speech, actions = self.ask(text, folder=folder)
                self.assertEqual(actions, [])
                self.assertIn('bilemiyorum', speech, text)
                self.assertNotIn('yazılımı güncel.', speech)

    def test_the_status_answer_tells_of_a_new_program(self):
        """EN 303 645, 5.3-11: the wearer hears that there is an update without having to ask for one."""
        self.package()
        self.assertIn('Yeni yazılım var', self.ask('Durum ne?', wifi=-50)[0])
        self.assertNotIn('Yeni yazılım', self.ask('Durum ne?', wifi=-50, fw='poc-0.6m')[0])
        self.assertNotIn('Yeni yazılım', self.ask('Durum ne?', folder=False, wifi=-50)[0])
        self.package(build=5)
        self.assertNotIn('Yeni yazılım', self.ask('Durum ne?', wifi=-50)[0])

    VERSION = ('Sürümün ne?', 'Yazılım sürümün ne?', 'Hangi sürümsün?', 'Hangi modelsin?', 'Modelin ne?', 'Saatin modeli ne?',
               'Bilekliğin yazılım sürümü kaç?', 'Rehber, sen hangi modelsin?', 'Versiyonun kaç?', 'Hangi yazılım sürümü yüklü?',
               'Model adın ne?', 'Yazılımın kaçıncı sürüm?')

    def test_the_model_and_the_version_are_said(self):
        """EN 303 645, 5.3-16. Until 26 Dec 2026 "Yazılım sürümün ne?" turned the camera on to read."""
        for text in self.VERSION:
            speech, actions = self.ask(text, folder=False)
            self.assertEqual((speech, actions), ('Modelim Rehber v13, modüllü saat. Yazılım sürümü 0.6, yapı 5.', []), text)
        for tag, words in (('poc-0.6', 'Rehber v82, GPS'), ('poc-0.6v', 'Rehber v85, mikrofonlu prototip'),
                           ('poc-0.6a', 'Rehber v14, anakartlı saat'), ('poc-0.6m', 'Rehber v13, modüllü saat')):
            speech = self.ask('Sürümün ne?', fw=tag)[0]
            self.assertIn(words, speech)
            self.assertTrue(speech.endswith('Yazılım sürümü 0.6.'), speech)

    def test_the_version_answer_tells_of_a_new_program(self):
        self.package()
        self.assertIn('Yeni yazılım var', self.ask('Sürümün ne?')[0])
        self.package(build=5)
        self.assertNotIn('Yeni yazılım', self.ask('Sürümün ne?')[0])

    def test_no_continuous_camera_in_the_station_of_the_module_watch(self):
        """Closed case, 26 Dec 2026: the watch refuses it, so the server must not say "Canlı bakış açık"."""
        texts = ('Canlı bakışı aç', "Asansörde 3'e basmama yardım et.", 'Işığı bul', 'Yerde cam var mı, tara')
        for text in texts:
            speech, actions = self.ask(text)
            self.assertEqual(actions, [], text)
            self.assertIn('stasyondan al', speech, text)
        for state in ({'usb': False}, {'fw': 'poc-0.6'}, {'fw': 'poc-0.6v'}, {'fw': 'poc-0.6a'}):      # on the arm; other boards
            self.assertNotIn('stasyondan al', self.ask('Işığı bul', **state)[0], state)

    def test_an_unknown_model_is_not_guessed(self):
        for tag in ('poc-0.6z', 'abc', None):
            speech, actions = self.ask('Hangi modelsin?', fw=tag)
            self.assertEqual((speech, actions), ('Modelimi ve yazılım sürümümü bilmiyorum; bileklik bildirmedi.', []), tag)

    def test_every_build_has_a_model_name(self):
        config = (ROOT / 'firmware/esp32/RehberPoc/Config.h').read_text(encoding='utf-8')
        tags = set(re.findall(r'#define REHBER_FW_TAG "([^"]+)"', config))
        self.assertEqual(len(tags), 5)
        for tag in tags:
            self.assertIsNotNone(firmware_update.describe(tag + '7' if tag.endswith('.') else tag), tag)

    def test_the_model_of_something_else_is_not_the_watch(self):
        for text in ('Bu telefonun modeli ne?', 'Bu hangi model?', 'Arabanın modeli ne?', 'Uygulamanın sürümü ne?',
                     'Bu ilacın yeni sürümü var mı?', 'Hangi model daha iyi?', 'Android sürümü kaç?'):
            self.assertNotIn('Modelim', self.ask(text)[0], text)

    def test_other_updates_are_not_the_watch(self):
        self.package()
        for text in ('Hava durumunu güncelle', 'Güncel haberler neler?', 'Alışveriş listemi güncelle', 'Saat kaç?',
                     'Telefonumu nasıl güncellerim?', 'Döviz kuru güncel mi?', 'Güncelleme ne demek?', 'Saati güncelleme',
                     'Yazılımı güncelleme sakın'):
            self.assertNotIn(('update', None), self.ask(text)[1], text)

    def test_the_model_cannot_start_it(self):
        self.assertIn('update', agent_module.FLOW_ACTIONS)
        self.assertIn('update', agent_module.NOT_FOR_LLM)


if __name__ == '__main__':
    unittest.main()
