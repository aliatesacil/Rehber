"""Jüriye dönük ekran (scripts/hardware/sunum.py, sunum.html) ve sergi sabahı denetimi (sergi_denetim.py, sergi.sh). Kart, ağ ve tarayıcı yok."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import unittest.mock
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tests/poc'), str(ROOT / 'scripts/hardware')]
import usb_read_bridge_test as ubt  # noqa: E402  (its FakeDevice)
import rehber_masa as masa  # noqa: E402
import sergi_denetim as check  # noqa: E402
import sunum  # noqa: E402

PAGE = sunum.PAGE.read_text(encoding='utf-8')


class PlanTest(unittest.TestCase):
    """Süre, sıra ve çözümler SERGI_GUNU.md'den gelir: belge bozulursa bu test kırılır, jüri önünde sayfa değil."""

    def test_the_guide_gives_ten_minutes_without_a_gap(self):
        steps = sunum.plan()['adimlar']
        self.assertEqual((steps[0]['bas'], steps[-1]['son']), (0, 600))
        self.assertTrue(all(a['son'] == b['bas'] for a, b in zip(steps, steps[1:])))
        self.assertTrue(all(s['ne'] and s['kim'] for s in steps))

    def test_every_fault_has_something_to_do(self):
        faults = sunum.plan()['ariza']
        self.assertGreaterEqual(len(faults), 8)
        self.assertTrue(all(f['belirti'] and f['cozum'] for f in faults))

    def test_a_result_that_was_not_measured_is_not_read_out(self):
        said = sunum.plan()['konusma']
        self.assertIn('Bir kutu seçer misiniz?', said)
        self.assertNotRegex(said, r'[⟦⟧]|Deney A')

    def test_markdown_becomes_plain_words(self):
        self.assertEqual(sunum.plain(' Kabloyu **çıkar** tak **[denendi]**; [jüri belgesi](x.md). `--vlm=` '), 'Kabloyu çıkar tak; jüri belgesi. --vlm=')
        self.assertEqual(sunum.plain('Eski komut: `.tools/x`, sonra **[denendi]**.'), 'Eski komut: .tools/x, sonra.')      # yol bozulmaz
        self.assertEqual(sunum.table('## A\n\nyazı\n| x | y |\n|---|---|\n| 1 | 2 |\n\n| 3 | 4 |\n## B\n| 5 |\n', 'A'), [['1', '2']])
        self.assertEqual(sunum.table('## A\n', 'B'), [])


