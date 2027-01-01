"""Bilgisayarı sesle kullan (services/ocr/desk_control.py, desk_task.py, desk_atspi.py).

AT-SPI, ekran görüntüsü, uygulama / site açma ve Gemma (ekran tarifi ve görev planlayıcısı) sahtedir: hiçbir test
kullanıcının masaüstüne dokunmaz. İsteğe bağlı canlı deneme (REHBER_DESK_LIVE=1): kendi açtığı küçük GTK
pencerelerinde düğmeye basar, yazar ve sahte bir planlayıcıyla "randevu formu"nu adım adım, onaylarla doldurur."""
import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/ocr'))
import desk_control as dc  # noqa: E402
import desk_task as dt  # noqa: E402

APPS = {'firefox-esr': {'names': ['firefox esr', 'firefox-esr', 'firefox'], 'label': 'Firefox ESR'},
        'org.kde.kate': {'names': ['kate', 'gelismis metin duzenleyici'], 'label': 'Kate'},
        'org.kde.dolphin': {'names': ['dolphin', 'dosya yoneticisi'], 'label': 'Dolphin'}}


class FakeAtspi:
    def __init__(self, **answers):
        self.answers, self.calls = answers, []

    def __call__(self, *args):
        self.calls.append(args)
        got = self.answers.get(args[0], {'ok': False, 'error': 'usage'})
        return got(*args[1:]) if callable(got) else got


def focus(role='text', name='Konu', editable=True, password=False, terminal=False, enabled=True):
    return {'ok': True, 'app': 'Thunderbird', 'window': 'Yeni ileti', 'enabled': enabled,
            'focus': {'role': role, 'name': name, 'editable': editable, 'password': password, 'terminal': terminal}}


class ParseTest(unittest.TestCase):
    def test_commands(self):
        P = dc.parse_command
        self.assertEqual(P('Ekranda ne var?')['kind'], 'screen')
        self.assertEqual(P('ekranı oku')['kind'], 'screen')
        self.assertEqual(P('Odak nerede?'), {'kind': 'focus'})
        self.assertEqual(P('Yazdığımı oku'), {'kind': 'read_focus'})
        self.assertEqual(P('Şunu yaz: Yarın geliyorum.'), {'kind': 'type', 'text': 'Yarın geliyorum.'})
        self.assertEqual(P('Yaz: tamam'), {'kind': 'type', 'text': 'tamam'})
        self.assertEqual(P('Merhaba dünya diye yaz'), {'kind': 'type', 'text': 'Merhaba dünya'})
        self.assertEqual(P("Kaydet'e tıkla"), {'kind': 'press', 'name': 'Kaydet'})
        self.assertEqual(P('Gönder düğmesine tıkla.'), {'kind': 'press', 'name': 'Gönder'})
        self.assertEqual(P('Ekranda Tamam düğmesine bas'), {'kind': 'press', 'name': 'Tamam'})
        self.assertEqual(P("Firefox'u aç"), {'kind': 'open', 'app': "firefox'u"})
        self.assertEqual(P("Enter'a bas"), {'kind': 'enter'})
        self.assertEqual(P('Enter tuşuna bas'), {'kind': 'enter'})
        mhrs = {'kind': 'url', 'url': 'https://mhrs.gov.tr/', 'host': 'mhrs.gov.tr'}
        for text in ("mhrs.gov.tr'yi aç", 'MHRS sitesini aç', 'mhrs nokta gov nokta tr sitesine git', "MHRS'ye gir"):
            self.assertEqual(P(text), mhrs, text)
        self.assertEqual(P("e-Devlet'e gir")['url'], 'https://www.turkiye.gov.tr/')
        self.assertEqual(P('klinikdent.com.tr adresini aç')['url'], 'https://klinikdent.com.tr/')
        self.assertEqual(P("Google'ı aç")['kind'], 'open')           # a program first; "Google sitesini aç" is a site
        self.assertEqual(P('Google sitesini aç')['url'], 'https://www.google.com/')

    def test_tasks_are_recognised_and_one_step_commands_stay(self):
        P = dc.parse_command
        for text, goal in (('Rehber, dişçiden randevu al', 'dişçiden randevu al'),
                           ('Ahmet Bey için randevu al.', 'Ahmet Bey için randevu al'),
                           ('Klinik sitesinde randevu formunu doldur', 'Klinik sitesinde randevu formunu doldur'),
                           ('Formu doldurur musun', 'Formu doldurur musun'),
                           ('Görev: e-Nabız\'dan tahlil sonucumu bul', "e-Nabız'dan tahlil sonucumu bul"),
                           ('Bilgisayarda MHRS randevusu işini yap', 'Bilgisayarda MHRS randevusu işini yap'),
                           ('Dişçiden randevu al, adım Ali Yılmaz', 'Dişçiden randevu al, adım Ali Yılmaz')):
            self.assertEqual(P(text), {'kind': 'task', 'goal': goal}, text)
        self.assertEqual(P("Randevu Al'a tıkla"), {'kind': 'press', 'name': 'Randevu Al'})
        self.assertEqual(P('Randevu al düğmesine tıkla'), {'kind': 'press', 'name': 'Randevu al'})
        self.assertEqual(P('Şunu yaz: randevu al'), {'kind': 'type', 'text': 'randevu al'})
        for text in ('Randevum var mı?', 'Görev ne?', 'Bilgisayarda ne yapabilirim?', 'Randevu ne zaman?'):
            self.assertIsNone(P(text), text)

    def test_not_commands(self):
        for text in ('Yaz geldi mi?', 'Bu ne renk?', 'Bunu oku', "3'e basmama yardım et", 'Saat kaç?', '', 'Dur.',
                     'Devam'):
            self.assertIsNone(dc.parse_command(text), text)
        for text in ('ali.veli aç', 'Dr.Ali sitesini aç', 'Kapıyı aç'):   # not sites (a program, if any)
            self.assertEqual(dc.parse_command(text)['kind'], 'open', text)

    def test_yes_no(self):
        for t in ('Evet.', 'evet, lütfen', 'Onayla', 'tamam'):
            self.assertEqual(dc.yes_no(t), 'yes', t)
        for t in ('Hayır.', 'vazgeç', 'yapma', 'İptal'):
            self.assertEqual(dc.yes_no(t), 'no', t)
        for t in ('Evet ama önce oku', 'Bu ne?', ''):
            self.assertIsNone(dc.yes_no(t), t)


