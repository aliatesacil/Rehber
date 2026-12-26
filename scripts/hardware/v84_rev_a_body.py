#!/usr/bin/env python3
"""Rev A kart denemesi v84 gövdesine giriyor mu: parça × komşu × beden kesişim hacmi (FINAL_URUN.md, G2 kapısı).

Parçalar `yerlesim-denemesi/rev-a-deneme.kicad_pcb` dosyasındaki yerlerinde birer kutudur. Kutu avlu değildir: kılıfta
çizilen gövde (Fab katmanı) ile pedlerin ortak dış kutusudur; yükseklik v84_electronics_budget.py'deki değerdir (ayrıklar: TALLER, MOTOR).
Şarj yayları (J1.1-J1.3) üreticinin çizimindeki basılmayan gövdedir; pede basan kemer kutuda yoktur.
Gövde, hissedilmez84.scad modüllerinin kendisidir. Kesişimi OpenSCAD hesaplar.

  .tools/placement-python/bin/python scripts/hardware/v84_rev_a_body.py           ölçer, govde-carpisma.json yazar (openscad PATH'te; ≈15 dakika)
  .tools/placement-python/bin/python scripts/hardware/v84_rev_a_body.py --check   OpenSCAD'siz: kayıt bugünkü girdilere mi ait?

Bu bir çizim hesabıdır: kart yapılmadı, parça ölçülmedi. Çizimde olmayan şeyler NOT_DRAWN listesindedir ve ölçülmemiştir.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import functools
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import v84_camera_flex as flex
import v84_electronics_budget as budget
import v84_rev_a_board as board

PCB = board.TRIAL / 'rev-a-deneme.kicad_pcb'
PLACED = board.TRIAL / 'yerlesim.json'
RESULT = board.TRIAL / 'govde-carpisma.json'

TOUCH = 1e-4                                            # mm: kutular her yandan bu kadar küçültülür; yüz yüze değme çakışma sayılmaz
ZERO = 5e-4                                             # mm³: "0,000" diye yazılan en büyük hacim
PITCH = 30.0                                            # mm: aynı OpenSCAD koşusunda kümelerin arası (gövdenin kart bölümünden büyük)
LEGS = {'J2', 'J3', 'J6', 'J7', 'TP1', 'TP2', 'TP3', 'TP4', 'TP5'}    # gövdesi yok: yalnız ped ve lehim
MOTOR = (7.1, 2.1)                                      # M1: çap, yükseklik (en çok); parca-secimi.json, VC0720B001F
# Bütçedeki yükseklikten büyük alınanlar. U9: TI'ın 6 bacaklı SOT-23 kılıfı (DBV0006A) en çok 1,45 mm'dir (depoda:
# hardware/v10/research/assembly-clearance/README.md); bütçe 1,10 yazıyor. TMAG5273'ün kendi çizimi teyit edilmedi.
TALLER = {'U9': 1.45}

# Gövdedeki komşular: ad -> (SCAD, ne olduğu). Titreşim motoru ve mikrofonlar SCAD'de ayrı modül değildir, neighbours() ekler.
SHAPES = {
    'taban_tepsisi': ('base_part();', 'kabuğun altı, dudağıyla'),
    'ust_kapak': ('top_part();', 'kabuğun üstü; hoparlör, mikrofon ve zar yataklarıyla'),
    'piller': ('cells();', 'iki hücre, %10 şişme payıyla'),
    'hoparlor': ('speaker_body();', 'LS1’in çizimdeki yeri'),
    'hoparlor_bandi': ('speaker_tape();', 'hoparlörün ön yüz bandı'),
    'mikrofon_botlari': ('mic_boots();', 'silikon botlar'),
    'mikrofon_zarlari': ('mic_membranes();', 'ePTFE zarlar'),
    'kamera_modulu': ('ccm();', '6 × 6 × 4,4 mm modül'),
    'kamera_penceresi': ('window_part();', 'iç pencere'),
    'mahremiyet_kapagi': ('shutter_part(0); shutter_part(1);', 'açık ve kapalı konum'),
    'led': ('led_pkg();', 'LED ve esnek devresinin yuvası'),
    'led_difuzoru': ('led_diffuser_part();', 'buzlu difüzör'),
    'tus_basliklari': ('key_caps();', 'READ ve STOP başlıkları'),
    'tus_yiginlari': ('key_stacks();', 'kubbe ve paslanmaz destek'),
    'tus_etekleri': ('key_skins();', 'LSR etekler'),
    'nabiz_adasi': ('island_part(0); island_part(1);', 'dinlenme ve basılı konum'),
    'nabiz_korugu': ('ppg_seal();', 'LSR körük, dinlenme konumu'),
    'basinc_zari': ('vent_membrane();', 'Gore zarı'),
    'ek_yeri_bandi': ('seam_psa();', 'taban ile kapak arasındaki bant'),
    'sarj_yaylari': ('charge_springs();', 'J1’in çizimdeki temsilî hâli: Ø1,0 mm üç silindir'),
    'sarj_pedleri': ('pads();', 'tabana gömülü üç ped'),
    'sarj_diskleri': ('discs();', 'iki çelik disk'),
    'kayis_pimi_ve_ucu': ('spring_bars(); strap_ends();', 'yaylı pim ve kayış ucu'),
}
# Kesişmesi çakışma olmayan çiftler; hacimleri yine yazılır.
SAME = {
    ('LS1', 'hoparlor'): 'LS1 gövdedeki hoparlörün kendisidir',
    ('MK1', 'mikrofonlar'): 'MK1 gövdedeki mikrofonun kendisidir',
    ('MK2', 'mikrofonlar'): 'MK2 gövdedeki mikrofonun kendisidir',
    ('M1', 'titresim_motoru'): 'M1 gövdedeki motorun kendisidir: çizimde 1,04 mm yukarıda (Rev B modeminin üstünde), burada kart üstünde',
    **{(f'J1.{i}', 'sarj_yaylari'): 'J1 gövdedeki şarj yayının kendisidir; çizimde Ø1,0 mm silindir' for i in (1, 2, 3)},
    ('J4', 'kamera_esnek_devresi'): 'esnek devrenin ucu J4’ün ağzına girer: J4’ün kutusu ağızdan 0,35 mm ileri uzanır (0,35 × 12,5 × 0,30 mm)',
}
# Kutular her yandan 0,2 mm büyütülünce değen, ama tasarımda zaten değen ya da daha yakın duran çiftler.
CLOSE = {
    ('kart', 'hoparlor'): 'hoparlör karta oturur', ('kart', 'mikrofonlar'): 'mikrofonlar karta oturur', ('kart', 'sarj_yaylari'): 'yaylar kartın altına basar',
    ('LS1', 'hoparlor_bandi'): 'bant hoparlörün ön yüzüne yapışır', ('LS1', 'ust_kapak'): 'oturma çerçevesi, 0,15 mm’lik bandın hemen üstünde',
    ('LS1', 'taban_tepsisi'): 'dudaktaki hoparlör çentiği her yandan 0,15 mm boşlukla çizilmiş',
    ('MK1', 'mikrofon_botlari'): 'bot mikrofonun üstüne oturur (çizimde 0,02 mm ara)', ('MK2', 'mikrofon_botlari'): 'bot mikrofonun üstüne oturur (çizimde 0,02 mm ara)',
}
NOT_DRAWN = [
    'tuş ve LED esnek devresi (J6’ya giden yol)', 'anten, anten kablosu ve J5’e takılan fişin kablo yolu (fişin takılı yüksekliği kutuda var)',
    'pil, hoparlör ve titreşim motoru telleri; J2, J3, J7’deki telin lehimden sonraki yolu', 'şarj yayının pede basan kemeri (pede bilerek değer) ve üç ped ucunun z = 1,05’te düz kesilmesi (gövde çiziminde henüz yok)',
    'mahremiyet kapağının mıknatısı (MAG1)', 'pil sıcaklık algılayıcısı ve koruma devresi',
    'nabız adası esnek devresi (Rev A’da ada takılı değil; çizimde duran ada ve körük yine ölçüldü)',
    'lehim ve yapıştırıcı kalınlığı, dizgi ve baskı sapması; parçalar ve kart anma ölçüsüyle alındı',
    'kartı gövdede tutan kanca, dayanak ve baskılar: ana çizimde yok; ayrı denemede çizildi ve ölçüldü (mechanical/v84-hissedilmez/kart-tutucu-denemesi)',
    'çizimde duran Rev B parçaları (nRF9151, eSIM) ve eski yonga kutuları: Rev A’da yoklar, ölçülmediler; Rev A parçaları onların yerini kullanır',
    'ara konumlar: basılı tuş ve yarı açık mahremiyet kapağı',
]


# ---------------------------------------------------------------- kutular
def turn(point, degrees):
    """KiCad: artı açı saat yönünün tersine, y aşağı."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return point[0] * c + point[1] * s, -point[0] * s + point[1] * c


