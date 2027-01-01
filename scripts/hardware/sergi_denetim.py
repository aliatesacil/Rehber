#!/usr/bin/env python3
"""Sergi sabahı denetimi: gösteriye başlamadan ne eksik, ne yapılacak? 3 saniyeden kısa sürer, hiçbir ayarı değiştirmez.

  python3 scripts/hardware/sergi_denetim.py            denetler; DUR yoksa 0 döner
  bash scripts/hardware/sergi.sh                       denetler, sonra gösteriyi açar (docs/guides/SERGI_GUNU.md)
TAMAM: hazır. BAK: gösteri açılır ama bunu düzeltin. DUR: bu düzelmeden okuma ya da ses çalışmaz. ELLE: bu bilgisayarda ölçülemedi.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import usb_read_bridge as base  # noqa: E402
import rehber_masa as masa  # noqa: E402
import sunum  # noqa: E402

OK, LOOK, STOP, HAND = 'TAMAM', 'BAK', 'DUR', 'ELLE'
MODEL_MIB, DISK_GB, LOUD = 6600, 1.0, 0.5      # Gemma 4 E4B ≈6,6 GB; kulaklıksız duyulacak en az ses düzeyi (kararımız)


def run(*cmd, timeout=2.5):
    """Komutun çıktısı; komut yoksa, hata verirse ya da takılırsa None."""
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return done.stdout.strip() if done.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def fetch(url):
    with urllib.request.urlopen(url, timeout=2.5) as r:
        return json.loads(r.read())


def power(root='/sys/class/power_supply'):
    def read(path):
        try:
            return Path(path).read_text(encoding='ascii').strip()
        except OSError:
            return ''
    supplies = [Path(p) for p in glob.glob(f'{root}/*')]
    batteries = [p for p in supplies if read(p / 'type') == 'Battery' and read(p / 'scope') != 'Device']      # fare ve kulaklık değil
    if not batteries:
        return OK, 'pilsiz bilgisayar'
    charge = read(batteries[0] / 'capacity') or '?'
    if any(read(p / 'online') == '1' for p in supplies if p not in batteries) or read(batteries[0] / 'status') in ('Charging', 'Full'):
        return OK, f'takılı, pil %{charge}'
    return STOP, f'takılı değil (pil %{charge}). Pilde model yavaşlar, okuma yetişmez: şarj aletini takın'


def card(ports=None, given='auto'):
    """Kartı köprünün kendisi gibi seçer (usb_read_bridge.pick_port): burada TAMAM yazıp orada "bulunamadı" çıkmasın."""
    ports = base.serial_ports() if ports is None else ports
    port = base.pick_port(given, ports)
    if port is None:
        return STOP, 'bulunamadı. USB veri kablosunu takın ya da yedek kabloyu deneyin'
    if not os.access(port, os.R_OK | os.W_OK):
        return STOP, f'{port} açılamıyor. sudo usermod -aG dialout $USER yazın, oturumu kapatıp açın'
    others = [p for p, _ in ports if p != port and re.search(r'tty(USB|ACM)', p)]
    if others:
        return LOOK, f"{port} seçilecek, ama {', '.join(others)} de takılı. Yalnız kartın veri kablosu kalsın"
    return OK, port


def tesseract(run=run):
    try:
        base._need_tesseract()
    except RuntimeError as e:
        return STOP, str(e)
    langs = run(shutil.which('tesseract') or 'tesseract', '--list-langs')
    if langs is not None and 'tur' not in langs.split():
        return STOP, 'Türkçe dil dosyası yok: sudo apt install tesseract-ocr-tur (internet ister)'
    return OK, 'Türkçe okuyucu kurulu'


def model(name=base.VLM_DEFAULT, url='http://127.0.0.1:11434', fetch=fetch):
    try:
        have = [m.get('name') for m in fetch(url + '/api/tags').get('models', [])]
    except (OSError, ValueError):
        return STOP, 'Ollama kapalı: sudo systemctl start ollama. Olmuyorsa komuta --vlm= ekleyin (yedek kip)'
    if name not in have:
        return STOP, f'{name} kurulu değil. İnternet varken: ollama pull {name}. Şimdilik --vlm= ekleyin'
    return OK, name


def graphics(run=run, fetch=fetch, url='http://127.0.0.1:11434'):
    try:
        if fetch(url + '/api/ps').get('models'):
            return OK, 'model bellekte'
    except (OSError, ValueError):
        pass
    out = run('nvidia-smi', '--query-gpu=memory.total,memory.used', '--format=csv,noheader,nounits')
    found = re.match(r'(\d+), *(\d+)', out or '')
    if not found:
        return HAND, 'bellek ölçülemedi; oyun ve video programlarını kapatın'
    free = int(found.group(1)) - int(found.group(2))
    if free < MODEL_MIB:
        return LOOK, f'{free / 1000:.1f} GB boş, model {MODEL_MIB / 1000:.1f} ister. Ekran kartını kullanan programları kapatın'.replace('.', ',', 2)
    return OK, f'{free / 1000:.1f} GB boş'.replace('.', ',')


def sound(run=run, player=None):
    if (player or masa.desk_alarm.player)() is None:
        return LOOK, 'alarm için ses çalıcı yok; sayfanın sesi yine çalışır'
    out = run('wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@')
    found = re.search(r'([\d.]+)', out or '')
    if not found:
        return HAND, 'düzeyi ölçülemedi; bir kez dinleyin'
    level = float(found.group(1))
    if 'MUTED' in out:
        return STOP, 'kapalı (sessizde). Hoparlörü açın'
    return (OK if level >= LOUD else LOOK), f"düzey %{round(100 * level)}{'' if level >= LOUD else '; salon gürültülüdür, yükseltin'}"


def voice():
    if base.PiperVoice.find() is None:
        return STOP, 'Türkçe ses bulunamadı (.tools/piper-voices). Cevap yalnız ekranda yazar'
    return OK, 'Türkçe ses hazır'


def listening():
    if base.find_stt_python() is None:
        return LOOK, 'konuşma tanıma kurulu değil; soruları 1-5 tuşlarıyla sorun'
    return OK, 'konuşma tanıma kurulu'


def disk(path=base.ROOT, usage=shutil.disk_usage):
    free = usage(path).free / 1e9
    return (OK, f'{free:.0f} GB boş') if free >= DISK_GB else (LOOK, 'neredeyse dolu; birkaç dosya silin')


def lock(run=run):
    idle, locked = run('gsettings', 'get', 'org.gnome.desktop.session', 'idle-delay'), run('gsettings', 'get', 'org.gnome.desktop.screensaver', 'lock-enabled')
    if idle is None:
        return HAND, 'ölçülemedi; ekranın kendiliğinden kapanmasını ve kilidi elle kapatın'
    if re.search(r'\b0$', idle) is None:
        return LOOK, 'ekran bir süre sonra kapanır: gsettings set org.gnome.desktop.session idle-delay 0'
    if locked == 'true':
        return LOOK, 'kilit açık: gsettings set org.gnome.desktop.screensaver lock-enabled false'
    return OK, 'ekran açık kalır'


def wifi(run=run):
    state = run('nmcli', 'radio', 'wifi')
    if state is None:
        return HAND, 'ölçülemedi; kapalı olduğunu simgeden görün'
    return (OK, 'kapalı') if state == 'disabled' else (LOOK, 'açık. Kapatın: nmcli radio wifi off (isterseniz jürinin önünde)')


def port(argv=()):
    busy = masa.busy_port(list(argv))
    return (STOP, f'{busy} dolu: REHBER açık olabilir. Açık pencereyi kullanın ya da Ctrl+C ile kapatın') if busy else (OK, 'boş')


def notes():
    try:
        found = sunum.plan()
    except (OSError, ValueError):
        found = {'adimlar': [], 'ariza': []}
    if not found['adimlar'] or not found['ariza']:
        return LOOK, f'{sunum.GUIDE.name} içindeki tablo okunamadı; jüri ekranı çalışır, notları boş kalır'
    return OK, f"{len(found['adimlar'])} adım, {len(found['ariza'])} arıza çözümü"


def checks(argv=()):
    """[(ad, denetim)]. Komutta kapatılan (--vlm= yedek kip, --no-voice, --stt off) denetlenmez."""
    ap = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    for name in ('--vlm', '--port', '--stt'):
        ap.add_argument(name)
    ap.add_argument('--no-voice', action='store_true')
    own = ap.parse_known_args(list(argv))[0]
    rows = [('Priz', power), ('Kart', lambda: card(given=own.port or 'auto')), ('Okuyucu', tesseract)]
    rows += [] if own.vlm == '' else [('Görsel model', lambda: model(own.vlm or base.VLM_DEFAULT)), ('Ekran kartı', graphics)]
    rows += [('Ses', sound)] + ([] if own.no_voice else [('Seslendirme', voice)]) + ([] if own.stt == 'off' else [('Dinleme', listening)])
    return rows + [('Wi-Fi', wifi), ('Ekran', lock), ('Disk', disk), ('Kapı', lambda: port(argv)), ('Notlar', notes)]


def examine(rows):
    """Hepsi aynı anda; biri çökerse denetim sürer."""
    def one(row):
        try:
            return (row[0], *row[1]())
        except Exception as e:  # noqa: BLE001
            return row[0], HAND, f'denetlenemedi ({type(e).__name__}: {e})'
    with ThreadPoolExecutor(max_workers=len(rows)) as pool:
        return list(pool.map(one, rows))


def report(found):
    order = {STOP: 0, LOOK: 1, HAND: 2, OK: 3}
    lines = [f'{state:5}  {name:13} {words}' for name, state, words in sorted(found, key=lambda r: order[r[1]])]
    stops, looks = (sum(r[1] == s for r in found) for s in (STOP, LOOK))
    last = f'{stops} şey düzelmeden gösteri çalışmaz.' if stops else f'Gösteri açılabilir; {looks} şeye bakın.' if looks else 'Hazır.'
    return '\n'.join([*lines, last])


def main(argv=None):
    found = examine(checks(sys.argv[1:] if argv is None else argv))
    print(report(found))
    return 1 if any(r[1] == STOP for r in found) else 0


if __name__ == '__main__':
    sys.exit(main())