class PageTest(unittest.TestCase):
    def test_nothing_from_outside_and_no_markup_from_answers(self):
        for bad in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function'):
            self.assertNotIn(bad, PAGE)
        self.assertEqual(re.findall(r'https?://', PAGE), [])

    def test_the_drawings_are_never_shown_without_their_label(self):
        box = PAGE.split('id="drawing"')[1].split('</section>')[0]
        self.assertIn('Sonraki tasarım: üretilmedi, ölçülmedi</h2>', box)
        self.assertNotIn('drawing-title', PAGE.split('<script>')[1])      # betik başlığı değiştiremez

    def test_its_questions_are_ones_that_were_tried(self):
        tried = sunum.GUIDE.read_text(encoding='utf-8').split('**Çalışan sorular')[1].split('\n\n')[0]
        for question in re.findall(r"'([^']+)'", re.search(r'const ASKS = \[(.*?)\]', PAGE).group(1)):
            self.assertIn(f'"{question}"', tried)

    def test_the_keys_are_the_ones_on_the_buttons_and_s_stays_with_the_other_page(self):
        keys = re.search(r"const KEYS = \{(.*?)\};", PAGE, re.S).group(1)
        bound = set(re.findall(r"(?:^|[ ,])([a-z]): ", keys))
        self.assertEqual(bound, {k.lower() for k in re.findall(r'<kbd>([A-Z])</kbd>', PAGE)})
        self.assertNotIn('s', bound)
        guide = sunum.GUIDE.read_text(encoding='utf-8')
        for key in bound:
            self.assertIn(f'**{key.upper()}**', guide, 'tuş belgede anlatılmıyor')

    @unittest.skipUnless(shutil.which('node'), 'node yok')
    def test_a_value_the_readings_do_not_agree_on_is_not_shown(self):
        code = PAGE.split('<script>')[1].split('</script>')[0]
        row = re.search(r'^function readerRow.*?^}', code, re.S | re.M).group(0)
        kinds = re.search(r'^const KINDS.*$', code, re.M).group(0)
        out = subprocess.run(['node', '-e', kinds + row + '''
const make = tag => ({tag, kids: [], set textContent(t) { this.kids = [t]; }, append(...k) { this.kids.push(...k); }, setAttribute() {}});
globalThis.document = {createElement: make};
const words = e => typeof e === 'string' ? e : e.kids.map(words).join(' ');
for (const status of ['verified', 'conflict', 'unconfirmed']) console.log(words(readerRow({kind: 'dosage', value: '50 mg', status})));
'''], capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertIn('Doz bilgisi: 50 mg', out[0])
        for line in out[1:]:
            self.assertIn('söylemedi', line)
            self.assertNotIn('50', line)

    @unittest.skipUnless(shutil.which('node'), 'node yok')
    def test_only_what_the_answer_is_about_gets_a_row(self):
        """Köprü kutudaki bütün sayıları yollar; cevapta geçmeyene "söyledi" yazılıyordu (1 Ocak 2027)."""
        code = PAGE.split('<script>')[1].split('</script>')[0]
        parts = [re.search(p, code, re.S | re.M).group(0) for p in (r'^const KINDS[^\n]*', r'^function aboutThis.*?^}')]
        cases = [('20 film tablet.', 'dosage', '500 mg', 'verified', False), ('Doz 500 mg.', 'dosage', '500 mg', 'verified', True),
                 ('Doz 1500 mg.', 'dosage', '500 mg', 'verified', False), ('Doz 1500 mg, sonra 500 mg.', 'dosage', '500 mg', 'verified', True),
                 ('20 film tablet.', 'dosage', '50 mg', 'conflict', False), ('Doz bilgisi iki okumada farklı çıktı.', 'dosage', '50 mg', 'conflict', True),
                 ('Doz doğrulanamadı.', 'dosage', '50 mg', 'conflict', True), ('Fiyat iki okumada farklı çıktı.', 'price', '5 TL', 'conflict', True),
                 ('Son kullanma tarihi 05.2028.', 'price', '57,90 TL', 'verified', False)]
        data = json.dumps([[a, {'kind': k, 'value': v, 'status': s}] for a, k, v, s, _ in cases])
        out = subprocess.run(['node', '-e', '\n'.join(parts) + f'\nconsole.log(JSON.stringify({data}.map(([a, c]) => aboutThis(a, c))))'],
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), [c[-1] for c in cases])

    def test_it_says_no_internet_only_when_everything_is_here(self):
        class Part:
            def __init__(self, url=None):
                if url:
                    self.url = url

        def bridge(reader, stt=None, speech=None):
            return type('B', (), {'reader': reader, 'stt': stt, 'speech': speech})()
        here, away = Part('http://127.0.0.1:11434'), Part('http://192.168.1.5:11434')
        self.assertTrue(sunum.local(bridge(here, here, Part())))
        self.assertTrue(sunum.local(bridge(Part())))      # Tesseract: adresi yok
        for b in (bridge(away), bridge(here, away), bridge(here, here, away), bridge(masa.base.ServerReader('http://127.0.0.1:1', 'x'))):
            self.assertFalse(sunum.local(b))
        self.assertIn('plan.yerel && !s.web_on && !s.connectors', PAGE)

    @unittest.skipUnless(shutil.which('node'), 'node yok')
    def test_the_script_parses(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sunum.js'
            path.write_text(PAGE.split('<script>')[1].split('</script>')[0], encoding='utf-8')
            self.assertEqual(subprocess.run(['node', '--check', str(path)], capture_output=True, text=True).stderr, '')


class ServedTest(unittest.TestCase):
    """Gerçek HTTP, sahte kart: yeni adresler köprünün izin denetiminden geçer, eskiler aynı kalır."""

    def setUp(self):
        self.b = masa.DeskBridge(ubt.FakeDevice('ok'), lambda jpeg, question=None: {'ok': True, 'answer': 'okundu'}, log=lambda *a: None, read_timeout=3)
        self.b.steady_wait = 0
        threading.Thread(target=self.b.pump, daemon=True).start()
        self.addCleanup(self.b.stop.set)
        self.opened = []
        with unittest.mock.patch.object(masa.base, 'say', lambda *a: None), unittest.mock.patch.object(masa.webbrowser, 'open', self.opened.append):
            self.srv = masa.serve_pages(self.b, 0, open_at='/sunum')
            ubt.wait_until(lambda: self.opened)
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.base = f'http://127.0.0.1:{self.srv.server_address[1]}'

    def get(self, path, **headers):
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base + path, headers=headers), timeout=5) as r:
                return r.status, r.headers.get('Content-Type'), r.read()
        except urllib.error.HTTPError as e:
            return e.code, None, e.read()

    def test_the_browser_is_opened_at_the_jury_screen(self):
        self.assertEqual(self.opened, [self.base + '/sunum'])

    def test_the_page_gets_this_runs_token(self):
        code, kind, body = self.get('/sunum')
        self.assertEqual((code, kind), (200, 'text/html; charset=utf-8'))
        self.assertIn(self.srv.token, body.decode())
        self.assertNotIn('__BRIDGE_TOKEN__', body.decode())
        self.assertEqual(self.get('/sunum?notlar')[0], 200)

    def test_another_site_gets_nothing(self):
        for path in ('/sunum', '/sunum/plan', '/sunum/cizim/kasa.png'):
            self.assertEqual(self.get(path, Host='kotu.example')[0], 403, path)
            self.assertEqual(self.get(path, Origin='http://kotu.example')[0], 403, path)

    def test_only_the_listed_drawings_are_served(self):
        for name, path, _ in sunum.DRAWINGS:
            self.assertTrue(path.is_file(), path)
            code, kind, body = self.get(f'/sunum/cizim/{name}.png')
            self.assertEqual((code, kind, body), (200, 'image/png', path.read_bytes()))
        for bad in ('/sunum/cizim/../../README.md', '/sunum/cizim/yok.png', '/sunum/cizim/', '/sunum/x', '/sunumx'):
            self.assertEqual(self.get(bad)[0], 404, bad)

    def test_the_bridges_own_pages_stay(self):
        self.assertIn('Rehber masa kamerası', self.get('/')[2].decode())
        self.assertEqual(self.get('/status')[0], 200)
        self.assertEqual(self.get('/last.jpg')[0], 403)      # belirteçsiz fotoğraf yok

    def test_a_broken_guide_does_not_take_the_screen_down(self):
        with unittest.mock.patch.object(sunum, 'plan', side_effect=ValueError('bozuk')):
            code, _, body = self.get('/sunum/plan')
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)['adimlar'], [])
        self.assertIn('okunamadı', json.loads(body)['hata'])


