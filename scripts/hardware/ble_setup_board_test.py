#!/usr/bin/env python3
"""Telefonla kurulumun bileklik tarafı, gerçek kartla: BLE SETUP → NVS → Wi-Fi → bağlantı denemesi.

Dizüstünün Bluetooth'u telefonun yerine geçer. Kurulum kareleri telefonun kendi kodlayıcısıyla üretilir
(`apps/android/.../SetupBlob.java`, değiştirilmeden derlenir). Kart gerçek `RehberPoc` yazılımını çalıştırır.
Sunucu bu dizüstündeki gerçek REHBER servisidir; TLS sertifikasını geçici bir kök CA, dizüstünün yerel IP'si
için imzalar (`link_check_board_test.py`). Akış telefonla aynıdır:

1. Servis UUID'siyle tara, bağlan, şifreli bağ kur (Just Works), olay karakteristiğine abone ol.
2. Kareleri SETUP karakteristiğine yanıtlı yazmayla gönder: BEGIN, DATA…, COMMIT.
3. `SETUP_RESULT` 0 ("kaydedildi") beklenir. Ardından, bileklik Wi-Fi'ye bağlanıp `/v1/ping` attıktan sonra
   ikinci bir `SETUP_RESULT` gelir: 16 = kurulum tamam (TELEFONSUZ_AJAN.md §3.4).

Wi-Fi şifresi yalnız bir dosyadan okunur. Kart onu NVS'e yazar; test bitince kartın eski hali (yedek) geri
yüklenmelidir. Kayıtlarda ağ adı, şifre, belirteç ve IP yoktur.

  .tools/placement-python/bin/python scripts/hardware/ble_setup_board_test.py --ssid-file A --pass-file B --log K
"""
import argparse
import asyncio
import importlib.util
import os
import pathlib
import secrets
import subprocess
import sys
import tempfile
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
JDK_BIN = ROOT / '.tools/java/usr/lib/jvm/java-21-openjdk-amd64/bin'
SETUP_BLOB = ROOT / 'apps/android/app/src/main/java/org/rehber/bileklik/SetupBlob.java'
SERVICE = 'b87a0000-1e75-4bd0-a6f5-2d7b739a1000'
EVENT = 'b87a0002-1e75-4bd0-a6f5-2d7b739a1000'
SETUP = 'b87a0003-1e75-4bd0-a6f5-2d7b739a1000'
EVT_SETUP_RESULT = 16
RESULT_NAMES = {0: 'kaydedildi', 1: 'pencere kapalı', 2: 'çerçeve', 3: 'CRC', 4: 'geçersiz', 5: 'çok büyük',
                6: 'saklama', 16: 'kurulum tamam', 17: 'eksik', 18: 'ağ yok', 19: 'şifre', 20: 'Wi-Fi başka',
                21: 'adres yok', 22: 'ulaşılamıyor', 23: 'sertifika', 24: 'belirteç', 25: 'sunucu hatası'}

DRIVER = r'''
import org.rehber.bileklik.SetupBlob;
import java.nio.file.*;
import java.util.Arrays;
public final class BoardSetup {
  public static void main(String[] a) throws Exception {
    SetupBlob.Settings s = new SetupBlob.Settings();
    s.wifi.add(new SetupBlob.WifiNetwork(Files.readString(Paths.get(a[0])).strip(), Files.readString(Paths.get(a[1])).strip()));
    s.baseUrl = a[2];
    s.token = a[3];
    s.rootCaPem = Files.readString(Paths.get(a[4]));
    s.profile = 1; s.fallMode = 0; s.cloudConsent = 0; s.wrist = 0; s.speechRateWpm = 165; s.quiet = 0;
    s.userName = "Deneme";
    s.contacts = Arrays.asList("+905321234567");
    byte[] blob = SetupBlob.build(s);
    for (byte[] f : SetupBlob.frames(blob, SetupBlob.dataPayloadForMtu(Integer.parseInt(a[5])))) {
      StringBuilder sb = new StringBuilder();
      for (byte b : f) sb.append(String.format("%02x", b & 0xff));
      System.out.println(sb);
    }
  }
}
'''


