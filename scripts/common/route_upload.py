#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Validate a reviewed route, encode it, optionally upload over USB (pyserial)."""
import argparse, json, math, struct, zlib, time
from pathlib import Path

def encode(obj):
    if obj.get('version') != 1 or obj.get('walked_and_reviewed') is not True:
        raise ValueError('Yalnızca yürünerek kontrol edilmiş version=1 rotalar yüklenebilir.')
    pts = obj.get('points', [])
    if not 2 <= len(pts) <= 100:
        raise ValueError('Bağımsız GPS rotası 2–100 nokta içermeli.')
    payload = bytearray(struct.pack('<4sHBB', b'RBR2', len(pts), 0, 0))
    prev = None
    for i, p in enumerate(pts):
        lat, lon, cue = p['lat'], p['lon'], p['cue']
        if (not isinstance(lat, (int,float)) or isinstance(lat,bool) or not isinstance(lon,(int,float)) or isinstance(lon,bool)
            or not math.isfinite(lat) or not math.isfinite(lon) or not -85 <= lat <= 85 or not -180 <= lon <= 180
            or type(cue) is not int or cue not in (1,2,3,4) or ((i == len(pts)-1) != (cue == 4)) or (i == 0 and cue != 3)):
            raise ValueError(f'Geçersiz nokta: {i+1}')
        la,lo=round(lat*1e7),round(lon*1e7)
        if prev:
            dx=(lo-prev[1])*math.cos((la+prev[0])*0.5e-7*math.pi/180)
            dy=la-prev[0]
            if not 25 <= math.hypot(dx,dy)*0.0111194926644559 <= 200:
                raise ValueError(f'{i}–{i+1} arası 25–200 metre olmalı.')
        payload += struct.pack('<iiB', la,lo,cue)
        prev=(la,lo)
    payload += struct.pack('<I', zlib.crc32(payload))
    return bytes(payload)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('route',type=Path);p.add_argument('--output',type=Path);p.add_argument('--port')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--v10-flash', action='store_true', help='ESP32 v10/v11: doğrulanmış rotayı ayrı flash alanına kaydet')
    mode.add_argument('--v10-ram', action='store_true', help='ESP32 v10/v11: u komutuyla yalnız RAM yükle; yeniden açılışta rota silinir')
    a=p.parse_args(); data=encode(json.loads(a.route.read_text()))
    if a.output:a.output.write_bytes(data)
    if a.port:
        import serial
        print('USB bağlıyken READ düğmesini tutun; yükleme bitene kadar bırakmayın.')
        with serial.Serial(a.port,115200,timeout=.2,write_timeout=3) as s:
            time.sleep(1);s.reset_input_buffer();s.write(b'u' if a.v10_ram else b'U' if a.v10_flash else b'RBR-UPLOAD\n');s.flush()
            deadline=time.monotonic()+5
            while time.monotonic()<deadline:
                line=s.readline().strip()
                if line==(b'READY-V10-RAM' if a.v10_ram else b'READY-V10-FLASH' if a.v10_flash else b'READY'):break
                if line.startswith(b'ERR'):raise RuntimeError(line.decode())
            else:raise RuntimeError('Bileklik hazır yanıtı vermedi. USB ve READ düğmesini kontrol et.')
            s.write(struct.pack('<H',len(data))+data);s.flush()
            deadline=time.monotonic()+10
            while time.monotonic()<deadline:
                line=s.readline().strip()
                if line==(b'OK-V10-RAM' if a.v10_ram else b'OK-V10-FLASH' if a.v10_flash else b'OK'):
                    print('Rota yalnız RAM belleğe yüklendi. READ düğmesini bırakın; en az 1 saniye sonra v komutuyla başlatılabilir.' if a.v10_ram else 'Rota flash hafızaya kaydedildi; yönlendirme otomatik başlamaz.');return
                if line.startswith(b'ERR'):raise RuntimeError(line.decode())
            raise RuntimeError('Kayıt onayı alınamadı; yüklemeyi doğrulamadan kullanmayın.')
    print(f'Rota doğrulandı: {(len(data)-12)//9} nokta, {len(data)} bayt.')
if __name__=='__main__':main()