class MorningTest(unittest.TestCase):
    def supply(self, **kinds):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name, files in kinds.items():
            d = Path(tmp.name) / name
            d.mkdir()
            for k, v in files.items():
                (d / k).write_text(v + '\n', encoding='ascii')
        return check.power(tmp.name)

    def test_power(self):
        battery, mouse = {'type': 'Battery', 'capacity': '81', 'status': 'Discharging'}, {'type': 'Battery', 'scope': 'Device', 'capacity': '9', 'status': 'Discharging'}
        self.assertEqual(self.supply(AC={'type': 'Mains', 'online': '0'}, BAT0=battery)[0], check.STOP)
        self.assertEqual(self.supply(AC={'type': 'Mains', 'online': '1'}, BAT0=battery)[0], check.OK)
        self.assertEqual(self.supply(ucsi={'type': 'USB', 'online': '1'}, BAT0=battery)[0], check.OK)      # USB-C şarj
        self.assertEqual(self.supply(fare=mouse)[0], check.OK)                                            # masaüstü; farenin pili sayılmaz

    def test_card(self):
        self.assertEqual(check.card([])[0], check.STOP)
        self.assertEqual(check.card([('/dev/ttyS0', None)])[0], check.STOP)                               # yerleşik port kart değildir
        with unittest.mock.patch.object(check.os, 'access', lambda p, m: False):
            self.assertIn('dialout', check.card([('/dev/ttyUSB0', 1)])[1])
        with unittest.mock.patch.object(check.os, 'access', lambda p, m: True):
            self.assertEqual(check.card([('/dev/ttyUSB0', 1)]), (check.OK, '/dev/ttyUSB0'))
            self.assertEqual(check.card([('/dev/ttyUSB0', 1), ('/dev/ttyACM0', 1)])[0], check.LOOK)
            self.assertEqual(check.card([('/dev/ttyUSB0', 1), ('/dev/ttyUSB1', 0x1A86)])[1].split()[0], '/dev/ttyUSB1')      # köprü de onu seçer
            self.assertEqual(check.card([('/dev/ttyUSB0', 1), ('/dev/x', 1)], given='/dev/x')[1].split()[0], '/dev/x')

    def test_the_local_model(self):
        def closed(url):
            raise ConnectionRefusedError
        self.assertIn('systemctl start ollama', check.model(fetch=closed)[1])
        self.assertEqual(check.model('m', fetch=lambda u: {'models': [{'name': 'baska'}]})[0], check.STOP)
        self.assertEqual(check.model('m', fetch=lambda u: {'models': [{'name': 'm'}]})[0], check.OK)
        none = lambda u: {'models': []}  # noqa: E731
        self.assertEqual(check.graphics(lambda *a: '8192, 400', none)[0], check.OK)
        self.assertEqual(check.graphics(lambda *a: '8192, 3000', none), (check.LOOK, '5,2 GB boş, model 6,6 ister. Ekran kartını kullanan programları kapatın'))
        self.assertEqual(check.graphics(lambda *a: '8192, 7900', lambda u: {'models': [1]})[0], check.OK)  # dolu, çünkü model orada
        self.assertEqual(check.graphics(lambda *a: None, none)[0], check.HAND)

    def test_sound_screen_and_network(self):
        there = lambda: print  # noqa: E731
        for out, want in (('Volume: 0.80', check.OK), ('Volume: 0.20', check.LOOK), ('Volume: 0.80 [MUTED]', check.STOP), (None, check.HAND)):
            self.assertEqual(check.sound(lambda *a, o=out: o, there)[0], want, out)
        for idle, locked, want in (('uint32 0', 'false', check.OK), ('uint32 300', 'false', check.LOOK), ('uint32 0', 'true', check.LOOK), (None, None, check.HAND)):
            self.assertEqual(check.lock(lambda *a, i=idle, k=locked: i if a[-1] == 'idle-delay' else k)[0], want, idle)
        for out, want in (('disabled', check.OK), ('enabled', check.LOOK), (None, check.HAND)):
            self.assertEqual(check.wifi(lambda *a, o=out: o)[0], want)

    def test_the_spare_mode_does_not_ask_for_the_model(self):
        names = [n for n, _ in check.checks()]
        for spare in (['--vlm='], ['--vlm', '']):
            self.assertEqual([n for n in names if n not in [m for m, _ in check.checks(spare)]], ['Görsel model', 'Ekran kartı'], spare)
        self.assertEqual([n for n, _ in check.checks(['--vlm', 'baska'])], names)
        self.assertEqual(set(names) - {n for n, _ in check.checks(['--no-voice', '--stt', 'off', '--http', '8091'])}, {'Seslendirme', 'Dinleme'})

    def test_one_broken_check_does_not_hide_the_others_and_the_worst_comes_first(self):
        def broken():
            raise OSError('x')
        found = check.examine([('A', lambda: (check.OK, 'a')), ('B', broken), ('C', lambda: (check.STOP, 'c'))])
        self.assertEqual([r[1] for r in found], [check.OK, check.HAND, check.STOP])
        lines = check.report(found).splitlines()
        self.assertTrue(lines[0].startswith('DUR') and lines[-1].startswith('1 şey'))
        self.assertEqual(check.report([('A', check.OK, 'a')]).splitlines()[-1], 'Hazır.')

    def launch(self, ready, *argv, awake=True):
        """sergi.sh, sahte python3 ve systemd-inhibit ile: hangi komutlar verildi?"""
        with tempfile.TemporaryDirectory() as tmp:
            log, tools = Path(tmp) / 'log', Path(tmp) / 'repo/scripts/hardware'
            tools.mkdir(parents=True)
            shutil.copy(ROOT / 'scripts/hardware/sergi.sh', tools)
            for name, body in (('python3', f'echo "$@" >> {log}\ncase "$1" in *denetim*) exit {0 if ready else 1};; esac'),
                               ('systemd-inhibit', f'{"" if awake else "exit 1"}\necho inhibit >> {log}\nwhile [[ $1 == --* ]]; do shift; done\nexec "$@"')):
                (Path(tmp) / name).write_text('#!/bin/bash\n' + body + '\n')
                (Path(tmp) / name).chmod(0o755)
            code = subprocess.run(['bash', str(tools / 'sergi.sh'), *argv], stdin=subprocess.DEVNULL, capture_output=True,
                                  env={**os.environ, 'PATH': f'{tmp}:{os.environ["PATH"]}'}, timeout=20).returncode
            return code, log.read_text().split('\n')[:-1]

    def test_one_command_checks_keeps_awake_and_opens(self):
        checked, opened = 'scripts/hardware/sergi_denetim.py --vlm=', 'scripts/hardware/rehber_masa.py --sergi --ac --vlm='
        self.assertEqual(self.launch(True, '--vlm='), (0, [checked, 'inhibit', 'inhibit', opened]))      # önce denenir, sonra onunla açılır
        self.assertEqual(self.launch(True, '--vlm=', awake=False), (0, [checked, opened]))                # uyku engellenemese de gösteri açılır
        self.assertEqual(self.launch(False), (1, ['scripts/hardware/sergi_denetim.py']))      # uçbirim yokken soramaz: açmaz


if __name__ == '__main__':
    unittest.main()