def numbers(node, count=None):
    return [float(v) for v in node[1:count]]


def outline(fp, layers):
    """Kılıftaki çizgilerin köşeleri, kılıf ekseninde."""
    out = []
    for kind in ('fp_line', 'fp_rect', 'fp_poly', 'fp_circle', 'fp_arc'):
        for d in flex.children(fp, kind):
            if flex.children(d, 'layer')[0][1] not in layers:
                continue
            if kind == 'fp_circle':
                c, e = (numbers(flex.children(d, k)[0], 3) for k in ('center', 'end'))
                r = math.dist(c, e)
                out += [(c[0] - r, c[1] - r), (c[0] + r, c[1] + r)]
            else:
                out += [tuple(numbers(q, 3)) for k in ('start', 'mid', 'end') for q in flex.children(d, k)]
                out += [tuple(numbers(q, 3)) for p in flex.children(d, 'pts') for q in flex.children(p, 'xy')]
    return out


def pad_corners(fp, angle):
    """Pedlerin köşeleri, kılıf ekseninde. Dosyada pedin yeri kılıfa göre, açısı karta göredir."""
    out = []
    for pad in flex.children(fp, 'pad'):
        at, (w, h) = numbers(flex.children(pad, 'at')[0]), numbers(flex.children(pad, 'size')[0], 3)
        shape = [(sx * w / 2, sy * h / 2) for sx in (-1, 1) for sy in (-1, 1)]
        shape += [tuple(numbers(q, 3)) for prim in flex.children(pad, 'primitives') for g in flex.children(prim, 'gr_poly')
                  for q in flex.children(flex.children(g, 'pts')[0], 'xy')]
        for p in shape:
            x, y = turn(p, (at[2] if len(at) > 2 else 0.0) - angle)
            out.append((at[0] + x, at[1] + y))
    return out


