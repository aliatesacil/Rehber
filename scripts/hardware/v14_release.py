#!/usr/bin/env python3
"""v14'ün üretim klasörü: fabrikaya ve baskıcıya gidecek dosyalar tek yerde, sağlama toplamlarıyla. Hiçbir yere yüklemez.

  python scripts/hardware/v14_release.py            hardware/v14-anakart/uretim/ klasörünü yeniden üretir (KiCad ortamı; v14_board.py'ninki)
  python scripts/hardware/v14_release.py --check    klasör kaynaklarla aynı mı, Gerber'ler paneli tam anlatıyor mu (KiCad istemez)
Kasa dosyaları v14_case.py --cad'in ürettikleridir. Denetim Gerber, delik ve kart dosyalarını KiCad'siz okur; her pedi, deliği ve parçayı kartla karşılaştırır.
"""
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

from shapely.geometry import Point, Polygon, box as rect
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v14_case as case  # noqa: E402
import v14_fit as fit  # noqa: E402
import v14_panel as panel  # noqa: E402
import v14_schematic as schematic  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = fit.BASE / 'uretim'
BOARDS = {'ana': fit.BASE / 'kicad/rehber-v14.kicad_pcb', 'nabiz': fit.BASE / 'kicad-nabiz/rehber-v14-nabiz.kicad_pcb'}
SOURCES = [*BOARDS.values(), fit.BASE / 'bom.json', Path(__file__).with_name('v14_panel.py')]
COPPER = {'F_Cu': 'üst', 'In1_Cu': 'iç 1', 'In2_Cu': 'iç 2', 'B_Cu': 'alt'}
NEEDED = {*COPPER, 'F_Mask', 'B_Mask', 'F_Paste', 'F_Silkscreen', 'B_Silkscreen', 'Edge_Cuts'}
PANEL = (70.0, 70.0)
# JLCPCB önizlemesinde (25 Aralık 2026) parçanın 1. ucu ortasına göre nerede çizildi: (sağa, yukarı; yalnız yön önemli, o sırada dosyadaki dönüş).
# Dizgi makinesi fabrikanın kendi çizimini kullanır; KiCad'in dönüşü ona uymayabilir. Parça numarası değişirse yeniden bakılmalıdır.
SEEN = {'C2913202': (-46, -60, 90), 'C15464': (22, 55, -90), 'C2845237': (-34, 42, 0), 'C70288': (-15, 22, -90), 'C5777771': (-33, 15, -90),
        'C892059': (14, -11, 180), 'C910544': (46, -22, 90), 'C527464': (-28, -59, 0), 'C967633': (-33, -57, 90), 'C2680319': (-10, 11, -90),
        'C2859066': (47, 31, -90), 'C250433': (-19, -31, 0), 'C15127': (26, 27, 90), 'C236117': (-22, -38, 0), 'C145189': (-13, -23, 0),
        'C5140547': (-1, 0, 0), 'C134410': (-1, 0, 0), 'C910729': (13, 0, 180), 'C22390138': (-13, 19, 180)}
J9 = (45.6, 27.0)                                       # v14_board.FIXED; eksi işareti bu eksende verilir
MIDDLE = {'C2913202', 'C561390'}                         # fabrikanın ortası lehim yerlerinin ortasıdır, KiCad'inki gövdenin: U1 ve J4


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pack(target, rows):
    """Aynı içerikten hep aynı zip: tarih yazılmaz."""
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(rows.items()):
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)


def layer(name):
    return next((k for k in sorted(NEEDED, key=len, reverse=True) if name.removesuffix(Path(name).suffix).endswith(k)), None)


