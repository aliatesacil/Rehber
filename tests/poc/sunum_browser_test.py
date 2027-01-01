"""Jüri ekranı (scripts/hardware/sunum.html) gerçek bir başsız Firefox'ta, sahte kartla. Firefox yoksa atlanır (≈40 sn).

Sergi dizüstünün tarayıcısı Firefox'tur. Ses çalan testler bir ses çıkışı ister (sanal da olur): yoksa kalırlar."""
import io
import math
import struct
import sys
import threading
import time
import unittest
import unittest.mock
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tests/poc'), str(ROOT / 'scripts/hardware')]
import usb_read_bridge_test as ubt  # noqa: E402
import rehber_masa as masa  # noqa: E402
from firefox_bidi import Firefox, find_firefox  # noqa: E402

LABEL = 'Son kullanma tarihi 05.2028. Doz 500 mg.'
ALL = [{'kind': 'expiry', 'value': '05.2028', 'status': 'verified'}, {'kind': 'dosage', 'value': '500 mg', 'status': 'verified'},
       {'kind': 'price', 'value': '57,90 TL', 'status': 'verified'}]


def tone(seconds):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b''.join(struct.pack('<h', int(3000 * math.sin(i / 6))) for i in range(int(16000 * seconds))))
    return buf.getvalue()