def load_link_test():
    spec = importlib.util.spec_from_file_location('link_check_board_test',
                                                  ROOT / 'scripts/hardware/link_check_board_test.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def serial_reader(port, lines, stop):
    import serial  # noqa: PLC0415
    p = serial.Serial()
    p.port, p.baudrate, p.timeout = port, 115200, 0.2
    p.dtr = p.rts = False
    p.open()
    p.rts = True          # reset: a fresh boot, setup window open (an unprovisioned board)
    time.sleep(0.12)
    p.rts = False
    buf = b''
    while not stop.is_set():
        buf += p.read(4096)
        while b'\n' in buf:
            raw, buf = buf.split(b'\n', 1)
            lines.append((time.monotonic(), raw.decode('utf-8', 'replace').rstrip('\r')))
    p.close()


async def run_ble(frames_for_mtu, events, log):
    from bleak import BleakClient, BleakScanner  # noqa: PLC0415
    t0 = time.monotonic()
    device = await BleakScanner.find_device_by_filter(
        lambda d, ad: SERVICE in [u.lower() for u in ad.service_uuids], timeout=30)
    if device is None:
        raise SystemExit('bileklik BLE taramasında bulunamadı')
    log.append(f'BLE bulundu {time.monotonic() - t0:.1f} s')
    # a board with erased NVS has forgotten an earlier bond; BlueZ would retry the stale keys and be dropped
    subprocess.run(['bluetoothctl', 'remove', device.address], capture_output=True, timeout=10)
    device = await BleakScanner.find_device_by_filter(
        lambda d, ad: SERVICE in [u.lower() for u in ad.service_uuids], timeout=30) or device

    def on_event(_handle, data):
        data = bytes(data)
        events.append((time.monotonic(), data))
        if len(data) >= 7 and data[1] == EVT_SETUP_RESULT:
            log.append(f'SETUP_RESULT {data[6]} ({RESULT_NAMES.get(data[6], "?")}) +{time.monotonic() - t0:.1f} s')

    async with BleakClient(device, timeout=30) as client:
        log.append(f'bağlandı, MTU {client.mtu_size}')
        try:
            await client.pair()
            log.append('şifreli bağ kuruldu (Just Works)')
        except Exception as error:  # noqa: BLE001 - already bonded is fine
            log.append(f'eşleştirme: {type(error).__name__}')
        await client.start_notify(EVENT, on_event)
        frames = frames_for_mtu(client.mtu_size)
        t_send = time.monotonic()
        for f in frames:
            await client.write_gatt_char(SETUP, bytes.fromhex(f), response=True)
        log.append(f'{len(frames)} çerçeve yazıldı ({time.monotonic() - t_send:.2f} s)')
        deadline = time.monotonic() + 130
        while time.monotonic() < deadline:
            codes = [d[6] for _t, d in events if len(d) >= 7 and d[1] == EVT_SETUP_RESULT]
            if any(c >= 16 for c in codes) or any(c not in (0,) and c < 16 for c in codes):
                break
            await asyncio.sleep(0.2)
        await asyncio.sleep(1)
        log.append(f'BLE kapandı, toplam {time.monotonic() - t0:.1f} s')
        return t_send


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--port', default='/dev/ttyUSB0')
    ap.add_argument('--ssid-file', required=True)
    ap.add_argument('--pass-file', required=True)
    ap.add_argument('--log', help='kayıt (ağ adı, şifre, belirteç ve IP olmadan)')
    args = ap.parse_args(argv)
    lt = load_link_test()
    ssid = pathlib.Path(args.ssid_file).read_text(encoding='utf-8').strip()
    ip = lt.lan_ip()
    token = secrets.token_hex(24)
    log, events, serial_lines = [], [], []
    with tempfile.TemporaryDirectory(prefix='rehber-ble-') as tmp:
        tmp = pathlib.Path(tmp)
        ca_pem, crt, key = lt.make_certs(tmp, ip)
        (tmp / 'ca.pem').write_text(ca_pem)
        (tmp / 'BoardSetup.java').write_text(DRIVER, encoding='utf-8')
        subprocess.run([str(JDK_BIN / 'javac'), '-encoding', 'UTF-8', '-d', str(tmp / 'cls'), str(SETUP_BLOB),
                        str(tmp / 'BoardSetup.java')], check=True, capture_output=True)
        port = lt.free_port()
        url = f'https://{ip}:{port}'

        def frames_for_mtu(mtu):
            out = subprocess.run([str(JDK_BIN / 'java'), '-cp', str(tmp / 'cls'), 'BoardSetup', args.ssid_file,
                                  args.pass_file, url, token, str(tmp / 'ca.pem'), str(mtu)],
                                 check=True, capture_output=True, text=True).stdout.split()
            return out

        env = dict(os.environ, REHBER_TOKEN=token, REHBER_STT_ENGINE='disabled', REHBER_AGENT_LLM='',
                   REHBER_SCENE_ENABLED='')
        server = subprocess.Popen([str(lt.SERVER_PY), '-c', lt.SERVER_CODE, str(ROOT / 'services/ocr'), str(port),
                                   str(crt), str(key)], env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True)
        stop = threading.Event()
        reader = threading.Thread(target=serial_reader, args=(args.port, serial_lines, stop), daemon=True)
        try:
            if server.stdout.readline().strip() != 'ready':
                raise SystemExit('sunucu açılmadı')
            reader.start()
            time.sleep(6)   # boot: "Rehber hazır.", setup window, BLE advertising
            try:
                t_send = asyncio.run(run_ble(frames_for_mtu, events, log))
            except Exception as error:  # noqa: BLE001 - keep the serial log for the diagnosis
                log.append(f'BLE hatası: {type(error).__name__}: {error}')
                t_send = time.monotonic()
                time.sleep(3)
        finally:
            stop.set()
            reader.join(3)
            server.terminate()
            server.wait(5)
    codes = [(t, d[6]) for t, d in events if len(d) >= 7 and d[1] == EVT_SETUP_RESULT]
    for line in log:
        print(line)
    secret_bits = [ssid, token, ip]
    clean = [(t, ln) for t, ln in serial_lines if not any(b and b in ln for b in secret_bits)]
    if args.log:
        pathlib.Path(args.log).write_text(
            '\n'.join(log) + '\n--- seri (RehberPoc) ---\n' + '\n'.join(ln for _t, ln in clean) + '\n', encoding='utf-8')
    saved = any(c == 0 for _t, c in codes)
    link = [(t, c) for t, c in codes if c >= 16]
    ok = saved and link and link[0][1] == 16
    if link:
        print(f'kayıttan bağlantı sonucuna: {link[0][0] - t_send:.1f} s, sonuç {link[0][1]} ({RESULT_NAMES.get(link[0][1])})')
    print('GEÇTİ' if ok else 'KALDI')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