@functools.lru_cache(maxsize=None)
def boxes():
    """{ref: {'yuz', 'kutu': [x0, y0, z0, x1, y1, z1], 'olcu'}}: 112 parça, üç şarj yayı, M1 ve 'kart'; SCAD ekseninde mm."""
    g = budget.geometry()
    place = board.load(g, PLACED)
    parts = {q['ref']: q for q in budget.PARTS}
    root = flex.parse(PCB.read_text(encoding='utf-8'))
    edge = [numbers(q, 3) for d in flex.children(root, 'gr_line') if flex.children(d, 'layer')[0][1] == 'Edge.Cuts' for k in ('start', 'end') for q in flex.children(d, k)]
    low, high = g['pcb']['z0'], g['pcb']['z0'] + g['pcb']['t']
    xs, ys = [x - board.OX for x, _ in edge], [board.OY - y for _, y in edge]
    out = {'kart': {'yuz': None, 'kutu': [min(xs), min(ys), low, max(xs), max(ys), high], 'olcu': 'kart kenarı (Edge.Cuts), kalınlık SCAD'}}
    for fp in flex.children(root, 'footprint'):
        ref = next(str(p[2]) for p in flex.children(fp, 'property') if str(p[1]) == 'Reference')
        if ref == 'J1':                                 # pedlerin yeri budget.springs'ten; gövdeler aşağıda
            continue
        slot, at = place[ref][0], numbers(flex.children(fp, 'at')[0])
        angle, face = at[2] if len(at) > 2 else 0.0, flex.children(fp, 'layer')[0][1][0]
        body, pads = outline(fp, ('F.Fab', 'B.Fab')), pad_corners(fp, angle)
        if ref in ('LS1', 'MK1', 'MK2'):                # pedleri geçici: gövde ölçüsü SCAD'deki parçadan
            w, h = parts[ref]['body']
            corners, how = [(slot['cx'] - w / 2, slot['cy'] - h / 2), (slot['cx'] + w / 2, slot['cy'] + h / 2)], 'çizimdeki gövde (pedi geçici)'
        else:
            if not body and ref not in LEGS:
                raise ValueError(f'{ref}: kılıfta gövde çizimi yok')
            how = ('ped ve lehim (geçici)' if ref == 'J6' else 'ped ve lehim') if not body else 'kılıftaki gövde ve pedler'
            if ref == 'J5':
                body, how = body + outline(fp, ('Dwgs.User',)), how + ', kablo çıkışı; yükseklik fiş takılıyken'
            turned = [turn(p, angle) for p in body + pads]
            corners = [(at[0] + x - board.OX, board.OY - at[1] - y) for x, y in turned]
        z = max(slot['z'], TALLER.get(ref, 0.0))
        if ref in TALLER:
            how += f"; yükseklik {z} (bütçede {slot['z']})"
        z0, z1 = (high, high + z) if face == 'F' else (low - z, low)
        if face != slot['yuz']:
            raise ValueError(f'{ref}: kart dosyası ile yerlesim.json farklı yüzde')
        out[ref] = {'yuz': face, 'kutu': [min(c[0] for c in corners), min(c[1] for c in corners), z0, max(c[0] for c in corners), max(c[1] for c in corners), z1], 'olcu': how}
    if set(out) - {'kart'} != set(place):
        raise ValueError(f'kart dosyası ile yerlesim.json farklı: {sorted(set(place) ^ (set(out) - {"kart"}))}')
    for s in budget.springs(g):
        x0, y0, x1, y1 = s['govde']
        out[f"J1.{s['bacak']}"] = {'yuz': 'B', 'kutu': [x0, y0, low - budget.SPRING['govde_z'], x1, y1, low], 'olcu': 'üreticinin çizimindeki gövde, basılmayan yükseklik'}
    lx, ly = g['lra'][:2]
    d, h = MOTOR
    out['M1'] = {'yuz': 'F', 'kutu': [lx - d / 2, ly - d / 2, high, lx + d / 2, ly + d / 2, high + h],
                 'olcu': 'silindir Ø7,1 × 2,1 (aday motorun en çok ölçüsü); yeri çizimden, kart üstünde; yerlesim.json’da yok'}
    return {ref: {**b, 'kutu': [round(v, 4) for v in b['kutu']]} for ref, b in sorted(out.items())}