def outline(text):
    """Kenar katmanının (x0, y0, x1, y1) mm sınırı ve açık kalan uç sayısı."""
    scale = 10 ** int(re.search(r'%FSLAX\d(\d)Y\d\d\*%', text).group(1))
    at, ends, box = None, {}, [1e9, 1e9, -1e9, -1e9]
    for x, y, d in re.findall(r'^X(-?\d+)Y(-?\d+)(?:I-?\d+J-?\d+)?D0([12])\*', text, re.M):
        new = (int(x) / scale, int(y) / scale)
        if d == '1':
            for q in (at, new):
                k = (round(q[0], 3), round(q[1], 3))
                ends[k] = ends.get(k, 0) + 1
                box = [min(box[0], q[0]), min(box[1], q[1]), max(box[2], q[0]), max(box[3], q[1])]
        at = new
    return [round(v, 3) for v in box], sum(n % 2 for n in ends.values())


def flashes(text):
    """Gerber'de tek vuruşla basılan şekillerin (ped, geçiş) ortaları, mm."""
    scale, at, out = 10 ** int(re.search(r'%FSLAX\d(\d)Y\d\d\*%', text).group(1)), [0, 0], []
    for x, y, d in re.findall(r'^(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?D0([123])\*', text, re.M):
        at = [int(x) / scale if x else at[0], int(y) / scale if y else at[1]]
        if d == '3':
            out.append(tuple(at))
    return out


def moves(text):
    """[(x, y, çiziyor mu)]: Gerber'in çizgi ve bölge kenarları, mm."""
    scale = 10 ** int(re.search(r'%FSLAX\d(\d)Y\d\d\*%', text).group(1))
    return [(int(x) / scale, int(y) / scale, d == '1') for x, y, d in re.findall(r'^X(-?\d+)Y(-?\d+)(?:I-?\d+J-?\d+)?D0([12])\*', text, re.M)]


def regions(text):
    """Gerber'de içi dolu çizilen alanlar (delikler ince yarıkla dışarı bağlıdır)."""
    head, out = re.search(r'%FSLAX\d\d\d\d\d\*%|%FSLAX\d\dY\d\d\*%', text).group(0) + '\n', []
    for body in re.findall(r'^G36\*\n(.*?)^G37\*', text, re.M | re.S):
        ring = [(x, y) for x, y, _ in moves(head + body)]
        out.append(Polygon(ring).buffer(0.0005).buffer(-0.0005))
    return out


def drilled(text):
    """Excellon: [(çap, x, y)]"""
    size, tool, out = {t: float(d) for t, d in re.findall(r'^T(\d+)C([\d.]+)', text, re.M)}, None, []
    for row in text.splitlines():
        if re.fullmatch(r'T\d+', row):
            tool = row[1:]
        elif tool and (m := re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)', row)):
            out.append((size[tool], float(m[1]), float(m[2])))
    return out