@unittest.skipUnless(find_firefox() and ubt._have_pil(), 'Firefox ya da Pillow yok')
class JuryScreenTest(unittest.TestCase):
    def setUp(self):
        self.next, self.delay, self.voiced, self.length = {}, 0.3, [], 0.2
        self.dev = ubt.FakeDevice('ok')
        self.b = masa.DeskBridge(self.dev, self.read, log=lambda *a: None, read_timeout=6)
        self.b.steady_wait, self.b.frame_wait = 0, 0.3
        self.b.speech = lambda text, slow=False: self.voiced.append(text) or tone(self.length)
        threading.Thread(target=self.b.pump, daemon=True).start()
        self.addCleanup(self.b.stop.set)
        with unittest.mock.patch.object(masa.base, 'say', lambda *a: None):
            self.srv = masa.serve_pages(self.b, 0)
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.url = f'http://127.0.0.1:{self.srv.server_address[1]}/sunum'
        self.dev.live(ubt.JPEG)

    def read(self, jpeg, question=None):
        time.sleep(self.delay)
        return {'ok': True, 'answer': LABEL, 'checked': ALL, 'question': question, **self.next}

    def open(self, path=''):
        ff = Firefox()
        ff.__enter__()
        self.addCleanup(ff.__exit__, None, None, None)
        ff.go(self.url + path)
        self.assertTrue(ff.wait('plan.adimlar.length > 0 && !first', 10))
        return ff

    def answer(self, ff, key, words):
        ff.keys(key)
        self.assertTrue(ff.wait(f"!working && document.getElementById('answer').textContent.includes({words!r})", 10), words)

    def rows(self, ff):
        return ff.js("return [...document.querySelectorAll('#readers li')].map(li => li.innerText.replace(/\\s+/g, ' '))")

    def test_a_visit(self):
        ff = self.open()
        self.assertEqual(ff.js("return document.getElementById('where').textContent"), 'Bu bilgisayarda çalışıyor, internet kullanmıyor')
        self.answer(ff, ' ', '05.2028')
        rows = self.rows(ff)
        self.assertEqual(len(rows), 2, rows)      # fiyat bu cevapta söylenmedi: "söyledi" denmez
        self.assertTrue(all('söyledi' in r for r in rows) and '500 mg' in ' '.join(rows))
        self.next = {'answer': '20 film tablet.'}
        self.answer(ff, '3', '20 film tablet')
        self.assertEqual(self.rows(ff), [])
        self.next = {'answer': 'Son kullanma tarihi 05.2028. Doz bilgisi iki okumada farklı çıktı, bu yüzden söylemiyorum.',
                     'checked': [ALL[0], {'kind': 'dosage', 'value': '50 mg', 'status': 'conflict'}, ALL[2]]}
        self.answer(ff, '1', 'söylemiyorum')
        rows = ' '.join(self.rows(ff))
        self.assertIn('söylemedi', rows)
        self.assertNotIn('50 mg', ff.js('return document.body.innerText'))
        self.assertTrue(ff.wait('!voice', 5))
        # Esc kaldırır, eski cevap geri gelmez ve yeniden söylenmez
        said = len(self.voiced)
        ff.js('escape()')
        time.sleep(1)
        self.assertIn('Bir kutu seçin', ff.js("return document.getElementById('answer').textContent"))
        self.assertEqual(len(self.voiced), said)
        # Çizim yalnız etiketiyle; yeni okuma onu kapatır
        ff.keys('t')
        self.assertTrue(ff.wait("!document.getElementById('drawing').hidden"))
        self.assertIn('üretilmedi, ölçülmedi', ff.js("return document.getElementById('drawing').innerText"))
        self.answer(ff, ' ', 'söylemiyorum')
        self.assertTrue(ff.js("return document.getElementById('drawing').hidden"))
        self.assertEqual(ff.console_errors(), [])

    def test_stop_ends_the_reading_and_the_voice(self):
        ff = self.open()
        self.length = 6
        self.answer(ff, ' ', '05.2028')
        self.assertTrue(ff.wait('voice && !voice.paused', 5), 'ses başlamadı')
        ff.keys('d')
        self.assertTrue(ff.wait('!voice', 2), 'D sesi kesmedi')
        self.delay = 4
        ff.keys(' ')
        self.assertTrue(ff.wait("document.getElementById('answer').textContent.includes('okuyor')", 5))
        ff.keys('d')
        self.assertTrue(ff.wait("!working && document.getElementById('answer').textContent.startsWith('Bir kutu')", 3))

    def test_leaving_the_full_screen_with_esc_also_stops_the_voice(self):
        """Tam ekranda Esc'i tarayıcı kendine saklar, sayfa yalnız `fullscreenchange` görür (1 Ocak 2027'de sanal ekranda gerçek
        tuşlarla denendi). Başsız Firefox tam ekran açmadığı için burada o olay gönderilir."""
        ff = self.open()
        self.length = 8
        self.answer(ff, ' ', '05.2028')
        self.assertTrue(ff.wait('voice && !voice.paused', 5))
        ff.js("leaving = true; document.dispatchEvent(new Event('fullscreenchange'))")      # F: yalnız tam ekrandan çıkar
        self.assertTrue(ff.js('return !!voice'))
        ff.js("document.dispatchEvent(new Event('fullscreenchange'))")
        self.assertTrue(ff.wait('!voice', 2), 'ses sürüyor')

    def test_forgetting_elsewhere_clears_this_screen(self):
        ff = self.open()
        self.answer(ff, ' ', '05.2028')
        self.assertTrue(ff.wait("!document.getElementById('caption').hidden", 5))
        self.b.forget()
        self.assertTrue(ff.wait("shown === null && document.getElementById('answer').textContent.startsWith('Bir kutu')", 3))
        self.assertNotIn('05.2028', ff.js('return document.body.innerText'))
        self.assertTrue(ff.js("return document.getElementById('caption').hidden"))      # okunan kare değil, canlı görüntü

    def test_the_notes_window_drives_the_jurys(self):
        ff = self.open()
        # Aynı tarayıcıda ikinci pencere yerine çerçeve: BroadcastChannel ve localStorage aynı kökendedir
        ff.js("const f = document.createElement('iframe'); f.id = 'not'; f.src = '/sunum?notlar'; document.body.append(f)")
        press = ("document.getElementById('not').contentDocument.dispatchEvent("
                 "new (document.getElementById('not').contentWindow.KeyboardEvent)('keydown', {key: %r, bubbles: true}))")
        if not ff.wait("document.getElementById('not').contentDocument.getElementById('steps') && "
                       "document.getElementById('not').contentDocument.getElementById('steps').children.length > 0", 5):
            self.skipTest('sayfa çerçeveye alınmıyor')
        ff.js(press % 'h')
        self.assertTrue(ff.wait('sound === false', 2), 'H jüri ekranını susturmadı')
        ff.js(press % 'h')
        self.assertTrue(ff.wait('sound === true', 2))
        ff.js(press % 't')
        self.assertTrue(ff.wait("!document.getElementById('drawing').hidden", 2), 'çizim jüriye açılmadı')
        ff.js(press % 'd')
        self.assertTrue(ff.wait("document.getElementById('drawing').hidden", 2))

    def test_the_fault_goes_when_the_cable_is_back(self):
        ff = self.open()
        with self.b.cond:
            self.b.link['up'] = False
        self.assertTrue(ff.wait("document.getElementById('notes-open').classList.contains('alert')", 3))
        self.assertIn('Kabloyu çıkar tak', ff.js("return document.getElementById('fault').textContent"))
        with self.b.cond:
            self.b.link['up'] = True
        self.assertTrue(ff.wait("!document.getElementById('notes-open').classList.contains('alert')", 3), 'arıza satırı kaldı')


if __name__ == '__main__':
    unittest.main()