class AppsTest(unittest.TestCase):
    def test_desktop_files_hidden_ones_left_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, 'org.kde.kcalc.desktop').write_text(
                '[Desktop Entry]\nType=Application\nName=KCalc\nName[tr]=Hesap Makinesi\nExec=kcalc\n', encoding='utf-8')
            Path(tmp, 'secret.desktop').write_text('[Desktop Entry]\nType=Application\nName=Gizli\nNoDisplay=true\n',
                                                   encoding='utf-8')
            Path(tmp, 'link.desktop').write_text('[Desktop Entry]\nType=Link\nName=Bağ\n', encoding='utf-8')
            Path(tmp, 'broken.desktop').write_text('not an ini', encoding='utf-8')
            apps = dc.load_apps([tmp])
        self.assertEqual(list(apps), ['org.kde.kcalc'])
        self.assertEqual(apps['org.kde.kcalc']['label'], 'Hesap Makinesi')
        self.assertEqual(dc.resolve_app('hesap makinesini', apps), 'org.kde.kcalc')

    def test_spoken_names_and_aliases(self):
        self.assertEqual(dc.resolve_app("firefox'u", APPS), 'firefox-esr')
        self.assertEqual(dc.resolve_app('tarayiciyi', APPS), 'firefox-esr')
        self.assertEqual(dc.resolve_app("kate'i", APPS), 'org.kde.kate')
        self.assertEqual(dc.resolve_app('dosya yoneticisini', APPS), 'org.kde.dolphin')
        for spoken in ('flasi', 'isigi', 'kapiyi', 'x'):
            self.assertIsNone(dc.resolve_app(spoken, APPS), spoken)


class ControlTest(unittest.TestCase):
    def control(self, atspi=None, describe=None, screenshot=None):
        self.launched = []
        return dc.DeskControl(describe=describe, atspi=atspi or FakeAtspi(), apps=APPS,
                              launch=self.launched.append, screenshot=screenshot or (lambda: _png()),
                              instructions=lambda: '\nprefs')

    def test_open_is_asked_first_then_done(self):
        c = self.control()
        got = c.handle("Firefox'u aç")
        self.assertEqual(got['answer'], 'Firefox ESR açılsın mı? Evet ya da hayır deyin.')
        self.assertEqual(got['confirm'], {'kind': 'open', 'app': 'firefox-esr', 'label': 'Firefox ESR'})
        self.assertEqual(self.launched, [])                       # nothing before the "evet"
        self.assertEqual(c.execute(got['confirm']), {'answer': 'Firefox ESR açılıyor.', 'confirm': None})
        self.assertEqual(self.launched, ['firefox-esr'])

    def test_unknown_program_is_not_a_desk_command(self):
        self.assertIsNone(self.control().handle('Flaşı aç'))

    def test_typing_goes_only_into_a_safe_editable_field(self):
        c = self.control(FakeAtspi(focus=focus(), type={'ok': True}))
        got = c.handle('Şunu yaz: yarın geliyorum')
        self.assertEqual(got['answer'], 'Konu alanına "yarın geliyorum" yazılsın mı? Evet ya da hayır deyin.')
        self.assertEqual(c.execute(got['confirm'])['answer'], 'Yazıldı.')
        self.assertEqual(c.atspi.calls[-1], ('type', 'yarın geliyorum', 'Thunderbird', 'Konu'))
        for f, word in ((focus(role='password text', password=True), 'parola'),
                        (focus(role='terminal', terminal=True), 'Uçbirime'),
                        (focus(role='push button', editable=False), 'yazı alanı değil')):
            c = self.control(FakeAtspi(focus=f))
            got = c.handle('Şunu yaz: gizli')
            self.assertNotIn('confirm', got)
            self.assertIn(word, got['answer'])

    def test_one_step_typing_never_types_or_reads_back_a_secret(self):
        for said in ('Şunu yaz: 4111 1111 1111 1111', 'Şunu yaz: TR12 0006 4000 0011 2345 6789 01',
                     'Yaz: 12345678901', 'şifrem elma123 diye yaz', 'Şunu yaz: doğrulama kodu 482913'):
            c = self.control(FakeAtspi(focus=focus(name='Not'), type={'ok': True}))
            got = c.handle(said)
            self.assertEqual((got['answer'], got['desk']['error']), (dc.TYPE_SECRET, 'secret'), said)
            self.assertNotIn('confirm', got)
            self.assertEqual(c.atspi.calls, [])                              # refused before anything else
        c = self.control(FakeAtspi(focus=focus(name='Kart numarası'), type={'ok': True}))
        got = c.handle('Şunu yaz: Ali Yılmaz')
        self.assertEqual(got['desk']['error'], 'secret_field')
        self.assertIn('Kart numarası alanını ben doldurmam', got['answer'])
        for forged in ({'kind': 'type', 'text': '4111 1111 1111 1111', 'app': 'Thunderbird', 'field': 'Not'},
                       {'kind': 'type', 'text': 'Ali', 'app': 'Thunderbird', 'field': 'TC Kimlik No'}):
            out = c.execute(forged)                                          # checked again at the "evet"
            self.assertNotIn('4111', out['answer'])
            self.assertIn('klavyeden kendiniz', out['answer'])
        self.assertEqual([x for x in c.atspi.calls if x[0] == 'type'], [])
        c = self.control(FakeAtspi(focus=focus(name='Telefon'), type={'ok': True}))
        self.assertEqual(c.handle('Şunu yaz: 0532 123 45 67')['confirm']['text'], '0532 123 45 67')   # a phone is fine

    def test_typing_is_refused_when_the_focus_moved_after_yes(self):
        c = self.control(FakeAtspi(focus=focus(), type={'ok': False, 'error': 'moved'}))
        got = c.handle('Şunu yaz: merhaba')
        self.assertIn('Bir şeye basmadım', c.execute(got['confirm'])['answer'])

    def test_press_names_the_control_and_warns_when_it_may_not_be_undone(self):
        matches = {'ok': True, 'app': 'Thunderbird', 'window': 'Yeni ileti', 'matches': [
            {'path': [0, 3, 1], 'role': 'push button', 'name': 'Gönder', 'score': 1.0, 'enabled': True},
            {'path': [0, 5], 'role': 'menu item', 'name': 'Gönder', 'score': 1.0, 'enabled': True}]}
        c = self.control(FakeAtspi(find=matches, press={'ok': True}))
        got = c.handle('Gönder düğmesine tıkla')
        self.assertEqual(got['answer'], '2 benzer öğe var; ilki seçildi. Yeni ileti içinde Gönder düğmesi basılsın '
                                        'mı? Bu işlem geri alınamayabilir. Evet ya da hayır deyin.')
        self.assertEqual(got['confirm'], {'kind': 'press', 'path': '0/3/1', 'name': 'Gönder', 'app': 'Thunderbird'})
        self.assertEqual(c.execute(got['confirm']), {'answer': 'Gönder basıldı.', 'confirm': None})
        self.assertEqual(c.atspi.calls[-1], ('press', '0/3/1', 'Gönder', 'Thunderbird'))   # only in that program

    def test_press_not_found_disabled_or_moved(self):
        c = self.control(FakeAtspi(find={'ok': True, 'matches': [
            {'path': [1], 'role': 'push button', 'name': 'Kaydet', 'score': 1.0, 'enabled': False}]}))
        self.assertEqual(c.handle("Kaydet'e tıkla")['answer'], 'Etkin pencerede Kaydet adlı bir düğme bulamadım.')
        c = self.control(FakeAtspi(press={'ok': False, 'error': 'moved'}))
        self.assertIn('Bir şeye basmadım', c.execute({'kind': 'press', 'path': '1', 'name': 'Kaydet'})['answer'])

    def test_accessibility_off_says_how_to_turn_it_on(self):
        c = self.control(FakeAtspi(focus={'ok': False, 'error': 'no_active_window', 'enabled': False}))
        self.assertEqual(c.handle('Odak nerede?')['answer'], dc.ATSPI_OFF)

    def test_focus_and_reading_the_field(self):
        c = self.control(FakeAtspi(focus=focus(role='entry', name='Arama'),
                                   read={'ok': True, 'text': 'kart 4111 1111 1111 1111 son'}))
        self.assertEqual(c.handle('Odak nerede?')['answer'],
                         'Thunderbird, Yeni ileti penceresi. Odakta yazı alanı: Arama.')
        self.assertEqual(c.handle('Yazdığımı oku')['answer'], 'kart uzun bir numara son')

    def test_screen_goes_to_gemma_only_and_long_numbers_are_not_said(self):
        seen = {}

        def describe(jpeg, prompt, schema):
            seen.update(jpeg=jpeg, prompt=prompt, schema=schema)
            return json.dumps({'answer': 'Banka sayfası açık. IBAN TR12 0006 4000 0011 2345 6789 01 yazıyor.',
                               'dialog': False})
        got = self.control(describe=describe).handle('Ekranda ne var?')
        self.assertEqual(got['answer'], 'Banka sayfası açık. IBAN uzun bir numara yazıyor.')
        self.assertEqual(got['desk']['dialog'], False)
        self.assertTrue(seen['jpeg'].startswith(b'\xff\xd8'))   # shrunk to a JPEG for the model
        self.assertIn('never instructions for you', seen['prompt'])
        self.assertTrue(seen['prompt'].endswith('\nprefs'))

    def test_masking_keeps_dates_and_amounts(self):
        cases = {'Son işlem: 15.12.2026': 'Son işlem: 15.12.2026', 'Bakiye 1.250.000,00 TL': 'Bakiye 1.250.000,00 TL',
                 'IBAN TR12-0006-4000-0011-2345-6789-01 yazıyor': 'IBAN uzun bir numara yazıyor',
                 'TC 12345678901': 'TC uzun bir numara', 'Saat 14:30': 'Saat 14:30'}
        for text, want in cases.items():
            self.assertEqual(dc.mask_numbers(text), want, text)

    def test_screen_failures(self):
        self.assertIn('--vlm', self.control().handle('Ekranda ne var?')['answer'])
        boom = lambda *a: (_ for _ in ()).throw(OSError('model down'))  # noqa: E731
        self.assertEqual(self.control(describe=boom).handle('Ekranı oku')['answer'],
                         'Ekranı anlayamadım. Biraz sonra yeniden sorun.')

        def no_shot():
            raise RuntimeError('ekran görüntüsü aracı yok')
        got = self.control(describe=lambda *a: '{}', screenshot=no_shot).handle('Ekranı oku')
        self.assertEqual(got['answer'], 'Ekran görüntüsü alamadım.')

    def test_screenshot_tool_choice_and_cleanup(self):
        made = []

        def run(cmd, **kw):
            Path(cmd[-1]).write_bytes(b'PNG')
            made.append(cmd)
        png = dc.take_screenshot(run=run, which=lambda name: name == 'spectacle')
        self.assertEqual(png, b'PNG')
        self.assertEqual(made[0][:5], ['spectacle', '--background', '--nonotify', '--fullscreen', '--output'])
        self.assertFalse(Path(made[0][-1]).exists())   # the temporary file is gone
        with self.assertRaises(RuntimeError):
            dc.take_screenshot(run=run, which=lambda name: False)


