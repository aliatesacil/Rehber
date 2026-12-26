#!/usr/bin/env python3
"""IRAM bütçe kapısı: ESP32 (klasik) derlemesinde boş IRAM bir eşiğin altına düşerse hata ver.

Mikrofonlu PoC derlemesinde IRAM'de yalnız ≈700 B boş (firmware/esp32/RehberPoc/README.md); IRAM'e
kod ekleyen bir değişiklik bağlamayı kırar ya da son baytları yer. Bu betik bunu derleme sonrası
ölçer ve sayıyı elle tabloya yazmayı beklemeden durdurur.

Hesap (firmware/poc/README.md ile aynı): boş = 131072 − (.iram0.vectors + .iram0.text). Sayılar
`xtensa-esp32-elf-size -A <elf>` çıktısından okunur.

Kullanım (proje çekirdeği 3.3.2 ile derledikten sonra; başka çekirdekle ölçülen sayı karşılaştırılmaz):
  python3 scripts/firmware/iram_budget.py --elf <derleme>/RehberPoc.ino.elf --min-free 512 --label mikrofonlu
  python3 scripts/firmware/iram_budget.py --size-output size.txt --min-free 512
Çıkış kodu: 0 bütçe içinde, 1 eşiğin altında, 2 kullanım/okuma hatası.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

IRAM_TOTAL = 131072  # ESP32 IRAM0 bölgesi (128 KiB), bu projedeki ölçüm tanımı
SECTIONS = ('.iram0.vectors', '.iram0.text')
DEFAULT_MIN_FREE = 512
_ROW = re.compile(r'^(\.\S+)\s+(\d+)\s+(\d+)\s*$')


class BudgetError(ValueError):
    """Okunamayan ya da eksik `size -A` çıktısı."""


def parse_size_output(text):
    """`size -A` satırları -> {bölüm: bayt}."""
    sizes = {}
    for line in (text or '').splitlines():
        m = _ROW.match(line.strip())
        if m:
            sizes[m.group(1)] = sizes.get(m.group(1), 0) + int(m.group(2))
    return sizes


def iram_free(sizes, total=IRAM_TOTAL):
    missing = [s for s in SECTIONS if s not in sizes]
    if missing:
        raise BudgetError('size çıktısında yok: ' + ', '.join(missing) + ' (ESP32 ELF mi?)')
    used = sum(sizes[s] for s in SECTIONS)
    return total - used, used


def find_size_tool():
    """PATH ya da arduino-cli veri klasörlerinde xtensa-esp32-elf-size."""
    found = shutil.which('xtensa-esp32-elf-size')
    if found:
        return found
    roots = [os.environ.get('REHBER_ARDUINO_DATA', ''), '/tmp/rehber-v03-tools/data',
             str(Path.home() / '.arduino15')]
    for root in filter(None, roots):
        hits = sorted(glob.glob(os.path.join(root, 'packages/esp32/tools/**/bin/xtensa-esp32-elf-size'),
                                recursive=True))
        if hits:
            return hits[-1]
    return None


def check(text, min_free=DEFAULT_MIN_FREE, label=''):
    free, used = iram_free(parse_size_output(text))
    return {'label': label, 'iram_used': used, 'iram_free': free, 'min_free': min_free, 'ok': free >= min_free}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument('--elf', help='derlenmiş ELF (size aracıyla okunur)')
    src.add_argument('--size-output', help='kaydedilmiş `size -A` çıktısı (- = stdin)')
    p.add_argument('--size-tool', help='xtensa-esp32-elf-size yolu (yoksa aranır)')
    p.add_argument('--min-free', type=int, default=DEFAULT_MIN_FREE, help='izin verilen en az boş IRAM (bayt)')
    p.add_argument('--label', default='', help='rapordaki ad (ör. mikrofonlu)')
    a = p.parse_args(argv)
    try:
        if a.elf:
            tool = a.size_tool or find_size_tool()
            if not tool:
                raise BudgetError('xtensa-esp32-elf-size bulunamadı (--size-tool verin; çekirdek 3.3.2 kurulu mu?)')
            text = subprocess.run([tool, '-A', a.elf], check=True, capture_output=True, text=True).stdout
        elif a.size_output == '-':
            text = sys.stdin.read()
        else:
            text = Path(a.size_output).read_text(encoding='utf-8')
        result = check(text, a.min_free, a.label)
    except (BudgetError, OSError, subprocess.CalledProcessError) as e:
        print(f'iram_budget: {e}', file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    if not result['ok']:
        print(f'iram_budget: boş IRAM {result["iram_free"]} B < {a.min_free} B '
              f'({a.label or "derleme"}); IRAM_ATTR eklenen kodu flaşa taşıyın', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
