"""Masa köprüsü sayfası (scripts/hardware/bridge_page.html) gerçek bir başsız Firefox'ta.

Mikrofon yolu (AudioWorklet, 16 kHz, örtüşme), konuşma algılama, sesli cevap, Escape, odak ve köprü yeniden başlayınca
olanlar sahte kartla denenir. Firefox yoksa atlanır; mikrofon sahtedir, ses çıkmaz, ağ kapalıdır.
Sahte ses gerçek zamanda çalındığı için ≈65 sn sürer; sayfanın hesap yapan bölümü (yeniden örnekleme, konuşma algılama)
bridge_page_test.py'de tarayıcısız, sanal saatle bir saniyede sınanır.
"""
import io
import math
import os
import queue
import struct
import sys
import threading
import time
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/poc'))
import usb_read_bridge_test as ubt  # noqa: E402  (its FakeDevice and the bridge module)
from firefox_bidi import Firefox, find_firefox  # noqa: E402

ub = ubt.ub
PAGE = Path(os.environ.get('REHBER_BRIDGE_PAGE') or ub.PAGE_FILE)   # an older page, to see these tests fail on it

try:
    import numpy as np
except ImportError:
    np = None
ESC, TAB = '\ue00c', '\ue004'


class FakeStt:
    """The recogniser: keeps the WAVs, answers `text` after `delay` seconds."""
    state, error, info = 'ready', None, {}

    def __init__(self):
        self.wavs, self.text, self.delay = [], '', 0.0

    def __call__(self, wav):
        self.wavs.append(wav)
        text = self.text
        time.sleep(self.delay)
        return {'ok': bool(text), 'text': text, 'reason': 'ok' if text else 'empty', 'ms': 1}


def tone_wav(seconds=1.2, rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b''.join(struct.pack('<h', int(6000 * math.sin(i / 6))) for i in range(int(seconds * rate))))
    return buf.getvalue()


def read_wav(data):
    with wave.open(io.BytesIO(data), 'rb') as w:
        x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float64) / 32768
        return x, w.getframerate(), w.getnchannels(), w.getsampwidth()


def level_db(x, rate, hz):
    """Level of one frequency (dBFS, sine peak = 0)."""
    n = np.arange(len(x))
    w = np.hanning(len(x))
    return 20 * np.log10(2 * abs(np.sum(x * w * np.exp(-2j * np.pi * hz * n / rate))) / np.sum(w) + 1e-12)


# Sound for the page's microphone: a MediaStream from the page's own AudioContext. segs: [[ms, {Hz: amplitude}], ...].
SOUND_JS = """
window.sound = async (segs, rate) => {
  if (rate) { audioCtx = new AudioContext({sampleRate: rate}); micWorklet = null; }
  const ctx = ensureAudioCtx(), n = ms => Math.round(ctx.sampleRate * ms / 1000);
  const total = segs.reduce((s, x) => s + n(x[0]), 0), b = ctx.createBuffer(1, total, ctx.sampleRate);
  const d = b.getChannelData(0);
  let at = 0;
  for (const [ms, tones] of segs) {
    for (let i = 0; i < n(ms); i++, at++) {
      let v = (Math.random() - .5) * 0.002;
      for (const hz in tones) v += tones[hz] * Math.sin(2 * Math.PI * hz * at / ctx.sampleRate);
      d[at] = v;
    }
  }
  window.dest = ctx.createMediaStreamDestination();
  window.source = ctx.createBufferSource();
  source.buffer = b;
  source.connect(dest);
  return dest.stream;
};
"""
SPEECH = {300: .12, 1000: .12, 3000: .08}