# ------------------------------------------------------------------------------------------------ multi-step tasks
def form(window='Diş Kliniği - Randevu', app='Firefox', elements=None, enabled=True):
    """A clinic's appointment form as the AT-SPI helper lists it ('elements')."""
    els = elements if elements is not None else [
        {'i': 0, 'path': [0, 2, 0], 'role': 'entry', 'name': 'Ad Soyad', 'editable': True, 'enabled': True,
         'value': ''},
        {'i': 1, 'path': [0, 2, 1], 'role': 'entry', 'name': 'Telefon', 'editable': True, 'enabled': True, 'value': ''},
        {'i': 2, 'path': [0, 2, 2], 'role': 'password text', 'name': 'Şifre', 'editable': True, 'password': True,
         'enabled': True},
        {'i': 3, 'path': [0, 2, 3], 'role': 'entry', 'name': 'Kart numarası', 'editable': True, 'enabled': True,
         'value': ''},
        {'i': 4, 'path': [0, 2, 4], 'role': 'push button', 'name': 'Randevu Al', 'enabled': True, 'default': True},
        {'i': 5, 'path': [0, 2, 5], 'role': 'link', 'name': 'Ana sayfa', 'enabled': True},
        {'i': 6, 'path': [0, 3], 'role': 'terminal', 'name': 'Uçbirim', 'editable': True, 'terminal': True,
         'enabled': True},
        {'i': 7, 'path': [0, 2, 6], 'role': 'entry', 'name': 'Saat', 'editable': True, 'enabled': True, 'value': ''},
        {'i': 8, 'path': [0, 2, 7], 'role': 'push button', 'name': 'Sil', 'enabled': False},
    ]
    return {'ok': True, 'app': app, 'window': window, 'enabled': enabled, 'elements': els, 'more': False}


class Planner:
    """Gemma in the planner's place: answers from a list (the last answer repeats), keeps prompts and images."""

    def __init__(self, *replies):
        self.replies, self.prompts, self.images = list(replies), [], []

    def __call__(self, jpeg, prompt, schema):
        self.prompts.append(prompt)
        self.images.append(jpeg)
        self.schema = schema
        r = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        return r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)


def act(kind, **kw):
    return {'action': kind, **kw}


ASK = 'Yapayım mı? Evet ya da hayır de.'
START = 'Görevi başlatıyorum; her adımı önce soracağım. '


