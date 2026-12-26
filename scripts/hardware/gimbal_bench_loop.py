#!/usr/bin/env python3
"""Çok eksenli kamera masa prototipinin OCR döngüsü: kare al, yazının merkezini bul, kamerayı oraya çevir.

Tasarım: docs/architecture/COK_EKSENLI_KAMERA.md. Cihaz: firmware/esp32/RehberGimbalTest (aynı ağdaki ESP32-CAM).
Her turda:
  1. GET  <cihaz>/frame.jpg?steady=1   -> JPEG + X-Frame-Id (karenin duruş etiketi cihazda saklanır) + X-Steady
  2. yazı bloğunun merkezi (0..1, x sağa, y aşağı):
       varsayılan: yerel Tesseract + services/ocr/app.py analyze_framing (sunucunun X-Aim-Center'ı ile aynı hesap;
                   ağ gerekmez, cihazın kendi erişim noktasında çalışır)
       --server:   REHBER sunucusunun POST /v1/read cevabındaki X-Aim-Center başlığı
  3. GET  <cihaz>/aim?f=<kare>&x=<cx>&y=<cy>  -> cihaz o karenin duruşuyla hedefi kurar ve tutar

Örnek:
  .tools/placement-python/bin/python scripts/hardware/gimbal_bench_loop.py --device http://192.168.4.1
  .tools/placement-python/bin/python scripts/hardware/gimbal_bench_loop.py --device http://10.0.0.42 \\
      --server https://rehber.example --token-file ~/.rehber-token
"""
import argparse
import json
import math
import os
import secrets
import shutil
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def parse_aim_center(value):
    """'0.512,0.430' -> (0.512, 0.43); anything else (missing, malformed, outside 0..1) -> None."""
    if not value:
        return None
    parts = value.strip().split(',')
    if len(parts) != 2:
        return None
    try:
        cx, cy = float(parts[0]), float(parts[1])
    except ValueError:
        return None
    if not all(math.isfinite(v) and 0.0 <= v <= 1.0 for v in (cx, cy)):
        return None
    return cx, cy


class Device:
    """HTTP side of RehberGimbalTest."""

    def __init__(self, base, timeout=5.0):
        self.base = base.rstrip('/')
        self.timeout = timeout

    def frame(self):
        """-> (jpeg, frame id or None, steady)."""
        with urllib.request.urlopen(f'{self.base}/frame.jpg?steady=1', timeout=self.timeout) as r:
            jpeg = r.read()
            raw_id = r.headers.get('X-Frame-Id')
            steady = r.headers.get('X-Steady') == '1'
        frame_id = int(raw_id) if raw_id and raw_id.isdigit() and int(raw_id) > 0 else None
        return jpeg, frame_id, steady

    def aim(self, frame_id, cx, cy):
        query = urllib.parse.urlencode({'f': frame_id, 'x': f'{cx:.4f}', 'y': f'{cy:.4f}'})
        with urllib.request.urlopen(f'{self.base}/aim?{query}', timeout=self.timeout) as r:
            return json.loads(r.read().decode('utf-8')).get('result', '')


def step(device, locate):
    """One round. Returns what happened (for the log)."""
    jpeg, frame_id, steady = device.frame()
    info = {'frame': frame_id, 'steady': steady, 'bytes': len(jpeg)}
    if frame_id is None:
        info['result'] = 'kare-kimligi-yok'
        return info
    t0 = time.monotonic()
    centre = locate(jpeg)
    info['ocr_ms'] = int((time.monotonic() - t0) * 1000)
    if centre is None:
        info['result'] = 'yazi-yok'
        return info
    info['center'] = centre
    info['result'] = device.aim(frame_id, *centre)
    return info