def grow(box, by):
    return [v - by for v in box[:3]] + [v + by for v in box[3:]]


def meet(a, b):
    """İki kutunun kesişim hacmi."""
    return math.prod(max(0.0, min(a[i + 3], b[i + 3]) - max(a[i], b[i])) for i in range(3))


def shape(ref, box):
    x0, y0, z0, x1, y1, z1 = box
    if ref == 'M1':                                     # büyütülmüş 'M1+' kutu kalır: güvenli taraf
        return f'translate([{(x0 + x1) / 2:.4f}, {(y0 + y1) / 2:.4f}, {z0:.4f}]) cylinder(d = {x1 - x0:.4f}, h = {z1 - z0:.4f}, $fn = 96);'
    return f'translate([{x0:.4f}, {y0:.4f}, {z0:.4f}]) cube([{x1 - x0:.4f}, {y1 - y0:.4f}, {z1 - z0:.4f}]);'


def between(items):
    """Parçaların birbiriyle ve kartla kesişimi: [(a, b, mm³)]; kutulardan doğrudan."""
    names = sorted(items)
    out = [(a, b, meet(grow(items[a], -TOUCH), grow(items[b], -TOUCH))) for i, a in enumerate(names) for b in names[i + 1:]]
    return [(a, b, round(v, 3)) for a, b, v in out if v > ZERO]


def spread(items):
    """Birbirine değmeyen kutulardan kümeler: her kesişim parçası tek kutuya aittir. [[ref, …], …]"""
    groups = []
    for ref in sorted(items):
        wide = grow(items[ref], 0.01)
        for group in groups:
            if all(meet(wide, items[other]) == 0.0 for other in group):
                group.append(ref)
                break
        else:
            groups.append([ref])
    return groups