@unittest.skipUnless(find_firefox() and np is not None, 'Firefox ya da numpy yok')
class BrowserPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ff = Firefox()
        cls.ff.__enter__()
        cls.addClassCleanup(cls.ff.__exit__, None, None, None)
        cls.old_page, ub.PAGE_FILE = ub.PAGE_FILE, PAGE
        cls.addClassCleanup(setattr, ub, 'PAGE_FILE', cls.old_page)

    def setUp(self):
        jpeg = ubt.JPEG
        if ubt._have_pil():
            from PIL import Image
            buf = io.BytesIO()
            Image.new('RGB', (64, 48), (120, 130, 140)).save(buf, 'JPEG')
            jpeg = buf.getvalue()
        self.dev = ubt.FakeDevice('ok', jpeg=jpeg)
        self.dev.out = queue.Queue()
        self.dev.out.put(b'\n#RehberUsbRead psram=1\n#ready\n' + ubt.CAP_LINE + ubt.rfrm(jpeg))
        self.gate = threading.Event()
        self.gate.set()
        self.b = ub.Bridge(self.dev, self.read, log=lambda *a: None)
        self.b.steady_wait = 0
        self.b.stt = self.stt = FakeStt()
        self.b.speech = lambda text, slow=False: (self.voice_gate.wait(5), tone_wav(0.6))[1]
        self.voice_gate = threading.Event()
        self.voice_gate.set()
        self.addCleanup(self.b.stop.set)
        threading.Thread(target=self.b.pump, daemon=True).start()

        def feed():
            while not self.b.stop.wait(0.15):
                self.dev.live(jpeg)
        threading.Thread(target=feed, daemon=True).start()
        self.srv = ub.serve_http(self.b, 0)
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.addCleanup(self.gate.set)
        self.open()

    def read(self, jpeg):
        self.gate.wait(10)
        return {'ok': True, 'answer': 'Süt.'}

    def open(self):
        self.ff.go(f'http://127.0.0.1:{self.srv.server_address[1]}/')
        self.assertTrue(self.ff.wait('bridgeStatus && lastFrameAt > 0 && !camMissing()', 8))
        self.ff.js(SOUND_JS)

    def js(self, body, timeout=30):
        return self.ff.js(body, timeout)

    def wait(self, expr, seconds=5.0):
        return self.ff.wait(expr, seconds)

    def speak_in(self, segs, mode='ptt', rate=None):
        """Open the page's microphone on a made-up sound and let it play."""
        import json
        self.js(f"""const s = await sound({json.dumps(segs)}, {rate or 'null'});
            if (!await micOpen(s)) throw new Error('mikrofon açılmadı');
            mic.mode = '{mode}'; mic.armedAt = performance.now(); if ('{mode}' === 'hands') $('handsfree').checked = true;
            source.start();""")

    # ------------------------------------------------------------ microphone: 16 kHz, no aliasing
    def check_utterance(self, rate, via):
        # 11 kHz would fold to 5 kHz, 9 kHz to 7 kHz, if samples were simply dropped
        self.speak_in([[700, {}], [1000, {**SPEECH, 11000: .12, 9000: .12}], [1500, {}]], rate=rate)
        self.assertTrue(ubt.wait_until(lambda: self.stt.wavs, 8), 'söz sunucuya gitmedi')
        self.assertEqual(self.js('return [mic.via, audioCtx.sampleRate];') if via else None, via and [via, rate or 48000])
        x, sr, ch, width = read_wav(self.stt.wavs[0])
        self.assertEqual((sr, ch, width), (16000, 1, 2))
        self.assertAlmostEqual(len(x) / sr, 0.4 + 1.0 + 0.8, delta=0.12)   # before it, the sentence, the pause after it
        mid = x[int(.6 * sr):int(1.2 * sr)]
        for hz, amp in SPEECH.items():
            self.assertAlmostEqual(level_db(mid, sr, hz), 20 * math.log10(amp), delta=1.0, msg=f'{hz} Hz')
        for hz in (5000, 7000):
            self.assertLess(level_db(mid, sr, hz), 20 * math.log10(.12) - 50, f'{hz} Hz örtüşme')

    def test_worklet_sends_16_khz_without_aliasing(self):
        self.check_utterance(None, 'worklet')
        self.assertEqual(self.js('return [mic.stream, mic.node, $("talk").getAttribute("aria-pressed")];'),
                         [None, None, 'false'])   # push-to-talk is over: the microphone is closed

    def test_44100_hz_sound_card(self):
        self.check_utterance(44100, 'worklet')

    def test_script_processor_is_the_fallback(self):
        self.js("Object.defineProperty(BaseAudioContext.prototype, 'audioWorklet', {value: undefined, configurable: true});")
        self.check_utterance(None, 'script')

    def test_a_busy_page_loses_no_sound_in_the_worklet(self):
        # the live picture, a long history: the page's thread is blocked 150 ms in every 200 while the user speaks
        self.js("""window.jam = setInterval(() => { const t = performance.now(); while (performance.now() - t < 150); }, 200);""")
        self.speak_in([[700, {}], [2000, {1000: .12}], [1500, {}]])
        self.assertTrue(ubt.wait_until(lambda: self.stt.wavs, 12))
        self.js('clearInterval(jam);')
        x, sr, _, _ = read_wav(self.stt.wavs[0])
        mid = x[int(.6 * sr):int(2.2 * sr)]
        # a dropped block is a phase jump: the tone's own level falls below its power
        self.assertAlmostEqual(level_db(mid, sr, 1000), 20 * math.log10(.12), delta=0.3)

    # ------------------------------------------------------------ voice activity (unchanged rules, 16 kHz frames)
    def test_hands_free_waits_for_the_request_after_a_lone_word(self):
        self.speak_in([[700, {}], [400, SPEECH], [1200, {}], [900, SPEECH], [2600, {}]], mode='hands')
        self.assertTrue(ubt.wait_until(lambda: self.stt.wavs, 8))
        time.sleep(1.0)
        self.assertEqual(len(self.stt.wavs), 1)   # "Rehber … saat kaç?" is one sentence
        x, sr, _, _ = read_wav(self.stt.wavs[0])
        self.assertAlmostEqual(len(x) / sr, 0.4 + 0.4 + 1.2 + 0.9 + 0.8, delta=0.15)

    def test_push_to_talk_ends_after_the_usual_pause_and_silence_ends_it(self):
        self.speak_in([[700, {}], [400, SPEECH], [1200, {}], [900, SPEECH], [1500, {}]])
        self.assertTrue(ubt.wait_until(lambda: self.stt.wavs, 8))
        self.assertAlmostEqual(len(read_wav(self.stt.wavs[0])[0]) / 16000, 1.6, delta=0.15)
        self.js("VAD.pttWaitMs = 900;")
        self.speak_in([[4000, {}]])
        self.assertTrue(self.wait("mic.mode === null && $('said').textContent.startsWith('Ses duyulmadı')", 5))

    def test_deaf_while_the_page_itself_speaks(self):
        self.js("toneUntil = performance.now() + 2200;")   # the page's own sound plays
        self.speak_in([[700, {}], [1200, SPEECH], [2500, {}]], mode='hands')
        time.sleep(3.5)
        self.assertEqual(self.stt.wavs, [])

    def test_an_amplified_room_is_said(self):
        self.speak_in([[3000, {200: .2}]])
        self.assertTrue(self.wait("mic.mode === null && $('said').textContent.startsWith('Mikrofon çok gürültülü')", 5))

    # ------------------------------------------------------------ the microphone never stays open or deaf
    def test_two_quick_presses_open_one_microphone(self):
        self.js("""window.streams = [];
          navigator.mediaDevices.getUserMedia = async () => { await sleep(400); const s = await sound([[3000, {}]]); streams.push(s); return s; };
          $('talk').click(); $('talk').click(); $('handsfree').click();""")
        self.assertTrue(self.wait('mic.mode', 5))
        self.assertEqual(self.js('await sleep(500); return streams.length;'), 1)
        self.js("micStop();")
        self.assertEqual(self.js("return streams.map(s => s.getTracks()[0].readyState);"), ['ended'])

    def test_escape_while_the_permission_box_is_open(self):
        self.js("""window.streams = [];
          navigator.mediaDevices.getUserMedia = async () => { await sleep(700); const s = await sound([[3000, {}]]); streams.push(s); return s; };
          $('talk').click(); await sleep(200);""")
        self.ff.keys(ESC)
        self.js('await sleep(1200);')
        self.assertEqual(self.js("return [mic.mode, mic.stream, streams.map(s => s.getTracks()[0].readyState)];"),
                         [None, None, ['ended']])

    def test_a_failed_start_closes_the_microphone_again(self):
        self.js("""const s = await sound([[1000, {}]]); window.track = s.getTracks()[0];
          audioCtx.createMediaStreamSource = () => { throw new Error('farklı örnekleme hızı'); };
          window.ok = await micOpen(s); await sleep(60);""")
        self.assertEqual(self.js("return [ok, track.readyState, mic.stream, $('urgent-live').textContent];"),
                         [False, 'ended', None, 'Mikrofon açılamadı.'])

    def test_an_unplugged_microphone_is_said(self):
        self.speak_in([[5000, {}]], mode='hands')
        self.js("mic.stream.getAudioTracks()[0].dispatchEvent(new Event('ended')); await sleep(60);")
        self.assertEqual(self.js("return [mic.stream, $('handsfree').checked, $('urgent-live').textContent.slice(0, 26)];"),
                         [None, False, 'Mikrofondan ses gelmiyor. '])
        self.speak_in([[5000, {}]], mode='hands')
        self.js("mic.node.port.onmessage = null; mic.src.disconnect();")   # open, but not one frame comes
        self.assertTrue(self.wait("mic.stream === null", 6))

    def test_a_silent_recogniser_does_not_leave_the_microphone_deaf(self):
        self.js('VAD.hearMs = 600;')
        self.stt.delay = 2.0
        self.speak_in([[700, {}], [700, SPEECH], [3000, {}]], mode='hands')
        self.assertTrue(self.wait('!!mic.sending', 5))
        self.assertTrue(self.wait("!mic.sending && mic.mode === 'hands' && $('said').textContent.startsWith('Konuşma tanınamadı')", 3))

    def test_escape_takes_a_spoken_question_back(self):
        self.stt.delay, self.stt.text = 1.0, 'Saat kaç?'
        self.speak_in([[700, {}], [700, SPEECH], [3000, {}]])
        self.assertTrue(self.wait('!!mic.sending', 5))
        self.ff.keys(ESC)
        time.sleep(1.5)
        self.assertEqual(self.js("return [recent.length, $('said').textContent, mic.sending];"),
                         [0, 'Dinleme durduruldu.', None])

    def test_a_refused_sentence_is_an_error_not_an_empty_question(self):
        self.js("""window.fetch = (f => (u, o) => String(u).startsWith('/hear')
          ? Promise.resolve(new Response('{"ok":false,"error":"ses WAV değil"}', {status: 400})) : f(u, o))(window.fetch);""")
        self.speak_in([[700, {}], [700, SPEECH], [3000, {}]])
        self.assertTrue(self.wait("$('said').textContent.includes('ses WAV değil')", 5))

    # ------------------------------------------------------------ the spoken answer
    AUDIO_SPY = """window.played = []; document.addEventListener('playing', e => played.push(e.target), true);
        document.addEventListener('ended', e => e.target.wasEnded = true, true);
        window.sounding = () => [...document.querySelectorAll('audio')].filter(a => !a.paused).length;"""

    def test_every_answer_is_spoken_to_its_end(self):
        self.js(self.AUDIO_SPY + "$('voice').checked = true;")
        for i, q in enumerate(('Saat kaç?', 'Bugün günlerden ne?', 'Saat kaç?'), 1):
            self.js(f"await act('ask', '{q}');")
            self.assertTrue(self.wait(f"played.length === {i} && played[{i - 1}].wasEnded", 6), f'{i}. cevap')
        self.assertEqual(self.js("return [document.querySelectorAll('audio').length, voiceAudio, voiceLoading];"), [0, None, None])

    def test_escape_silences_an_answer_that_is_still_being_prepared(self):
        self.voice_gate.clear()   # Chatterbox takes seconds
        self.js(self.AUDIO_SPY + "await act('ask', 'Saat kaç?'); $('listen').click(); await sleep(200);")
        self.assertFalse(self.js("return $('stop').hidden;"))
        self.ff.keys(ESC)
        self.voice_gate.set()
        time.sleep(0.8)
        self.assertEqual(self.js("return [played.length, $('listen').textContent.trim()];"), [0, 'Dinle D'])

    def test_listen_then_slow_is_one_voice(self):
        self.voice_gate.clear()
        self.js(self.AUDIO_SPY + "await act('ask', 'Saat kaç?');")
        self.js("$('listen').click(); await sleep(60); $('listen-slow').click(); await sleep(60);")
        self.voice_gate.set()
        self.assertTrue(self.wait('played.length > 0', 4))
        time.sleep(0.3)
        self.assertEqual(self.js('return [played.length, sounding()];'), [1, 1])

    def test_a_voice_paused_from_outside_does_not_leave_the_microphone_deaf(self):
        self.js(self.AUDIO_SPY + "await act('ask', 'Saat kaç?'); $('listen').click();")
        self.assertTrue(self.wait('voiceAudio && played.length', 4))
        self.js("voiceAudio.pause();")   # a headset's pause button
        self.assertTrue(self.wait('!voiceAudio && !audioPlaying()', 3))

    def sentences(self, *made):
        """The bridge's real voice speaks sentence by sentence; made: one Event each, or an error to raise."""
        class Voice(ub.PiperVoice):
            def stream(self, text, rate_wpm=None, slow=False):
                for i, ready in enumerate(made):
                    if isinstance(ready, Exception):
                        raise ready
                    ready.wait(10)
                    yield tone_wav(0.5 + 0.1 * i)
        self.b.speech = Voice('piper', 'model')
        self.js(self.AUDIO_SPY)

    def test_the_first_sentence_plays_while_the_others_are_made(self):
        first, second = threading.Event(), threading.Event()
        first.set()
        self.sentences(first, second)
        self.js("await act('ask', 'Saat kaç?'); $('listen').click();")
        self.assertTrue(self.wait('played.length === 1 && played[0].wasEnded', 4), 'ilk cümle beklemedi')
        time.sleep(0.6)   # longer than the "paused from outside" rule waits
        self.assertTrue(self.js("return audioPlaying() && $('answer').classList.contains('speaking') && !$('stop').hidden;"))
        second.set()
        self.assertTrue(self.wait('played.length === 2 && !voiceAudio', 4), 'ikinci cümle söylenmedi')
        self.assertAlmostEqual(self.js('return played[1].duration;'), 0.6, delta=0.05)
        self.assertEqual(self.js("return document.querySelectorAll('audio').length;"), 0)

    def test_escape_between_two_sentences(self):
        first, second = threading.Event(), threading.Event()
        first.set()
        self.sentences(first, second)
        self.js("await act('ask', 'Saat kaç?'); $('listen').click();")
        self.assertTrue(self.wait('played.length === 1 && played[0].wasEnded', 4))
        self.ff.keys(ESC)
        second.set()
        time.sleep(0.8)
        self.assertEqual(self.js("return [played.length, voiceAudio, $('urgent-live').textContent];"), [1, None, 'Durduruldu.'])

    def test_a_voice_that_breaks_after_one_sentence_ends_there(self):
        first = threading.Event()
        first.set()
        self.sentences(first, RuntimeError('piper'))
        self.js("await act('ask', 'Saat kaç?'); $('listen').click();")
        self.assertTrue(self.wait('played.length === 1 && !voiceAudio && !audioPlaying()', 4))
        # the sentence that was not said may be the warning: never end as if the answer were complete
        self.assertTrue(self.wait("$('urgent-live').textContent.startsWith('Cevabın gerisi seslendirilemedi')", 2))

    # ------------------------------------------------------------ keyboard and screen reader
    def test_the_focus_stays_where_the_user_left_it(self):
        self.gate.clear()
        self.js("$('read').focus(); $('read').click(); await sleep(400);")
        self.assertTrue(self.js("return $('read').disabled;"))
        self.gate.set()
        self.assertTrue(self.wait("!busy && document.activeElement.id === 'read'", 5))
        self.gate.clear()
        self.js("$('read').click(); await sleep(400); $('stop').focus(); $('stop').click();")
        self.assertTrue(self.wait("!busy && document.activeElement.id === 'read'", 5))   # "Durdur" went away
        self.gate.set()
        # "Dinle" goes away while the next answer is made
        self.js("await act('ask', 'Saat kaç?'); $('listen').focus();")
        self.assertEqual(self.js('return document.activeElement.id;'), 'listen')
        self.gate.clear()
        self.js("act('read'); await sleep(700);")
        self.gate.set()
        self.assertTrue(self.wait("!busy && document.activeElement.id === 'listen'", 5))
        # a user who moved on is not pulled back
        self.js("$('tool-time').focus(); await sleep(600);")
        self.assertEqual(self.js('return document.activeElement.id;'), 'tool-time')
        for q in ('Saat kaç?', 'Bugün günlerden ne?'):
            self.js(f"await act('ask', '{q}');")
        self.js("const b = $('history').querySelectorAll('button')[1]; b.focus(); b.click();")
        self.assertIn('Saat kaç?', self.js('return document.activeElement.textContent;'))

    def test_the_instructions_dialog_keeps_focus_and_keys(self):
        self.b.settings.add_instruction('Önce tarihi söyle')
        self.b.settings.add_instruction('Kısa konuş')
        self.js("$('instr-open').click(); await sleep(400); $('instr-list').querySelector('button').focus(); await sleep(1300);")
        self.assertEqual(self.js("return document.activeElement.getAttribute('aria-label');"), 'Sil: Önce tarihi söyle.')
        self.ff.keys('r', 't')   # letters in a dialog are not the page's shortcuts
        time.sleep(0.5)
        self.assertEqual(self.js('return recent.length;'), 0)
        self.js("document.activeElement.click(); await sleep(700);")
        self.assertEqual(self.js("return [document.activeElement.getAttribute('aria-label'), $('instr-msg').textContent];"),
                         ['Sil: Kısa konuş.', 'Silindi: Önce tarihi söyle.'])

    def test_a_notice_is_read_once(self):
        self.js("""window.heard = [];
          for (const id of ['said', 'urgent-live']) new MutationObserver(() => {
            if ($(id).getAttribute('aria-live') !== 'off' && $(id).textContent) heard.push($(id).textContent); })
            .observe($(id), {childList: true, characterData: true, subtree: true});
          sayNow('Kamera görüntüsü yok.'); await sleep(700);""")
        self.assertEqual(self.js("return [heard, $('said').getAttribute('aria-live')];"), [['Kamera görüntüsü yok.'], 'polite'])

    # ------------------------------------------------------------ the bridge goes away and comes back
    def test_a_restarted_bridge_gets_its_page_back(self):
        port = self.srv.server_address[1]
        self.js("window.old = true; $('handsfree').checked = true;")
        self.srv.shutdown()
        self.srv.server_close()
        self.assertTrue(self.wait("$('offline').classList.contains('show')", 5))
        self.srv = ub.serve_http(self.b, port)   # a new run: a new token
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        end = time.monotonic() + 10
        while time.monotonic() < end:
            try:
                if self.js("return !window.old && bridgeStatus && lastFrameAt > 0;"):
                    break
            except Exception:   # noqa: BLE001  (between two pages)
                pass
            time.sleep(0.1)
        self.assertEqual(self.js("return [!!window.old, $('handsfree').checked];"), [False, False])
        self.assertTrue(self.wait("$('said').textContent.startsWith('Köprü yeniden başladı')", 4))
        self.assertTrue(self.js("await act('ask', 'Saat kaç?'); return recent[0].r.answer.startsWith('Saat ');"))

    def test_a_reload_does_not_show_a_switch_that_is_not_on(self):
        self.js("$('handsfree').checked = true;")
        self.ff.cmd('browsingContext.reload', {'context': self.ff.ctx, 'wait': 'complete'})
        self.assertFalse(self.js("return $('handsfree').checked;"))


if __name__ == '__main__':
    unittest.main()
