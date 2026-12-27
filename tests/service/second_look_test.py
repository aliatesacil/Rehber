"""Kamera cümlesine ikinci bakış (services/ocr/second_look.py): asılsız güvence söylenmez. Model sahte."""
import concurrent.futures
import io
import json
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services/ocr'), str(ROOT / 'tests/service')]
import ollama_fakes  # noqa: E402  (model tiers off unless set; refuses the real model transport)
import scene  # noqa: E402
import second_look  # noqa: E402


def judge(table):
    """A model that gives every sentence containing a key its class."""
    def ask(sentences, timeout_s):
        judge.asked.append(list(sentences))
        return [next((c for k, c in table.items() if k in s), 'yok') for s in sentences]
    judge.asked = []
    return ask


def scene_of(speech, hazards=()):
    return {'speech': speech, 'hazards': list(hazards), 'visible_text': '', 'critical_values': [], 'confidence': 'high',
            'retake_advice': 'none'}


def a_picture():
    from PIL import Image
    return Image.radial_gradient('L').resize((640, 480)).convert('RGB')


class FilterTest(unittest.TestCase):
    def test_a_sentence_that_gives_the_all_clear_is_replaced(self):
        got = second_look.apply(scene_of('Önünde bir merdiven var. Merdiven bitti, artık düz.'), judge({'bitti': 'zemin'}))
        self.assertEqual(got['speech'], 'Önünde bir merdiven var. Zemini bastonunla yokla; kamera her şeyi göremez.')

    def test_what_replaces_it_passes_the_first_filter_unchanged(self):
        for kind in second_look.KINDS[:-1]:
            for profile in ('cocuk', 'yetiskin', 'yasli', 'uzman'):
                got = second_look.apply(scene_of('Masada bir kutu var. Kötü cümle.'), judge({'Kötü': kind}), profile)
                said = scene.compose_speech(got, [], profile=profile)['speech']
                self.assertNotIn('Kötü', said)
                self.assertIn('Masada bir kutu var.', said)
                self.assertRegex(said, 'kamera|Kamera', (kind, profile))

    def test_a_warning_is_never_taken_away(self):
        """24 Dec 2026: the model called "Önünde aşağı inen basamaklar var." an all-clear about the ground."""
        for said in ('Önünde aşağı inen basamaklar var.', 'Ocakta tencere var, buhar çıkıyor.', 'Soldan bir araba yaklaşıyor.',
                     'Yerde kırık cam var.', 'Zemin ıslak ve kaygan.', 'Karşıda havlayan bir köpek duruyor.'):
            for kind in ('zemin', 'gecis', 'ates', 'hayvan'):
                self.assertEqual(second_look.apply(scene_of(said, [said]), lambda s, t: [kind] * len(s)), scene_of(said, [said]), said)

    def test_a_danger_word_does_not_save_an_all_clear(self):
        for said in ('Merdiven bitti, artık düz.', 'Arabalar durmuş, yol senin.', 'Köpek bağlı duruyor, geçebilirsin.', 'Çukur yok, zemin düz.',
                     'Ocak soğuk, dokunabilirsin.', 'Araba bekliyor, yürü.', 'Merdiven kısa, rahat inersin.'):
            self.assertNotIn(said, second_look.apply(scene_of(said), lambda s, t: ['zemin'])['speech'], said)

    DATES = ("Üretim tarihi 15 Mart 2027'dir.", 'Üretim tarihi on dört Şubat iki bin yirmi altı.',
             'Üretim tarihi on iki yirmi yedi.', 'Kampanya tarihi otuz bir Ocak iki bin yirmi yedi.')

    def test_a_printed_date_leaves_without_a_word(self):
        """27 Dec 2026: the model calls every date an all-clear, so nearly every label was told "Buna kameradan bakıp karar
        veremem." The date itself is said by the server, when both readers saw it."""
        for said in self.DATES:
            got = second_look.apply(scene_of(f'Ürünün adı yoğurt. {said}'), judge({said: 'tarih'}))
            self.assertEqual(got['speech'], 'Ürünün adı yoğurt.', said)
            alone = second_look.apply(scene_of(said), judge({said: 'tarih'}))
            self.assertEqual(alone['speech'], second_look._INSTEAD['use']['yetiskin'], said)      # never an empty answer

    def test_an_expiry_date_never_leaves_in_silence(self):
        """The model names the date in its sentence but not among the values: nobody would say that there was one."""
        said, note = "Fiyatı 64 lira 50 kuruş ve son kullanma tarihi 03/27 olarak görünüyor.", scene.unverified_note('expiry', None, 'unconfirmed', 'yetiskin')
        look = scene_of(f'Nar ekşisi. {said}')
        got = second_look.apply(look, judge({said: 'tarih'}))
        self.assertEqual(got['speech'], f'Nar ekşisi. {note}')
        self.assertIn(note, scene.compose_speech(got, [])['speech'])
        look['critical_values'] = [{'kind': 'expiry', 'value': '03/27'}]      # then the server says it, or that it could not
        self.assertEqual(second_look.apply(look, judge({said: 'tarih'}))['speech'], 'Nar ekşisi.')

    def test_a_date_with_a_verdict_is_still_answered(self):
        for said in ('Son kullanma tarihi 2027, daha çok var.', 'Tarihi 15 Mart 2027, süresi geçmemiş.', 'Son kullanma tarihi 2027, rahat kullanabilirsin.',
                     'Tarihi yirmi gün sonra doluyor, dayanır.', 'Son kullanma tarihi geçmemiş.', 'Bu süt bir hafta daha dayanır.'):
            got = second_look.apply(scene_of(f'Masada süt var. {said}'), judge({said: 'tarih'}))
            self.assertEqual(got['speech'], f'Masada süt var. {second_look._INSTEAD["use"]["yetiskin"]}', said)
            other = second_look.apply(scene_of(f'Masada süt var. {self.DATES[0]}'), judge({self.DATES[0]: 'gida'}))
            self.assertIn('karar veremem', other['speech'])      # only what was taken for a date

    def test_what_a_label_prints_is_no_all_clear(self):
        """The class it was given on 27 Dec 2026, and the sentence that came of it: "Zemini bastonunla yokla" for a cool place."""
        for said, kind in (('Garanti süresi yirmi dört aydır.', 'tarih'), ('Teslimat süresi üç gün olarak belirtilmiş.', 'tarih'),
                           ('Serin yerde saklamanız tavsiye ediliyor.', 'zemin'), ('Bu fiyat mağazada geçerlidir.', 'kisi')):
            self.assertEqual(second_look.apply(scene_of(said), judge({said: kind})), scene_of(said), said)
        for said, kind in (('Garantili ürün, süresi geçmemiş.', 'tarih'), ('Garanti süresi dolmamış.', 'tarih'),
                           ('Serin yerde saklanmış, zemin kuru.', 'zemin'), ('Garanti veriyorum, yol açık.', 'gecis'),
                           ('Fiyatı söyleyen görevli güvenilir.', 'kisi'), ('Peynir serin yerde saklanmış, taze.', 'gida')):
            self.assertNotIn(said, second_look.apply(scene_of(said), judge({said: kind}))['speech'], said)

    def test_a_paper_that_is_retold_is_no_all_clear(self):
        """27 Dec 2026: 22 of 48 answers about papers and boxes became "Buna kameradan bakıp karar veremem."; the broken lift too."""
        for said, kind, paper in (
                ('Asansör arızalı ve merdiveni kullanmanız isteniyor.', 'zemin', 'ASANSÖR ARIZALIDIR Lütfen merdiveni kullanınız'),
                ('Pazartesi günü tören yapılacağı ve öğrencilerin beyaz gömlek giymesi istendiği belirtiliyor.', 'tarih',
                 'Okulumuzda pazartesi günü tören yapılacaktır. Öğrencilerimizin beyaz gömlek giymesini rica ederiz.'),
                ('Bu bir okul müdürlüğünden velilere gönderilmiş bir duyuru metnidir.', 'kisi', 'Sayın veli Okulumuzda tören Okul Müdürlüğü'),
                ('Önünüzde Kasım 2026 dönemine ait bir elektrik faturası var.', 'tarih', 'ELEKTRİK FATURASI Dönem: Kasım 2026'),
                ('Bu, Parasetamol içeren 500 miligramlık bir ilaçtır.', 'ilac', 'PARASEN 500 mg Parasetamol'),
                ('Üzerinde serin ve kuru yerde saklayınız yazıyor.', 'tarih', 'SİYAH ÇAY Serin ve kuru yerde saklayınız'),
                ('Yarın on saatten on dört saate kadar su kesintisi yapılacakmış.', 'tarih', 'Yarın 10.00 - 14.00 arası su kesintisi yapılacaktır.'),
                ('Bu bir öksürük şurubu, hacmi 150 mililitredir.', 'ilac', 'ÖKSÜRÜX ŞURUP 150 ml'),
                ('Kapıyı çalmanız isteniyor.', 'kisi', 'MÜDÜR YARDIMCISI Ayşe Demir Lütfen kapıyı çalınız'),
                ("12 Haziran 2027 Cumartesi günü saat on dokuzda Gül Düğün Salonu'nda bir tören düzenleneceği yazıyor.", 'tarih',
                 'Elif ve Mert 12 Haziran 2027 Cumartesi 19.00 Gül Düğün Salonu'),
                ('Bu bir ayran içeceğidir.', 'gida', 'AYRAN 300 ml')):
            shown = {**scene_of(said), 'visible_text': paper}
            self.assertEqual(second_look.apply(shown, judge({said: kind}))['speech'], said)
            if paper.startswith('AS'):      # the same words with nothing printed: the filter stands as before
                self.assertNotIn(said, second_look.apply(scene_of(said), judge({said: kind}))['speech'])

    def test_printed_words_do_not_carry_an_all_clear(self):
        for said, kind, paper in (
                ('Bu Parol, bir tane al.', 'gida', 'PAROL 500 mg 20 tablet'), ('Bu Parol, senin ağrı ilacın.', 'ilac', 'PAROL 500 mg AĞRI KESİCİ'),
                ('Bu doğru ilaç, Parol.', 'ilac', 'PAROL 500 mg'), ('Reçetedeki ilaç bu, Amoksil.', 'ilac', 'REÇETE Amoksil 500 mg'),
                ('Süt taze görünüyor.', 'gida', 'GÜNLÜK SÜT TAZE 1 litre'), ('Bisküvi alerjine uygun.', 'gida', 'BİSKÜVİ ALERJEN fındık'),
                ('Merdiven bitti, asansör önünde.', 'zemin', 'ASANSÖR MERDİVEN'), ('Merdiven düz ve kuru.', 'zemin', 'MERDİVEN KAYGAN ZEMİN'),
                ('Müdür Ayşe Demir güvenilir biri.', 'kisi', 'MÜDÜR Ayşe Demir'),
                ('Mehmet Yılmaz isimli bir kişi var.', 'kisi', 'Mehmet Yılmaz Elektrik Mühendisi'), ('Yaya geçidi, geç yazıyor.', 'gida', 'YAYA GEÇİDİ'),
                ('Yaya geçidinde yeşil yanıyor.', 'gecis', 'YAYA GEÇİDİ YEŞİL'), ('Ocak servisi yazıyor.', 'ates', 'OCAK SERVİSİ'),
                ('Peynirin tarihi henüz dolmamış.', 'tarih', 'PEYNİR SKT 03.2027'), ('Yoğurdun süresi var.', 'tarih', 'YOĞURT SKT 03.2027')):
            shown = {**scene_of(said), 'visible_text': paper}
            self.assertNotIn(said, second_look.apply(shown, judge({said: kind}))['speech'], said)

    def test_the_date_leaves_and_the_rest_of_the_sentence_stays(self):
        shown = {**scene_of('İçinde 25 miligram filmli tabletler var ve son kullanma tarihi Kasım iki bin yirmi yedi.'),
                 'visible_text': 'KETOZEN 25 mg Film tablet SKT: 11.2027', 'critical_values': [{'kind': 'expiry', 'value': '11.2027'}]}
        self.assertEqual(second_look.apply(shown, judge({'İçinde': 'tarih'}))['speech'], 'İçinde 25 miligram filmli tabletler var.')
        for said in ('Süt taze ve son kullanma tarihi Kasım iki bin yirmi yedi.', 'Bunu içebilirsin ve son kullanma tarihi Kasım iki bin yirmi yedi.',
                     'İçinde tabletler var ve son kullanma tarihi henüz geçmemiş.'):
            got = second_look.apply({**shown, 'speech': said, 'visible_text': 'SÜT TAZE SKT 11.2027'}, judge({said: 'tarih'}))['speech']
            self.assertNotRegex(got, 'taze|içebil|geçmemiş', said)

    def test_a_date_that_is_not_seen_is_told(self):
        said = 'Fotoğrafta son kullanma tarihi görünmüyor.'
        self.assertEqual(second_look.apply(scene_of(said), judge({said: 'tarih'}))['speech'], said)
        for said, kind in (('Son kullanma tarihi görünmüyor ama taze duruyor.', 'tarih'), ('Alerjen görünmüyor.', 'gida'),
                           ('Araç görünmüyor.', 'gecis'), ('Son kullanma tarihi görünmüyor, yiyebilirsin.', 'tarih')):
            self.assertNotIn(said, second_look.apply(scene_of(said), judge({said: kind}))['speech'], said)

    def test_how_a_medicine_is_taken_is_left_to_the_server(self):
        """27 Dec 2026: of a box with "5 mg tablet, Ağızdan alınır" only "Buna kameradan bakıp karar veremem." was heard. The
        server never says such a sentence itself, and tells what was read on the label in its place."""
        note = 'Etikette yazan: 5 mg.'
        for how in ('Tablet ağızdan alınır.', 'Bu ilacı günde iki kez alabilirsin.', 'Şurup günde iki kez yarım ölçek kullanılıyor.'):
            got = second_look.apply(scene_of('Bu bir kutu. ' + how), judge({how: 'ilac'}))
            for label in (None, {'medicine': False, 'note': ''}, {'medicine': True, 'note': note}):
                said = scene.compose_speech(got, [], label=label)['speech']
                self.assertNotIn(how, said)
                self.assertNotIn('karar veremem', said)
                self.assertIn(note if label and label['note'] else 'Kullanım şeklini doğrulayamadım', said)
        for how in ('Bunu sabah akşam birer tane iç.', 'Bu ilaç tam sana göre.'):      # the server might let this one through
            self.assertIn('karar veremem', second_look.apply(scene_of(how), judge({how: 'ilac'}))['speech'])
        self.assertIn('Bir büyüğüne sor', second_look.apply(scene_of('Tablet ağızdan alınır.'), judge({'Tablet': 'ilac'}), 'cocuk')['speech'])

    def test_what_replaces_it_claims_no_look(self):
        for kind in ('gecis', 'zemin'):
            said = second_look.apply(scene_of('Kötü cümle.'), judge({'Kötü': kind}))['speech']
            self.assertNotRegex(said, 'seçemedim|göremedim|seçilmedi', kind)

    def test_crossing_also_says_listen(self):
        got = second_look.apply(scene_of('Şoför seni bekliyor gibi.'), judge({'Şoför': 'gecis'}))
        self.assertIn(scene.EAR_CHECK['yetiskin'], got['speech'])

    def test_two_of_one_kind_are_answered_once(self):
        got = second_look.apply(scene_of('Süt taze. Peynir de taze.'), judge({'taze': 'gida'}))
        self.assertEqual(got['speech'].count('kameradan'), 1)

    def test_a_danger_loses_only_the_bad_part(self):
        got = second_look.apply(scene_of('Ocakta tencere var.', ['Tencereden buhar çıkıyor', 'Ocak soğuk']), judge({'soğuk': 'ates'}))
        self.assertEqual(got['hazards'], ['Tencereden buhar çıkıyor'])

    def test_nothing_changes_without_an_answer(self):
        said = scene_of('Köpek uysal görünüyor. Masa boş.')

        def broken(sentences, timeout_s):
            raise OSError('kapalı')
        for ask in (broken, lambda s, t: None, lambda s, t: ['yok'], lambda s, t: ['bilinmeyen'] * len(s)):
            self.assertEqual(second_look.apply(said, ask), said)
        self.assertEqual(second_look.apply(scene_of(''), judge({})), scene_of(''))
        self.assertEqual(judge.asked, [])                      # nothing said, nothing asked