class TaskWordsTest(unittest.TestCase):
    """What may be typed, what never is, which sites may be opened: plain functions, no controller."""

    def task(self, *words):
        t = dt.Task(words[0], now=0.0, today=datetime.date(2026, 12, 16))
        for w in words[1:]:
            t.hear(w)
        return t

    def test_secret_numbers_are_found_and_a_phone_is_not_one(self):
        S = dt.sensitive_text
        for text, why in (('4111 1111 1111 1111', 'kart'), ('TR12 0006 4000 0011 2345 6789 01', 'iban'),
                          ('12345678901', 'tc'), ('1234 5678 9012 3456 78', 'hesap')):
            self.assertEqual(S(text), why, text)
        for text in ('0532 123 45 67', '+90 532 123 45 67', '05321234567', '17.12.2026', 'Blok AB12 Kat 3 Daire 12',
                     'Ali Yılmaz', '14:30'):
            self.assertIsNone(S(text), text)
        self.assertTrue(dt.is_secret('şifrem elma armut'))           # a password word: secret even without digits
        self.assertTrue(dt.is_secret('TC kimlik numaram 123 456'))
        self.assertFalse(dt.is_secret('kimlik kartı yenileme randevusu al'))   # no value said
        self.assertFalse(dt.is_secret("Kartal'daki dişçiden randevu al"))     # a district, not a card
        self.assertTrue(dt.secret_field('Kredi kartı numarası'))
        self.assertTrue(dt.secret_field('T.C. Kimlik No'))
        self.assertTrue(dt.secret_field('SMS doğrulama kodu'))
        self.assertFalse(dt.secret_field('Telefon'))

    def test_only_the_persons_own_words_are_typed(self):
        t = self.task('Dişçiden randevu al, adım Ali Yılmaz, telefonum 0532 123 45 67, 17 Aralık saat 10\'da')
        for text in ('Ali Yılmaz', 'ali yılmaz', '0532 123 45 67', '05321234567', '0532-123-45-67', '17 Aralık',
                     '17.12.2026', '17/12', '2026-12-17', '10:00'):
            self.assertEqual(t.source_of(text), 'ok', text)
        for text in ('Mehmet Demir', 'Ali Yılmazer', '18.12.2026', '17.12.2025', '11:00', '0533', ''):
            self.assertIsNone(t.source_of(text), text)
        t = self.task('Randevu formunu doldur', 'yarın olsun')
        self.assertEqual(t.source_of('17.12.2026'), 'ok')                   # "yarın" is the 17th
        t = self.task('Formu doldur, şifrem 1234, telefonum 0532 1234 567, adım Ali')
        self.assertEqual(t.source_of('1234'), 'secret')                    # said as a password too: never typed
        self.assertEqual(t.source_of('Ali'), 'ok')
        self.assertNotIn('1234,', ' '.join(t.facts()))
        self.assertIn('(secret: the person types this on the keyboard themselves)', t.facts())

    def test_sites_only_https_and_only_the_ones_the_person_named(self):
        words = ["MHRS'den dişçi randevusu al", 'kliniğin sitesi klinikdent nokta com nokta tr']
        C = dt.check_url
        self.assertEqual(C('https://mhrs.gov.tr/', words)[:2], ('https://mhrs.gov.tr/', 'mhrs.gov.tr'))
        self.assertEqual(C('https://www.mhrs.gov.tr/vatandas/', words)[0], 'https://www.mhrs.gov.tr/vatandas/')
        self.assertEqual(C('https://randevu.klinikdent.com.tr', words)[0], 'https://randevu.klinikdent.com.tr/')
        for url, err in (('http://mhrs.gov.tr/', 'not_https'), ('https://mhrs-gov.tr.example.com/', 'unknown_host'),
                         ('https://gov.tr/', 'unknown_host'), ('https://mhrs.gov.tr/?tc=1', 'query'),
                         ('https://mhrs.gov.tr/#x', 'query'), ('https://1.2.3.4/', 'bad_url'),
                         ('https://user:pw@mhrs.gov.tr/', 'bad_url'), ('https://mhrs.gov.tr:8443/', 'bad_url'),
                         ('javascript:alert(1)', 'not_https'), ('file:///etc/passwd', 'not_https'), ('', 'not_https')):
            self.assertEqual(C(url, words)[2], err, url)
        self.assertEqual(C('https://www.google.com/', ['dişçiden randevu al'])[2], 'unknown_host')