# ---------------------------------------------------------------- OpenSCAD
def neighbours():
    """{ad: SCAD}: gövdedeki her şey."""
    text = budget.SCAD.read_text(encoding='utf-8')
    ics = re.search(r'module top_ics\(\) \{(.*?)\n\}', text, re.S).group(1)
    out = {name: code for name, (code, _) in SHAPES.items()}
    out['mikrofonlar'] = ' '.join(line.split('//')[0].strip() for line in ics.splitlines() if re.search(r'// MK[12]\b', line))
    out['titresim_motoru'] = ' '.join(line.split('//')[0].strip() for line in ics.splitlines() if 'Z-LRA' in line)
    if out['mikrofonlar'].count('cube') != 2 or out['titresim_motoru'].count('cylinder') != 1:
        raise ValueError('SCAD’de mikrofonlar ya da titreşim motoru beklenen biçimde değil')
    out['kamera_esnek_devresi'] = flex.solid(flex.design_points())
    return out


def layout(items):
    """[(kayma x, kayma y, küçültme payı düşülmüş {ref: kutu})]: aynı koşuda yan yana ölçülecek kümeler."""
    sets = spread(items)
    if len(sets) > 15:
        raise ValueError('küme sayısı çok fazla')
    return [((i % 5 - 2) * PITCH, i // 5 * PITCH, {ref: items[ref] for ref in group}) for i, group in enumerate(sets)]


def program(items, neighbour):
    rows = [f'include <{budget.SCAD}>', f'module komsu() {{ {neighbour} }}']
    for dx, dy, group in layout(items):
        solids = '\n'.join(shape(ref, box) for ref, box in group.items())
        rows.append(f'translate([{dx:g}, {dy:g}, 0]) intersection() {{ union() {{\n{solids}\n}} komsu(); }}')
    return '\n'.join(rows) + '\n'


def share(triangles, items):
    """Kesişim gövdesinin üçgenleri -> {ref: mm³}. Üçgen, içinde durduğu kutunundur; hacim ıraksama teoremiyle, kapalılık denetlenir."""
    import numpy as np
    out, left = {}, np.ones(len(triangles), bool)
    middle = triangles.mean(axis=1)
    for dx, dy, group in layout(items):
        for ref, box in group.items():
            b = np.array(box) + np.array([dx, dy, 0.0] * 2)
            mine = left & (middle > b[:3] - 1e-3).all(axis=1) & (middle < b[3:] + 1e-3).all(axis=1)
            if not mine.any():
                continue
            left &= ~mine
            t = triangles[mine] - (b[:3] + b[3:]) / 2
            normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            if np.abs(normal.sum(axis=0) / 2).max() > 1e-2:
                raise RuntimeError(f'{ref}: kesişim yüzeyi kapalı değil')
            out[ref] = abs(float((t[:, 0] * normal).sum() / 6))
    if left.any():
        raise RuntimeError('kesişimin bir bölümü hiçbir kutuya ait değil')
    return out


def cut(size, items, neighbour):
    """Kutuların bir komşuyla kesişimi: {ref: mm³}; kesişmeyen parça sözlükte yoktur."""
    import numpy as np
    import trimesh
    with tempfile.TemporaryDirectory() as tmp:
        source, target = Path(tmp) / 'a.scad', Path(tmp) / 'a.stl'
        source.write_text(program(items, neighbour), encoding='utf-8')
        done = subprocess.run(['openscad', '-D', 'part="none"', '-D', f'size="{size}"', '-o', str(target), str(source)], capture_output=True, text=True)
        if 'Current top level object is empty' in done.stderr:
            return {}
        noise = [line for line in done.stderr.splitlines() if ('WARNING' in line or 'ERROR' in line) and 'valid 2-manifold' not in line]
        if done.returncode or noise:                    # 2-manifold uyarısı: yüzeyin kapalılığına share() bakar
            raise RuntimeError(done.stderr[-2000:])
        return share(np.asarray(trimesh.load(target, process=False).triangles, float), items)


def measured():
    """Ölçülen kutular: {'asil': …, 'paylı': …}; anahtar 'ref' ya da 'ref+' (0,2 mm büyütülmüş)."""
    raw = {ref: b['kutu'] for ref, b in boxes().items()}
    items = {ref: grow(b, -TOUCH) for ref, b in raw.items()}
    items.update({ref + '+': grow(b, budget.CLEAR_Z - 0.001) for ref, b in raw.items()})
    return items


# ---------------------------------------------------------------- sınama
def probes():
    """Bilerek bozulan yerler: [(açıklama, beden, ref, kayma, komşu, beklenen mm³ ya da None)]."""
    raw = {ref: b['kutu'] for ref, b in boxes().items()}
    volume = lambda ref: math.prod(raw[ref][i + 3] - raw[ref][i] for i in range(3))

    def to(ref, x, y, z):
        """Kutunun ortasını (x, y, z)'ye götüren kayma."""
        b = raw[ref]
        return [round(c - (b[i] + b[i + 3]) / 2, 4) for i, c in enumerate((x, y, z))]
    c = raw['C100']
    inward = -0.30 if boxes()['C100']['yuz'] == 'F' else 0.30              # parça hangi yüzdeyse oradan karta doğru
    return [
        ('C100 bütünüyle pilin içinde: hacmin kendisi çıkmalı', 'M', 'C100', to('C100', 14.0, 17.5, 1.6), 'piller', volume('C100')),
        ('C100 karta 0,30 mm batık: taban alanı × 0,30 çıkmalı', 'M', 'C100', [0.0, 0.0, inward], 'kart', (c[3] - c[0]) * (c[4] - c[1]) * 0.30),
        ('U9 2,5 mm dışarı: pile girmeli', 'M', 'U9', [2.5, 0.0, 0.0], 'piller', None),
        ('C100 bütünüyle taban duvarının içinde, dirsek ucunda', 'M', 'C100', to('C100', 0.0, 0.5, 3.4), 'taban_tepsisi', volume('C100')),
        ('L1 4 mm yukarı: tavana girmeli', 'M', 'L1', [0.0, 0.0, 4.0], 'ust_kapak', None),
        ('U14 nabız adasının üstünde, alt yüzde', 'XL', 'U14', to('U14', 0.0, 11.5, 2.2), 'nabiz_adasi', None),
        ('U14 1 mm aşağı: tabana girmeli', '3XS', 'U14', [0.0, 0.0, -1.0], 'taban_tepsisi', None),
        ('ortadaki şarj yayı 6 mm nabız adasına doğru: basılı algılayıcıya 3,5 × 1,25 × 0,90 girmeli', 'M', 'J1.2', [0.0, 6.0, 0.0], 'nabiz_adasi', 3.5 * 1.25 * 0.90),
    ]


def probe_items(ref, shift):
    items = {r: b['kutu'] for r, b in boxes().items() if r != 'kart'}
    items[ref] = [v + shift[i % 3] for i, v in enumerate(items[ref])]
    return {r: grow(b, -TOUCH) for r, b in items.items()}


def probe_neighbour(name):
    return 'pcb();' if name == 'kart' else neighbours()[name]


# ---------------------------------------------------------------- kayıt
def sha(text):
    return hashlib.sha256(text if isinstance(text, bytes) else text.encode('utf-8')).hexdigest()


def inputs():
    """Kaydın ait olduğu girdiler. `olcum`: OpenSCAD'e verilen bütün metinler (kutular kart dosyasından gelir)."""
    around = neighbours()
    texts = [program(measured(), code) for _, code in sorted(around.items())]
    texts += [size + program(probe_items(ref, shift), probe_neighbour(name)) for _, size, ref, shift, name, _ in probes()]
    return {'yerlesim_sha256': sha(PLACED.read_bytes()), 'govde_sha256': sha(budget.SCAD.read_bytes()),
            'olcum_sha256': sha('\n'.join(texts).replace(str(board.ROOT), ''))}


def describe():
    """OpenSCAD gerektirmeyen bölüm; --check bunu yeniden hesaplayıp kayıtla karşılaştırır."""
    items = boxes()
    note = {name: text for name, (_, text) in SHAPES.items()}
    note.update({'mikrofonlar': 'MK1 ve MK2’nin çizimdeki yeri', 'titresim_motoru': 'Ø7 × 2,0 mm, çizimdeki yükseklikte (kartın 1,04 mm üstünde)',
                 'kamera_esnek_devresi': 'v84_camera_flex.py’nin yolu, J4’ün ağzına kadar'})
    data = {
        'durum': 'ÇİZİM HESABI: kart yapılmadı, parça ölçülmedi',
        'yontem': 'Her parça bir kutudur: kılıfta çizilen gövde ile pedlerin ortak dış kutusu, bütçedeki yükseklikle (U9 ve M1 daha yüksek alındı). Kesişim OpenSCAD ile. '
                  f'Kutular her yandan {TOUCH} mm küçültüldü; bundan sığ değme çakışma sayılmaz. "paylı": kutu her yandan {budget.CLEAR_Z - 0.001} mm büyütüldü',
        'girdi': inputs(),
        'parca_sayisi': len(items) - 2,
        'kutular': items,
        'komsular': {name: note[name] for name in sorted(neighbours())},
        'ayni_parca': {f'{ref} / {name}': why for (ref, name), why in SAME.items()},
        'cizimde_yok': NOT_DRAWN,
        'parcalar_arasi_cakisma': between({ref: b['kutu'] for ref, b in items.items()}),
    }
    return json.loads(json.dumps(data, ensure_ascii=False))


def summarize(found):
    """{(beden, komşu): {ref: mm³}} -> kayıttaki ölçüm bölümleri."""
    sizes, clash, same, near = {}, [], [], {}
    for (size, name), got in sorted(found.items(), key=lambda kv: (list(budget.R_I).index(kv[0][0]), kv[0][1])):
        row = sizes.setdefault(size, {}).setdefault(name, {'parcalar_mm3': 0.0, 'kart_mm3': 0.0})
        for ref, volume in sorted(got.items()):
            if ref.endswith('+'):
                if (ref[:-1], name) not in SAME and volume > ZERO:
                    row_near = near.setdefault(f'{ref[:-1]} / {name}', {'neden': CLOSE.get((ref[:-1], name), 'AÇIKLANMADI: 0,2 mm boşluk kuralı tutmuyor')})
                    row_near[size] = round(volume, 3)
            elif (ref, name) in SAME:
                same.append({'beden': size, 'parca': ref, 'komsu': name, 'mm3': round(volume, 3)})
            else:
                row['kart_mm3' if ref == 'kart' else 'parcalar_mm3'] += volume
                if volume > ZERO:
                    clash.append({'beden': size, 'parca': ref, 'komsu': name, 'mm3': round(volume, 3)})
    for size in sizes.values():
        for row in size.values():
            row.update({k: round(v, 3) for k, v in row.items()})
    return {'bedenler': sizes, 'cakismalar': clash, 'ayni_parca_hacimleri': same, 'payli_kesisimler_mm3': near}


def measure(jobs=4, sizes=tuple(budget.R_I), log=print):
    around, items = neighbours(), measured()
    heavy = ('ust_kapak', 'taban_tepsisi', 'ek_yeri_bandi')
    order = sorted(((s, n) for s in sizes for n in around), key=lambda k: k[1] not in heavy)

    def one(key):
        got = cut(key[0], items, around[key[1]])
        bad = {r: round(v, 3) for r, v in got.items() if not r.endswith('+') and (r, key[1]) not in SAME and v > ZERO}
        log(*key, bad or 'temiz', flush=True)
        return got

    def bad(row):
        text, size, ref, shift, name, want = row
        got = cut(size, probe_items(ref, shift), probe_neighbour(name))
        out = {'ne': text, 'beden': size, 'parca': ref, 'kayma_mm': shift, 'komsu': name, 'bulunan_mm3': {r: round(v, 3) for r, v in got.items() if v > ZERO and (r, name) not in SAME},
               'beklenen_mm3': None if want is None else round(want, 3)}
        log('sınama', out, flush=True)
        return out
    with ThreadPoolExecutor(jobs) as pool:
        tests = [pool.submit(bad, row) for row in probes()]
        found = dict(zip(order, pool.map(one, order)))
        return {**summarize(found), 'sinama': [t.result() for t in tests]}


def missed(data):
    """Bulunmayan, yanlış parçaya yazılan ya da bilinen hacmi tutmayan sınamalar."""
    return [p['ne'] for p in data['sinama'] if list(p['bulunan_mm3']) != [p['parca']]
            or (p['beklenen_mm3'] is not None and abs(p['bulunan_mm3'][p['parca']] - p['beklenen_mm3']) > 0.005)]


def verdict(data):
    if not data['sinama'] or missed(data):
        return 'ÖLÇÜM GEÇERSİZ (bilerek bozulan yerlerin hepsi bulunmadı)'
    return 'ÇAKIŞMA VAR' if data['cakismalar'] or data['parcalar_arasi_cakisma'] else 'ÇAKIŞMA YOK (yalnız ölçülen komşularla; bakılmayanlar: cizimde_yok)'


def stale(record):
    """Kayıt ile bugünkü girdiler arasındaki farklar (boşsa güncel). OpenSCAD gerekmez."""
    now = json.loads(json.dumps(describe()))
    out = [key for key, value in now.items() if record.get(key) != value]
    want = {(s, n) for s in budget.R_I for n in now['komsular']}
    if {(s, n) for s, row in record.get('bedenler', {}).items() for n in row} != want:
        out.append('bedenler')
    if [(p['ne'], p['kayma_mm']) for p in record.get('sinama', [])] != [(p[0], p[3]) for p in probes()]:
        out.append('sinama')
    return out + ([] if record.get('sonuc') == verdict({**record, 'parcalar_arasi_cakisma': now['parcalar_arasi_cakisma']}) else ['sonuc'])


def refresh(record):
    """Yalnız açıklama metinleri değiştiyse kaydı yeniden ölçmeden tazeler; ölçümün girdisi değiştiyse ValueError."""
    notes = {'durum', 'yontem', 'ayni_parca', 'komsular', 'cizimde_yok', 'sonuc'}
    left = [key for key in stale(record) if key not in notes]
    if left:
        raise ValueError('yeniden ölçülmeli: ' + ', '.join(left))
    fresh = {**record, **{key: value for key, value in describe().items() if key in notes}}
    return {**fresh, 'sonuc': verdict(fresh)}                       # sonuç, ölçülmüş değerlerden yeniden okunur


def save(data):
    text = json.dumps(data, ensure_ascii=False, indent=1)
    text = re.sub(r'\[\s+(-?[\d.]+(?:,\s+-?[\d.]+)*)\s+\]', lambda m: '[' + re.sub(r'\s+', ' ', m.group(1)) + ']', text)    # sayı listeleri tek satırda
    RESULT.write_text(text + '\n', encoding='utf-8')


def report(data):
    print(f"{data['sonuc']}: {data['parca_sayisi']} parça (üçü şarj yayı), M1 ve kart; {len(data['komsular'])} komşu; {len(data['bedenler'])} beden")
    print(f"  bilerek bozulan yer: {len(data['sinama'])}, bulunan: {len(data['sinama']) - len(missed(data))}")
    for text in missed(data):
        print(f'  BULUNMADI: {text}')
    for row in data['cakismalar']:
        print(f"  {row['beden']:4}{row['parca']} ile {row['komsu']}: {row['mm3']} mm³")
    for a, b, v in data['parcalar_arasi_cakisma']:
        print(f'  {a} ile {b}: {v} mm³')
    for pair, row in data['payli_kesisimler_mm3'].items():
        print(f"  0,2 mm'den yakın: {pair} ({row['neden']})")


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--check', action='store_true', help='OpenSCAD’siz: kayıt bugünkü yerleşime ve gövdeye mi ait')
    a.add_argument('--notes', action='store_true', help='OpenSCAD’siz: girdiler aynıysa yalnız açıklama metinlerini tazeler')
    a.add_argument('--jobs', type=int, default=4, help='aynı anda çalışan OpenSCAD sayısı')
    args = a.parse_args(argv)
    if args.check:
        record = json.loads(RESULT.read_text(encoding='utf-8')) if RESULT.exists() else {}
        old = stale(record)
        if old:
            print('HATA: kayıt bugünkü girdilere ait değil:', ', '.join(old))
            return 1
        report(record)
        print('Kayıt güncel.')
        return int(bool(missed(record)))
    if args.notes:
        save(refresh(json.loads(RESULT.read_text(encoding='utf-8'))))
        print('Açıklamalar tazelendi; ölçüm aynı girdilere ait.')
        return 0
    data = {**describe(), **measure(args.jobs)}
    data['sonuc'] = verdict(data)
    save(data)
    report(data)
    return int(bool(missed(data)))


if __name__ == '__main__':
    sys.exit(main())
