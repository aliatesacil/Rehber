#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""unittest dosyalarını ayrı süreçlerde, aynı anda koşar; toplamı ve yalnız kalanların çıktısını yazar.

    python3 scripts/tests/run_parallel.py [-j 6] [-W error] tests/service/a_test.py tests/service/b_test.py ...

scripts/check.sh kullanır: aynı testler, aynı sonuç kuralı (biri kalırsa çıkış 1), daha kısa süre. Gerçek Firefox'la
mağaza sayfası bekleyen dosya tek başına 5 dakikadan uzun sürdüğü için ayrıca bölünür (SPLIT).
"""
import argparse
import concurrent.futures
import os
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPLIT = {'tests/service/shop_order_test.py': 4}
TIMEOUT_S = 1200


def test_names(path):
    """'package.module.Class.test_x' for every test method in the file, read from its source."""
    module, cls, names = path[:-3].replace('/', '.'), None, []
    for line in (ROOT / path).read_text(encoding='utf-8').splitlines():
        if m := re.match(r'class (\w+)\(', line):
            cls = m[1]
        elif cls and (m := re.match(r'    def (test\w*)\(', line)):
            names.append(f'{module}.{cls}.{m[1]}')
    return names


def jobs(paths):
    for path in paths:
        parts = SPLIT.get(path)
        if parts:
            names = test_names(path)
            yield from ((f'{path} [{i + 1}/{parts}]', names[i::parts]) for i in range(parts) if names[i::parts])
        else:
            yield path, [path]


def run(job, warnings):
    title, targets = job
    began = time.monotonic()
    cmd = [sys.executable, *(f'-W{w}' for w in warnings), '-m', 'unittest', *targets]
    try:
        done = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TIMEOUT_S,
                              text=True, encoding='utf-8', errors='replace')
        code, out = done.returncode, done.stdout
    except subprocess.TimeoutExpired as err:
        out = err.stdout or ''
        code, out = 1, (out.decode('utf-8', 'replace') if isinstance(out, bytes) else out) + f'\n{TIMEOUT_S} sn aşıldı'
    ran = re.findall(r'^Ran (\d+) tests?', out, re.M)
    skipped = re.findall(r'skipped=(\d+)', out)
    if not ran:             # a file that stopped before unittest's own count did not pass, whatever it returned
        code = code or 1
    return title, code, int(ran[-1]) if ran else 0, int(skipped[-1]) if skipped else 0, time.monotonic() - began, out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('-j', type=int, default=max(1, min(6, (os.cpu_count() or 2) // 2)), help='aynı anda en çok kaç süreç')
    p.add_argument('-W', action='append', default=[], metavar='KURAL', help='Python uyarı kuralı, ör. error')
    p.add_argument('files', nargs='+')
    a = p.parse_args(argv)
    missing = [f for f in a.files if not (ROOT / f).is_file()]
    if missing:
        p.error('dosya yok: ' + ', '.join(missing))
    began, total, skipped, failed = time.monotonic(), 0, 0, []
    work = sorted(jobs(a.files), key=lambda j: j[0].split(' ')[0] not in SPLIT)       # the long ones first
    with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for title, code, ran, skip, took, out in pool.map(lambda j: run(j, a.W), work):
            total, skipped = total + ran, skipped + skip
            if code:
                failed.append(title)
                print(f'--- KALDI: {title} ({took:.0f} sn)\n{out.rstrip()}\n', flush=True)
    print(f'Ran {total} tests in {time.monotonic() - began:.3f}s ({len(a.files)} dosya, {a.j} süreç)')
    print('FAILED: ' + ', '.join(failed) if failed else 'OK' + (f' (skipped={skipped})' if skipped else ''))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