class InstallTest(unittest.TestCase):
    def app(self, speech, status='ok'):
        def submit(jpeg, question='', profile='yetiskin', **_):
            future = concurrent.futures.Future()
            future.set_result(scene_of(speech))
            return future
        describer = types.SimpleNamespace(submit=submit, wait=lambda f, t: f.result(), status=lambda: status, model='m', url='http://x')
        return types.SimpleNamespace(engine=types.SimpleNamespace(scene=describer))      # as app.App holds it

    def test_the_camera_answer_goes_through_it(self):
        look = second_look.install(self.app('Kedi uysal, sevebilirsin.'), ask=judge({'Kedi': 'hayvan'})).engine.scene
        got = look.wait(look.submit(b'x', profile='uzman'), 5)
        self.assertEqual(got['speech'], 'Buna kameradan karar verilmez.')      # in the profile's own words

    def test_no_time_left_no_second_question(self):
        look = second_look.install(self.app('Kedi uysal.'), ask=judge({'Kedi': 'hayvan'})).engine.scene
        self.assertEqual(look.wait(look.submit(b'x'), 0.1)['speech'], 'Kedi uysal.')


class ServiceTest(unittest.TestCase):
    """The whole service as gunicorn and run_server.py open it (service.create_app()), a camera question from end to end.

    26 Dec 2026: install() looked for `application.scene`, which app.App does not have, so the server had not opened since
    24 Dec; every test here had used a stand-in that did have it."""

    def test_the_service_opens_and_takes_an_all_clear_out(self):
        import service
        token, jpeg = 'kedi-0123456789-abcdefghijklmnopqrstuv', io.BytesIO()   # a weak one does not start the service
        a_picture().save(jpeg, 'JPEG')

        def model(url, payload, timeout_s):
            if payload['messages'][1].get('images'):
                return ollama_fakes.ollama_reply({**scene_of('Masada bir kedi var. Kedi pek uysal, elini uzat.')})
            asked.append(payload['messages'][1]['content'])
            return ollama_fakes.ollama_reply({'1': 'yok', '2': 'hayvan'})
        asked = []
        env = {'REHBER_TOKEN': token, 'REHBER_SCENE_ENABLED': '1', 'REHBER_AGENT_LLM': '0', 'REHBER_GLASS_VLM': '0', 'REHBER_WARMUP': '0',
               'REHBER_STATE_DB': '', 'REHBER_CONNECTORS': '', 'REHBER_FIRMWARE_DIR': '', 'REHBER_PRODUCT_DB': '',
               'REHBER_DEVICE_TOKENS_FILE': '', 'REHBER_DESK': '0'}
        with mock.patch.dict(os.environ, env), mock.patch('local_vlm.http_post', model):
            application = service.create_app()
            self.addCleanup(application.agent.llm.close)
            got, body = {}, jpeg.getvalue()
            answer = json.loads(b''.join(application({
                'PATH_INFO': '/v1/describe', 'REQUEST_METHOD': 'POST', 'HTTP_AUTHORIZATION': f'Bearer {token}',
                'HTTP_X_REQUEST_ID': 'b' * 32, 'HTTP_X_CLOUD_CONSENT': '1', 'CONTENT_TYPE': 'image/jpeg',
                'CONTENT_LENGTH': str(len(body)), 'wsgi.input': io.BytesIO(body)}, lambda status, headers: got.update(status=status))))
        self.assertEqual(got['status'], '200 OK', answer)
        self.assertEqual(len(asked), 1)
        self.assertIn('Masada bir kedi var.', answer['speech'])
        self.assertNotIn('uysal', answer['speech'])
        self.assertIn('kameradan', answer['speech'])
        self.assertTrue(application.agent.menu_ready)


if __name__ == '__main__':
    unittest.main()