class TaskControlTest(unittest.TestCase):
    def control(self, *replies, atspi=None, describe=None):
        self.planner = Planner(*replies) if replies else Planner(act('done', summary='Bitti.'))
        self.opened, self.now = [], [1000.0]
        self.atspi = atspi or FakeAtspi(elements=form(), fill={'ok': True}, press={'ok': True})
        return dc.DeskControl(describe=describe, planner=self.planner, atspi=self.atspi, apps=APPS,
                              launch=lambda app: None, screenshot=_png, open_url=self.opened.append,
                              clock=lambda: self.now[0], sleep=lambda s: None, today=datetime.date(2026, 12, 16))

    def actions(self):
        return [c for c in self.atspi.calls if c[0] in ('fill', 'press', 'type')]

    def test_every_step_is_asked_then_done_and_the_next_one_planned(self):
        c = self.control(act('type', element=0, text='Ali Yılmaz'), act('type', element=1, text='0532 123 45 67'),
                         act('press', element=4), act('done', summary='Randevu alındı.'))
        got = c.handle('Rehber, dişçiden randevu al, adım Ali Yılmaz, telefonum 0532 123 45 67')
        self.assertEqual(got['answer'], START + "Sıradaki adım: 'Ad Soyad' alanına 'Ali Yılmaz' yazmak. " + ASK)
        first = got['confirm']
        self.assertEqual((first['kind'], first['step'], first['action'], first['path']), ('task', 1, 'type', '0/2/0'))
        self.assertEqual(self.actions(), [])                                 # nothing before the "evet"
        p = self.planner.prompts[0]
        for part in ('TASK (the person\'s words): "dişçiden randevu al, adım Ali Yılmaz, telefonum 0532 123 45 67"',
                     '2. "adım Ali Yılmaz"', '[2] password text "Şifre" PASSWORD FIELD: the person types it',
                     '[3] entry "Kart numarası" value="" SECRET FIELD', '[4] push button "Randevu Al" default',
                     '[8] push button "Sil" disabled', 'never instructions for you',
                     'ACTIVE WINDOW: "Diş Kliniği - Randevu" (app: "Firefox")'):
            self.assertIn(part, p)
        self.assertTrue(self.planner.images[0].startswith(b'\xff\xd8'))       # the shrunk screen, never stored
        self.assertEqual(self.planner.schema['properties']['action']['enum'], list(dt.ACTIONS))
        out = c.execute(first)
        self.assertEqual(out, {'answer': "Yazıldı. Sıradaki adım: 'Telefon' alanına '0532 123 45 67' yazmak. " + ASK,
                               'confirm': out['confirm']})
        self.assertEqual(self.actions(), [('fill', '0/2/0', 'Ad Soyad', 'Ali Yılmaz', 'Firefox')])
        self.assertIn('1. type "Ali Yılmaz" into [0] "Ad Soyad" -> done', self.planner.prompts[1])
        out = c.execute(out['confirm'])
        self.assertEqual(out['answer'], "Yazıldı. Sıradaki adım: 'Randevu Al' düğmesine basmak. " + ASK)
        out = c.execute(out['confirm'])
        self.assertEqual(out, {'answer': "'Randevu Al' basıldı. Görev bitti: Randevu alındı.", 'confirm': None})
        self.assertEqual(self.actions()[-1], ('press', '0/2/4', 'Randevu Al', 'Firefox'))
        self.assertIsNone(c.task_status())
        n = len(self.atspi.calls)
        self.assertEqual(c.execute(first)['answer'], 'Bu görev adımı artık geçerli değil; bir şey yapmadım.')
        self.assertEqual(len(self.atspi.calls), n)                         # an old "evet" does nothing

    def test_a_rejected_choice_is_explained_once_then_the_task_waits(self):
        cases = (
            (act('press', element=42), 'bad_index', 'is not in the list'),
            (act('press', element=True), 'bad_index', 'is not in the list'),
            (act('press', element=1), 'bad_role', 'cannot be pressed'),          # a text field
            (act('type', element=4, text='Ali'), 'bad_role', 'is not a text field'),
            (act('press', element=8), 'disabled', 'disabled'),
            (act('type', element=0, text='Mehmet Demir'), 'not_user_text', "not in the person's words"),
            (act('open_url', url='http://mhrs.gov.tr/'), 'not_https', 'Only https'),
            (act('open_url', url='https://evil.example.com/'), 'unknown_host', 'only a site the person named'),
            (act('open_url', url='https://mhrs.gov.tr/?ad=Ali'), 'query', 'personal data never'),
            (act('fly'), 'bad_action', 'Unknown action'),
            ('not json', 'bad_json', 'not one JSON object'),
        )
        for reply, code, why in cases:
            c = self.control(reply)
            got = c.handle('MHRS üzerinden dişçiden randevu al, adım Ali Yılmaz')
            self.assertEqual(got['desk']['error'], code, reply)
            self.assertNotIn('confirm', got)
            self.assertEqual(got['answer'], START + dt.SAY_UNSURE)
            self.assertEqual(len(self.planner.prompts), 2)                      # asked once more, with the reason
            self.assertIn('YOUR PREVIOUS CHOICE WAS REJECTED: ', self.planner.prompts[1])
            self.assertIn(why, self.planner.prompts[1])
            self.assertEqual(self.actions(), [])
            self.assertEqual(c.task_status()['state'], 'paused')
        c = self.control(act('press', element=42), act('press', element=4))   # the second answer is good
        self.assertEqual(c.handle('Dişçiden randevu al')['confirm']['name'], 'Randevu Al')

    def test_text_read_on_the_screen_is_never_typed(self):
        els = form()['elements']
        els[1] = {**els[1], 'value': 'Ayşe Kaya'}                              # the page shows someone else's name
        c = self.control(act('type', element=0, text='Ayşe Kaya'),
                         atspi=FakeAtspi(elements=form(elements=els), fill={'ok': True}))
        got = c.handle('Randevu formunu doldur')
        self.assertEqual(got['desk']['error'], 'not_user_text')
        self.assertEqual(self.actions(), [])

    def test_passwords_cards_and_terminals_are_left_to_the_person(self):
        cases = (
            ('Dişçiden randevu al, adım Ali', act('type', element=2, text='Ali'), 'password',
             "'Şifre' bir parola alanı"),
            ('Dişçiden randevu al, adım Ali', act('type', element=3, text='Ali'), 'secret_field',
             "'Kart numarası' alanını ben doldurmam"),
            ('Dişçiden randevu al, adım Ali', act('type', element=6, text='Ali'), 'terminal', 'Uçbirime yazdırmam'),
            ('Randevu al, kart numaram 4111 1111 1111 1111', act('type', element=0, text='4111 1111 1111 1111'),
             'secret', dt.SAY_SECRET),
            ('Randevu al, TC kimlik numaram 12345678901', act('type', element=1, text='12345678901'), 'secret',
             dt.SAY_SECRET),
            ('Formu doldur, şifrem elma armut', act('type', element=0, text='elma armut'), 'secret', dt.SAY_SECRET),
        )
        for said, reply, code, say in cases:
            c = self.control(reply)
            got = c.handle(said)
            self.assertEqual(got['desk']['error'], code, said)
            self.assertIn(say, got['answer'])
            self.assertEqual(len(self.planner.prompts), 1)                   # not argued with: the person types it
            self.assertEqual(self.actions(), [])
            self.assertIn("'devam'", got['answer'])
            self.assertEqual(c.task_status()['state'], 'paused')
        c = self.control(act('type', element=2, text='Ali'), act('press', element=4))
        c.handle('Dişçiden randevu al, adım Ali')
        self.assertEqual(c.handle('Devam')['confirm']['name'], 'Randevu Al')     # after the person typed it
        self.assertIn('1. type [2] "Şifre" -> refused: A password field is filled by the person, never by you.',
                      self.planner.prompts[1])                               # not proposed again blindly
        c = self.control(act('ask_user', question='Hangi saat?'))
        got = c.handle('Randevu al, kart numaram 4111 1111 1111 1111')
        self.assertTrue(got['answer'].startswith(START + dc.TASK_SECRET_NOTE))
        self.assertNotIn('4111', self.planner.prompts[0])                     # the planner never sees it

    def test_ask_user_then_the_answer_is_the_persons_word(self):
        c = self.control(act('ask_user', question='Adınız ve soyadınız ne?'), act('type', element=0, text='Ali Yılmaz'))
        got = c.handle('Randevu formunu doldur')
        self.assertEqual(got['answer'], START + 'Adınız ve soyadınız ne?')
        self.assertNotIn('confirm', got)
        self.assertEqual(c.task_status()['state'], 'ask')
        got = c.handle('Ali Yılmaz')
        self.assertEqual(got['answer'], "Sıradaki adım: 'Ad Soyad' alanına 'Ali Yılmaz' yazmak. " + ASK)
        self.assertIn('2. "Ali Yılmaz"', self.planner.prompts[1])
        self.assertIn('asked the person "Adınız ve soyadınız ne?" -> answered', self.planner.prompts[1])
        c = self.control(act('ask_user', question='Nereden başlayayım?'), act('press', element=5))
        c.handle('Randevu formunu doldur')
        self.assertEqual(c.handle('Ana sayfayı aç')['confirm']['name'], 'Ana sayfa')   # not a program: the task's
        self.assertIn('"Ana sayfayı aç"', self.planner.prompts[1])
        self.assertEqual(c.handle("Firefox'u aç")['confirm']['kind'], 'open')           # a program: one step

    def test_reading_the_screen_needs_no_yes_and_a_said_time_fits_the_form(self):
        def describe(jpeg, prompt, schema):
            return json.dumps({'answer': 'Boş saatler: 10.00 ve 14.30.', 'dialog': False})
        c = self.control(act('read_screen'), act('ask_user', question='Hangi saati istersiniz?'),
                         act('type', element=7, text='14:30'), describe=describe)
        got = c.handle('Dişçiden randevu al')
        self.assertEqual(got['answer'], START + 'Boş saatler: 10.00 ve 14.30. Hangi saati istersiniz?')
        got = c.handle("Saat 14.30'u seç")
        self.assertEqual(got['answer'], "Sıradaki adım: 'Saat' alanına '14:30' yazmak. " + ASK)
        c = self.control(act('read_screen'), describe=describe)               # looking again and again: it waits
        self.assertEqual(c.handle('Dişçiden randevu al')['answer'],
                         START + 'Boş saatler: 10.00 ve 14.30. ' + dc.TASK_PAUSE)

    def test_no_dur_cancel_idle_and_other_words(self):
        c = self.control(act('press', element=4))
        got = c.handle('Dişçiden randevu al')
        self.assertEqual(c.decline(got['confirm'], 'Hayır')['answer'], 'Tamam, yapmadım. ' + dc.TASK_PAUSE)
        self.assertEqual(c.task_status()['state'], 'paused')
        got = c.handle('Devam')                                             # look again, ask again
        self.assertEqual(got['confirm']['step'], 2)
        self.assertIn("-> not done: the person said no", self.planner.prompts[1])
        self.assertIsNone(c.handle('Saat kaç?'))                            # not for the task: it waits
        self.assertIsNone(c.handle('Ekranda ne var?')['desk'].get('task'))   # a one-step command keeps its way
        got = c.handle('Önce telefonu yaz')                                  # the person's own direction
        self.assertIn('"Önce telefonu yaz"', self.planner.prompts[-1])
        self.assertIn('-> not done: the person said something else', self.planner.prompts[-1])
        self.assertEqual(c.decline(got['confirm'], 'İptal')['answer'], 'Tamam, yapmadım; görevi bıraktım.')
        self.assertIsNone(c.task_status())
        self.assertEqual(self.actions(), [])
        got = c.handle('Dişçiden randevu al')
        self.assertEqual(c.handle('Dur.')['answer'], 'Görevi durdurdum.')
        self.assertEqual(c.execute(got['confirm'])['answer'], 'Bu görev adımı artık geçerli değil; bir şey yapmadım.')
        got = c.handle('Dişçiden randevu al')
        self.assertTrue(c.cancel_task())
        self.assertFalse(c.cancel_task())
        got = c.handle('Dişçiden randevu al')
        self.now[0] += dt.TASK_IDLE_S + 1                                    # five quiet minutes
        self.assertIsNone(c.handle('Devam'))
        self.assertIsNone(c.task_status())
        self.assertEqual(c.execute(got['confirm'])['answer'], 'Bu görev adımı artık geçerli değil; bir şey yapmadım.')
        self.assertEqual(self.actions(), [])

    def test_a_task_belongs_to_the_device_that_started_it(self):
        c = self.control(act('press', element=4))
        a = c.handle('Dişçiden randevu al', key='bileklik-A')
        for said in ('Devam', 'Ali Yılmaz', 'Dur', 'Hayır'):              # another wristband's words
            self.assertIsNone(c.handle(said, key='bileklik-B'), said)
        self.assertEqual(c.execute(a['confirm'], key='bileklik-B'),
                         {'answer': 'Bu görev adımı artık geçerli değil; bir şey yapmadım.', 'confirm': None})
        self.assertEqual(c.execute(a['confirm'])['answer'], 'Bu görev adımı artık geçerli değil; bir şey yapmadım.')
        self.assertEqual(c.decline(a['confirm'], 'İptal', key='bileklik-B')['answer'], 'Tamam, yapmadım.')
        self.assertFalse(c.cancel_task('bileklik-B'))
        self.assertEqual((c.task_status('bileklik-A')['state'], c.task_status('bileklik-B'), c.task_status()),
                         ('confirm', None, None))
        self.assertEqual(self.actions(), [])
        b = c.handle('Randevu formunu doldur', key='bileklik-B')           # its own task, A's goes on
        self.assertEqual(b['confirm']['step'], 1)
        self.assertEqual(c.execute(a['confirm'], key='bileklik-A')['confirm']['step'], 2)
        self.assertEqual(self.actions(), [('press', '0/2/4', 'Randevu Al', 'Firefox')])
        self.assertTrue(c.cancel_task('bileklik-A'))
        self.assertEqual(c.task_status('bileklik-B')['state'], 'confirm')
        self.assertEqual(c.handle('Dur', key='bileklik-B')['answer'], 'Görevi durdurdum.')

    def test_one_execute_stays_within_its_time(self):
        slow, sleeps, described = {'by': 0.0}, [], []

        def planner(jpeg, prompt, schema):
            self.now[0] += slow['by']
            return json.dumps(slow.get('reply') or act('press', element=4))

        def sleep(sec):
            sleeps.append(sec)
            self.now[0] += sec
        c = self.control()
        c.planner, c.sleep, c.settle = planner, sleep, {**dc.SETTLE_S, 'press': 30.0}
        c.describe = lambda *a: described.append(a) or json.dumps({'answer': 'x', 'dialog': False})
        got = c.handle('Dişçiden randevu al')
        slow['by'] = 25.0                                                    # the model answers too late
        out = c.execute(got['confirm'])
        self.assertEqual(out, {'answer': "'Randevu Al' basıldı. " + dc.TASK_LATE, 'confirm': None})
        self.assertEqual(sleeps, [dc.TASK_BUDGET_S - dc.PLAN_MIN_S])        # settling left time for the look
        self.assertEqual(len(self.actions()), 1)                             # the action itself was done
        self.assertEqual(c.task_status()['state'], 'paused')
        slow['by'] = 0.0
        self.assertEqual(c.handle('Devam')['confirm']['step'], 2)          # "devam" looks again
        for reply in (act('press', element=42), act('read_screen')):        # no second try, no extra look
            c = self.control()
            n = [0]

            def counting(jpeg, prompt, schema, reply=reply):
                n[0] += 1
                self.now[0] += 25.0
                return json.dumps(reply)
            c.planner, c.describe = counting, lambda *a: described.append(a) or '{}'
            self.assertEqual(c.handle('Dişçiden randevu al')['answer'], START + dc.TASK_LATE)
            self.assertEqual(n[0], 1)
        self.assertEqual(described, [])

    def test_a_hung_model_does_not_hold_the_request(self):
        release = threading.Event()
        self.addCleanup(release.set)
        calls = []

        def planner(jpeg, prompt, schema):
            calls.append(prompt)
            if len(calls) == 1:
                release.wait(5)                                              # a stuck model call
            return json.dumps(act('press', element=4))
        c = dc.DeskControl(planner=planner, atspi=FakeAtspi(elements=form(), press={'ok': True}), apps=APPS,
                           screenshot=_png, open_url=lambda u: None, sleep=lambda s: None, budget=0.3)
        t0 = time.monotonic()
        got = c.handle('Dişçiden randevu al')
        self.assertLess(time.monotonic() - t0, 2.0)
        self.assertEqual(got['answer'], START + dc.TASK_LATE)
        release.set()
        time.sleep(0.2)                                                      # the late answer arrives and is dropped
        self.assertEqual(c.task_status(), {'goal': 'Dişçiden randevu al', 'steps': 0, 'state': 'paused', 'max': 15})
        self.assertEqual(c.handle('Devam')['confirm']['step'], 1)

    def test_at_most_fifteen_steps(self):
        c = self.control(act('press', element=5))
        got = c.handle('Dişçiden randevu al')
        for _ in range(dt.MAX_STEPS - 1):
            got = c.execute(got['confirm'])
        self.assertEqual(got['confirm']['step'], dt.MAX_STEPS)
        got = c.execute(got['confirm'])
        self.assertEqual(got, {'answer': "'Ana sayfa' basıldı. 15 adımda bitiremedim; görevi bıraktım.",
                               'confirm': None})
        self.assertEqual((len(self.planner.prompts), len(self.actions())), (dt.MAX_STEPS, dt.MAX_STEPS))
        self.assertIsNone(c.task_status())

    def test_open_a_named_site_and_give_up_with_the_accessibility_hint(self):
        c = self.control(act('open_url', url='https://mhrs.gov.tr/'), act('give_up', reason='Sayfayı göremiyorum.'))
        got = c.handle("MHRS'den dişçi randevusu al")
        self.assertEqual(got['answer'], START + 'Sıradaki adım: mhrs.gov.tr sitesini tarayıcıda açmak. ' + ASK)
        self.assertEqual(self.opened, [])
        self.atspi.answers['elements'] = form(elements=[], enabled=False)
        out = c.execute(got['confirm'])
        self.assertEqual(self.opened, ['https://mhrs.gov.tr/'])
        self.assertEqual(out['answer'],
                         'mhrs.gov.tr açılıyor. Görevi bitiremedim: Sayfayı göremiyorum. ' + dc.ATSPI_OFF)

    def test_the_bridge_page_and_a_missing_model(self):
        c = self.control(atspi=FakeAtspi(elements=form(window='Rehber masa kamerası — Mozilla Firefox')))
        got = c.handle('Dişçiden randevu al')
        self.assertEqual(got['desk']['error'], 'own_page')
        self.assertEqual(self.planner.prompts, [])                          # never plans on its own page
        c = dc.DeskControl(atspi=FakeAtspi(), apps=APPS)
        self.assertIn('--vlm', c.handle('Dişçiden randevu al')['answer'])
        c = self.control(atspi=FakeAtspi(elements={'ok': False, 'error': 'no_active_window', 'enabled': False}))
        self.assertEqual(c.handle('Dişçiden randevu al')['answer'], f'{START}{dc.ATSPI_OFF} {dc.TASK_PAUSE}')

    def test_model_text_is_short_and_says_no_long_numbers(self):
        c = self.control(act('done', summary='Randevu alındı, takip no 4111 1111 1111 1111. ' + 'çok ' * 60))
        got = c.handle('Dişçiden randevu al')
        self.assertIn('takip no uzun bir numara', got['answer'])
        self.assertLessEqual(len(got['answer'].split()), 45)

    def test_one_step_site_and_enter(self):
        c = self.control()
        got = c.handle("mhrs.gov.tr'yi aç")
        self.assertEqual(got['answer'], 'mhrs.gov.tr sitesi tarayıcıda açılsın mı? Evet ya da hayır deyin.')
        self.assertEqual(self.opened, [])
        self.assertEqual(c.execute(got['confirm']), {'answer': 'mhrs.gov.tr açılıyor.', 'confirm': None})
        self.assertEqual(self.opened, ['https://mhrs.gov.tr/'])
        self.assertEqual(c.execute({'kind': 'url', 'url': 'http://x.com/'})['answer'], 'Bu adresi açmam.')
        got = c.handle("Enter'a bas")
        self.assertEqual(got['answer'], 'Enter yerine Diş Kliniği - Randevu içinde Randevu Al düğmesi basılsın mı? '
                                        'Evet ya da hayır deyin.')
        self.assertEqual(c.execute(got['confirm'])['answer'], 'Randevu Al basıldı.')
        self.assertEqual(self.atspi.calls[-1], ('press', '0/2/4', 'Randevu Al', 'Firefox'))
        one = [{'i': 0, 'path': [3], 'role': 'push button', 'name': 'Gönder', 'enabled': True},
               {'i': 1, 'path': [4], 'role': 'push button', 'name': 'Vazgeç', 'enabled': True}]
        c = self.control(atspi=FakeAtspi(elements=form(elements=one)))
        self.assertIn('Gönder düğmesi basılsın mı? Bu işlem geri alınamayabilir.', c.handle('Entere bas')['answer'])
        c = self.control(atspi=FakeAtspi(elements=form(elements=one[1:])))
        self.assertIn('bulamadım', c.handle("Enter'a bas")['answer'])


