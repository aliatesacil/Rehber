#!/usr/bin/env python3
"""Ses paketi kart testi: `RehberSesPaketiTest`in seri çıktısını paketin bilgisayardaki kopyasıyla karşılaştırır.

Kart (firmware/esp32/RehberSesPaketiTest) LittleFS'teki `/prompts.rpk`'den her sesi okur, CRC-32'sini alır,
libhelix ile çözer ve sonra RehberPoc'un `PocAudio`suyla çalar. Bu betik aynı paketi bilgisayarda açar ve
her ses için şunları denetler:
- Paket: girdinin yeri, uzunluğu ve CRC-32'si birebir aynı mı (LittleFS görüntüsü ve PromptPack.h ayrıştırması).
- Çözme: hatasız mı, MP3 çerçevelerinin hepsi çözüldü mü (bit deposu ve bilgi çerçevesi için en çok 2 eksik),
  örnekleme hızı aynı mı, ses sessiz değil mi.
- Hız: çözme gerçek zamandan en az `MIN_REALTIME` kat hızlı mı (kamera ve Wi-Fi görevleri de aynı işlemcide).
- Çalma: istekten susmaya kadar geçen süre, sesin süresinden en çok `PLAY_SLACK_MS` uzun mu (okuma ya da
  çözme gerçek zamana yetişmezse çalma uzar).

Kullanım:
  .tools/placement-python/bin/python scripts/hardware/prompt_pack_board_check.py --port /dev/ttyUSB0 --log kayit.txt
  python3 scripts/hardware/prompt_pack_board_check.py --from-log kayit.txt
Yükleme komutları: firmware/esp32/RehberSesPaketiTest/README.md.
"""
import argparse
import json
import pathlib
import re
import statistics
import struct
import sys
import time
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_PACK = ROOT / 'release' / 'poc-prompts' / 'prompts.rpk'
DEFAULT_PROMPTS = ROOT / 'release' / 'poc-prompts' / 'prompts.json'

# firmware/poc/PromptPack.h
MAGIC = b'RPK1'
HEADER = 8
ENTRY = 8
OUT_RATE = 16000            # PocAudio plays everything at 16 kHz

MAX_MISSING_FRAMES = 2      # libhelix: first frame(s) wait for the bit reservoir; the Xing/Info frame
MIN_PEAK = 1000             # a clip quieter than this (of 32767) is treated as silent
MIN_REALTIME = 2.0          # decode must run >= 2x real time
PLAY_SLACK_MS = 300         # request -> silence may exceed the clip by: open + read + ring drain polling
PLAY_EARLY_MS = 30          # ... and may be shorter only by timer granularity

LINE = re.compile(r'^(BOOT|PACK|CLIP|DECODED|PLAY|PLAYDONE|END)\b(.*)$')
FIELD = re.compile(r'(\w+)=(\S+)')

# MPEG audio Layer III: bitrate (kbit/s) by version, samplerate by version
_BR_V1 = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320)
_BR_V2 = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)
_SR = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}


# --- The pack, read on the computer -----------------------------------------------------------------
def read_pack(data):
    """[(n, offset, length)] for every entry with a clip; raises ValueError for a damaged pack."""
    if len(data) < HEADER or data[:4] != MAGIC:
        raise ValueError('paket başlığı yok (RPK1)')
    count = struct.unpack_from('<H', data, 4)[0]
    if not 0 < count <= 255 or HEADER + count * ENTRY > len(data):
        raise ValueError(f'girdi sayısı geçersiz: {count}')
    out = []
    for n in range(1, count + 1):
        off, length = struct.unpack_from('<II', data, HEADER + (n - 1) * ENTRY)
        if length:
            if off < HEADER + count * ENTRY or off + length > len(data):
                raise ValueError(f'{n}. girdi dosyanın dışını gösteriyor')
            out.append((n, off, length))
    return count, out


def mp3_frames(clip):
    """(frames, samplerate, samples per frame) of an MPEG Layer III stream; skips an ID3v2 tag."""
    i = 0
    if clip[:3] == b'ID3' and len(clip) >= 10:
        size = (clip[6] & 0x7F) << 21 | (clip[7] & 0x7F) << 14 | (clip[8] & 0x7F) << 7 | (clip[9] & 0x7F)
        i = 10 + size
    frames, rate, spf = 0, 0, 0
    while i + 4 <= len(clip):
        h = struct.unpack_from('>I', clip, i)[0]
        if h >> 21 != 0x7FF:
            i += 1
            continue
        ver, layer = (h >> 19) & 3, (h >> 17) & 3
        bri, sri, pad = (h >> 12) & 15, (h >> 10) & 3, (h >> 9) & 1
        if ver == 1 or layer != 1 or bri in (0, 15) or sri == 3:
            i += 1
            continue
        sr = _SR[ver][sri]
        if ver == 3:
            br, spf_here, length = _BR_V1[bri], 1152, 144 * _BR_V1[bri] * 1000 // sr + pad
        else:
            br, spf_here, length = _BR_V2[bri], 576, 72 * _BR_V2[bri] * 1000 // sr + pad
        if i + length > len(clip) + 1 or length < 4 or not br:
            break
        frames, rate, spf = frames + 1, sr, spf_here
        i += length
    return frames, rate, spf


