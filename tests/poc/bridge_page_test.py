"""Masa köprüsü sayfası (scripts/hardware/bridge_page.html), tarayıcısız: hızlı çekirdek.

Sayfanın hesap yapan bölümü (48/44,1 -> 16 kHz, konuşma algılama, WAV, uyandırma sözü penceresi) sayfadaki kodun
kendisidir; JavaScriptCore'da sanal saatle koşar (page_js.py), bu yüzden dakikalarca mikrofon bir saniyede sınanır.
Gerçek sayfa (AudioWorklet, sesli cevap, odak, Escape): bridge_page_browser_test.py, başsız Firefox, ≈65 sn.
"""
import math
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/poc'))
from page_js import LIB, PageJs  # noqa: E402

PAGE = Path(os.environ.get('REHBER_BRIDGE_PAGE') or ROOT / 'scripts/hardware/bridge_page.html')


class StaticPageTest(unittest.TestCase):
    page = PAGE.read_text(encoding='utf-8')

    def test_text_never_becomes_markup_and_nothing_is_loaded_from_outside(self):
        for bad in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function'):
            self.assertNotIn(bad, self.page)
        urls = set(re.findall(r'https?://[^\s\'"<>)]+', self.page))
        self.assertEqual({u for u in urls if 'www.w3.org' not in u}, set())

    def test_named_groups_have_a_role(self):   # aria-label on a bare div or canvas is not read by screen readers
        for tag in re.findall(r'<(?:div|canvas)\b[^>]*aria-label=[^>]*>', self.page):
            self.assertIn('role=', tag)
        for tag in re.findall(r'<dialog\b[^>]*>', self.page):
            self.assertIn('aria-labelledby=', tag)


# What the page's microphone code touches, and a clock that only moves with the sound.
STUBS = """
let clock = 1000, busy = false, voiceAudio = null, cueAudio = null, toneUntil = 0, camera = true;
const performance = {now: () => clock}, H = {}, sent = [], said = [], tones = [], acts = [], timers = [];
const elements = {};
const $ = id => elements[id] || (elements[id] = {checked: false, hidden: false, textContent: '', firstChild: {textContent: ''},
  style: {setProperty() {}}, classList: {toggle() {}}, setAttribute() {}, addEventListener() {},
  append(x) { this.textContent += x.textContent; }});
const document = {createElement: () => ({textContent: ''})};
const setTimeout = (f, ms) => timers.push([clock + ms, f]), clearTimeout = n => { timers[n - 1] = null; };
const setCaption = (cls, text) => { $('said').textContent = text; said.push(text); }, sayNow = text => said.push(text);
const playTone = f => tones.push(f), playCueClip = () => {}, updateStopButton = () => {}, stopVoice = () => {};
const stopEverything = () => said.push('DUR'), bridgeRestarted = () => {}, camMissing = () => !camera, act = (...a) => acts.push(a);
class AbortController { constructor() { this.signal = {aborted: false}; } abort() { this.signal.aborted = true; } }
class Blob { constructor(parts) { this.data = parts[0]; } }
let answer = {action: 'ignore'};
const fetch = async (url, options) => { sent.push([url, options.body.data]); return {status: 200, json: async () => answer}; };
"""
DRIVER = """
const pcm = i => Array.from(new Int16Array(sent[i][1], 44)), head = i => Array.from(new Uint8Array(sent[i][1], 0, 44));
let noise = 1, t = 0;
const random = () => { noise = (noise * 16807) % 2147483647; return noise / 2147483647 - .5; };   // the same room every run
function open(mode) {
  Object.assign(mic, {stream: {getTracks: () => []}, mode, armedAt: clock, pre: [], hist: [], inSpeech: false, calib: [], frames: []});
  $('handsfree').checked = mode === 'hands';
}
function sound(segments, rate = 16000, block = 128) {   // [[ms, {Hz: amplitude}], ...] through the page's own path
  const frames = new MicFrames(rate, f => { clock += 20; micFeed(f); });
  mic.rate = Math.min(rate, 16000);
  let part = new Float32Array(block), n = 0;
  for (const [ms, tones] of segments) for (let i = 0; i < rate * ms / 1000; i++, t++) {
    let v = random() * 0.002;
    for (const hz in tones) v += tones[hz] * Math.sin(2 * Math.PI * hz * t / rate);
    part[n++] = v;
    if (n === block) { frames.push(part); part = new Float32Array(block); n = 0; }
  }
}
"""
SPEECH = '{300: .12, 1000: .12, 3000: .08}'
BEFORE = 0.3      # kept from before the sentence: 0,4 s less the 5 loud frames that started it