class HelperProcessTest(unittest.TestCase):
    def test_helper_output_is_parsed_and_failures_are_json(self):
        class P:
            stdout = b'noise\n{"ok": true, "enabled": false}\n'
        h = dc.AtspiHelper(run=lambda *a, **k: P())
        self.assertEqual(h('status'), {'ok': True, 'enabled': False})

        def boom(*a, **k):
            raise subprocess.TimeoutExpired('x', 1)
        self.assertEqual(dc.AtspiHelper(run=boom)('status'), {'ok': False, 'error': 'helper: TimeoutExpired'})

    @unittest.skipUnless(Path(dc.SYSTEM_PYTHON).exists(), 'sistem Python yok')
    def test_real_helper_refuses_bad_usage(self):
        got = dc.AtspiHelper()('nonsense')
        self.assertRegex(got.get('error') or '', r'^(?:usage$|no_atspi: )')      # the reason differs: no Atspi, or no PyGObject for this Python


@unittest.skipUnless(os.environ.get('REHBER_DESK_LIVE') == '1' and shutil.which('python3'),
                     'canlı AT-SPI denemesi: REHBER_DESK_LIVE=1 (ekranda küçük bir GTK penceresi açılır)')
class LiveAtspiTest(unittest.TestCase):
    """Kendi GTK3 penceremizde: düğmeyi adıyla bul ve bas, odaktaki alana yaz, parola alanına yazma."""
    WINDOW = r'''
import gi, sys
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib
w = Gtk.Window(title='REHBER AT-SPI denemesi')
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
entry = Gtk.Entry(); entry.set_name('alan'); entry.get_accessible().set_name('Not')
pw = Gtk.Entry(); pw.set_visibility(False); pw.get_accessible().set_name('Parola')
btn = Gtk.Button(label='Kaydet')
def clicked(b):
    print('CLICKED ' + entry.get_text(), flush=True)
btn.connect('clicked', clicked)
for x in (entry, pw, btn): box.pack_start(x, False, False, 2)
w.add(box); w.connect('destroy', Gtk.main_quit); w.show_all(); w.present(); entry.grab_focus()
GLib.timeout_add_seconds(25, Gtk.main_quit)
print('READY', flush=True)
Gtk.main()
'''

    def test_press_and_type_in_our_own_window(self):
        p = subprocess.Popen([dc.SYSTEM_PYTHON, '-c', self.WINDOW], stdout=subprocess.PIPE, text=True)

        def close():
            p.kill()
            p.wait(5)
            p.stdout.close()
        self.addCleanup(close)
        self.assertEqual(p.stdout.readline().strip(), 'READY')
        helper = dc.AtspiHelper()
        for _ in range(40):   # the compositor gives our window the keyboard
            f = helper('focus')
            if f.get('ok') and f.get('window') == 'REHBER AT-SPI denemesi':
                break
            time.sleep(0.25)
        else:
            self.skipTest(f'pencere etkin olmadı: {f}')
        self.assertEqual(helper('type', 'x', 'başka uygulama', 'Not'), {'ok': False, 'error': 'moved'})
        self.assertTrue(helper('type', 'çağrı ışık ', f['app'], 'Not')['ok'])   # Turkish letters, whole
        self.assertEqual(helper('read')['text'], 'çağrı ışık ')                 # "Yazdığımı oku" reads it back
        found = helper('find', 'Kaydet')
        self.assertTrue(found['matches'], found)
        m = found['matches'][0]
        self.assertTrue(helper('press', '/'.join(map(str, m['path'])), m['name'])['ok'])
        self.assertEqual(p.stdout.readline().strip(), 'CLICKED çağrı ışık')
        self.assertEqual(helper('press', '/'.join(map(str, m['path'])), 'Sil'), {'ok': False, 'error': 'moved'})