class RemoteLocator:
    """X-Aim-Center from a REHBER server's /v1/read (the band's own path once PocNet passes the header on)."""

    def __init__(self, server, token, timeout=30.0):
        self.url = server.rstrip('/') + '/v1/read'
        self.token = token
        self.timeout = timeout

    def __call__(self, jpeg):
        req = urllib.request.Request(self.url, data=jpeg, method='POST', headers={
            'Authorization': f'Bearer {self.token}',
            'Content-Type': 'image/jpeg',
            'X-Request-Id': secrets.token_hex(16),
            'X-Profile': 'yetiskin',
        })
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            r.read()
            return parse_aim_center(r.headers.get('X-Aim-Center'))


def _use_local_tesseract():
    """Sistemde yoksa .tools/ocr-debs içindeki açılmış Debian paketini kullan (benchmark_dual_reader.py gibi)."""
    if shutil.which('tesseract'):
        return True
    root = ROOT / '.tools/ocr-debs/root'
    binary = root / 'usr/bin/tesseract'
    if not binary.exists():
        return False
    tessdata = next((root / 'usr/share/tesseract-ocr').glob('*/tessdata'), None)
    if tessdata is None:
        return False
    os.environ['PATH'] = f"{binary.parent}{os.pathsep}{os.environ.get('PATH', '')}"
    os.environ['LD_LIBRARY_PATH'] = f"{root / 'usr/lib/x86_64-linux-gnu'}{os.pathsep}{os.environ.get('LD_LIBRARY_PATH', '')}"
    os.environ['TESSDATA_PREFIX'] = str(tessdata)
    return True


class LocalLocator:
    """The server's own framing code, run here: decode -> prepare_for_ocr -> Tesseract words -> analyze_framing."""

    def __init__(self):
        if not _use_local_tesseract():
            raise RuntimeError('tesseract bulunamadı: sisteme kurun ya da .tools/ocr-debs içine açın (docs/TOOLS.md)')
        sys.path.insert(0, str(ROOT / 'services/ocr'))
        import app  # noqa: E402  (services/ocr/app.py; needs Pillow)
        self.app = app
        self.engine = app.Engine(enable_cache=False)

    def __call__(self, jpeg):
        try:
            image = self.engine._decode_jpeg(jpeg)
        except ValueError:
            return None
        prepped = self.app.prepare_for_ocr(image)
        with tempfile.TemporaryDirectory(prefix='rehber-gimbal-') as tmp:
            text, words = self.engine._run_tesseract(prepped, Path(tmp), 'ocr', with_words=True)
        if not text.strip():
            return None
        framing = self.app.analyze_framing(words, prepped.width, prepped.height, gray=prepped)
        if not framing:
            return None
        cx, cy = framing['center']
        return parse_aim_center(f'{cx},{cy}')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--device', default='http://192.168.4.1', help='RehberGimbalTest adresi')
    ap.add_argument('--server', help='REHBER sunucusu (https://...); verilmezse yerel Tesseract')
    ap.add_argument('--token-file', help='sunucu belirteci dosyası (komut satırına belirteç yazılmaz)')
    ap.add_argument('--period', type=float, default=1.0, help='turlar arası bekleme, s')
    ap.add_argument('--count', type=int, default=0, help='tur sayısı (0 = durdurulana kadar)')
    args = ap.parse_args(argv)

    if args.server:
        if not args.token_file:
            ap.error('--server için --token-file gerekir')
        token = Path(args.token_file).expanduser().read_text(encoding='utf-8').strip()
        locate = RemoteLocator(args.server, token)
    else:
        locate = LocalLocator()
    device = Device(args.device)
    n = 0
    while args.count <= 0 or n < args.count:
        n += 1
        try:
            info = step(device, locate)
        except OSError as e:  # urllib errors are OSError subclasses
            info = {'result': f'baglanti: {e}'}
        centre = info.get('center')
        where = f' merkez=({centre[0]:.3f},{centre[1]:.3f})' if centre else ''
        print(f"[{n}] kare={info.get('frame')} sabit={int(bool(info.get('steady')))}"
              f" ocr={info.get('ocr_ms', '-')}ms{where} -> {info['result']}", flush=True)
        time.sleep(args.period)
    return 0


if __name__ == '__main__':
    sys.exit(main())