@unittest.skipUnless(LIB, 'JavaScriptCore yok (libjavascriptcoregtk)')
class MicrophoneCoreTest(unittest.TestCase):
    page = PAGE.read_text(encoding='utf-8')
    script = page[page.index('<script>') + 8:page.rindex('</script>')]

    def setUp(self):
        self.js = PageJs()
        self.addCleanup(self.js.close)
        mic = re.search(r'^const mic = \{.*?\};$', self.script, re.S | re.M).group(0)
        speech = self.script[self.script.index('const VAD = {'):self.script.index('// ---- showing a result')]
        self.js.run(STUBS + mic + '\n' + speech + DRIVER)

    def hear(self, mode, *segments, extra=''):
        """Seconds of every sentence the page sent for this sound."""
        self.js.run(f"open('{mode}'); sound([{', '.join(segments)}]{extra});")
        return self.js.get('sent.map(s => (s[1].byteLength - 44) / 32000)')

    def test_the_whole_script_parses(self):
        self.js.check_syntax(self.script)

    def test_resampler(self):
        got = self.js.get("""(() => {
          const run = (rate, hz, block) => {
            const out = [], m = new MicFrames(rate, f => out.push(...f)), x = new Float32Array(rate);
            for (let i = 0; i < rate; i++) x[i] = Math.sin(2 * Math.PI * hz * i / rate);
            for (let i = 0; i < x.length; i += block) m.push(x.subarray(i, i + block));
            return out;
          };
          const rms = (a, f) => Math.sqrt(a.slice(800, 15000).reduce((s, v, i) => s + f(v, i + 800) ** 2, 0) / 14200);
          const res = {};
          for (const rate of [48000, 44100, 96000, 22050]) {
            res[rate] = {
              n: run(rate, 1000, 128).length,
              // the 1 kHz tone comes out as the same tone at the same time: no gain, no delay
              error: rms(run(rate, 1000, 128), (v, i) => v - Math.sin(2 * Math.PI * 1000 * i / 16000)),
              blocks: rms(run(rate, 1000, 128), v => v) - rms(run(rate, 1000, 2048), v => v),
              pass: [100, 3000, 6500].map(hz => 20 * Math.log10(rms(run(rate, hz, 128), v => v) * Math.SQRT2)),
              stop: [8300, 9500, 10500].filter(hz => hz < rate / 2)
                .map(hz => 20 * Math.log10(rms(run(rate, hz, 128), v => v) * Math.SQRT2)),
            };
          }
          const slow = []; new MicFrames(8000, f => slow.push(f.length)).push(new Float32Array(8000));
          res.slow = [slow.length, slow[0]];
          return res; })()""")
        self.assertEqual(got.pop('slow'), [50, 160])
        for rate, r in got.items():
            with self.subTest(rate=rate):
                self.assertAlmostEqual(r['n'], 16000, delta=330)   # whole 20 ms frames of one second
                self.assertLess(r['error'], 0.002)
                self.assertAlmostEqual(r['blocks'], 0, delta=1e-7)
                for db in r['pass']:
                    self.assertAlmostEqual(db, 0, delta=0.3)
                for db in r['stop']:
                    self.assertLess(db, -55)

    def test_the_worklet_source_is_the_same_resampler(self):
        self.js.run("""let made = null; class AudioWorkletProcessor { constructor() { this.port = {postMessage: f => posted.push(...f)}; } }
          const posted = [], sampleRate = 48000, registerProcessor = (name, c) => { made = new c(); };""")
        self.js.run(self.js.get('MIC_WORKLET').split('\nregisterProcessor', 1)[1].join(('registerProcessor', '')))
        same = self.js.get("""(() => { const here = [], m = new MicFrames(48000, f => here.push(...f));
          for (let b = 0; b < 200; b++) { const x = Float32Array.from({length: 128}, (_, i) => Math.sin((b * 128 + i) / 9));
            m.push(x); if (!made.process([[x]])) return 'stopped'; }
          made.process([[]]);   // a muted microphone: zeros, not an exception
          made.port.onmessage(); return [here.length > 7000, here.every((v, i) => v === posted[i]), made.process([[]])]; })()""")
        self.assertEqual(same, [True, True, False])      # after micStop's message the node may be thrown away

    def test_worklet_and_script_processor_blocks_send_the_same_sound(self):
        sent = []
        for block in (128, 2048):
            self.js.run("sent.length = 0; noise = 1; t = 0; clock = 1000;")
            self.assertEqual(len(self.hear('ptt', '[700, {}]', f'[1000, {SPEECH}]', '[1500, {}]', extra=f', 48000, {block}')), 1)
            sent.append((self.js.get('pcm(0)'), self.js.get('head(0)')))
        self.assertEqual(sent[0], sent[1])
        head = bytes(sent[0][1])
        self.assertEqual((head[:4], head[8:16], head[36:40]), (b'RIFF', b'WAVEfmt ', b'data'))
        self.assertEqual((int.from_bytes(head[22:24], 'little'), int.from_bytes(head[24:28], 'little'), head[34]), (1, 16000, 16))
        self.assertEqual(int.from_bytes(head[40:44], 'little'), 2 * len(sent[0][0]))

    # ------------------------------------------------------------ voice activity
    def test_push_to_talk_ends_after_the_usual_pause(self):
        seconds = self.hear('ptt', '[700, {}]', f'[400, {SPEECH}]', '[1200, {}]', f'[900, {SPEECH}]', '[1500, {}]')
        self.assertEqual(len(seconds), 1)                        # one press, one question
        self.assertAlmostEqual(seconds[0], BEFORE + 0.4 + 0.8, delta=0.03)      # what came before, the word, the pause
        self.assertIsNone(self.js.get('mic.mode'))               # the microphone is closed again

    def test_hands_free_waits_for_the_request_after_a_lone_word(self):
        seconds = self.hear('hands', '[700, {}]', f'[400, {SPEECH}]', '[1200, {}]', f'[900, {SPEECH}]', '[2600, {}]')
        self.assertEqual(len(seconds), 1)                        # "Rehber … saat kaç?" is one sentence
        self.assertAlmostEqual(seconds[0], BEFORE + 0.4 + 1.2 + 0.9 + 0.8, delta=0.03)
        self.assertEqual(self.js.get('sent[0][0]'), '/hear?wake=1')
        self.js.run('sent.length = 0;')                          # a short request after the pause: the usual pause ends it
        seconds = self.hear('hands', '[700, {}]', f'[300, {SPEECH}]', '[1200, {}]', f'[400, {SPEECH}]', '[2600, {}]')
        self.assertAlmostEqual(seconds[0], BEFORE + 0.3 + 1.2 + 0.4 + 0.8, delta=0.03)

    def test_a_lone_word_without_a_request_and_a_long_sentence_end_by_their_own_rules(self):
        lone, = self.hear('hands', '[700, {}]', f'[400, {SPEECH}]', '[2600, {}]')
        self.assertAlmostEqual(lone, BEFORE + 0.4 + 1.8, delta=0.03)
        self.js.run('sent.length = 0;')
        long, = self.hear('hands', '[700, {}]', f'[1100, {SPEECH}]', '[2600, {}]')
        self.assertAlmostEqual(long, BEFORE + 1.1 + 0.8, delta=0.03)            # a whole sentence: the usual pause

    def test_clicks_and_endless_sound(self):
        self.assertEqual(self.hear('hands', '[700, {}]', *[f'[60, {SPEECH}], [900, {{}}]'] * 5, f'[200, {SPEECH}]', '[2600, {}]'), [])
        seconds = self.hear('hands', '[700, {}]', f'[11500, {SPEECH}]')
        self.assertAlmostEqual(seconds[0], 10.0, delta=0.05)

    def test_silence_ends_the_press(self):
        self.assertEqual(self.hear('ptt', '[6800, {}]'), [])
        self.assertEqual(self.js.get('mic.mode'), 'ptt')
        self.js.run('sound([[600, {}]]);')
        self.assertIsNone(self.js.get('mic.mode'))
        self.assertIn('Ses duyulmadı', self.js.get('said[said.length - 1]'))

    def test_deaf_while_the_page_itself_speaks(self):
        self.js.run('toneUntil = clock + 2200;')
        self.assertEqual(self.hear('hands', '[700, {}]', f'[1200, {SPEECH}]', '[2500, {}]'), [])
        self.assertEqual(len(self.hear('hands', '[700, {}]', f'[1200, {SPEECH}]', '[2500, {}]')), 1)      # and not afterwards

    def test_our_own_voice_drops_a_half_heard_sentence(self):
        self.js.run(f"open('hands'); sound([[700, {{}}], [600, {SPEECH}]]); voiceAudio = {{}}; sound([[600, {SPEECH}], [2500, {{}}]]);")
        self.assertEqual(self.js.get('[sent.length, mic.inSpeech]'), [0, False])

    def test_an_amplified_room_is_said(self):
        self.assertEqual(self.hear('hands', '[3000, {200: .2}]'), [])
        self.assertEqual(self.js.get('[mic.mode, $("said").textContent.slice(0, 22)]'), [None, 'Mikrofon çok gürültülü'])

    def test_a_noisy_street_raises_the_floor_and_speech_above_it_is_heard(self):
        room = '{150: .004}'                                     # about -51 dBFS, above the fixed start level
        seconds = self.hear('hands', f'[4000, {room}]', f'[1200, {SPEECH}]', f'[2600, {room}]')
        self.assertEqual(len(seconds), 1)
        self.assertAlmostEqual(seconds[0], BEFORE + 1.2 + 0.8, delta=0.03)

    # ------------------------------------------------------------ what the answer changes
    def test_a_follow_up_needs_no_wake_word_for_eight_seconds(self):
        self.js.run("open('hands'); sound([[700, {}]]); micAfterAnswer();")
        self.js.run(f"sound([[1000, {{}}], [1200, {SPEECH}], [1500, {{}}]]);")
        self.js.run(f"sound([[6000, {{}}], [1200, {SPEECH}], [1500, {{}}]]);")
        self.assertEqual(self.js.get('sent.map(s => s[0])'), ['/hear', '/hear?wake=1'])

    def test_what_was_heard_is_acted_on(self):
        say = f"sound([[700, {{}}], [1200, {SPEECH}], [1500, {{}}]]);"
        self.js.run("answer = {action: 'ask', question: 'Saat kaç?', stt_ms: 90}; open('ptt'); " + say)
        self.assertEqual(self.js.get('acts'), [['ask', 'Saat kaç?', {'heard': 'Saat kaç?', 'stt_ms': 90}]])
        self.js.run("answer = {action: 'read'}; camera = false; open('hands'); " + say)
        self.assertEqual(self.js.get('[acts.length, said[said.length - 1]]'), [1, 'Kamera görüntüsü yok.'])
        self.js.run("answer = {action: 'stop'}; busy = true; " + say)      # "Rehber, dur" works while an answer is made
        self.assertEqual(self.js.get('said[said.length - 1]'), 'DUR')

    def test_one_sentence_at_a_time(self):
        say = f"sound([[700, {{}}], [1200, {SPEECH}], [1500, {{}}]]);"
        self.js.run("open('hands'); mic.sending = {hands: true}; " + say)
        self.assertEqual(self.js.get('sent.length'), 0)          # deaf while the last sentence is being understood
        self.js.run("mic.sending = null; " + say)
        self.assertEqual(self.js.get('[sent.length, mic.sending, mic.mode]'), [1, None, 'hands'])


if __name__ == '__main__':
    unittest.main()
