#!/usr/bin/env python3
"""Rev A kartının ilk yerleşim ve iz çekme denemesi (FINAL_URUN.md, G2 kapısı).

Soru: `placement-revA.json` avluların sığdığını gösterir. Aynı kartta izler de sığar mı?
Betik gerçek KiCad kılıflarını ve `kicad/design.json` hatlarını kullanır, izleri
`v84_rev_a_route.cpp` ile çeker, sonucu KiCad'in kendi denetimine (DRC) saydırır.

Bu bir sığma denemesidir, üretilecek kart değildir: 50 Ω, akım yolu, ısı ve gürültü tasarlanmadı.
Kılıfı seçilmemiş dört parçanın (J6, LS1, MK1, MK2) pedleri GEÇİCİDİR. Şarj yayının (J1) pedleri üreticinin çizimindendir.

Kullanım (.tools/placement-python/bin/python ile; KiCad 9'un pcbnew modülü PYTHONPATH'te, kicad-cli PATH'te olmalı):
  v84_rev_a_board.py --record                    kayıtlı yerleşimden kartı, izleri ve sonuc.json'u yeniden üretir
  v84_rev_a_board.py --improve 20 --save y.json  placement-revA.json'dan başlayıp yeni yerleşim arar (dakika)
KiCad'siz denetim: tests/placement/v84_rev_a_board_test.py ve v84_rev_a_measure.py
"""
import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import random
import re
import struct
import subprocess
import sys
import tempfile

import v84_camera_flex as flex
import v84_electronics_budget as budget

ROOT = Path(__file__).resolve().parents[2]
KICAD = ROOT / 'hardware' / 'v12-hissedilmez' / 'kicad'
TRIAL = ROOT / 'hardware' / 'v12-hissedilmez' / 'yerlesim-denemesi'
OX, OY = 100.0, 100.0          # kartın KiCad sayfasındaki yeri; KiCad'de y aşağı bakar
GND, PLANE_3V2 = 'GND', '3V2'

