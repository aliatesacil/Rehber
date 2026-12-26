"""Kırmızı takımın üçüncü turunu ikiye ayırır: kurallar "açık" yarıyla düzeltilir, "ayrılmış" yarı bir kez ölçülür.

Bir çekirdek metnin bütün türevleri (kırılmış, birleşik, aksansız, büyük harfli, ek satırlı) çekirdeğiyle aynı yarıdadır.
Ürün adıyla fiyat ve soru niyeti satırları ayırmadan önce görüldüğü için bütünüyle açık yarıdadır.
Kullanım: red_team_split.py <vakalar3.tsv> <çıktı klasörü>
"""
import collections
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
from scene import tr_fold  # noqa: E402

SEED = 313
SEEN = ('urun-adiyla-fiyat', 'niyet')


def key(text):
    return re.sub(r'[^a-z0-9%]', '', tr_fold(text.replace('\\n', '\n')))


def main():
    lines = Path(sys.argv[1]).read_text(encoding='utf-8').splitlines()
    rows = [line.split('\t') for line in lines[1:]]
    added = key('Günde 2 kez 1 tablet')
    group = {}
    for row in rows:
        name, text = row[0], re.split(r' ≠ | \| model: ', row[2])[0]
        group[id(row)] = key(text).replace(added, '', 1) if name == 'turetme/ikinci-satir' else key(text)
    strata = collections.defaultdict(list)      # each group is drawn within the first class it appears in
    for row in rows:
        if group[id(row)] not in {g for members in strata.values() for g in members}:
            strata[row[0]].append(group[id(row)])
    rng, held = random.Random(SEED), set()
    for name in sorted(strata):
        if name not in SEEN:
            members = sorted(strata[name])
            rng.shuffle(members)
            half = len(members) // 2 + (len(members) % 2 and rng.random() < 0.5)
            held.update(members[:half])
    out = Path(sys.argv[2])
    counts = collections.Counter()
    with open(out / 'acik.tsv', 'w', encoding='utf-8') as seen, open(out / 'ayrilmis.tsv', 'w', encoding='utf-8') as unseen:
        for file in (seen, unseen):
            file.write(lines[0] + '\n')
        for row, line in zip(rows, lines[1:]):
            is_held = group[id(row)] in held and row[0] not in SEEN
            (unseen if is_held else seen).write(line + '\n')
            counts[row[0].split('/')[0], 'ayrilmis' if is_held else 'acik'] += 1
    for name, n in sorted(counts.items()):
        print(*name, n)


if __name__ == '__main__':
    main()