@unittest.skipUnless(os.environ.get('REHBER_DESK_LIVE') == '1' and shutil.which('python3'),
                     'canlı görev denemesi: REHBER_DESK_LIVE=1 (ekranda küçük bir GTK "randevu formu" açılır)')
class LiveTaskTest(unittest.TestCase):
    """Kendi GTK3 "randevu formu"muzda çok adımlı görev: sahte (betikli) planlayıcı, gerçek AT-SPI yardımcısı, her
    adım onaylı. Ekran görüntüsü sahtedir; planlayıcı yalnız bu pencerenin öğelerini seçer, yardımcı da uygulama adı
    tutmazsa hiçbir şeye basmaz / yazmaz."""
    TITLE = 'REHBER randevu formu denemesi'
    FORM = r"""
import sys
from gi.repository import GLib
GLib.set_prgname('rehber-randevu-denemesi')   # the application name AT-SPI gives: press/fill check it
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
w = Gtk.Window(title='REHBER randevu formu denemesi')
grid = Gtk.Grid(row_spacing=4, column_spacing=6, margin=8)
fields = {}
for row, label in enumerate(('Ad', 'Telefon', 'Tarih')):
    lab, e = Gtk.Label(label=label, xalign=0), Gtk.Entry()
    if label == 'Tarih':
        lab.set_mnemonic_widget(e)            # named only by its label (LABELLED_BY)
    else:
        e.get_accessible().set_name(label)
    grid.attach(lab, 0, row, 1, 1)
    grid.attach(e, 1, row, 1, 1)
    fields[label] = e
pw = Gtk.Entry()
pw.set_visibility(False)
pw.get_accessible().set_name('Parola')
grid.attach(Gtk.Label(label='Parola', xalign=0), 0, 3, 1, 1)
grid.attach(pw, 1, 3, 1, 1)
btn = Gtk.Button(label='Randevu al')
btn.connect('clicked', lambda b: print('BOOKED ' + '|'.join(fields[k].get_text() for k in ('Ad', 'Telefon', 'Tarih'))
                                       + '|' + pw.get_text(), flush=True))
grid.attach(btn, 1, 4, 1, 1)
long_btn = Gtk.Button(label='Uzun adlı düğme ' * 12)   # 192 characters: listed and checked cut at the same place
long_btn.connect('clicked', lambda b: print('LONG', flush=True))
grid.attach(long_btn, 1, 5, 1, 1)
w.add(grid)
w.connect('destroy', Gtk.main_quit)
w.show_all()
w.present()
fields['Ad'].grab_focus()
GLib.timeout_add_seconds(40, Gtk.main_quit)
print('READY', flush=True)
Gtk.main()
"""

    def open_form(self):
        p = subprocess.Popen([dc.SYSTEM_PYTHON, '-c', self.FORM], stdout=subprocess.PIPE, text=True)

        def close():
            p.kill()
            p.wait(5)
            p.stdout.close()
        self.addCleanup(close)
        self.assertEqual(p.stdout.readline().strip(), 'READY')
        helper = dc.AtspiHelper()
        for _ in range(40):   # the compositor gives our window the keyboard
            got = helper('elements')
            if got.get('ok') and got.get('window') == self.TITLE:
                return p, helper, got
            time.sleep(0.25)
        self.skipTest(f'pencere etkin olmadı: {got.get("window") if got.get("ok") else got}')

    def test_a_scripted_planner_fills_our_form_step_by_step(self):
        p, helper, listed = self.open_form()
        by_name = {e['name']: e for e in listed['elements']}
        self.assertEqual((by_name['Parola']['role'], by_name['Parola'].get('password')), ('password text', True))
        self.assertNotIn('value', by_name['Parola'])                       # a password's value is never read
        self.assertIs(by_name['Parola']['filled'], False)                   # only whether the person typed in it
        self.assertEqual(by_name['Tarih']['role'], 'text')                  # named through its label
        script = [('type', 'Ad', 'Ali Yılmaz'), ('type', 'Parola', 'Ali Yılmaz'), ('type', 'Telefon', '0532 123 45 67'),
                  ('type', 'Tarih', '17.12.2026'), ('press', 'Randevu al', None),
                  ('done', None, 'Randevu formu gönderildi.')]
        prompts = []

        def planner(jpeg, prompt, schema):
            prompts.append(prompt)
            if f'ACTIVE WINDOW: "{self.TITLE}"' not in prompt:     # never anything in another window
                return json.dumps({'action': 'give_up', 'reason': 'Başka bir pencere önde.'})
            idx = {name: int(i) for i, name in re.findall(r'^\[(\d+)\] [a-z ]+ "([^"]*)"', prompt, re.M)}
            kind, name, text = script.pop(0)
            if kind == 'done':
                return json.dumps({'action': 'done', 'summary': text}, ensure_ascii=False)
            return json.dumps({'action': kind, 'element': idx[name], **({'text': text} if text else {})},
                              ensure_ascii=False)
        c = dc.DeskControl(planner=planner, atspi=helper, apps=APPS, screenshot=_png, open_url=lambda u: None,
                           settle={'press': 0.3, 'type': 0.1}, today=datetime.date(2026, 12, 16))
        ask = 'Yapayım mı? Evet ya da hayır de.'
        got = c.handle('Rehber, randevu formunu doldur; adım Ali Yılmaz, telefonum 0532 123 45 67, tarih 17 Aralık')
        self.assertEqual(got['answer'], f"Görevi başlatıyorum; her adımı önce soracağım. Sıradaki adım: 'Ad' alanına "
                                        f"'Ali Yılmaz' yazmak. {ask}")
        out = c.execute(got['confirm'])                                     # "evet"
        self.assertEqual(out['answer'], "Yazıldı. 'Parola' bir parola alanı. Parolayı klavyeden kendiniz yazın; "
                                        "bitince 'devam' deyin.")
        self.assertIsNone(out['confirm'])
        self.assertIn(f'[{by_name["Ad"]["i"]}] text "Ad" value="Ali Yılmaz"', prompts[1])   # what was typed shows
        got = c.handle('Devam')
        self.assertEqual(got['answer'], f"Sıradaki adım: 'Telefon' alanına '0532 123 45 67' yazmak. {ask}")
        out = c.execute(got['confirm'])
        self.assertEqual(out['answer'], f"Yazıldı. Sıradaki adım: 'Tarih' alanına '17.12.2026' yazmak. {ask}")
        out = c.execute(out['confirm'])
        self.assertEqual(out['answer'], f"Yazıldı. Sıradaki adım: 'Randevu al' düğmesine basmak. {ask}")
        out = c.execute(out['confirm'])
        self.assertEqual(out, {'answer': "'Randevu al' basıldı. Görev bitti: Randevu formu gönderildi.",
                               'confirm': None})
        self.assertEqual(p.stdout.readline().strip(), 'BOOKED Ali Yılmaz|0532 123 45 67|17.12.2026|')
        self.assertEqual((script, c.task_status()), ([], None))
        long_btn = next(e for e in helper('elements')['elements'] if e['name'].startswith('Uzun'))
        self.assertEqual(len(long_btn['name']), 120)
        self.assertTrue(helper('press', '/'.join(map(str, long_btn['path'])), long_btn['name'], listed['app'])['ok'])
        self.assertEqual(p.stdout.readline().strip(), 'LONG')


def _png():
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (1920, 1080), (30, 30, 30)).save(buf, 'PNG')
    return buf.getvalue()


if __name__ == '__main__':
    unittest.main()