def expected(pack_bytes, prompts=None):
    """{n: {...}} the board should report, from the pack file (and texts from prompts.json)."""
    count, entries = read_pack(pack_bytes)
    texts = {p['n']: p['text'] for p in prompts or []}
    exp = {}
    for n, off, length in entries:
        clip = pack_bytes[off:off + length]
        frames, rate, spf = mp3_frames(clip)
        exp[n] = {'off': off, 'len': length, 'crc': zlib.crc32(clip), 'frames': frames, 'sr': rate,
                  'ms': frames * spf * 1000 / rate if rate else 0, 'text': texts.get(n, '')}
    return count, exp


# --- The board's lines -------------------------------------------------------------------------------
def parse_log(text):
    """{'boot': {...}, 'pack': {...}, 'clips': {n: {...}}, 'plays': {n: ms}, 'decoded', 'playdone', 'end'}."""
    out = {'boot': None, 'pack': None, 'clips': {}, 'plays': {}, 'decoded': None, 'playdone': None, 'end': False}
    for raw in text.splitlines():
        m = LINE.match(raw.strip())
        if not m:
            continue
        kind, fields = m.group(1), dict(FIELD.findall(m.group(2)))
        if kind == 'BOOT':   # a reboot mid-log starts the record over
            out = {'boot': fields, 'pack': None, 'clips': {}, 'plays': {}, 'decoded': None, 'playdone': None,
                   'end': False}
        elif kind == 'PACK':
            out['pack'] = fields
        elif kind == 'CLIP' and fields.get('n', '').isdigit():
            out['clips'][int(fields['n'])] = fields
        elif kind == 'DECODED':
            out['decoded'] = fields
        elif kind == 'PLAY' and fields.get('n', '').isdigit() and fields.get('ms', '').isdigit():
            out['plays'][int(fields['n'])] = int(fields['ms'])
        elif kind == 'PLAYDONE':
            out['playdone'] = fields
        elif kind == 'END':
            out['end'] = True
    return out


def _int(fields, key, base=10):
    try:
        return int(fields[key], base)
    except (KeyError, ValueError):
        return None


def judge(log, count, exp):
    """(rows, summary, problems): one row per expected clip and the list of failures in Turkish."""
    problems, rows = [], []
    pack = log['pack'] or {}
    if not log['boot']:
        problems.append('kartın açılış satırı (BOOT) yok')
    if pack.get('fs') != '1':
        problems.append('LittleFS bağlanamadı (görüntü yüklenmemiş ya da bölüm farklı)')
    elif pack.get('file') != '1':
        problems.append('/prompts.rpk kartta yok')
    else:
        if _int(pack, 'entries') != count:
            problems.append(f"paket girdi sayısı kartta {pack.get('entries')}, dosyada {count}")
        if _int(pack, 'fw') is not None and _int(pack, 'fw') != count:
            problems.append(f"firmware {pack.get('fw')} cümle biliyor, pakette {count} girdi var")
    for n, e in sorted(exp.items()):
        c = log['clips'].get(n)
        row = {'n': n, 'text': e['text'], 'exp_ms': e['ms']}
        rows.append(row)
        if c is None or c.get('read') == '0':
            row['state'] = 'yok'
            problems.append(f'{n}: kart sesi okuyamadı')
            continue
        bad = []
        if (_int(c, 'off'), _int(c, 'len'), _int(c, 'crc', 16)) != (e['off'], e['len'], e['crc']):
            bad.append('paket baytları farklı')
        frames, err, sr, peak = _int(c, 'frames'), _int(c, 'err'), _int(c, 'sr'), _int(c, 'peak')
        if err:
            bad.append(f'{err} çözme hatası')
        if frames is None or not e['frames'] - MAX_MISSING_FRAMES <= frames <= e['frames']:
            bad.append(f"{frames}/{e['frames']} çerçeve çözüldü")
        if sr != e['sr']:
            bad.append(f"örnekleme {sr} Hz, beklenen {e['sr']}")
        if peak is None or peak < MIN_PEAK:
            bad.append('ses sessiz')
        out, dec_us = _int(c, 'out'), _int(c, 'dec_us')
        clip_ms = out * 1000 / OUT_RATE if out else 0
        row.update(clip_ms=clip_ms, read_ms=(_int(c, 'read_us') or 0) / 1000, dec_ms=(dec_us or 0) / 1000)
        row['realtime'] = clip_ms / row['dec_ms'] if row['dec_ms'] else None
        if row['realtime'] is not None and row['realtime'] < MIN_REALTIME:
            bad.append(f"çözme gerçek zamanın yalnız {row['realtime']:.1f} katı")
        play = log['plays'].get(n)
        if play is not None:
            row['play_ms'] = play
            row['play_over_ms'] = play - clip_ms
            if not -PLAY_EARLY_MS <= play - clip_ms <= PLAY_SLACK_MS:
                bad.append(f'çalma {play} ms, ses {clip_ms:.0f} ms')
        elif log['playdone'] and log['playdone'].get('audio') == '1':
            bad.append('çalınmadı')
        row['state'] = 'tamam' if not bad else '; '.join(bad)
        problems.extend(f'{n}: {b}' for b in bad)
    if log['playdone'] is None:
        problems.append('çalma aşaması bitmedi (PLAYDONE yok)')
    elif log['playdone'].get('audio') != '1':
        problems.append('PocAudio başlamadı')
    ok_rows = [r for r in rows if r.get('state') == 'tamam']
    rt = [r['realtime'] for r in rows if r.get('realtime')]
    over = [r['play_over_ms'] for r in rows if 'play_over_ms' in r]
    reads = [r['read_ms'] for r in rows if 'read_ms' in r]
    summary = {
        'entries': count,
        'ok': len(ok_rows),
        'total_clip_s': round(sum(r.get('clip_ms', 0) for r in rows) / 1000, 1),
        'realtime_min': round(min(rt), 1) if rt else None,
        'realtime_median': round(statistics.median(rt), 1) if rt else None,
        'read_ms_max': round(max(reads), 1) if reads else None,
        'read_ms_median': round(statistics.median(reads), 1) if reads else None,
        'play_over_ms_median': round(statistics.median(over)) if over else None,
        'play_over_ms_max': round(max(over)) if over else None,
        'boot': log['boot'],
    }
    return rows, summary, problems


