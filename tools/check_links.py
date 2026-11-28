#!/usr/bin/env python3
"""Depodaki göreli Markdown bağlantılarını denetler.

Kullanım:
    python3 tools/check_links.py [--root .] [--verbose]

Üçüncü taraf kaynak kopyaları (`*/sources/*`) ve üretilmiş klasörler
(`.git`, `.tools`, `release`, build, `.gradle`, `__pycache__`) atlanır.
"""
import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
REF_RE = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+)")
SKIP_PARTS = {'.git', '.tools', 'release', 'build', '.gradle', '__pycache__'}


def link_targets(text):
    for match in LINK_RE.finditer(text):
        yield match.group(1)
    for line in text.splitlines():
        match = REF_RE.match(line)
        if match:
            yield match.group(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', default='.')
    parser.add_argument('--verbose', action='store_true')
    args = parser.parse_args()
    root = Path(args.root).resolve()
    broken = []
    checked = 0

    for path in root.rglob('*.md'):
        if any(part in SKIP_PARTS for part in path.parts):
            continue
        if 'sources' in path.parts:
            continue
        text = path.read_text(encoding='utf-8', errors='replace')
        for raw in link_targets(text):
            target = raw.strip()
            if target.startswith(('http://', 'https://', 'mailto:', '#', '/')):
                continue
            path_part = target.split('#', 1)[0]
            if not path_part:
                continue
            checked += 1
            resolved = (path.parent / unquote(path_part)).resolve()
            try:
                resolved.relative_to(root)
            except ValueError:
                continue
            if not resolved.exists():
                broken.append((path.relative_to(root).as_posix(), raw))

    if broken:
        print(f'HATA: {len(broken)} kırık bağlantı ({checked} kontrol edildi)')
        for source, target in broken:
            print(f'  {source}: {target}')
        return 1

    print(f'OK: {checked} göreli bağlantı kontrol edildi, kırık yok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