def tree(text):
    """KiCad dosyası -> iç içe listeler."""
    stack = [[]]
    for quoted, mark, word in re.findall(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', text):
        if mark == '(':
            stack.append([])
        elif mark == ')':
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(word or quoted)
    return stack[0][0]


def kids(node, name):
    return [k for k in node if isinstance(k, list) and k and k[0] == name]


def design(name):
    """Kart dosyasından, panel eksenlerinde beklenenler: {'delik': [(çap, x, y)], 'ped': {katman: [(x, y)]}, 'parca': {ad: (x, y, dönüş)}}"""
    board, (px, py) = tree(BOARDS[name].read_text(encoding='utf-8')), next(place for n, place, _ in panel.PLACES if n == name)
    edge = [tuple(map(float, p[1:3])) for kind in ('gr_line', 'gr_arc') for g in kids(board, kind) if kids(g, 'layer')[0][1] == 'Edge.Cuts' for p in (kids(g, 'start') + kids(g, 'mid') + kids(g, 'end'))]
    x0, y1 = min(x for x, _ in edge), max(y for _, y in edge)

    def spot(x, y):
        return x - x0 + px, y1 - y + py
    out = {'delik': [], 'ped': {k: [] for k in ('F_Cu', 'B_Cu', 'F_Mask', 'B_Mask', 'F_Paste')}, 'parca': {}, 'uc': {}, 'orta': {}, 'isi': {}}
    for v in kids(board, 'via'):
        out['delik'].append((float(kids(v, 'drill')[0][1]), *spot(*map(float, kids(v, 'at')[0][1:3]))))
    for f in kids(board, 'footprint'):
        fx, fy, turn = (*map(float, kids(f, 'at')[0][1:]), 0.0)[:3]
        ref = next(t[2] for t in kids(f, 'property') if t[1] == 'Reference')
        out['parca'][ref] = (*spot(fx, fy), turn)
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        named = []
        for q in kids(f, 'pad'):
            x, y = map(float, kids(q, 'at')[0][1:3])
            at = spot(fx + x * c + y * s, fy - x * s + y * c)
            if q[1]:
                named.append(at)
                if q[1] in ('1', 'A1'):
                    out['uc'].setdefault(ref, at)
            if kids(q, 'drill'):
                out['delik'].append((float(kids(q, 'drill')[0][1]), *at))
            layers = kids(q, 'layers')[0][1:]
            if q[1] == panel.CAPS.get(ref) and 'F.Mask' in layers:      # maske açıklığı panelde kapaklı çizilir (v14_panel.finish)
                w, h = map(float, kids(q, 'size')[0][1:])
                out['isi'][ref], layers = rect(at[0] - w / 2, at[1] - h / 2, at[0] + w / 2, at[1] + h / 2), [n for n in layers if n != 'F.Mask']
            for k in out['ped']:
                if q[2] != 'np_thru_hole' and (k.replace('_', '.') in layers or '*.' + k[2:] in layers):
                    out['ped'][k].append(at)
        if named:
            out['orta'][ref] = tuple((min(v) + max(v)) / 2 for v in zip(*named))
    return out


def placement(ref, code, board, seen=SEEN):
    """Dizgi makinesine yazılacak (x, y, dönüş): 1. uç, fabrikanın çiziminde de kartta olduğu köşeye gelir."""
    x, y, turn = board['parca'][ref]
    middle = board['orta'][ref] if code in MIDDLE else (x, y)
    if not re.match(r'(U|Q|D|FL|MK)\d', ref):
        return (*middle, turn)
    if code not in seen:
        raise ValueError(f'{ref} ({code}): 1. ucun yönüne fabrikanın önizlemesinde bakılmadı')
    dx, dy, then = seen[code]
    own, pad = math.degrees(math.atan2(dy, dx)) - then, board['uc'][ref]
    want = math.degrees(math.atan2(pad[1] - board['orta'][ref][1], pad[0] - board['orta'][ref][0]))
    off = lambda a: abs((own + a - want + 180) % 360 - 180)
    best = min((turn + quarter for quarter in (0, -90, 90, 180)), key=off)
    if off(best) > 30:
        raise ValueError(f'{ref} ({code}): 1. uç hiçbir çeyrek dönüşte yerine gelmiyor ({off(best):.0f}°)')
    return (*middle, (best + 180) % 360 - 180)


def missing(want, have, reach=0.02):
    """want'taki noktalardan have'de karşılığı olmayanlar (son iki değer x, y; öncekiler aynı olmalı)."""
    grid = {}
    for h in have:
        grid.setdefault((*h[:-2], round(h[-2]), round(h[-1])), []).append(h[-2:])
    return [w for w in want if not any(math.dist(w[-2:], h) < reach for i in (-1, 0, 1) for j in (-1, 0, 1) for h in grid.get((*w[:-2], round(w[-2]) + i, round(w[-1]) + j), ()))]


def read_zip(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def table(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def listed_parts():
    """bom.json'daki satırlar: [(parça adı, yerler, kılıf, LCSC)]"""
    return [(s['mpn'], s['yerler'], s['kilif'], s['lcsc']) for b in json.loads((fit.BASE / 'bom.json').read_text(encoding='utf-8'))['kartlar'].values() for s in b['satirlar']]


def prints():
    return {n: case.STL / f'{n}.stl' for n in (*case.PRINT, *case.STATION)}


def touches(board, gerber):
    """Panelde eklenen üretim dokunuşları yerinde mi: ısı pedlerinin maske kapakları, alt yüzün çerçeveleri ve yazılarının yeri."""
    bad, opened, below = [], regions(gerber['F_Mask']), flashes(gerber['B_Mask'])
    for ref, pad in board['isi'].items():
        vias = [Point(d[1:]) for d in board['delik'] if pad.contains(Point(d[1:]))]
        area = unary_union([r for r in opened if r.intersects(pad)]).intersection(pad)       # yalnız bakırın üstü: U7'nin açıklığı pedden 0,025 mm taşar
        if any(area.distance(v) < 0.24 for v in vias) or any(pad.contains(Point(f)) for f in flashes(gerber['F_Mask'])) or any(v.distance(Point(f)) < 0.5 for v in vias for f in below):
            bad.append(f'{ref}: ısı pedinde maskesiz geçiş')
        if not 0.55 * pad.area < area.area < pad.area * 0.95:
            bad.append(f'{ref}: ısı pedinin açık alanı {area.area:.2f} mm², ped {pad.area:.2f}')
    for k in ('F_Silkscreen', 'B_Silkscreen'):
        if thin := [d for d in map(float, re.findall(r'%ADD\d+C,([\d.]+)', gerber.get(k, ''))) if 0.02 < d < panel.INK - 1e-6]:
            bad.append(f'{k}: {min(thin)} mm yazı çizgisi, en az {panel.INK}')
    if 'J9' in board['parca']:
        x, y, _ = board['parca']['J9']
        rows = moves(gerber['B_Silkscreen'])
        drawn = {tuple(sorted(((round(a[0], 2), round(a[1], 2)), (round(b[0], 2), round(b[1], 2))))) for a, b in zip(rows, rows[1:]) if b[2]}
        shift = lambda v: (round(v[0] - J9[0] + x, 2), round(v[1] - J9[1] + y, 2))
        for name, frame in panel.FRAMES.items():
            if lost := [s for s in frame if tuple(sorted(map(shift, s))) not in drawn]:
                bad.append(f'{name}: çerçevenin {len(lost)} çizgisi eksik')
        spots = [((a[0] + b[0]) / 2 - x + J9[0], (a[1] + b[1]) / 2 - y + J9[1]) for a, b in drawn]
        for name, (x0, y0, x1, y1), least in (('PIL', (36.6, 29.4, 38.9, 30.7), 5), ('MOTOR', (47.5, 31.7, 52.5, 33.1), 10), ("J6'nın solu", (35.0, 31.6, 43.2, 34.1), 0)):
            n = sum(x0 < u < x1 and y0 < v < y1 for u, v in spots)
            if n < least or not least and n:
                bad.append(f'alt yüz, {name}: {n} yazı çizgisi (yazı yanlış uçların yanında)')
    return bad


def audit(folder=OUT, names=tuple(BOARDS), rows=None, stls=None):
    """(sorunlar, özet). names: paneldeki kartlar; rows: dizilecek parçalar; stls: basılacaklar"""
    rows, stls = rows or listed_parts(), stls or prints()
    bad, g = [], {n: d.decode('utf-8') for n, d in read_zip(folder / 'kart-gerber.zip').items()}
    found = {layer(n): t for n, t in g.items() if not n.endswith('.drl')}
    bad += [f'katman yok: {n}' for n in sorted(NEEDED - set(found))]
    bad += [f'{n}: boş katman' for n, t in found.items() if not re.search(r'D0[123]\*', t)]
    box, loose = outline(found['Edge_Cuts'])
    size = (round(box[2] - box[0], 2), round(box[3] - box[1], 2))
    if loose or any(abs(a - b) > 0.02 for a, b in zip(size, PANEL)):
        bad.append(f'panel kenarı: {size} mm, açık uç {loose}')
    spots_drilled = drilled(''.join(t for n, t in g.items() if n.endswith('.drl')))
    boards = {n: design(n) for n in names}
    own = [d for b in boards.values() for d in b['delik']]
    extra = 4 + panel.BITES * sum(len(panel.TABS[n]) for n in names)             # takım delikleri ve köprülerin ısırıkları
    if lost := missing(own, spots_drilled):
        bad.append(f'{len(lost)} delik yerinde değil: {lost[:3]}')
    if len(spots_drilled) != len(own) + extra or min(d[0] for d in spots_drilled) < 0.3:
        bad.append(f'delik sayısı {len(spots_drilled)}, beklenen {len(own) + extra}')
    for k in boards['ana']['ped']:
        pads = [q for b in boards.values() for q in b['ped'][k]]
        seen = flashes(found.get(k, '%FSLAX46Y46*%'))
        if lost := missing(pads, seen):
            bad.append(f'{k}: {len(lost)} ped yerinde değil: {lost[:3]}')
        if k == 'F_Paste' and len(seen) != len(pads):
            bad.append(f'macun açıklığı {len(seen)}, ped {len(pads)}')
    if {'F_Mask', 'B_Mask', 'B_Silkscreen'} <= set(found):
        bad += touches(boards['ana'], found)
    want = {ref: code for _, refs, _, code in rows for ref in refs}
    listed = {r: s['LCSC Part #'] for s in table(folder / 'parca-listesi.csv') for r in s['Designator'].split(',')}
    placed = table(folder / 'parca-konumlari.csv')
    spots = {r['Designator']: r for r in placed}
    if want != listed:
        bad.append(f'parça listesi bom.json ile farklı: {sorted(set(want.items()) ^ set(listed.items()))[:4]}')
    if set(want) != set(spots) or len(placed) != len(spots):
        bad.append(f'parça listesi ile konumlar farklı: {sorted(set(want) ^ set(spots))}')
    parts = {r: placement(r, want[r], b) for b in boards.values() for r in b['parca'] if r in want}
    for ref, r in spots.items():
        x, y, turn = parts.get(ref, (1e9, 1e9, 0))
        if math.dist((x, y), (float(r['Mid X']), float(r['Mid Y']))) > 0.01 or abs((turn - float(r['Rotation']) + 180) % 360 - 180) > 0.01:
            bad.append(f'{ref}: yeri ya da dönüşü beklenenden farklı')
    for ref, r in spots.items():
        if not (box[0] < float(r['Mid X']) < box[2] and box[1] < float(r['Mid Y']) < box[3]) or r['Layer'] != 'top':
            bad.append(f'{ref}: panelin dışında ya da alt yüzde')
    stl = read_zip(folder / 'baski-stl.zip')
    for n, path in stls.items():
        if stl.get(f'{n}.stl') != path.read_bytes():
            bad.append(f'{n}.stl eski')
    if (folder / 'kesim.dxf').read_bytes() != (case.CASE / 'kesim.dxf').read_bytes():
        bad.append('kesim.dxf eski')
    return bad, {'panel_mm': size, 'katman': len(NEEDED), 'delik': len(spots_drilled), 'en_kucuk_delik_mm': min(d[0] for d in spots_drilled), 'karsilastirilan_ped': sum(len(q) for b in boards.values() for q in b['ped'].values()), 'dizilen_parca': len(spots), 'parca_cesidi': len(table(folder / 'parca-listesi.csv')), 'baski_dosyasi': len(stl)}


def whole_panel(tmp):
    subprocess.run([sys.executable, str(Path(__file__).with_name('v14_panel.py')), '--out', str(tmp)], check=True, capture_output=True)


def produce(folder, make_panel, names, rows, stls):
    """Klasörün dosyaları (icindekiler.json dışında). make_panel(tmp): panel.kicad_pcb, gerber/ ve konum.csv'yi tmp'ye yazar."""
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        make_panel(tmp)
        rules = {'board': {'design_settings': {'rules': schematic.RULES}}, 'meta': {'filename': 'panel.kicad_pro', 'version': 1}, 'net_settings': {'classes': [schematic.NET_CLASS], 'meta': {'version': 4}}}
        (tmp / 'panel.kicad_pro').write_text(json.dumps(rules), encoding='utf-8')          # kart projesininki değil: KiCad penceresi onu kendi uyarı düzeyleriyle yeniden yazar
        drc = tmp / 'drc.json'
        subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--severity-error', '-o', str(drc), str(tmp / 'panel.kicad_pcb')], check=True, capture_output=True)
        d = json.loads(drc.read_text(encoding='utf-8'))
        if d['violations'] or d['unconnected_items']:
            raise SystemExit(f"panel denetimi: {len(d['violations'])} hata, {len(d['unconnected_items'])} çekilmemiş")
        pack(folder / 'kart-gerber.zip', {f.name: re.sub(rb'(?m)^.*(CreationDate|Created by KiCad|DRILL file).*\n', b'', f.read_bytes()) for f in (tmp / 'gerber').iterdir() if f.suffix != '.gbrjob'})    # iş dosyası kalınlığı ve yüzeyi yanlış anlatıyor
        known = {ref: code for _, refs, _, code in rows for ref in refs}
        boards = [design(b) for b in names]
        spots, drawn = {r: placement(r, known[r], b) for b in boards for r in b['parca'] if r in known}, {r: v for b in boards for r, v in b['parca'].items()}
        with open(folder / 'parca-konumlari.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['Designator', 'Val', 'Package', 'Mid X', 'Mid Y', 'Rotation', 'Layer'])
            for r in table(tmp / 'konum.csv'):           # panel, nabız kartının parçalarına önek koyar; parça listesindeki adla aynı olmalı
                if (ref := r['Ref'].removeprefix('nabiz-')) in known:
                    if math.dist(drawn[ref][:2], (float(r['PosX']), float(r['PosY']))) > 0.01 or abs((drawn[ref][2] - float(r['Rot']) + 180) % 360 - 180) > 0.01:
                        raise SystemExit(f"{ref}: KiCad'in verdiği yer karttan okunanla aynı değil")
                    x, y, turn = spots[ref]
                    w.writerow([ref, r['Val'], r['Package'], f'{x:.4f}', f'{y:.4f}', f'{turn:g}', r['Side']])
    merged = {}
    for name, refs, shape, code in rows:                # iki kart tek siparişte: aynı parça tek satır
        merged.setdefault(code, (name, [], shape))[1].extend(refs)
    with open(folder / 'parca-listesi.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        w.writerows([name, ','.join(refs), shape, code] for code, (name, refs, shape) in merged.items())
    pack(folder / 'baski-stl.zip', {f'{n}.stl': path.read_bytes() for n, path in stls.items()})
    (folder / 'kesim.dxf').write_bytes((case.CASE / 'kesim.dxf').read_bytes())


NAMES = ('kart-gerber.zip', 'parca-konumlari.csv', 'parca-listesi.csv', 'baski-stl.zip', 'kesim.dxf')


def build():
    produce(OUT, whole_panel, tuple(BOARDS), listed_parts(), prints())
    bad, summary = audit()
    if bad:
        raise SystemExit('\n'.join(bad))
    (OUT / 'icindekiler.json').write_text(json.dumps({
        'durum': 'Dosyalar üretildi ve bilgisayarda denetlendi. Hiçbir şey sipariş edilmedi.', 'ozet': summary,
        'kaynak_sha256': {str(p.relative_to(ROOT)): sha(p) for p in SOURCES}, 'kasa_imza': case.result()['imza'],
        'dosya_sha256': {n: sha(OUT / n) for n in NAMES}}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def check():
    note = json.loads((OUT / 'icindekiler.json').read_text(encoding='utf-8'))
    bad, summary = audit()
    bad += [f'{n} değişmiş' for n, h in note['dosya_sha256'].items() if sha(OUT / n) != h]
    bad += [f'{n} yenilendi; üretim klasörü eski' for n, h in note['kaynak_sha256'].items() if sha(ROOT / n) != h]
    bad += case.errors(case.result())
    if note['kasa_imza'] != case.result()['imza'] or note['ozet'] != json.loads(json.dumps(summary)):
        bad.append('kasa ya da özet eski')
    return bad, summary


def main():
    if '--check' not in sys.argv:
        build()
    bad, summary = check()
    print('\n'.join('HATA: ' + b for b in bad) or f'Üretim klasörü güncel: {json.dumps(summary, ensure_ascii=False)}')
    return int(bool(bad))


if __name__ == '__main__':
    sys.exit(main())