# Kılıfı olmayan parçalar: [(bacak, x, y, w, h)], avlunun ortasına göre, dönmemiş durumda (mm)
TEMP_PADS = {
    'J6': [(str(i + 1), -1.5 + 1.5 * (i % 3), -0.75 + 1.5 * (i // 3), 1.0, 0.9) for i in range(6)],
    'LS1': [('1', -1.0, -4.8, 1.0, 1.0), ('2', 1.0, -4.8, 1.0, 1.0)],
    'MK1': [(n, x, y, 0.6, 0.6) for n, x, y in (
        ('VDD', -0.8, 1.2), ('GND', -0.8, 0.0), ('LR', -0.8, -1.2), ('SCK', 0.8, 1.2), ('WS', 0.8, 0.0), ('SD', 0.8, -1.2))],
}
TEMP_PADS['MK2'] = TEMP_PADS['MK1']

# Bacağına yakın durması gereken parçalar (şema notları ve veri sayfası kuralı): parça -> (parça, bacak)
NEAR = {
    'C104': ('U1', '20'), 'C105': ('U1', '46'), 'C106': ('U1', '55'), 'C107': ('U1', '56'), 'C112': ('U1', '29'),
    'C102': ('U1', '29'), 'C101': ('U1', '2'), 'C113': ('U1', '3'), 'C115': ('U1', '55'), 'C100': ('U1', '46'), 'C103': ('U1', '4'),
    'C116': ('U14', '4'), 'C200': ('U2', '17'), 'C207': ('U2', '17'), 'C201': ('U2', '9'), 'C202': ('L1', '2'),
    'C203': ('U2', '8'), 'C204': ('U2', '18'), 'C205': ('U2', '2'), 'C211': ('U3', '2'), 'C210': ('L2', '2'),
    'C400': ('U4', '4'), 'C401': ('U4', '1'), 'C402': ('U5', '4'), 'C403': ('U5', '1'), 'C600': ('U6', 'A2'), 'C601': ('U6', 'A2'),
    'C610': ('MK1', 'VDD'), 'C611': ('MK2', 'VDD'), 'C700': ('U7', 'C2'), 'C701': ('U7', 'A2'), 'C800': ('U8', '9'),
    'C801': ('U9', '4'), 'C802': ('U7', 'A1'), 'C406': ('J4', '4'),
}


def load_design():
    return {p['ref']: p for p in json.loads((KICAD / 'design.json').read_text(encoding='utf-8'))}


def expand(group):
    """'C101-C103' -> ['C101', 'C102', 'C103']; 'U1' -> ['U1']."""
    m = re.fullmatch(r'([A-Z]+)(\d+)(?:-[A-Z]+(\d+))?', group)
    letters, first, last = m.group(1), int(m.group(2)), int(m.group(3) or m.group(2))
    return [f'{letters}{i}' for i in range(first, last + 1)]


def expand_slot(ref):
    group, _, nth = ref.partition('#')
    return expand(group)[int(nth or 1) - 1]


# ---------------------------------------------------------------- iz kuralları
# JLC çok katman sınırları (hardware/v10/research/v64-esp32-host): iz ve boşluk 0,1, geçiş 0,3/0,15, kenar 0,2 mm
CLEAR, EDGE, VIA_D, VIA_HOLE = 0.10, 0.20, 0.30, 0.15
STEP = 0.05                                             # iz ızgarası
SAFE, SAFE_WIDE = 0.004, 0.008                          # çapraz izde iki ızgara noktası arasının payı; geniş iz pedin köşesine daha çok yaklaşır
SIGNAL_LAYERS = ('F.Cu', 'In2.Cu', 'In3.Cu', 'B.Cu')    # In1 toprak, In4 3,2 V düzlemi
# In4 düzleminden (3,2 V) pil hattına ayrılan parçalar, kart ekseninde. Tepe akım ince izden değil buradan geçer.
# U2'nin 8. (pil) ve 9. (sistem) bacağı yan yana: sınır aralarından başlar. Sistem parçası U3'e çıkar, bir kolu da pilin
# altından dolanıp şarj bobinine (L1) iner. Sol sınırı x = -0,6: işlemcinin 46. bacağı ile C100 3,2 V'un üstünde kalır. Sınırlar yalnız yerlesim.json'daki yerleşim içindir.
SPLIT = {
    'VBAT': [(-2.8, 6.22), (-1.0, 6.22), (-1.0, 7.0), (7.1, 7.2), (7.1, 5.3), (-2.8, 5.3)],
    'VSYS': [(-2.8, 6.22), (-1.0, 6.22), (-1.0, 7.0), (0.6, 9.6), (3.4, 12.6), (3.4, 17.2), (4.9, 17.2), (4.9, 20.0), (-0.6, 20.0), (-0.6, 13.4), (-2.0, 12.0),
             (-4.4, 9.6), (-4.4, 2.2), (1.9, 2.2), (1.9, 5.3), (-2.8, 5.3)],
}
# Tepe akımı taşıyan pedler ile işlemcinin çekirdek beslemesi (46) ve 10 µF kondansatörü: her biri düzleme bu kadar ayrı geçişle iner
# (başka bir ize bağlanması yetmez).
HEAVY = {('J2', '1'): 2, ('J3', '1'): 2, ('U2', '8'): 2, ('U2', '9'): 2, ('U3', '2'): 2, ('L2', '2'): 3, ('L100', '1'): 1, ('J2', '2'): 2, ('J3', '2'): 2, ('U1', '46'): 1, ('C100', '1'): 1}
CRITICAL = ['XTAL_N', 'XTAL_P', 'XTAL_P_IC', 'WIFI_RF', 'WIFI_ANT', 'BUCK_SW', 'CHG_SW', 'MCU_RF_3V2', 'VMON']    # kısa kalmalı: yolu öbür hatlar açar
THIN = 0.10
NECK = 0.095                                            # iki bakırın birleştiği en dar yer (KiCad: connection_width): 0,1 mm, düzlem doldurucusunun yuvarlama payıyla
# Anten hattı: yalnız F.Cu, geçişsiz. RF_VIA: öbür hatların geçişi, In1'de açtığı boşluk (0,15 + 0,1) izin kenarından 0,1 mm uzakta kalacak kadar uzak durur.
RF_NETS, RF_WIDTH, RF_LAYER, RF_VIA = {'WIFI_RF', 'WIFI_ANT'}, 0.17, 'F.Cu', 0.35
RF_MAX = 7.0                                            # mm: 2,48 GHz'de karttaki dalga boyunun (≈70 mm, etkin εr ≈ 3) onda biri; bizim sınırımız, üretici yalnız "kısa" der
NTC_MAX = 5.0                                           # mm: pil sıcaklığı hatlarının toplamı; bizim sınırımız (10 tohumun 9'unda ≈3,2)
RULES = {'iz_mm': THIN, 'anten_izi_mm': RF_WIDTH, 'bosluk_mm': CLEAR, 'kenar_mm': EDGE, 'gecis_mm': VIA_D, 'delik_mm': VIA_HOLE, 'en_dar_bag_mm': NECK, 'anten_hatti_en_cok_mm': RF_MAX, 'sicaklik_hatti_en_cok_mm': NTC_MAX}
RECORD = {'guc_izi_mm': 0.3, 'tur': 300, 'ilk_tohum': 136, 'tohum_sayisi': 10}    # kayıtlı deneme; 1-135 ayarda ve önceki yerleşimlerde kullanıldı
POWER_NETS = {'3V2', 'VSYS', 'VBAT', 'CHARGE_5V', 'CHG_PMID', 'CHG_SW', 'BUCK_SW', 'MCU_RF_3V2', 'SPK_P', 'SPK_N', 'HAP_P', 'HAP_N', 'LED_A', 'LED_K'}


# ---------------------------------------------------------------- kılıflar
class Library:
    """Kılıfı (parça, yüz, dönüş) başına bir kez yükler; pedler SCAD eksenlerinde (y yukarı), avlu ortasına göre."""

    def __init__(self, design):
        import pcbnew
        self.p, self.design, self.cache = pcbnew, design, {}
        self.bench = pcbnew.CreateEmptyBoard()           # ölçü almak için; Flip kılıfın bir karta ait olmasını ister
        self.bench.SetCopperLayerCount(6)
        table = (KICAD / 'fp-lib-table').read_text(encoding='utf-8')
        self.libs = {n: u.replace('${KIPRJMOD}', str(KICAD)) for n, u in re.findall(r'\(name "([^"]+)"\) \(type "KiCad"\) \(uri "([^"]+)"', table)}

    def footprint(self, ref, face, rot, board=None):
        """KiCad kılıfı, (0, 0)'da, istenen yüzde ve dönüşte; verilen karta eklenmiş olarak."""
        p, part = self.p, self.design[ref]
        if part['footprint']:
            lib, name = part['footprint'].split(':')
            fp = p.FootprintLoad(self.libs[lib], name)
        else:
            fp = p.FOOTPRINT(None)
            fp.SetFPID(p.LIB_ID('GECICI', ref))
            for num, x, y, w, h in TEMP_PADS[ref]:
                pad = p.PAD(fp)
                pad.SetNumber(num)
                pad.SetAttribute(p.PAD_ATTRIB_SMD)
                pad.SetShape(p.PAD_SHAPE_RECT)
                pad.SetLayerSet(p.PAD.SMDMask())
                pad.SetSize(p.VECTOR2I(p.FromMM(w), p.FromMM(h)))
                pad.SetPosition(p.VECTOR2I(p.FromMM(x), p.FromMM(-y)))
                fp.Add(pad)
        fp.SetReference(ref)
        (board or self.bench).Add(fp)
        fp.SetPosition(p.VECTOR2I(0, 0))
        if face == 'B':
            fp.Flip(p.VECTOR2I(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        return fp

    def courtyard(self, fp, face):
        """Çizilen avlunun kutusu (orta x, orta y, w, h), KiCad eksenlerinde mm; avlu çizimi yoksa None.

        KiCad'in GetCourtyard() kutusu çizimden 0,09 mm büyük çıkar; burada çizginin kendisi ölçülür.
        """
        layer = self.p.F_CrtYd if face == 'F' else self.p.B_CrtYd
        lines = [d for d in fp.GraphicalItems() if d.GetLayer() == layer]
        if not lines:
            return None
        boxes, mm = [], self.p.ToMM
        for d in lines:
            box, half = d.GetBoundingBox(), d.GetWidth() / 2
            boxes.append((box.GetLeft() + half, box.GetTop() + half, box.GetRight() - half, box.GetBottom() - half))
        x0, y0, x1, y1 = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)
        return round(mm((x0 + x1) / 2), 3), round(mm((y0 + y1) / 2), 3), round(mm(x1 - x0), 3), round(mm(y1 - y0), 3)

    def shape(self, ref, face, rot):
        """{'off': konum kayması, 'w', 'h', 'pads': [(bacak, x, y)]} (avlu ortasına göre, y yukarı)."""
        name = self.design[ref]['footprint'] or ref
        key = (name, face, rot)
        if key not in self.cache:
            fp = self.footprint(ref, face, rot)
            c = self.courtyard(fp, face)
            cx, cy, w, h = c or (0.0, 0.0, None, None)
            mm = self.p.ToMM
            pads = [(q.GetNumber(), mm(q.GetPosition().x) - cx, -(mm(q.GetPosition().y) - cy)) for q in fp.Pads() if q.IsOnCopperLayer() and q.GetNumber()]
            self.cache[key] = {'off': (cx, cy), 'w': w, 'h': h, 'pads': pads}
        return self.cache[key]


# ---------------------------------------------------------------- yerleşim: hangi parça hangi yuvada, kaç derece
def slots(g, rows):
    """{yuva: {'yuz', 'cx', 'cy', 'w', 'h', 'q'}}; w ve h yerleşimdeki (dönmüş) avludur."""
    want, out = dict(budget.movable('A')), {}
    for r in rows:
        q = want[r['ref']]
        w, h = (q['h'], q['w']) if r['dondu'] else (q['w'], q['h'])
        x, y = r['x'] + w / 2, r['y'] + h / 2
        out[expand_slot(r['ref'])] = {'yuz': r['yuz'], 'cx': x, 'cy': y, 'w': w, 'h': h, 'z': q['z'], 'sabit': False}
    where = budget.fixed_at(g)
    for ref in ('LS1', 'MK1', 'MK2', 'U9'):
        q = next(q for q in budget.PARTS if q['ref'] == ref)
        x, y = where[ref]
        out[ref] = {'yuz': 'F', 'cx': x + q['w'] / 2, 'cy': y + q['h'] / 2, 'w': q['w'], 'h': q['h'], 'z': q['z'], 'sabit': True}
    return out


def turns(lib, ref, slot):
    """Avlusu yuvanın yönüne uyan dönüşler."""
    if ref == 'J4':                                     # ağız +y: kamera-fpc.json 1. bacağın yerini verir
        want = json.loads((KICAD.parent / 'kamera-fpc.json').read_text(encoding='utf-8'))['j4']['bacak1_x']
        return [r for r in (0, 90, 180, 270) if any(n == '1' and abs(slot['cx'] + x - want) < 0.02 for n, x, _ in lib.shape(ref, 'B', r)['pads'])]
    out = []
    for rot in (0, 90, 180, 270):
        s = lib.shape(ref, slot['yuz'], rot)
        if s['w'] is None:                              # geçici kılıf: uzun kenarı yuvanınkiyle aynı yönde
            long_x = ref == 'J6'
            if ((rot % 180 == 0) == long_x) == (slot['w'] > slot['h']):
                out.append(rot)
        elif abs(s['w'] - s['h']) < 0.05 or (s['w'] > s['h']) == (slot['w'] > slot['h']):
            out.append(rot)
    return out


def pin_nets(design):
    return {ref: {k: v for k, v in part['pins'].items() if v} for ref, part in design.items()}


class Wire:
    """Toplam hat uzunluğu: GND ve 3V2 iç katman düzlemi sayılır, kalanlar kutu yarı çevresi (HPWL)."""

    def __init__(self, design, lib, place, springs):
        self.lib, self.nets, self.near = lib, pin_nets(design), {}
        self.place, self.springs = place, springs        # place: ref -> [yuva, dönüş]
        self.members = {}
        for ref, pins in self.nets.items():
            for pin, net in pins.items():
                if net not in (GND, PLANE_3V2):
                    self.members.setdefault(net, []).append((ref, pin))
        for ref, target in NEAR.items():
            self.near.setdefault(ref, []).append((ref, target))
            self.near.setdefault(target[0], []).append((ref, target))
        self.of = {}
        for net, pins in self.members.items():
            for ref, _ in pins:
                self.of.setdefault(ref, set()).add(net)

    def pad(self, ref, pin):
        if ref == 'J1':
            x0, y0, x1, y1 = self.springs[int(pin) - 1]['pedler'][1]    # büyük ped
            return (x0 + x1) / 2, (y0 + y1) / 2
        slot, rot = self.place[ref]
        spots = [(x, y) for n, x, y in self.lib.shape(ref, slot['yuz'], rot)['pads'] if n == pin]
        x, y = spots[0]
        return slot['cx'] + x, slot['cy'] + y

    def net(self, name):
        pts = [self.pad(r, p) for r, p in self.members[name]]
        xs, ys = [a for a, _ in pts], [b for _, b in pts]
        return max(xs) - min(xs) + max(ys) - min(ys)

    def pull(self, ref, target):
        net = self.nets[target[0]][target[1]]
        pin = next(k for k, v in self.nets[ref].items() if v == net)
        a, b = self.pad(ref, pin), self.pad(*target)
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def cost(self, refs):
        nets = set().union(*(self.of.get(r, set()) for r in refs))
        pulls = {p for r in refs for p in self.near.get(r, [])}
        return sum(self.net(n) for n in sorted(nets)) + sum(self.pull(*p) for p in sorted(pulls))

    def total(self):
        return sum(self.net(n) for n in self.members)


def assign(design, lib, place, springs, g, seed=84, steps=60000):
    """Aynı ölçülü parçaları yuvalar arasında değiştirerek ve döndürerek hattı kısaltır; yuvaların yeri değişmez."""
    rng, wire = random.Random(seed), Wire(design, lib, place, springs)
    options = {ref: turns(lib, ref, slot) for ref, (slot, _) in place.items()}
    for ref, o in options.items():
        if not o:
            raise ValueError(f'{ref}: avlu yuvaya uymuyor')
        place[ref][1] = o[0]
    size = {ref: (tuple(sorted((slot['w'], slot['h']))), slot['z']) for ref, (slot, _) in place.items()}
    movable = [r for r, (slot, _) in place.items() if not slot['sabit'] and r != 'J4']
    groups = {}
    for r in movable:
        groups.setdefault(size[r], []).append(r)
    t0, t1 = 4.0, 0.02
    for i in range(steps):
        t = t0 * (t1 / t0) ** (i / steps)
        a = rng.choice(movable)
        mates = groups[size[a]]
        b = rng.choice(mates)
        refs = (a, b)
        before, old = wire.cost(refs), [list(place[r]) for r in refs]
        if a != b:
            place[a][0], place[b][0] = place[b][0], place[a][0]
        for r in dict.fromkeys(refs):
            place[r][1] = rng.choice(turns(lib, r, place[r][0]))
        d = wire.cost(refs) - before
        if d > 0 and rng.random() >= math.exp(-d / t):
            for r, o in zip(refs, old):
                place[r][:] = o
    return wire


# ---------------------------------------------------------------- yerleşimi bağlantılara göre iyileştirme
U = 20                                                  # yerleşim ızgarası: 0,05 mm
INSET = 2                                               # parçalar kart kenarından en az 0,1 mm içeride (bakır-kenar 0,2 mm)
INSETS = {'U1': 12, 'U2': 18, 'J5': -2}                 # kenar bacaklarına çıkış yolu; J5'in avlusu kenardan 0,1 mm taşar, pedi 0,2 mm içeride; U2'nin altında şarj yayının pedi var, geçişler ancak kenarda iner
# Öbür yüzde boş kalacak yer (mm): J5'in altı metalsiz (MHF4 kılıfı 1,50 × 1,58); U6'nın ortadaki bilyesi yalnız
# pedinin içindeki geçişle çıkar, geçişin öbür ucuna başka parça konamaz.
WELLS = {'J5': (1.5, 1.6), 'U6': (0.6, 0.6)}
WEIGHT = {'XTAL_P': 3, 'XTAL_N': 3, 'XTAL_P_IC': 3, 'WIFI_RF': 4, 'WIFI_ANT': 4, 'CHG_SW': 3, 'BUCK_SW': 3, 'MCU_RF_3V2': 2, 'CHG_BTST': 2, 'VMON': 2}
EDGE_COST, RF_COST = 800, 4000                           # yumuşak kural cezaları: 0,05 mm başına ve anten altı için (0,01 mm hat)
FPC_GAP = 0.2                                           # kamera esnek devresi ile parçalar arası (mm)
PULL_WEIGHT = 2                                         # kondansatörün bacağına çekilmesi
PULLS = {'C200': 6, 'C201': 5, 'C203': 5, 'C207': 5, 'C210': 5, 'C211': 6, 'C106': 5, 'C107': 4, 'C113': 4, 'C101': 4}    # şarj ve düşürücü akımının halkası, işlemcinin gürültüye duyarlı beslemesi


def yard(lib, ref, q):
    """(uzun, kısa): kılıfta çizilen avlu; tel lehim yeri ve seçilmemiş parçada bütçedeki tahmin."""
    s = lib.shape(ref, 'F', 0)
    w, h = (q['w'], q['h']) if s['w'] is None or q['src'] == 'tahmin' else (s['w'], s['h'])
    n = [math.ceil(v * U - 1e-6) for v in (w, h)]       # parçanın ortası iz ızgarasına otursun (U6 bilyeleri 0,4 mm aralıklı)
    w, h = (k / U if k % 2 == 0 else v for k, v in zip(n, (w, h)))
    return max(w, h), min(w, h)


def snap(g, lib, place):
    """Bütçe avlusuyla dizilmiş parçaları çizilen avluyla, ızgaraya oturtur; eski yerinin içinde kalır."""
    for ref, q in ((expand_slot(r), q) for r, q in budget.movable('A')):
        if ref == 'J4':
            continue
        slot, (a, b), new = place[ref][0], yard(lib, ref, q), {}
        wide = slot['w'] > slot['h']
        for axis, size, side, low in (('cx', 'w', a if wide else b, -g['pcb']['x']), ('cy', 'h', b if wide else a, g['pcb']['y0'])):
            start = round((slot[axis] - slot[size] / 2 - low) * U)
            spare = max(0, math.ceil(slot[size] * 10 - 1e-6) * U // 10 - math.ceil(side * U - 1e-6))
            new[axis], new[size] = low + (start + spare // 2) / U + side / 2, side
        place[ref][0] = {**slot, **new}


def breaks(g, lib, place):
    """Yumuşak kuralların bozulması: (kenar payı eksiği toplamı mm, [(parça, öbür yüzde altına giren)])."""
    p, short, under = g['pcb'], 0.0, []
    for ref, (s, _) in place.items():
        if s['sabit'] or ref == 'J4':
            continue
        need = INSETS.get(ref, INSET) / U
        gaps = (s['cx'] - s['w'] / 2 + p['x'], p['x'] - s['cx'] - s['w'] / 2, s['cy'] - s['h'] / 2 - p['y0'], p['y1'] - s['cy'] - s['h'] / 2)
        short += sum(max(0.0, need - v) for v in gaps)
    for well, size in WELLS.items() if lib else ():      # lib yoksa (KiCad'siz) yalnız kenar payı
        c, rot = place[well]
        ox, oy = lib.shape(well, c['yuz'], rot)['off']
        kx, ky = c['cx'] - ox, c['cy'] + oy
        under += [(well, ref) for ref, (s, _) in place.items() if s['yuz'] != c['yuz'] and abs(s['cx'] - kx) < (s['w'] + size[0]) / 2 - 1e-6
                  and abs(s['cy'] - ky) < (s['h'] + size[1]) / 2 - 1e-6]
    return short, under


def poses(lib, ref, q, room):
    """[(yüz, dönüş, w, h)]: parçanın durabileceği bütün hâller."""
    a, b = yard(lib, ref, q)
    out = []
    for face in 'FB':
        if q['face'] not in (None, face) or q['z'] > room[face]:
            continue
        for rot in (0, 90, 180, 270):
            for w, h in ((a, b), (b, a)):
                if rot in turns(lib, ref, {'yuz': face, 'w': w, 'h': h, 'cx': 0, 'cy': 0}) and (face, rot, w, h) not in out:
                    out.append((face, rot, w, h))
                    break
    return out


def solve(g, lib, place, wire, free, seconds, workers, hint=True, goal=True):
    """`free` parçalarını yeniden dizer, kalanlar yerinde durur. Daha iyi dizilim bulursa place'i günceller."""
    from ortools.sat.python import cp_model
    p, m = g['pcb'], cp_model.CpModel()
    width, height = int(2 * p['x'] * U), int(round((p['y1'] - p['y0']) * U))
    stack = budget.height_stack(g, 'A')
    room = {'F': stack['ust_yuz_siniri_mm'], 'B': stack['alt_yuz_siniri_mm']}
    parts = {expand_slot(ref): q for ref, q in budget.movable('A')}
    boxes = {'F': ([], []), 'B': ([], [])}
    zone_list = budget.zones(g)
    tall = budget.island_strips(m, zone_list, p, U)

    def fixed(face, rect):
        x0, y0, x1, y1 = rect
        a, b = math.floor((x0 + p['x']) * U + 1e-6), math.floor((y0 - p['y0']) * U + 1e-6)
        c, d = math.ceil((x1 + p['x']) * U - 1e-6), math.ceil((y1 - p['y0']) * U - 1e-6)
        boxes[face][0].append(m.new_fixed_size_interval_var(a, c - a, ''))
        boxes[face][1].append(m.new_fixed_size_interval_var(b, d - b, ''))
    for _, face, rect in budget.fixed_rects(g, 'A'):
        fixed(face, rect)
    fixed('F', budget.FPC_ZONE)
    fixed('B', zone_list[0][:4])
    low = round(budget.ISLAND_LOW - budget.CLEAR_Z, 3)   # 0,85 − 0,2 kayan noktada 0,65 etmez
    slot = place['J4'][0]
    fixed(slot['yuz'], (slot['cx'] - slot['w'] / 2, slot['cy'] - slot['h'] / 2, slot['cx'] + slot['w'] / 2, slot['cy'] + slot['h'] / 2))
    var, penalty = {}, []
    short, under = breaks(g, lib, place)
    for ref, q in parts.items():
        if ref == 'J4':
            continue
        slot, rot = place[ref]
        now = (slot['yuz'], rot)
        x_now, y_now = round((slot['cx'] - slot['w'] / 2 + p['x']) * U), round((slot['cy'] - slot['h'] / 2 - p['y0']) * U)
        if ref in free:
            options = poses(lib, ref, q, room)
        else:
            options = [(slot['yuz'], rot, slot['w'], slot['h'])]
        chosen = []
        for face, r, w, h in options:
            a, b = math.ceil(w * U - 1e-6), math.ceil(h * U - 1e-6)
            inset = INSETS.get(ref, INSET)
            on = m.new_bool_var('')
            if ref in free:
                if a > width or b > height:
                    continue
                x, y = m.new_int_var(0, width - a, ''), m.new_int_var(0, height - b, '')
                for v, top in ((x, width - a), (y, height - b)):
                    miss = m.new_int_var(0, inset, '')
                    m.add(miss >= inset - v).only_enforce_if(on)
                    m.add(miss >= v - top + inset).only_enforce_if(on)
                    penalty.append(EDGE_COST * (3 if ref in INSETS else 1) * miss)
            else:
                x, y = m.new_constant(x_now), m.new_constant(y_now)
            ix, iy = m.new_optional_fixed_size_interval_var(x, a, on, ''), m.new_optional_fixed_size_interval_var(y, b, on, '')
            boxes[face][0].append(ix)
            boxes[face][1].append(iy)
            if face == 'B' and q['z'] > low:
                tall[0].append(ix)
                tall[1].append(iy)
            if ref in WELLS:
                k = [math.ceil(v * U) + 1 for v in WELLS[ref]]
                ox, oy = lib.shape(ref, face, r)['off']
                cx, cy = round((w / 2 - ox) * U - k[0] / 2), round((h / 2 + oy) * U - k[1] / 2)
                other, clear = 'B' if face == 'F' else 'F', m.new_bool_var('')
                m.add_implication(clear, on)
                if any(a == ref for a, _ in under):
                    penalty.append(RF_COST * (on - clear))
                else:                                   # bir kez temizlendiyse bir daha bozulmaz
                    m.add(clear == on)
                boxes[other][0].append(m.new_optional_interval_var(x + cx, k[0], x + cx + k[0], clear, ''))
                boxes[other][1].append(m.new_optional_interval_var(y + cy, k[1], y + cy + k[1], clear, ''))
            if hint and ref in free:
                m.add_hint(on, int((face, r) == now))
                if (face, r) == now:
                    m.add_hint(x, x_now)
                    m.add_hint(y, y_now)
            chosen.append((on, face, r, w, h, x, y))
        if not chosen:
            return None
        m.add_exactly_one(c[0] for c in chosen)
        var[ref] = chosen
    for face in 'FB':
        m.add_no_overlap_2d(*boxes[face])
    m.add_no_overlap_2d(*tall)

    if goal:
        span = 2700
        pins = {}

        def pin(ref, num):
            """Bacağın yeri, 0,01 mm: sabitse (int, int), değilse iki değişken."""
            if ref not in free:
                x, y = wire.pad(ref, num)
                return round((x + p['x']) * 100), round((y - p['y0']) * 100)
            if (ref, num) not in pins:
                vx, vy = m.new_int_var(-100, span, ''), m.new_int_var(-100, span, '')
                for on, face, r, w, h, x, y in var[ref]:
                    dx, dy = next((a, b) for n, a, b in lib.shape(ref, face, r)['pads'] if n == num)
                    m.add(vx == 100 // U * x + round((w / 2 + dx) * 100)).only_enforce_if(on)
                    m.add(vy == 100 // U * y + round((h / 2 + dy) * 100)).only_enforce_if(on)
                pins[ref, num] = vx, vy
            return pins[ref, num]

        terms = []
        for net, members in wire.members.items():
            if not any(r in free for r, _ in members) or len(members) < 2:
                continue
            spots = [pin(*k) for k in members]
            for axis in (0, 1):
                lo, hi = m.new_int_var(-100, span, ''), m.new_int_var(-100, span, '')
                m.add_min_equality(lo, [s[axis] for s in spots])
                m.add_max_equality(hi, [s[axis] for s in spots])
                terms.append(WEIGHT.get(net, 1) * (hi - lo))
        for ref, target in NEAR.items():
            if ref in free or target[0] in free:
                net = wire.nets[target[0]][target[1]]
                a, b = pin(ref, next(k for k, v in wire.nets[ref].items() if v == net)), pin(*target)
                for axis in (0, 1):
                    d = m.new_int_var(0, span, '')
                    m.add_abs_equality(d, a[axis] - b[axis])
                    terms.append(PULLS.get(ref, PULL_WEIGHT) * d)
        m.minimize(sum(terms) + sum(penalty))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds, s.parameters.num_workers, s.parameters.random_seed = seconds, workers, 84
    status = s.solve(m)
    solve.durum = s.status_name(status)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    for ref in free:
        for on, face, r, w, h, x, y in var[ref]:
            if s.value(on):
                old = place[ref][0]
                place[ref][:] = [{**old, 'yuz': face, 'w': w, 'h': h, 'cx': s.value(x) / U - p['x'] + w / 2, 'cy': s.value(y) / U + p['y0'] + h / 2}, r]
    return s.objective_value if goal else 0.0


def budget_rows(place):
    """Yerleşim, v84_camera_flex'in okuduğu biçimde (avlunun sol alt köşesi, grup adları)."""
    rows = []
    for name, q in budget.movable('A'):
        s = place[expand_slot(name)][0]
        turned = (s['w'] > s['h']) != (q['w'] > q['h'])
        w, h = (q['h'], q['w']) if turned else (q['w'], q['h'])
        rows.append({'ref': name, 'yuz': s['yuz'], 'dondu': turned, 'x': s['cx'] - w / 2, 'y': s['cy'] - h / 2})
    return {'parcalar': rows}


def check(g, lib, place):
    """Yerleşimin gövde kuralları (KiCad'in bilmediği): yükseklik, nabız adası, FPC payı, kenar, anten altı. Hata listesi."""
    stack, errors = budget.height_stack(g, 'A'), []
    room, zone_list = {'F': stack['ust_yuz_siniri_mm'], 'B': stack['alt_yuz_siniri_mm']}, budget.zones(g)
    for ref, (s, _) in sorted(place.items()):
        rect = (s['cx'] - s['w'] / 2, s['cy'] - s['h'] / 2, s['cx'] + s['w'] / 2, s['cy'] + s['h'] / 2)
        if s['z'] > room[s['yuz']] and not s['sabit']:
            errors.append(f'{ref} yükseklikçe sığmıyor')
        if s['yuz'] == 'B' and any(s['z'] > z[4] and budget.overlap(rect, z[:4]) > 1e-3 for z in zone_list):
            errors.append(f'{ref} nabız adası bölgesinde yüksek kalıyor')
        if s['yuz'] == 'F' and budget.overlap(rect, budget.FPC_ZONE) > 1e-3 and not s['sabit']:
            errors.append(f'{ref} kamera FPC payında')
        errors += [f"{ref}, {q['bacak']}. şarj yayı ile çakışıyor" for q in budget.springs(g) if s['yuz'] == 'B' and budget.overlap(rect, q['avlu']) > 1e-3]
    gaps = flex.clearances(flex.design_points(), flex.obstacles(budget_rows(place)))
    errors += [f'kamera FPC ile {name} arası {gap:.2f} mm' for name, gap in gaps.items() if gap < FPC_GAP]
    short, under = breaks(g, lib, place)
    if short > 1e-6:
        errors.append(f'kenar payı toplam {short:.2f} mm eksik')
    return errors + [f'{b}, {a} parçasının öbür yüzde boş kalması gereken yerinde' for a, b in under]


def save(place, path, **extra):
    rows = [{'ref': r, 'yuz': s['yuz'], 'donus': rot, 'x': round(s['cx'], 3), 'y': round(s['cy'], 3), 'w': round(s['w'], 3), 'h': round(s['h'], 3)}
            for r, (s, rot) in sorted(place.items())]
    lines = ',\n'.join('  ' + json.dumps(row, ensure_ascii=False) for row in rows)
    head = json.dumps(extra, ensure_ascii=False, indent=1)[1:-1].strip()
    Path(path).write_text('{\n ' + (head + ',\n ' if head else '') + '"parcalar": [\n' + lines + '\n ]\n}\n', encoding='utf-8')


def load(g, path):
    """save() ile yazılan yerleşim: {ref: [yuva, dönüş]}; x ve y avlunun ortasıdır."""
    base = slots(g, json.loads(budget.PLACEMENT.read_text(encoding='utf-8'))['parcalar'])
    return {r['ref']: [{**base[r['ref']], 'yuz': r['yuz'], 'cx': r['x'], 'cy': r['y'], 'w': r['w'], 'h': r['h']}, r['donus']]
            for r in json.loads(Path(path).read_text(encoding='utf-8'))['parcalar']}


def improve(g, lib, place, wire, minutes, workers=8, seed=84, log=print, seconds=6.0):
    """Komşu parça kümelerini sırayla yeniden dizer (LNS); hedef ağırlıklı hat uzunluğudur."""
    import time
    rng, stop = random.Random(seed), time.time() + 60 * minutes
    movable = [r for r in place if not place[r][0]['sabit'] and r != 'J4']
    turn = 0

    def edge(ref):
        s, need = place[ref][0], INSETS.get(ref, INSET) / U
        return min(s['cx'] - s['w'] / 2 + g['pcb']['x'], g['pcb']['x'] - s['cx'] - s['w'] / 2, s['cy'] - s['h'] / 2 - g['pcb']['y0'], g['pcb']['y1'] - s['cy'] - s['h'] / 2) < need - 1e-6
    while time.time() < stop:
        x, y = rng.uniform(-g['pcb']['x'], g['pcb']['x']), rng.uniform(g['pcb']['y0'], g['pcb']['y1'])
        size = rng.choice((8, 12, 16))
        close = [r for r in movable if edge(r)]
        if turn % 4 == 3 and close:                     # kenara yapışan parça ve aynı yüzdeki komşuları
            c = place[rng.choice(close)][0]
            free = set(sorted((r for r in movable if place[r][0]['yuz'] == c['yuz']), key=lambda r: math.hypot(place[r][0]['cx'] - c['cx'], place[r][0]['cy'] - c['cy']))[:size])
        elif turn % 4 == 1 and (far := [r for r in PULLS if wire.pull(r, NEAR[r]) > 1.5]):    # uzak kalan kondansatör ve bacağının çevresi
            cap = rng.choice(far)
            px, py = wire.pad(*NEAR[cap])
            free = {cap, *sorted(movable, key=lambda r: math.hypot(place[r][0]['cx'] - px, place[r][0]['cy'] - py))[:size + 4]}
        elif turn % 4 == 2:                             # aynı hattın parçaları ve çevreleri
            net = rng.choice(list(wire.members))
            seedset = [r for r, _ in wire.members[net] if r in movable]
            if seedset:
                a, b = place[rng.choice(seedset)][0], place[rng.choice(seedset)][0]
                near = lambda r: min(math.hypot(place[r][0]['cx'] - c['cx'], place[r][0]['cy'] - c['cy']) for c in (a, b))
                free = set(sorted(movable, key=near)[:size])
            else:
                free = set()
        else:
            free = set(sorted(movable, key=lambda r: math.hypot(place[r][0]['cx'] - x, place[r][0]['cy'] - y))[:size])
        if free:
            solve(g, lib, place, wire, free, seconds, workers)
        turn += 1
        if turn % 10 == 0:
            short, under = breaks(g, lib, place)
            log(f'  {turn}. küme: hat {wire.total():.0f} mm, kenar eksiği {short:.2f} mm, boş kalması gereken yerde {under}')
    return place


# ---------------------------------------------------------------- KiCad kartı
def make_board(design, lib, place, g, path):
    p = lib.p
    b = p.CreateEmptyBoard()
    b.SetCopperLayerCount(6)
    s, mm = b.GetDesignSettings(), p.FromMM
    s.SetBoardThickness(mm(g['pcb']['t']))
    s.m_TrackMinWidth, s.m_MinClearance, s.m_MinConn = mm(0.09), mm(0.09), mm(NECK)
    s.m_ViasMinSize, s.m_MinThroughDrill, s.m_ViasMinAnnularWidth = mm(0.25), mm(0.15), mm(0.05)
    s.m_CopperEdgeClearance, s.m_HoleClearance, s.m_HoleToHoleMin = mm(0.2), mm(0.15), mm(0.2)
    b.GetAllNetClasses()['Default'].SetClearance(mm(0.1))
    nets = {}
    for part in design.values():
        for n in part['pins'].values():
            if n and n not in nets:
                nets[n] = p.NETINFO_ITEM(b, n)
                b.Add(nets[n])
    q = g['pcb']
    corners = [(-q['x'], q['y0']), (q['x'], q['y0']), (q['x'], q['y1']), (-q['x'], q['y1'])]
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        line = p.PCB_SHAPE(b, p.SHAPE_T_SEGMENT)
        line.SetLayer(p.Edge_Cuts)
        line.SetWidth(mm(0.01))
        line.SetStart(p.VECTOR2I(mm(OX + x0), mm(OY - y0)))
        line.SetEnd(p.VECTOR2I(mm(OX + x1), mm(OY - y1)))
        b.Add(line)
    items = [(ref, slot['yuz'], rot, slot['cx'], slot['cy']) for ref, (slot, rot) in place.items()]
    for ref, face, rot, cx, cy in items:
        fp = lib.footprint(ref, face, rot, b)
        ox, oy = lib.shape(ref, face, rot)['off']
        fp.SetPosition(p.VECTOR2I(mm(OX + cx - ox), mm(OY - cy - oy)))
        for pad in fp.Pads():
            net = design[ref]['pins'].get(pad.GetNumber())
            if net:
                pad.SetNet(nets[net])
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
    fp = p.FOOTPRINT(b)                                 # J1: üç yay teması, her biri üreticinin önerdiği iki pedle
    fp.SetReference('J1')
    for num, (x0, y0, x1, y1) in ((s['bacak'], r) for s in budget.springs(g) for r in s['pedler']):
        pad = p.PAD(fp)
        pad.SetNumber(num)
        pad.SetAttribute(p.PAD_ATTRIB_SMD)
        pad.SetShape(p.PAD_SHAPE_RECT)
        layers = p.LSET()
        layers.AddLayer(p.B_Cu)
        layers.AddLayer(p.B_Mask)
        pad.SetLayerSet(layers)
        pad.SetSize(p.VECTOR2I(mm(x1 - x0), mm(y1 - y0)))
        pad.SetPosition(p.VECTOR2I(mm(OX + (x0 + x1) / 2), mm(OY - (y0 + y1) / 2)))
        pad.SetNet(nets[design['J1']['pins'][num]])
        fp.Add(pad)
    fp.Reference().SetVisible(False)
    b.Add(fp)
    for fp in b.GetFootprints():                        # kılıf 4 katman için çizilmiş: yasak 6 katmanda da sürsün
        for zone in fp.Zones():
            if fp.GetReference() == 'J5':
                zone.SetLayerSet(p.LSET.AllCuMask(6))
    b.BuildConnectivity()
    p.SaveBoard(str(path), b)
    return b


def region(p, net):
    """SPLIT parçası, KiCad sayfasında çokgen."""
    poly = p.SHAPE_POLY_SET()
    poly.NewOutline()
    for x, y in SPLIT[net]:
        poly.Append(p.VECTOR2I(p.FromMM(OX + x), p.FromMM(OY - y)))
    return poly


def raster(lib, b, g, power):
    """İz çekicinin girdisi: (bayt dizisi, hat adları, genişlik). power: güç hatlarının iz genişliği (mm). Haritalar: 0 boş, n yalnız hat n girebilir, -1 kapalı."""
    p, q, mm = lib.p, g['pcb'], lib.p.FromMM
    w, h = round(2 * q['x'] / STEP) + 1, round((q['y1'] - q['y0']) / STEP) + 1
    half = [THIN / 2, power / 2, RF_WIDTH / 2, VIA_D / 2]    # iz sınıfları: ince, güç, anten; sonuncusu geçiş
    kinds = len(half) - 1
    layers = [b.GetLayerID(n) for n in SIGNAL_LAYERS]
    names = sorted({str(pad.GetNetname()) for pad in b.GetPads() if pad.GetNetname()})
    index = {n: i + 1 for i, n in enumerate(names)}
    maps = [array('h', bytes(2 * w * h)) for _ in range(kinds * len(layers) + 1)]

    def cells(poly):
        box = poly.BBox()
        x0, x1 = (p.ToMM(box.GetLeft()) - OX + q['x']) / STEP, (p.ToMM(box.GetRight()) - OX + q['x']) / STEP
        y0, y1 = (OY - p.ToMM(box.GetBottom()) - q['y0']) / STEP, (OY - p.ToMM(box.GetTop()) - q['y0']) / STEP
        for j in range(max(0, math.floor(y0)), min(h - 1, math.ceil(y1)) + 1):
            for i in range(max(0, math.floor(x0)), min(w - 1, math.ceil(x1)) + 1):
                if poly.Contains(p.VECTOR2I(mm(OX - q['x'] + i * STEP), mm(OY - q['y0'] - j * STEP))):
                    yield j * w + i

    def block(m, poly, net):
        for c in cells(poly):
            m[c] = net if m[c] in (0, net) else -1

    terms = {n: [] for n in names}
    for pad in b.GetPads():
        net = index.get(str(pad.GetNetname()), -1)
        for li, layer in enumerate(layers):
            if not pad.IsOnLayer(layer):
                continue
            for k, r in enumerate(half):
                poly = p.SHAPE_POLY_SET()
                pad.TransformShapeToPolygon(poly, layer, mm(CLEAR + r + (SAFE_WIDE if k in (1, 2) else SAFE)), mm(0.005), p.ERROR_OUTSIDE)
                block(maps[k * len(layers) + li] if k < kinds else maps[-1], poly, net)
            if net > 0:
                graze = set()                           # kendi hattının geçişi pede ya düzgün binsin ya hiç değmesin: kenardan teğet değme ince köprü bırakır
                for grow, note in ((VIA_D / 2 + 0.006, graze.update), (math.sqrt((VIA_D / 2) ** 2 - (THIN / 2) ** 2), graze.difference_update)):
                    poly = p.SHAPE_POLY_SET()
                    pad.TransformShapeToPolygon(poly, layer, mm(grow), mm(0.002), p.ERROR_INSIDE)
                    note(cells(poly))
                for c in graze:
                    maps[-1][c] = -1
                poly = p.SHAPE_POLY_SET()
                pad.TransformShapeToPolygon(poly, layer, 0, mm(0.005), p.ERROR_INSIDE)
                core = p.SHAPE_POLY_SET(poly)           # izin yuvarlak ucu bütünüyle pedin içinde kalsın; köşeden değen iz incelir
                core.Inflate(-mm(THIN / 2 - 0.002), p.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
                inside = list(cells(core)) if core.OutlineCount() else []
                count = HEAVY.get((pad.GetParentFootprint().GetReference(), pad.GetNumber()), 0)
                terms[names[net - 1]] += [(li, int(count > 0), inside or list(cells(poly)))] * max(1, count)
    for fp in b.GetFootprints():                        # kılıfların yasak bölgeleri (MHF4 altı metalsiz)
        for zone in fp.Zones():
            for k, r in enumerate(half):
                poly = p.SHAPE_POLY_SET(zone.Outline())
                poly.Inflate(mm(r + SAFE), p.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
                for li, layer in enumerate(layers):
                    if zone.IsOnLayer(layer) and (k == kinds and zone.GetDoNotAllowVias() or k < kinds and zone.GetDoNotAllowTracks()):
                        block(maps[k * len(layers) + li] if k < kinds else maps[-1], poly, -1)
    for k, m in enumerate(maps):
        n = math.ceil((EDGE + half[min(k // len(layers), kinds)] + 0.006) / STEP - 1e-9)
        for j in range(h):
            for i in range(w):
                if i < n or j < n or i >= w - n or j >= h - n:
                    m[j * w + i] = -1
    for li, name in enumerate(SIGNAL_LAYERS):
        if name != RF_LAYER:                            # anten sınıfı öbür katmanlara giremez, dolayısıyla geçiş de açamaz
            maps[2 * len(layers) + li] = array('h', [-1]) * (w * h)
    out = [struct.pack('<5if', w, h, len(layers), len(names), kinds, 10.0)]
    out += [struct.pack('<f', (RF_WIDTH / 2 + RF_VIA if {i, j} == {2, kinds} else a + c + CLEAR + SAFE) / STEP) for i, a in enumerate(half) for j, c in enumerate(half)]
    out += [m.tobytes() for m in maps]
    owner = array('h', [index[PLANE_3V2]]) * (w * h)
    for grow, mark in ((VIA_D / 2 + CLEAR + SAFE, lambda n: 0), (-VIA_D / 2 - SAFE, lambda n: index[n])):
        for n in SPLIT:                                 # önce hiçbirinin olmayan sınır payı, sonra hattın kendi içi
            poly = region(p, n)
            poly.Inflate(mm(grow), p.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
            for c in cells(poly):
                owner[c] = mark(n)
    out.append(owner.tobytes())
    for n in names:
        first = CRITICAL.index(n) + 1 if n in CRITICAL else 0
        out.append(struct.pack('<4i', 2 if n in RF_NETS else int(n in POWER_NETS), 1 if n == GND else 2 if n == PLANE_3V2 or n in SPLIT else 0, first, len(terms[n])))
        for li, direct, cs in terms[n]:
            out.append(struct.pack(f'<{len(cs) + 3}i', li, direct, len(cs), *cs))
    return b''.join(out), names, w


def build_router(folder):
    out = Path(folder) / 'iz-cekici'
    subprocess.run(['g++', '-O3', '-march=native', '-o', str(out), str(Path(__file__).with_name('v84_rev_a_route.cpp'))], check=True)
    return out


def route(lib, b, g, power=THIN, rounds=150, seed=1):
    """İzleri çeker ve karta ekler; (bağlantı, çekilemeyen, {hat: kart boşken bile ulaşılamayan}) döndürür."""
    data, names, _ = raster(lib, b, g, power)
    with tempfile.TemporaryDirectory() as tmp:
        router, src, dst = build_router(tmp), Path(tmp) / 'girdi.bin', Path(tmp) / 'cikti.txt'
        src.write_bytes(data)
        subprocess.run([str(router), str(src), str(dst), str(rounds), str(seed)], check=True)
        lines = dst.read_text().splitlines()
    p, q, mm = lib.p, g['pcb'], lib.p.FromMM
    at = lambda i, j: p.VECTOR2I(mm(OX - q['x'] + i * STEP), mm(OY - q['y0'] - j * STEP))
    layers, net, width, result = [b.GetLayerID(n) for n in SIGNAL_LAYERS], None, THIN, (0, 0)
    shut, drawn = {}, set()
    for line in lines:
        word, *rest = line.split()
        if word == 'hat':
            name = names[int(rest[0]) - 1]
            net, width = b.FindNet(name), RF_WIDTH if name in RF_NETS else power if name in POWER_NETS else THIN
        elif word == 'yol':
            pts = [tuple(map(int, s.split(','))) for s in rest]
            start = 0
            for k in range(1, len(pts)):                # doğrultu değişince parçayı kapat
                turn = k + 1 == len(pts) or tuple(b_ - a_ for a_, b_ in zip(pts[k - 1], pts[k])) != tuple(b_ - a_ for a_, b_ in zip(pts[k], pts[k + 1]))
                if turn:
                    piece = tuple(sorted((pts[start], pts[k])))
                    if pts[start][0] == pts[k][0] and pts[start] != pts[k] and (width, piece) not in drawn:
                        drawn.add((width, piece))
                        t = p.PCB_TRACK(b)
                        t.SetStart(at(*pts[start][1:]))
                        t.SetEnd(at(*pts[k][1:]))
                        t.SetWidth(mm(width))
                        t.SetLayer(layers[pts[k][0]])
                        t.SetNet(net)
                        b.Add(t)
                    start = k
        elif word == 'gecis':
            v = p.PCB_VIA(b)
            v.SetPosition(at(*map(int, rest[0].split(','))))
            v.SetWidth(p.PADSTACK.ALL_LAYERS, mm(VIA_D))
            v.SetDrill(mm(VIA_HOLE))
            v.SetNet(net)
            b.Add(v)
        elif word == 'kapali':
            shut[names[int(rest[0]) - 1]] = int(rest[1])
        elif word == 'toplam':
            result = tuple(map(int, rest))
    return (*result, shut)


def stitch(lib, b, path, target=('U1', '57')):
    """İşlemcinin toprak pedine, izler çekildikten sonra boş kalan yerlere geçiş ekler; eklenen sayıyı döndürür (Espressif en az 9 ister)."""
    import v84_rev_a_measure as measure
    p = lib.p
    p.SaveBoard(str(path), b)
    points = measure.stitches(measure.read(path), target)
    for x, y in points:
        v = p.PCB_VIA(b)
        v.SetPosition(p.VECTOR2I(p.FromMM(x), p.FromMM(y)))
        v.SetWidth(p.PADSTACK.ALL_LAYERS, p.FromMM(VIA_D))
        v.SetDrill(p.FromMM(VIA_HOLE))
        v.SetNet(b.FindNet(GND))
        b.Add(v)
    return len(points)


def planes(lib, b, g, path):
    """In1 toprak; In4 3,2 V düzlemi ve ondan ayrılan SPLIT parçaları. KiCad doldurur. Doldurucu kaydedilip yeniden açılan kart ister."""
    p, q, mm = lib.p, g['pcb'], lib.p.FromMM
    for layer, net in (('In1.Cu', GND), ('In4.Cu', PLANE_3V2), *(('In4.Cu', n) for n in SPLIT)):
        z = p.ZONE(b)
        z.SetAssignedPriority([PLANE_3V2, *SPLIT].index(net) if net in SPLIT else 0)    # eşit öncelikte ortak sınır koşudan koşuya değişir
        z.SetLayer(b.GetLayerID(layer))
        z.SetNet(b.FindNet(net))
        z.SetLocalClearance(mm(CLEAR))
        z.SetMinThickness(mm(0.1))
        z.SetPadConnection(p.ZONE_CONNECTION_FULL)
        box, m = z.Outline(), 0.25
        box.NewOutline()
        for x, y in SPLIT.get(net) or [(sx * (q['x'] - m), y) for sx, y in ((-1, q['y0'] + m), (1, q['y0'] + m), (1, q['y1'] - m), (-1, q['y1'] - m))]:
            box.Append(p.VECTOR2I(mm(OX + x), mm(OY - y)))
        b.Add(z)
    p.SaveBoard(str(path), b)
    b = p.LoadBoard(str(path))
    p.ZONE_FILLER(b).Fill(b.Zones())
    p.SaveBoard(str(path), b)


def drc(path):
    """KiCad'in kendi denetimi: {'hata': {tür: sayı}, 'cekilmemis': n, 'ham': json}."""
    out = Path(path).with_suffix('.drc.json')
    cli = subprocess.run(['which', 'kicad-cli'], capture_output=True, text=True).stdout.strip()
    subprocess.run([cli, 'pcb', 'drc', '--format', 'json', '--severity-all', '-o', str(out), str(path)], check=True, capture_output=True)
    raw = json.loads(out.read_text(encoding='utf-8'))
    count = {}
    for v in raw['violations']:
        count[(v['severity'], v['type'])] = count.get((v['severity'], v['type']), 0) + 1
    return {'say': count, 'cekilmemis': len(raw['unconnected_items']), 'ham': raw}


def fill(place):
    """Çizilen avluyla kart doluluğu (bütçedeki %82 avluları 0,09 mm büyük alır)."""
    g = budget.geometry()
    move = sum(s['w'] * s['h'] for r, (s, _) in place.items() if not s['sabit'])
    fixed = sum((r[2] - r[0]) * (r[3] - r[1]) for _, _, r in budget.fixed_rects(g, 'A'))
    return round((move + fixed) / budget.area(g, 'A')['kullanilabilir_mm2'], 3)


def errors(row):
    """Bir tohumun bozduğu kural sayısı; 0 ise kart eksiksizdir."""
    a = row['anten']
    line = (a['katman'] != [RF_LAYER]) + a['gecis'] + (a['alti_topraksiz_orani'] > 0) + (sum(a['uzunluk_mm'].values()) > RF_MAX)
    return row['cekilmemis'] + len(row['zayif_ped']) + len(row['uzun_halka']) + (row['sicaklik_hatti_mm'] > NTC_MAX) + line + sum(n for k, n in row['drc'].items() if k.startswith('error') or k.endswith('connection_width'))


def record():
    """Kayıtlı yerleşimi RECORD['tohum_sayisi'] ayrı tohumla çeker; hepsini yazar, eksiksizlerin hassas hatları en kısa olanını saklar."""
    from concurrent.futures import ThreadPoolExecutor
    import os
    import shutil
    import v84_rev_a_measure as measure
    g, design = budget.geometry(), load_design()
    lib = Library(design)
    place = load(g, TRIAL / 'yerlesim.json')
    target = TRIAL / 'rev-a-deneme.kicad_pcb'

    def one(seed):
        out = Path(tmp) / f'{seed}.kicad_pcb'
        subprocess.run([sys.executable, __file__, '--placement', str(TRIAL / 'yerlesim.json'), '--out', str(out), '--route', '--power', str(RECORD['guc_izi_mm']),
                        '--rounds', str(RECORD['tur']), '--seed', str(seed)], check=True, capture_output=True)
        raw = json.loads(out.with_suffix('.drc.json').read_text(encoding='utf-8'))
        say = {}
        for v in raw['violations']:
            key = f"{v['severity']}:{v['type']}"
            say[key] = say.get(key, 0) + 1
        data = measure.read(out)
        return {'tohum': seed, 'cekilmemis': len(raw['unconnected_items']), 'zayif_ped': measure.weak(data, HEAVY), 'uzun_halka': measure.long_loops(data), 'sicaklik_hatti_mm': round(sum(measure.length(data, n) for n in measure.NTC), 1), 'hassas_hat_mm': measure.sensitive(data, design), 'anten': measure.antenna(data, RF_NETS), 'drc': dict(sorted(say.items())),
                'dusum_mv': measure.measure(out)['besleme_dusumu']['toplam_dusum_mv']}
    with tempfile.TemporaryDirectory() as tmp:
        with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 2)) as pool:
            rows = list(pool.map(one, range(RECORD['ilk_tohum'], RECORD['ilk_tohum'] + RECORD['tohum_sayisi'])))
        best = min(rows, key=lambda r: (errors(r), r['hassas_hat_mm'], r['dusum_mv']))
        shutil.copyfile(Path(tmp) / f"{best['tohum']}.kicad_pcb", target)
        shutil.copyfile(Path(tmp) / f"{best['tohum']}.kicad_pro", target.with_suffix('.kicad_pro'))
    result = {
        'durum': 'SIĞMA DENEMESİ; üretilecek kart değildir. Kart yapılmadı, hiçbir değer ölçülmedi',
        'kart_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'kicad': lib.p.Version(), 'kurallar_mm': RULES,
        'kurulum': {**RECORD, 'iz_katmanlari': SIGNAL_LAYERS, 'duzlemler': {'In1.Cu': [GND], 'In4.Cu': [PLANE_3V2, *SPLIT]},
                    'agir_pedler': {f'{r}.{n}': k for (r, n), k in HEAVY.items()}},
        'gecici_pedler': [*TEMP_PADS], 'doluluk_cizilen_avluyla': fill(place), 'govde_kurallari': check(g, lib, place),
        'hat_hpwl_mm': round(Wire(design, lib, place, budget.springs(g)).total()),
        'eksiksiz_tohum': sum(not errors(r) for r in rows), 'tohumlar': rows, 'saklanan_tohum': best['tohum'],
        'saklanan_kart': measure.measure(target),
    }
    (TRIAL / 'sonuc.json').write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    measure.picture(target, place, TRIAL / 'onizleme.png')
    print(f"{result['eksiksiz_tohum']}/{len(rows)} tohum eksiksiz; saklanan {best}")


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--placement', type=Path, help='save() ile yazılmış yerleşim; verilmezse placement-revA.json')
    a.add_argument('--improve', type=float, default=0, metavar='DAKİKA', help='yerleşimi hat uzunluğuna göre iyileştir')
    a.add_argument('--save', type=Path, help='yerleşimi bu JSON dosyasına yaz')
    a.add_argument('--out', type=Path, help='.kicad_pcb dosyası')
    a.add_argument('--route', action='store_true', help='izleri de çek')
    a.add_argument('--record', action='store_true', help='kayıtlı denemeyi yeniden üret (yerlesim-denemesi/)')
    a.add_argument('--power', type=float, default=THIN, help='güç hatlarının iz genişliği (mm)')
    a.add_argument('--rounds', type=int, default=150)
    a.add_argument('--seed', type=int, default=1)
    args = a.parse_args()
    if args.record:
        return record()
    g, design = budget.geometry(), load_design()
    lib = Library(design)
    if args.placement:
        place = load(g, args.placement)
        wire = Wire(design, lib, place, budget.springs(g))
    else:
        rows = json.loads(budget.PLACEMENT.read_text(encoding='utf-8'))['parcalar']
        place = {ref: [slot, 0] for ref, slot in slots(g, rows).items()}
        wire = assign(design, lib, place, budget.springs(g), g, seed=args.seed)
        snap(g, lib, place)
    if args.improve:
        improve(g, lib, place, wire, args.improve, seed=args.seed)
    print('toplam hat (HPWL, GND ve 3V2 hariç): %.0f mm' % wire.total())
    print('gövde kuralları:', check(g, lib, place) or 'uygun')
    if args.save:
        save(place, args.save)
    if not args.out:
        return
    b = make_board(design, lib, place, g, args.out)
    if args.route:
        wired = route(lib, b, g, args.power, args.rounds, args.seed)
        print('iz: bağlantı %d, çekilemeyen %d, yolu baştan kapalı: %s' % wired)
        print('toprak pedine eklenen geçiş:', stitch(lib, b, args.out))
        planes(lib, b, g, args.out)
    r = drc(args.out)
    say = {f'{k[0]}:{k[1]}': v for k, v in sorted(r['say'].items())}
    print(say, 'çekilmemiş:', r['cekilmemis'])


if __name__ == '__main__':
    sys.exit(main())
