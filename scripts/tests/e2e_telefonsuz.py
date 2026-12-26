#!/usr/bin/env python3
"""Telefonsuz kullanımın uçtan uca çalıştırılması (donanımsız): telefonla ilk kurulum, sonra bas-konuş.

Gerçek olanlar:
- Telefon: Android'in `SetupBlob.java` kodlayıcısı kurulum paketini ve BLE çerçevelerini üretir.
- Bileklik: `firmware/poc/PocRuntime.h` + `AgentLink.h` bütün kararları verir
  (`scripts/tests/e2e_device_sim.cpp`, tuşlar ve zaman satır protokolüyle).
- Sunucu: `services/ocr` WSGI uygulaması, HTTPS (kurulumda bileğe yazılan kök sertifikayla doğrulanır),
  gerçek faster-whisper (Türkçe), gerçek espeak-ng + ffmpeg ile MP3, gerçek Tesseract.
- Konuşma: espeak-ng ile üretilmiş Türkçe cümleler (16 kHz mono PCM, bileğin gönderdiği biçim).
- SOS: sunucunun webhook kanalı, yerel bir HTTPS "SMS geçidi"ne gerçek istek atar.

Benzetilenler: kamera karesi (PIL ile çizilmiş ilaç etiketi), mikrofon (dosyadan PCM), Wi-Fi/TLS
yığını (bileklikteki NetworkClientSecure yerine Python ssl), Claude (bu çalıştırmada kapalı: anahtar yok).

Gerekli araçlar (.tools/, git dışı): `.tools/agent-e2e` (Pillow, faster-whisper, requests, imageio-ffmpeg),
`.tools/agent-e2e/tools-bin` (ffmpeg, espeak-ng, tesseract sarmalayıcıları), `.tools/whisper-models`
(Whisper `small`), `.tools/tts-debs`, `.tools/ocr-debs`, JDK (`.tools/java`), g++, openssl.

    .tools/agent-e2e/bin/python scripts/tests/e2e_telefonsuz.py [--model small] [--report release/reports/...]
"""
import argparse
import datetime
import difflib
import http.server
import json
import os
import pathlib
import secrets
import shutil
import socketserver
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from urllib.parse import quote
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS_BIN = ROOT / '.tools/agent-e2e/tools-bin'
JDK_BIN = ROOT / '.tools/java/usr/lib/jvm/java-21-openjdk-amd64/bin'
SETUP_BLOB = ROOT / 'apps/android/app/src/main/java/org/rehber/bileklik/SetupBlob.java'
DEVICE_SIM = ROOT / 'scripts/tests/e2e_device_sim.cpp'

TOKEN = 'e2e-' + secrets.token_hex(20)
CONTACTS = ['+905321112233', '+905559998877']

JAVA_DRIVER = r'''
import org.rehber.bileklik.SetupBlob;
import java.nio.file.*;
import java.util.Arrays;
public final class PhoneSetup {
  public static void main(String[] a) throws Exception {
    SetupBlob.Settings s = new SetupBlob.Settings();
    s.wifi.add(new SetupBlob.WifiNetwork("Ev Ağı", "parola-12345"));
    s.baseUrl = a[0];
    s.token = a[1];
    s.rootCaPem = new String(Files.readAllBytes(Paths.get(a[2])), "UTF-8");
    s.profile = 2; s.fallMode = 1; s.cloudConsent = 0; s.wrist = 0; s.speechRateWpm = 150; s.quiet = 0;
    s.userName = "Ayşe";
    s.contacts = Arrays.asList(a[3].split(","));
    byte[] blob = SetupBlob.build(s);
    for (byte[] f : SetupBlob.frames(blob, SetupBlob.dataPayloadForMtu(247))) {
      StringBuilder sb = new StringBuilder();
      for (byte b : f) sb.append(String.format("%02x", b & 0xff));
      System.out.println(sb);
    }
  }
}
'''


class Step:
    def __init__(self, name):
        self.name, self.ok, self.notes = name, True, []

    def check(self, cond, what):
        self.notes.append(('✓ ' if cond else '✗ ') + what)
        self.ok = self.ok and bool(cond)
        return cond


# --- local HTTPS "SMS gateway" (the webhook channel's target) -----------------------------------
class Gateway(http.server.BaseHTTPRequestHandler):
    received = []

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', '0')))
        Gateway.received.append({'auth': self.headers.get('Authorization'), 'json': json.loads(body)})
        self.send_response(200)
        self.send_header('Content-Length', '2')
        self.end_headers()
        self.wfile.write(b'ok')

    def log_message(self, *_):
        pass


class ThreadingWsgi(socketserver.ThreadingMixIn, WSGIServer):
    daemon_threads = True


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *_):
        pass


def tls_context(cert, key):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, key)
    return ctx


def make_cert(tmp):
    cert, key = tmp / 'ca.pem', tmp / 'key.pem'
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes',
                    '-keyout', str(key), '-out', str(cert), '-days', '2', '-subj', '/CN=127.0.0.1',
                    '-addext', 'subjectAltName=IP:127.0.0.1'], check=True, capture_output=True)
    return cert, key