# --- Serial --------------------------------------------------------------------------------------------
def capture(port, baud, timeout_s, log_path=None, reset=True):
    import serial  # pyserial; only the live mode needs it  # noqa: PLC0415
    p = serial.Serial()
    p.port, p.baudrate, p.timeout = port, baud, 0.2
    p.dtr = False   # ESP32-CAM-MB: DTR -> IO0, keep it high (no download mode)
    p.rts = False   # RTS -> EN
    p.open()
    if reset:
        p.rts = True
        time.sleep(0.12)
        p.rts = False
    lines, buf, start = [], b'', time.monotonic()
    out = open(log_path, 'w', encoding='utf-8') if log_path else None
    try:
        while time.monotonic() - start < timeout_s:
            buf += p.read(4096)
            while b'\n' in buf:
                raw, buf = buf.split(b'\n', 1)
                line = raw.decode('utf-8', 'replace').rstrip('\r')
                lines.append(line)
                if out:
                    out.write(line + '\n')
                    out.flush()
                if line.startswith(('PACK', 'DECODED', 'PLAYDONE')) or (line.startswith('PLAY ') and
                                                                         line.endswith('0 ms=0')):
                    print(line, flush=True)
                if line.strip() == 'END':
                    return '\n'.join(lines)
    finally:
        p.close()
        if out:
            out.close()
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', default='/dev/ttyUSB0')
    ap.add_argument('--baud', type=int, default=115200)
    ap.add_argument('--timeout', type=float, default=900, help='saniye (93 sesi çalmak ≈4 dk sürer)')
    ap.add_argument('--no-reset', action='store_true', help='kartı yeniden başlatma, yalnız dinle')
    ap.add_argument('--log', help='seri çıktıyı bu dosyaya da yaz')
    ap.add_argument('--from-log', help='kartı açmadan, kaydedilmiş bir çıktıyı değerlendir')
    ap.add_argument('--pack', default=str(DEFAULT_PACK))
    ap.add_argument('--prompts', default=str(DEFAULT_PROMPTS))
    ap.add_argument('--json', help='özeti ve satırları JSON olarak yaz')
    args = ap.parse_args(argv)

    pack_bytes = pathlib.Path(args.pack).read_bytes()
    prompts_path = pathlib.Path(args.prompts)
    prompts = json.loads(prompts_path.read_text(encoding='utf-8')) if prompts_path.exists() else None
    count, exp = expected(pack_bytes, prompts)
    if args.from_log:
        text = pathlib.Path(args.from_log).read_text(encoding='utf-8', errors='replace')
    else:
        text = capture(args.port, args.baud, args.timeout, args.log, reset=not args.no_reset)
    rows, summary, problems = judge(parse_log(text), count, exp)

    print(f"Ses paketi: {summary['ok']}/{summary['entries']} ses tamam, toplam {summary['total_clip_s']} s ses")
    if summary['realtime_min'] is not None:
        print(f"Çözme hızı: gerçek zamanın en az {summary['realtime_min']}, ortanca {summary['realtime_median']} katı")
    if summary['read_ms_max'] is not None:
        print(f"Paketten okuma (aç + başlık + girdi + ses): ortanca {summary['read_ms_median']} ms, "
              f"en çok {summary['read_ms_max']} ms")
    if summary['play_over_ms_median'] is not None:
        print(f"Çalma, sesin süresinden ortanca {summary['play_over_ms_median']} ms, "
              f"en çok {summary['play_over_ms_max']} ms uzun")
    for p in problems[:40]:
        print('  SORUN', p)
    if len(problems) > 40:
        print(f'  … {len(problems) - 40} sorun daha')
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps({'summary': summary, 'rows': rows, 'problems': problems},
                                                      ensure_ascii=False, indent=1), encoding='utf-8')
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