# --- the wristband -------------------------------------------------------------------------------
class Device:
    def __init__(self, exe, log, *args):
        self.p = subprocess.Popen([str(exe), *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.log = log

    def cmd(self, line):
        self.p.stdin.write(line + '\n')
        self.p.stdin.flush()
        out = []
        while True:
            ev = self.p.stdout.readline().rstrip('\n')
            if ev == 'ok':
                break
            if not ev:
                raise RuntimeError('device exited')
            out.append(ev)
        for ev in out:
            self.log.append('  bileklik: ' + ev)
        return out

    def state(self):
        evs = self.cmd('state')
        st = next(e[6:] for e in evs if e.startswith('state '))
        url, token, contacts, wifi = next(e for e in evs if e.startswith('settings ')).split(' ')[1:]
        return st, url, token, int(contacts), int(wifi)

    def close(self):
        self.p.stdin.write('quit\n')
        self.p.stdin.flush()
        self.p.wait(timeout=5)


PIPER = ROOT / '.tools/agent-e2e/bin/piper'
PIPER_VOICE = ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'


def voices():
    return (['piper'] if PIPER.exists() and PIPER_VOICE.exists() else []) + ['espeak']


def speech_pcm(text, tmp, n, voice='piper'):
    """Turkish speech (Piper dfki, or espeak-ng) -> 16 kHz mono s16le (what the wristband's mic sends)."""
    wav, raw = tmp / f'q{n}.wav', tmp / f'q{n}.raw'
    if voice == 'piper':
        # Without Piper's random part every run says the same thing: this script tests how the parts work together, and a
        # misheard sentence failed two of three runs on 24 Dec 2026. How well speech is recognised is measured elsewhere.
        subprocess.run([str(PIPER), '--model', str(PIPER_VOICE), '--noise_scale', '0', '--noise_w', '0',
                        '--output_file', str(wav)], input=text, text=True, check=True, capture_output=True)
    else:
        subprocess.run([str(TOOLS_BIN / 'espeak-ng'), '-v', 'tr', '-s', '140', '-w', str(wav), text], check=True,
                       capture_output=True)
    subprocess.run([str(TOOLS_BIN / 'ffmpeg'), '-nostdin', '-v', 'error', '-y', '-i', str(wav), '-ar', '16000',
                    '-ac', '1', '-f', 's16le', str(raw)], check=True)
    pcm = raw.read_bytes()
    # 0.3 s of silence before and after, like a real press-talk-release
    return b'\x00' * 9600 + pcm + b'\x00' * 9600


def label_jpeg():
    from PIL import Image, ImageDraw, ImageFont  # noqa: PLC0415 - venv only
    img = Image.new('RGB', (1400, 900), (250, 250, 247))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 84)
    small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 64)
    d.text((80, 80), 'PAROL 500 mg', font=font, fill=(15, 15, 15))
    d.text((80, 260), '20 Tablet', font=small, fill=(20, 20, 20))
    d.text((80, 420), 'SKT: 12.03.2027', font=font, fill=(10, 10, 10))
    d.text((80, 620), 'LOT: A1234', font=small, fill=(30, 30, 30))
    import io  # noqa: PLC0415
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=88)
    return buf.getvalue()


def smoke_alarm_pcm(path):
    """T3 smoke alarm (ISO 8201): 3.15 kHz, 0.5 s on / 0.5 s off x3, 1.5 s pause, twice; plus room noise."""
    import math  # noqa: PLC0415
    import random  # noqa: PLC0415
    rnd = random.Random(23)
    out = bytearray()
    rate = 16000

    def add(seconds, tone):
        for i in range(int(seconds * rate)):
            v = (7000 * math.sin(2 * math.pi * 3150 * i / rate) if tone else 0) + rnd.gauss(0, 120)
            out.extend(int(max(-32768, min(32767, v))).to_bytes(2, 'little', signed=True))

    add(0.6, False)
    for _ in range(2):
        for _ in range(3):
            add(0.5, True)
            add(0.5, False)
        add(1.5, False)
    path.write_bytes(bytes(out))


class Https:
    def __init__(self, base, token, cafile):
        self.base, self.token = base, token
        self.ctx = ssl.create_default_context(cafile=cafile)   # the root CA the phone wrote into the wristband

    def post(self, path, body, ctype, extra=None):
        rid = secrets.token_hex(16)
        headers = {'Authorization': f'Bearer {self.token}', 'X-Request-Id': rid, 'Content-Type': ctype}
        headers.update(extra or {})
        req = urllib.request.Request(self.base + path, data=body, headers=headers, method='POST')
        try:
            with urllib.request.urlopen(req, context=self.ctx, timeout=120) as r:
                return r.status, dict(r.headers), r.read(), rid
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read(), rid


def same(intent, want):
    """The reply names sub-intents ("ask_expiry", "describe_read") under the fast-path intent."""
    return intent == want or intent.startswith(want + '_')


def is_mp3(data):
    return len(data) > 200 and (data[:3] == b'ID3' or (data[0] == 0xFF and data[1] & 0xE0 == 0xE0))


# Ses her koşuda biraz farklı üretilir; Whisper bazen bir harfi farklı duyar (23 Aralık: 5 koşunun 2'si, "İlaycımı",
# "okruğunda"). Harf doğruluğunu ses ölçümleri sayar; burada bileklik doğru işi yaptı mı, ona bakılır.
def reminds_of(speech, label):
    """Hatırlatma, istenen sözü (en çok bir iki harf farkıyla) geri söylüyor mu?"""
    said, asked, _ = speech.partition(' hatırlatmamı istediniz.')
    return bool(asked) and difflib.SequenceMatcher(None, said, label).ratio() >= 0.85


def says_expiry(speech):
    """PAROL kutusunun tarihi 12.03.2027: rakamla ya da yazıyla, günü ve ayıyla birlikte."""
    low = speech.lower()
    return '12.03.2027' in low or 'on iki mart iki bin yirmi yedi' in low or '12 mart 2027' in low


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default='small')
    ap.add_argument('--report', default=str(ROOT / 'release/reports' / f'e2e-telefonsuz-{datetime.date.today():%Y%m%d}.md'))
    args = ap.parse_args(argv)
    for tool in ('espeak-ng', 'ffmpeg', 'tesseract'):
        if not (TOOLS_BIN / tool).exists():
            raise SystemExit(f'{TOOLS_BIN / tool} yok (bkz. betik başlığı)')
    javac = JDK_BIN / 'javac'
    if not javac.exists():
        javac = pathlib.Path(shutil.which('javac') or 'javac')

    tmp = pathlib.Path(tempfile.mkdtemp(prefix='rehber-e2e-'))
    log, steps = [], []
    cert, key = make_cert(tmp)

    # the server's environment, as in compose.yaml
    gw = socketserver.TCPServer(('127.0.0.1', 0), Gateway)
    gw.socket = tls_context(cert, key).wrap_socket(gw.socket, server_side=True)
    threading.Thread(target=gw.serve_forever, daemon=True).start()
    os.environ.update({
        'PATH': f'{TOOLS_BIN}:{os.environ.get("PATH", "")}',
        'REHBER_TOKEN': TOKEN,
        'REHBER_STT_ENGINE': 'whisper', 'REHBER_WHISPER_MODEL': args.model,
        'HF_HOME': str(ROOT / '.tools/whisper-models'), 'HF_HUB_OFFLINE': '1',
        'REHBER_AGENT_LLM': '', 'REHBER_SCENE_ENABLED': '',
        'REHBER_SOS_NOTIFIERS': 'webhook',
        'REHBER_SOS_WEBHOOK_URL': f'https://127.0.0.1:{gw.server_address[1]}/sms',
        'REHBER_SOS_WEBHOOK_TOKEN': 'gateway-secret',
        'SSL_CERT_FILE': str(cert),   # the server trusts the local gateway's certificate
    })
    sys.path.insert(0, str(ROOT / 'services/ocr'))
    import app as service  # noqa: PLC0415
    srv = make_server('127.0.0.1', 0, service.create_app(), server_class=ThreadingWsgi, handler_class=QuietHandler)
    srv.socket = tls_context(cert, key).wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base_url = f'https://127.0.0.1:{srv.server_address[1]}'

    # the wristband and the phone's encoder
    exe = tmp / 'device'
    subprocess.run(['g++', '-std=c++17', '-O1', f'-I{ROOT}', str(DEVICE_SIM), '-o', str(exe)], check=True)
    (tmp / 'PhoneSetup.java').write_text(JAVA_DRIVER, encoding='utf-8')
    subprocess.run([str(javac), '-encoding', 'UTF-8', '-d', str(tmp / 'cls'), str(SETUP_BLOB), str(tmp / 'PhoneSetup.java')],
                   check=True, capture_output=True)
    dev = Device(exe, log)

    # ---- 1. first setup with the phone ----
    st = Step('1. Telefonla ilk kurulum (BLE SETUP, RST1, MTU 247)')
    log.append('== ' + st.name)
    boot = dev.cmd('tick 50')
    st_, url, token, contacts, wifi = dev.state()
    st.check(url == '-' and token == '-', 'yeni bileklik: sunucu/belirteç yok, kurulum penceresi kendiliğinden açık')
    java = javac.with_name('java')
    frames = subprocess.run([str(java), '-cp', str(tmp / 'cls'), 'PhoneSetup', base_url, TOKEN, str(cert), ','.join(CONTACTS)],
                            check=True, capture_output=True, text=True).stdout.split()
    events = []
    for f in frames:
        events += dev.cmd('setupframe ' + f)
    st.check('ble 16 0' in events, f'SETUP_RESULT 0 (kaydedildi), {len(frames)} çerçeve')
    st.check(any('Ayarlar kaydedildi' in e for e in events), 'bileklik: "Ayarlar kaydedildi."')
    st_, url, token, contacts, wifi = dev.state()
    st.check(url == base_url and token == TOKEN and contacts == 2 and wifi == 1,
             'bileklik sunucu adresini, belirteci, 2 acil kişiyi ve Wi-Fi ağını sakladı')
    st.check('prof=senior' in st_ and 'rate=150' in st_, 'profil ve konuşma hızı uygulandı')
    net = Https(url, token, str(cert))   # from here on only what the wristband stored is used
    # the link check right after the setup (TELEFONSUZ_AJAN.md §3.4): Wi-Fi is up, so the device asks for /v1/ping
    ev = dev.cmd('tick 200')
    st.check(any('Bağlantıyı kontrol ediyorum' in e for e in events) and 'ping' in ev,
             'bileklik: "Bağlantıyı kontrol ediyorum." ve sunucuya POST /v1/ping')
    code, _h, body, _rid = net.post('/v1/ping', b'', 'application/octet-stream')
    st.check(code == 200 and body == b'{"ok":true}', f'gerçek sunucu: /v1/ping {code} (saklanan adres, belirteç ve kök CA ile)')
    ping = {200: 0, 401: 6, 403: 6}.get(code, 7)   # link::Ping Ok / Token / ServerError
    ev = dev.cmd(f'ping {ping}')
    st.check('ble 16 16' in ev and any('Kurulum tamam' in e for e in ev),
             'SETUP_RESULT 16 (bağlantı tamam) ve "Kurulum tamam."')
    st.check(any('basılı tut, konuş' in e for e in ev) and any('Durdur tuşu' in e for e in ev),
             'tuş kılavuzu çalındı (bas-konuş, durdur, acil durum)')
    bad = Https(url, 'x' * 40, str(cert))
    code_bad = bad.post('/v1/ping', b'', 'application/octet-stream')[0]
    st.check(code_bad == 401, f'yanlış belirteçle /v1/ping {code_bad}: bileklik "belirteci kabul etmedi" derdi')
    steps.append(st)
    dev.cmd('tick 200')

    jpeg = label_jpeg()
    n = 0

    def ask(text, step):
        """READ held, speech, release -> /v1/agent -> reply into the runtime; returns (json, events)."""
        nonlocal n
        n += 1
        pcm = speech_pcm(text, tmp, n, voices()[0])
        log.append(f'-- kullanıcı (READ basılı): "{text}"')
        dev.cmd('keys 1 0')
        ev = dev.cmd('tick 700')
        step.check('listen' in ev, 'READ 700 ms: dinlemeye başladı')
        dev.cmd(f'tick {len(pcm) // 32}')
        dev.cmd('keys 0 0')
        ev = dev.cmd('tick 30')
        step.check('stoplisten 1' in ev, 'READ bırakıldı: kayıt gönderiliyor')
        state = dev.state()[0]
        headers = {'X-Device-State': state, 'X-Profile': 'yasli', 'X-Speech-Rate': '150', 'X-Cloud-Consent': '0'}
        t0 = time.monotonic()
        code, h, body, _ = net.post('/v1/agent', pcm, 'audio/L16;rate=16000;channels=1', {**headers, 'Accept': 'application/json'})
        info = json.loads(body) if code == 200 else {}
        log.append(f'   sunucu (JSON, {time.monotonic() - t0:.1f} s): {info}')
        t0 = time.monotonic()
        code, h, body, rid = net.post('/v1/agent', pcm, 'audio/L16;rate=16000;channels=1', headers)
        dt = time.monotonic() - t0
        step.check(code == 200 and h.get('X-Request-Id') == rid, f'/v1/agent 200, X-Request-Id eşleşti ({dt:.1f} s)')
        audio = len(body) > 0
        if audio:
            step.check(h.get('X-Audio-Format') == 'mp3_16000_mono' and is_mp3(body), f'cevap MP3 ({len(body)} bayt)')
        actions = h.get('X-Agent-Actions') or '-'
        log.append(f'   cevap başlıkları: actions={actions} intent={h.get("X-Agent-Intent")} turn={h.get("X-Agent-Turn")}')
        ev = dev.cmd(f'agent 0 {1 if audio else 0} {actions}')
        if audio:
            ev += dev.cmd('tick 20') + dev.cmd('played')
        ev += dev.cmd('tick 60')
        return info, h, ev

    def run_look(turn, step):
        ev = dev.cmd('preview 150') + dev.cmd('tick 300')
        step.check('capture look' in ev, 'kamera turu: çekim /v1/agent/look için')
        code, h, body, rid = net.post('/v1/agent/look', jpeg, 'image/jpeg',
                                      {'X-Agent-Turn': turn, 'X-Profile': 'yasli', 'X-Speech-Rate': '150'})
        step.check(code == 200 and is_mp3(body) and h.get('X-Request-Id') == rid, f'/v1/agent/look 200 MP3 ({len(body)} bayt)')
        ev = dev.cmd('capture 1') + dev.cmd('answer 0')
        step.check('play 0' in ev, 'bileklik cevabı çaldı')
        dev.cmd('played')
        dev.cmd('tick 100')

    # ---- 2. push-to-talk commands ----
    s = Step('2. "Saat kaç?" — yerel cevap, eylem yok')
    log.append('== ' + s.name)
    info, h, ev = ask('Saat kaç?', s)
    s.check(info.get('intent') == 'time' and 'Saat' in info.get('speech', ''), f'anlaşılan: "{info.get("transcript")}" → "{info.get("speech")}"')
    s.check('play 0' in ev, 'sesli cevap çalındı')
    steps.append(s)

    s = Step('3. "Sesi aç." — ayar, kalıcı')
    log.append('== ' + s.name)
    at_top = 'vol=2' in dev.state()[0]   # the senior profile starts at the top level
    info, h, ev = ask('Sesi aç.', s)
    if at_top:   # nothing to raise: said, and no action that would pretend to change something
        s.check(not h.get('X-Agent-Actions') and 'zaten en yüksek' in info.get('speech', ''),
                f'anlaşılan: "{info.get("transcript")}" → "{info.get("speech")}", eylem yok (ses zaten en üstte)')
    else:
        s.check(h.get('X-Agent-Actions') == 'volume=up', f'anlaşılan: "{info.get("transcript")}", eylem volume=up')
        s.check(any(e.startswith('volume 2') for e in ev) and any(e.startswith('save') and 'volume=2' in e for e in ev),
                'ses düzeyi yükseldi ve kaydedildi (NVS)')
    steps.append(s)

    s = Step('4. "Sessiz moda geç." — sessiz kip')
    log.append('== ' + s.name)
    info, h, ev = ask('Sessiz moda geç.', s)
    s.check(h.get('X-Agent-Actions') == 'quiet=1', f'anlaşılan: "{info.get("transcript")}", eylem quiet=1')
    s.check(any(e.startswith('save') and 'quiet=1' in e for e in ev), 'sessiz kip açıldı ve kaydedildi')
    dev.cmd('tick 100')
    steps.append(s)

    s = Step('5. "Bu ilacın son kullanma tarihi ne?" — ajanın kamera turu')
    log.append('== ' + s.name)
    info, h, ev = ask('Bu ilacın son kullanma tarihi ne?', s)
    turn = h.get('X-Agent-Turn')
    s.check(bool(turn) and 'look' in (h.get('X-Agent-Actions') or ''), f'anlaşılan: "{info.get("transcript")}", eylem look + tur')
    s.check('previewreq' in ev, 'bileklik önizleme istedi')
    if turn:
        run_look(turn, s)
    steps.append(s)

    s = Step('6. "Son okuduğunda son kullanma tarihi neydi?" — kısa süreli okuma belleği')
    log.append('== ' + s.name)
    info, h, ev = ask('Son okuduğunda son kullanma tarihi neydi?', s)
    s.check(says_expiry(info.get('speech', '')), f'anlaşılan: "{info.get("transcript")}" → "{info.get("speech")}"')
    steps.append(s)

    s = Step('7. "Düşme algılamayı kapattın mı?" — soru ayarı değiştirmez')
    log.append('== ' + s.name)
    info, h, ev = ask('Düşme algılamayı kapattın mı?', s)
    s.check(not h.get('X-Agent-Actions'), f'anlaşılan: "{info.get("transcript")}" → "{info.get("speech")}", eylem yok')
    s.check('fall=1' in dev.state()[0], 'düşme algılama açık kaldı')
    steps.append(s)

    s = Step('8. "Alarm dinle." — çevre sesi, cihazda duman alarmı algılama')
    log.append('== ' + s.name)
    info, h, ev = ask('Alarm dinle.', s)
    s.check(h.get('X-Agent-Actions') == 'alerts=1' and 'watch 1' in ev, f'anlaşılan: "{info.get("transcript")}", dinleme açıldı')
    smoke = tmp / 'smoke.raw'
    smoke_alarm_pcm(smoke)
    ev = dev.cmd(f'alarm {smoke}') + dev.cmd('tick 300')
    s.check(any('Duman veya yangın alarmı' in e for e in ev), 'duman alarmı algılandı: titreşim + "Dikkat! Duman veya yangın alarmı algılandı."')
    steps.append(s)

    s = Step('9. "İmdat!" — telefonsuz acil yardım')
    log.append('== ' + s.name)
    Gateway.received.clear()
    info, h, ev = ask('İmdat!', s)
    s.check(h.get('X-Agent-Actions') == 'sos', f'anlaşılan: "{info.get("transcript")}", eylem sos')
    s.check(any('beş saniye içinde' in e for e in ev), 'bileklik: 5 sn geri sayım (STOP iptal eder)')
    ev = dev.cmd('tick 5300')
    sos_line = next((e for e in ev if e.startswith('sos voice ')), None)
    s.check(sos_line is not None, 'geri sayım bitti, SOS gönderimi başladı')
    if sos_line:
        body = sos_line[len('sos voice '):].encode()
        code, h2, data, rid = net.post('/v1/sos', body, 'application/json')
        status = h2.get('X-Sos-Status')
        s.check(code == 200 and status == 'sent' and h2.get('X-Sos-Delivered') == '2', f'/v1/sos 200, X-Sos-Status {status}, teslim {h2.get("X-Sos-Delivered")}')
        got = Gateway.received
        s.check(len(got) == 2 and {g['json']['to'] for g in got} == set(CONTACTS) and all(g['auth'] == 'Bearer gateway-secret' for g in got),
                'SMS geçidi 2 acil kişiye istek aldı')
        if got:
            text = got[0]['json']['text']
            log.append('   SMS metni: ' + text)
            s.check(text.startswith('ACİL DURUM (REHBER)') and 'Ayşe' in text and 'maps.google.com/?q=41.01' in text,
                    'mesaj: ad, neden, konum bağlantısı')
        ev = dev.cmd(f'sos {status}')
        s.check(any('yakınlarına gönderildi' in e for e in ev), 'bileklik: "Acil yardım isteği yakınlarına gönderildi."')
    steps.append(s)

    # ---- 10. conversation memory and a reminder (TELEFONSUZ_AJAN.md §4.7, §4.8) ----
    def ask_once(text, step):
        """Like ask(), but one request: the server now remembers the last answer, a second identical
        request would be a second turn ("geri al" twice)."""
        nonlocal n
        n += 1
        pcm = speech_pcm(text, tmp, n, voices()[0])
        log.append(f'-- kullanıcı (READ basılı): "{text}"')
        dev.cmd('keys 1 0')
        dev.cmd('tick 700')
        dev.cmd(f'tick {len(pcm) // 32}')
        dev.cmd('keys 0 0')
        ev = dev.cmd('tick 30')
        step.check('stoplisten 1' in ev, f'"{text}": kayıt gönderildi')
        # JSON, so the log shows what Whisper heard; the MP3 path is checked by steps 2-9 and the wristband
        # only needs to know whether there is speech to play.
        headers = {'X-Device-State': dev.state()[0], 'X-Profile': 'yasli', 'X-Speech-Rate': '150',
                   'X-Cloud-Consent': '0', 'Accept': 'application/json'}
        t0 = time.monotonic()
        code, h, body, rid = net.post('/v1/agent', pcm, 'audio/L16;rate=16000;channels=1', headers)
        info = json.loads(body) if code == 200 else {}
        actions = h.get('X-Agent-Actions') or '-'
        log.append(f'   cevap ({time.monotonic() - t0:.1f} s): duyulan="{info.get("transcript")}" '
                   f'intent={h.get("X-Agent-Intent")} actions={actions} konuşma="{info.get("speech")}"')
        audio = bool(info.get('speech'))
        ev = dev.cmd(f'agent 0 {1 if audio else 0} {actions}')
        if audio:
            ev += dev.cmd('tick 20') + dev.cmd('played')
        ev += dev.cmd('tick 60')
        return h, ev

    s = Step('10. Konuşma belleği ve hatırlatıcı: "biraz daha", "geri al", "bir dakika sonra ilacımı hatırlat"')
    log.append('== ' + s.name)
    # precondition, not under test: quiet mode off (step 4 turned it on) so the reminder is spoken. A real
    # press puts the wristband in the agent wait; the reply comes from the text, so no recognition luck.
    dev.cmd('keys 1 0')
    dev.cmd('tick 1300')
    dev.cmd('keys 0 0')
    dev.cmd('tick 30')
    code, h, body, _ = net.post('/v1/agent', b'', 'text/plain', {'X-Agent-Text': quote('Sessiz modu kapat.', safe=''),
                                                                 'X-Device-State': dev.state()[0]})
    dev.cmd(f'agent 0 {1 if body else 0} {h.get("X-Agent-Actions") or "-"}')
    if body:
        dev.cmd('played')
    dev.cmd('tick 60')
    s.check(h.get('X-Agent-Actions') == 'quiet=0' and 'quiet=0' in dev.state()[0],
            'ön koşul: sessiz kip kapandı (metinle; hatırlatma sesli duyulsun)')
    h, ev = ask_once('Sesi kıs.', s)
    s.check(h.get('X-Agent-Actions') == 'volume=down' and any(e.startswith('volume 1') for e in ev), 'ses 2 → 1')
    h, ev = ask_once('Biraz daha.', s)
    s.check(h.get('X-Agent-Intent') == 'volume' and h.get('X-Agent-Actions') == 'volume=down'
            and any(e.startswith('volume 0') for e in ev), '"Biraz daha": son adım bir kez daha (1 → 0)')
    h, ev = ask_once('Geri al.', s)
    if h.get('X-Agent-Intent') == 'suggest':
        # Piper speaks a little differently each run and Whisper sometimes hears "Gide al." The server then asks
        # "'Geri al' mı demek istediniz?" and changes nothing; the wearer says yes. The old volume must still come back.
        s.check(h.get('X-Agent-Actions') in (None, '-'), '"Geri al" yanlış duyuldu: sunucu önce sordu, ayarı değiştirmedi')
        h, ev = ask_once('Evet.', s)
    s.check(h.get('X-Agent-Intent') == 'undo' and h.get('X-Agent-Actions') == 'volume=1'
            and any(e.startswith('volume 1') for e in ev), '"Geri al": eski ses düzeyi geri geldi (0 → 1)')
    h, ev = ask_once('Bir dakika sonra ilacımı hatırlat.', s)
    s.check(h.get('X-Agent-Actions') == 'remind=1', 'hatırlatıcı bileklikte kuruldu (remind=1)')
    s.check('rem=1' in dev.state()[0], 'X-Device-State: rem=1')
    ev = dev.cmd('tick 61000')
    s.check(any(e.startswith('say ') and 'Hatırlatma zamanı.' in e for e in ev), 'bir dakika sonra: "Hatırlatma zamanı."')
    due = next((e for e in ev if e.startswith('agenttext ')), None)
    s.check(due == 'agenttext hatırlatma zamanı', 'bileklik sözleri sunucudan istedi')
    if due:
        code, h, body, _ = net.post('/v1/agent', b'', 'text/plain',
                                    {'X-Agent-Text': quote(due[len('agenttext '):], safe=''), 'X-Device-State': dev.state()[0],
                                     'X-Profile': 'yasli', 'Accept': 'application/json'})
        info = json.loads(body) if code == 200 else {}
        log.append(f'   hatırlatma: {info}')
        s.check(info.get('intent') == 'remind_due' and reminds_of(info.get('speech', ''), 'İlacımı'),
                f'sunucu: "{info.get("speech")}"')
        ev = dev.cmd('agent 0 1 -') + dev.cmd('played') + dev.cmd('tick 60')
        s.check('rem=0' in dev.state()[0], 'hatırlatıcı tükendi (rem=0)')
    steps.append(s)

    # ---- 11. today's board without a microphone: the same agent through the key menu ----
    s = Step('11. Mikrofonsuz bileklik (bugünkü v82): tuşla ajan menüsü → "Son kullanma tarihi"')
    log.append('== ' + s.name)
    plain = Device(exe, log, 'nomic')
    plain.cmd('tick 50')
    events = []
    for f in frames:
        events += plain.cmd('setupframe ' + f)
    s.check('ble 16 0' in events, 'telefonla aynı ilk kurulum (SETUP_RESULT 0)')
    ev = plain.cmd('tick 200')
    if 'ping' in ev:   # the link check: the server answered in step 1 already
        ev = plain.cmd('ping 0')
        s.check(any('Menü için okuma tuşunu basılı tut' in e for e in ev), 'tuş kılavuzu menüyü anlattı (mikrofonsuz)')

    def hold(dev_, ms):
        dev_.cmd('keys 1 0')
        ev_ = dev_.cmd(f'tick {ms}')
        dev_.cmd('keys 0 0')
        return ev_ + dev_.cmd('tick 700')

    ev = hold(plain, 1700)
    s.check(any('Ajan menüsü' in e for e in ev) and any(e.startswith('say ') and 'Durum.' in e for e in ev),
            'uzun READ: menü açıldı, ilk seçenek "Durum"')
    ev = hold(plain, 100)
    s.check(any('Son kullanma tarihi.' in e for e in ev), 'kısa READ: "Son kullanma tarihi."')
    ev = hold(plain, 1700)
    text_line = next((e for e in ev if e.startswith('agenttext ')), None)
    s.check(text_line == 'agenttext Son kullanma tarihi ne?', 'uzun READ: soru ajana metin olarak gitti')
    if text_line:
        state = plain.state()[0]
        code, h, body, rid = net.post('/v1/agent', b'', 'text/plain',
                                      {'X-Agent-Text': quote(text_line[len('agenttext '):], safe=''),
                                       'X-Device-State': state, 'X-Profile': 'yasli'})
        s.check(code == 200 and h.get('X-Request-Id') == rid and 'look' in (h.get('X-Agent-Actions') or ''),
                f'/v1/agent (X-Agent-Text) 200, eylem {h.get("X-Agent-Actions")}, niyet {h.get("X-Agent-Intent")}')
        audio = len(body) > 0
        ev = plain.cmd(f'agent 0 {1 if audio else 0} {h.get("X-Agent-Actions") or "-"}')
        if audio:
            ev += plain.cmd('played')
        ev += plain.cmd('tick 60')
        s.check('previewreq' in ev, 'bileklik kamera turuna geçti')
        turn = h.get('X-Agent-Turn')
        ev = plain.cmd('preview 150') + plain.cmd('tick 300')
        s.check('capture look' in ev, 'çekim /v1/agent/look için')
        code, h2, body2, rid2 = net.post('/v1/agent/look', jpeg, 'image/jpeg', {'X-Agent-Turn': turn, 'X-Profile': 'yasli'})
        s.check(code == 200 and is_mp3(body2), f'/v1/agent/look 200 MP3 ({len(body2)} bayt)')
        ev = plain.cmd('capture 1') + plain.cmd('answer 0')
        s.check('play 0' in ev, 'cevap çalındı')
        plain.cmd('played')
        # what was read is in the server memory: the menu's "Son okumanın özeti" works too
        code, h3, body3, _ = net.post('/v1/agent', b'', 'text/plain',
                                      {'X-Agent-Text': quote('Özetle.', safe=''), 'X-Device-State': state,
                                       'Accept': 'application/json'})
        info = json.loads(body3) if code == 200 else {}
        log.append(f'   özet: {info}')
        s.check('2027' in info.get('speech', '') or 'PAROL' in info.get('speech', '').upper(),
                f'menüden "Son okumanın özeti": "{info.get("speech")}"')
    plain.close()
    steps.append(s)

    # ---- 12. recognition table: the same commands in two synthetic voices (a measurement, not a gate) ----
    table = []
    # Ground truth: what the written sentence itself means to the server's fast path.
    import agent as agent_mod  # noqa: PLC0415 - services/ocr is on sys.path
    commands = ['Oku.', 'Saat kaç?', 'Bugün günlerden ne?', 'Pil ne durumda?', 'Sesi aç.', 'Sesi kıs.',
                'Sessiz moda geç.', 'Daha yavaş konuş.', 'Tekrar et.', 'Bu ne renk?', 'Bu kaç lira?',
                'Son kullanma tarihi ne?', 'Önümde ne var?', 'Karekodu oku.', 'Işığı bul.', 'Alarm dinle.',
                'Engel uyarısını kapat.', 'Düşme algılamayı aç.', 'Yaşlı profiline geç.', 'İmdat!']
    state = dev.state()[0]
    # with the device's current state ("sesi aç" while quiet mode is on means "leave quiet mode")
    def reference(text):
        intent, params = agent_mod.match_intent(text, agent_mod.parse_device_state(state))
        return 'quiet' if intent == 'volume' and 'quiet' in params else intent   # "sesi aç" leaves quiet mode
    expected = [(t, reference(t)) for t in commands]
    for voice in voices():
        for text, want in expected:
            n += 1
            pcm = speech_pcm(text, tmp, n, voice)
            code, h, body, _ = net.post('/v1/agent', pcm, 'audio/L16;rate=16000;channels=1',
                                        {'X-Device-State': state, 'Accept': 'application/json'})
            info = json.loads(body) if code == 200 else {}
            table.append((voice, text, want, info.get('transcript', ''), info.get('intent', ''),
                          ','.join(f"{a['name']}={a['value']}" if a['value'] else a['name'] for a in info.get('actions', []))))
    dev.close()
    srv.shutdown()
    gw.shutdown()

    ok = all(x.ok for x in steps)
    lines = [f'# Telefonsuz uçtan uca çalıştırma — {datetime.datetime.now():%d.%m.%Y %H:%M}', '',
             f'Sonuç: **{"GEÇTİ" if ok else "KALDI"}** ({sum(x.ok for x in steps)}/{len(steps)} adım). Whisper modeli `{args.model}`, CPU int8.',
             'Gerçek: Android kurulum kodlayıcısı, PocRuntime/AgentLink, sunucu (HTTPS, Whisper, espeak-ng, ffmpeg, Tesseract), '
             'webhook SMS geçidi. Benzetilen: kamera karesi, mikrofon (espeak-ng konuşması), bileklikteki TLS yığını; Claude kapalı.', '']
    for x in steps:
        lines.append(f'## {"✓" if x.ok else "✗"} {x.name}')
        lines += [f'- {note}' for note in x.notes]
        lines.append('')
    lines += ['## Tanıma tablosu (ölçüm; geçme koşulu değil)', '',
              'Aynı komutlar iki sentetik Türkçe sesle; gerçek bilek mikrofonu ve insan sesi değildir.', '',
              '| Ses | Söylenen | Beklenen niyet | Whisper | Niyet | Eylemler |', '|---|---|---|---|---|---|']
    for voice, text, want, heard, intent, acts in table:
        lines.append(f'| {voice} | {text} | {want} | {heard} | {"✓ " if same(intent, want) else "✗ "}{intent} | {acts} |')
    for voice in voices():
        rows = [t for t in table if t[0] == voice]
        hit = sum(same(t[4], t[2]) for t in rows)
        lines.append('')
        lines.append(f'{voice}: {hit}/{len(rows)} komut doğru niyete ulaştı.')
        print(f'Tanıma ({voice}): {hit}/{len(rows)} doğru niyet')
    lines += ['', '## Ayrıntılı günlük', '```', *log, '```', '']
    report = pathlib.Path(args.report)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text('\n'.join(lines), encoding='utf-8')
    for x in steps:
        print(('GEÇTİ ' if x.ok else 'KALDI ') + x.name)
        for note in x.notes:
            print('   ' + note)
    print(f'Rapor: {report}')
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
