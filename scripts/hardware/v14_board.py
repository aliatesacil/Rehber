#!/usr/bin/env python3
"""v14 anakartının yerleşimi, yolları ve KiCad kartı.

Eksenler: saatin iç boşluğunun köşesi sıfırdır; x kol boyunca parmak ucuna, y başparmak kenarından öbür kenara,
z deriden dışarı bakar (sol bilek). Uzunluklar mm. KiCad sayfasında y aşağı bakar.
Kameranın, mikrofonun, tuşların ve antenin yeri burada elle verilir (FIXED); nedeni hardware/v14-anakart/README.md'dedir.
Kalan parçaları v14_place.cpp dizer, yolları v14_route.cpp çeker, sonucu KiCad'in kendi denetimi (DRC) sayar.

  v14_board.py --search 12 --first 14 --out klasör     12 ayrı tohumla yerleştirir, çeker, doldurur, denetler; hepsini klasöre yazar
  v14_board.py --again klasör/tohum-14.json --search 6 --out klasör2     bulunmuş yerleşimin yollarını 6 tohumla yeniden çeker
  v14_board.py --renew klasör/kart.kicad_pcb            kayıtlı kartı güncel kılıflarla yeniler (yollar aynı); ardından --record
  v14_board.py --record klasör/tohum-14.kicad_pcb       seçileni projeye yazar (bacaklar, şema, yerleşim, kart, denetim) ve yeniden denetler
KiCad 9'un pcbnew modülü PYTHONPATH'te, kicad-cli PATH'te olmalıdır. Kart üretilmedi; hiçbir değer ölçülmedi.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

import numpy as np

import v14_schematic as schematic

BASE = schematic.BASE
KICAD = schematic.OUT
PLACEMENT, BOARD, RESULT = BASE / 'yerlesim.json', KICAD / 'rehber-v14.kicad_pcb', BASE / 'sonuc.json'
OX, OY = 100.0, 140.0
CASE = (55.4, 36.0)                                     # kasanın iç boyu
GND, V33 = 'GND', '3V3'

# Kart: (x, y, köşe yarıçapı). Sol altta antenin altı boş; sol üstte hoparlörün yeri; sağ altta kameranın köşesi.
OUTLINE = [(6.5, 0.3, 0.5), (34.98, 0.3, 0.5), (55.1, 20.42, 0.5), (55.1, 35.7, 2.0), (31.3, 35.7, 0.5), (31.3, 20.3, 0.5), (6.5, 20.3, 0.5)]
THICKNESS = 0.8
HOLES = [('H1', 53.3, 33.9), ('H2', 40.2, 33.9), ('H3', 28.4, 2.1)]    # M1.6; pilin olmadığı yerlerde
HOLE_D, HOLE_KEEP = 1.8, 1.7                            # delik çapı; bakırsız ve parçasız yarıçap (vida başı Ø3,2)
CORNER = (CASE[0], 0.0)                                 # kameranın baktığı köşe


def diagonal(a, b):
    """Kamera eksenleri -> kasa eksenleri: a köşeden içeri, b köşegene dik."""
    return CORNER[0] - (a - 0) / math.sqrt(2) + b * -1 / math.sqrt(2), CORNER[1] + a / math.sqrt(2) - b / math.sqrt(2)


FIXED = {                                               # parça: (yüz, x, y, KiCad dönüşü)
    'U1': ('F', 13.05, 10.3, 90), 'J4': ('F', 36.75, 18.65, 45), 'MK1': ('F', 32.0, 3.0, 180),
    'SW1': ('F', 39.5, 29.3, 0), 'SW2': ('F', 50.0, 29.3, 0),
    'J7': ('B', 17.1, 4.2, 180), 'C13': ('B', 9.05, 1.9, 180), 'J5': ('B', 42.3, 12.3, 0),
    # Konum alıcısı pil ile kameranın arasındaki tek boşlukta, alt yüzdedir; anten yayı parmak kenarında, kapaktaki şeridin ucunda.
    'U10': ('B', 43.5, 20.3, 0), 'J8': ('F', 53.8, 22.0, 270),
    'J9': ('B', 45.6, 27.0, 0), 'J2': ('B', 44.6, 30.0, 0), 'J6': ('B', 45.3, 33.0, 0), 'J1': ('B', 53.05, 28.0, 90),
}
UNDER = (43.5 - 3.75, 20.3 - 5.05, 43.5 + 3.75, 20.3 + 5.05)    # alıcının altı: B.Cu ve In2'de yalnız toprak (u-blox UBX-20053088 s. 81)
UNDER_RF = (UNDER[2] - 0.5, 22.0, 50.2, 25.35)          # anten ucunun altında da: In2'deki toprak adası RF_IN'in ucuna ve geçişine kadar uzar
MODULE = (6.5, 0.55, 26.5, 20.05)                       # modülün kart üstündeki yeri (avlu)
CABLE = [diagonal(a, b) for a, b in ((14.4, -6.2), (14.4, 6.2), (23.4, 6.2), (23.4, -6.2))]    # kamera kablosunun altı: parça yok
J4_YARD = [diagonal(a, b) for a, b in ((22.35, -7.15), (22.35, 7.15), (27.0, 7.15), (27.0, -7.15))]
ZONES = {'TH1': (31.8, 20.8, 37.6, 35.2), 'J3': (32.0, 21.0, 35.5, 35.0)}    # sıcaklık ölçer pilin üstünde, hoparlör telleri hoparlörün yanında
EDGE_PART = 0.25                                        # avlu ile kart kenarı arası; gövde ve pedler ≥0,5 mm içeride
ESCAPE = {'U2': 0.4, 'U3': 0.4, 'U7': 0.4, 'U8': 0.3, 'U9': 0.3}    # sık bacaklı yonganın dibinde kart kenarına kadar bir geçiş sığsın
SPREAD, SPREAD_W = 0.25, 1.2                            # avlular arasında yol ve geçiş için istenen boşluk (mm) ve bedeli

LOCKED = ['CAM_D2', 'CAM_D1', 'CAM_D3', 'CAM_D0', 'CAM_D4', 'CAM_PCLK_M', 'CAM_D5', 'CAM_D6', 'CAM_XCLK_M', 'CAM_D7', 'CAM_HREF', 'CAM_VSYNC', 'CAM_SCL', 'CAM_SDA']
WEIGHT = {'LX1': 4, 'LX2': 4, 'FB_3V3': 3, 'VSYS': 1.5, 'VBAT': 1.5, 'CHARGE_5V': 1.5, 'BAT_RAW': 1.5, 'SPK_P': 1.5, 'SPK_N': 1.5, 'MIC_CLK_M': 1.5, 'MIC_CLK': 1.5, 'ANT': 3, 'ANT_F': 3, 'RF_IN': 3}
# Bacağına yakın duracaklar: (parça.bacak, hedef, ağırlık, serbest uzaklık mm; ped ortasından ped ortasına)
NEAR = [
    ('C1.1', 'U2.13', 5, 1.9), ('C2.1', 'U2.2', 5, 1.9), ('C3.1', 'U2.10', 5, 1.9), ('R3.1', 'U2.12', 1, 3), ('R4.1', 'U2.16', 2, 3), ('R5.1', 'U2.15', 1, 3),
    ('C4.1', 'U3.10', 9, 1.5), ('C4.2', 'U3.8', 9, 2.0), ('C5.1', 'U3.6', 9, 1.5), ('C5.2', 'U3.8', 9, 2.0), ('L1.1', 'U3.9', 7, 1.7), ('L1.2', 'U3.7', 7, 1.7),
    ('R6.2', 'U3.4', 3, 1.8), ('R7.1', 'U3.4', 3, 1.8), ('C8.1', 'U4.4', 3, 1.5), ('C7.1', '@CELL', 0.3, 4), ('R1.1', 'J1.2', 0.3, 5), ('D1.1', 'J1.2', 1.5, 4),
    ('C10.1', 'U1.2', 0.6, 18), ('C11.1', 'U1.2', 0.6, 18), ('C12.1', 'U1.3', 0.4, 17),
    ('C20.1', 'U5.4', 3, 1.7), ('C21.1', 'U5.1', 3, 1.7), ('C22.1', 'U6.1', 3, 1.7), ('C29.1', 'U6.4', 4, 1.6), ('C25.1', 'J4.4', 4, 2.2), ('C26.1', 'J4.10', 4, 2.2), ('C27.1', 'J4.11', 4, 2.2), ('C28.1', 'J4.6', 0.5, 4),
    ('R26.1', 'J4.17', 3, 2.5), ('R25.1', '@CAM_XCLK_M', 2, 3), ('R43.1', '@MIC_CLK_M', 0.7, 4), ('R44.1', 'MK1.4', 2, 2.5), ('C47.1', 'MK1.1', 4, 1.8), ('C46.1', 'MK1.1', 1, 4),
    ('C40.1', 'U7.7', 5, 2.0), ('C41.1', 'U7.8', 5, 1.6), ('R45.2', 'U7.4', 0.7, 3), ('C42.1', 'U8.1', 4, 1.8), ('C43.1', 'U8.10', 4, 1.8), ('C44.1', 'U9.8', 8, 1.5), ('C45.1', 'U9.5', 4, 1.6),
    ('C56.1', 'J8.1', 6, 2.0), ('R53.1', 'C56.1', 6, 1.2), ('L2.1', 'R53.2', 6, 1.2), ('FL1.1', 'L2.1', 6, 1.4), ('FL1.4', 'U10.11', 4, 2.0),
    ('C50.1', 'U11.A2', 4, 1.5), ('U11.A1', 'U10.8', 1.5, 3.0), ('C51.1', 'U10.7', 2, 2.5), ('C52.1', 'U10.8', 3, 2.0), ('C53.1', 'U10.8', 4, 1.6), ('R50.1', 'U10.2', 0.7, 7), ('D2.2', 'U10.3', 0.7, 7),
    ('Q3.1', 'J9.3', 0.8, 5), ('Q3.4', 'J9.4', 0.8, 5), ('F1.2', 'J9.1', 0.8, 6),
]

# ---------------------------------------------------------------- iz kuralları (JLCPCB sınırları: hardware/v14-anakart/README.md)
CLEAR, EDGE, VIA_D, VIA_HOLE = 0.127, 0.30, 0.45, 0.30  # 0,30 mm delik: küçüğü kartı yaklaşık üç kat pahalı yapıyor
VIA_PAD, HOLE_GAP = 0.30, 0.20                          # geçiş ortası SMD pedden bu kadar uzak (lehim deliğe akmasın); delikler arası
STEP, SAFE = 0.05, 0.006
INNER, THIN = 0.15, 0.2                                 # iç düzlemin ize ve geçişe uzaklığı, dolgunun en dar yeri
WIDTHS = [0.127, 0.35, 0.25, 0.36]                      # iz sınıfları: sinyal, güç, orta, anten (F.Cu'da In1'e göre ≈50 Ω, JLC04081H-7628)
NECK, NECK_R = [0.127, 0.2, 0.15, 0.25], 1.0                  # kendi pedine bu kadar (mm) yakınken iz bu ene daralabilir: 0,5 mm aralıklı bacaktan başka türlü çıkamaz
POWER = {'VSYS', 'VBAT', 'CHARGE_5V', 'BAT_RAW', 'LX1', 'LX2', 'SPK_P', 'SPK_N'}
MIDDLE = {GND, V33, 'CAM_2V8', 'CAM_1V5', 'CAM_AVDD', 'LED_A', 'LED_K', 'MOT_P', 'MOT_N', 'DRV_REG', 'MIC_VDD', '3V3_GPS', 'NABIZ_V'}
RF = {'ANT', 'ANT_F', 'RF_IN'}
CRITICAL = ['LX1', 'LX2', 'FB_3V3', 'ANT', 'ANT_F', 'RF_IN', 'CAM_AVDD', 'CAM_XCLK', 'CAM_PCLK', 'CAM_PCLK_M', 'CAM_XCLK_M', 'MIC_CLK', 'MIC_CLK_M', 'USB_DP', 'USB_DM']    # yolu öbür hatlar açar
LAYERS, LAYER_COST = ('F.Cu', 'B.Cu', 'In2.Cu'), (1, 1, 4)    # In1 kesintisiz toprak; In2 3,3 V düzlemi, sıkışan iz kısa bir parça oradan geçebilir
EP = {('U1', '41'), ('U2', '17'), ('U7', '17')}         # ısı pedi: geçiş içine konur
# Düzleme kendi geçişiyle inen pedler: tepe akım taşıyanlar ve ısı pedleri (geçiş sayısı)
HEAVY = {('U1', '41'): 9, ('U1', '2'): 2, ('U2', '17'): 4, ('U7', '17'): 4, ('U2', '8'): 1, ('U3', '8'): 2, ('U3', '6'): 2, ('C5', '1'): 2, ('C5', '2'): 2, ('C4', '2'): 2, ('C1', '2'): 1,
         ('C2', '2'): 1, ('C3', '2'): 1, ('C10', '1'): 1, ('C10', '2'): 1, ('U1', '1'): 1, ('U1', '40'): 1, ('C13', '1'): 1, ('C13', '2'): 1, ('J2', '3'): 2, ('J1', '1'): 1, ('J1', '3'): 1, ('C40', '2'): 1,
         ('U5', '2'): 1, ('U6', '2'): 1, ('U10', '1'): 1, ('U10', '10'): 1, ('U10', '12'): 1, ('J9', '2'): 1}

# Süzgecin iki toprak ayağı gövdesinin altından birleşir: aradan başka iz geçemez, ama anten izinin tam eniyle hesap yapan ızgara da oraya yol bulamaz
LINKS = [('FL1', '2', '5', 0.15)]
# Seçilen kartta elle eklenen parça (hat, katman, baş, son, en): 3,3 V çeviricinin çıkışı ile C5 üst yüzde de doğrudan birleşir
TOUCH = [('3V3', 'F.Cu', (36.2, 4.6), (36.45, 4.05), 0.3)]


# ---------------------------------------------------------------- dış hat
def fillets():
    """[(başlangıç, orta, bitiş)] köşe yayları, sırayla; aralarındaki parçalar düz çizgidir."""
    out = []
    n = len(OUTLINE)
    for i, (x, y, r) in enumerate(OUTLINE):
        ax, ay, _ = OUTLINE[i - 1]
        bx, by, _ = OUTLINE[(i + 1) % n]
        u, v = (ax - x, ay - y), (bx - x, by - y)
        lu, lv = math.hypot(*u), math.hypot(*v)
        u, v = (u[0] / lu, u[1] / lu), (v[0] / lv, v[1] / lv)
        half = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))) / 2
        d, away = r / math.tan(half), r / math.sin(half)
        w = (u[0] + v[0], u[1] + v[1])
        lw = math.hypot(*w)
        cx, cy = x + w[0] / lw * away, y + w[1] / lw * away
        out.append(((x + u[0] * d, y + u[1] * d), (cx - w[0] / lw * r, cy - w[1] / lw * r), (x + v[0] * d, y + v[1] * d), (cx, cy), r))
    return out


def outline(n=8):
    """Dış hattın sık noktaları (kasa eksenleri)."""
    pts = []
    for start, middle, end, (cx, cy), r in fillets():
        a, m, b = (math.atan2(p[1] - cy, p[0] - cx) for p in (start, middle, end))
        turn = lambda t, s: (t - s + math.pi) % (2 * math.pi) - math.pi
        span = 2 * turn(m, a)
        pts += [(cx + r * math.cos(a + span * k / n), cy + r * math.sin(a + span * k / n)) for k in range(n + 1)]
    return pts


def field(points, gx, gy):
    """Izgara noktalarının çokgene uzaklığı; içeride eksi. gx, gy: eksenler."""
    pts = np.asarray(points, float)
    px, py = np.asarray(gx)[None, :], np.asarray(gy)[:, None]
    best, inside = np.full((len(gy), len(gx)), 1e9), np.zeros((len(gy), len(gx)), bool)
    for (x0, y0), (x1, y1) in zip(pts, np.roll(pts, -1, axis=0)):
        dx, dy = x1 - x0, y1 - y0
        size = dx * dx + dy * dy
        if size < 1e-12:
            continue
        t = np.clip(((px - x0) * dx + (py - y0) * dy) / size, 0, 1)
        best = np.minimum(best, np.hypot(px - x0 - t * dx, py - y0 - t * dy))
        if y0 != y1:
            inside ^= ((y0 > py) != (y1 > py)) & (px < dx * (py - y0) / dy + x0)
    return np.where(inside, -best, best)


# ---------------------------------------------------------------- kılıflar
class Library:
    """Kılıfları kicad/footprints'ten yükler; avlu ve ped yerlerini kasa eksenlerinde (y yukarı), kılıf başlangıcına göre verir."""

    def __init__(self, design):
        import pcbnew
        self.p, self.design, self.cache = pcbnew, design, {}
        self.bench = pcbnew.CreateEmptyBoard()
        self.bench.SetCopperLayerCount(4)

    def footprint(self, ref, face, rot, board=None):
        p = self.p
        lib, name = self.design[ref]['footprint'].split(':')
        fp = p.FootprintLoad(str(KICAD / 'footprints' / f'{lib}.pretty'), name)
        fp.SetFPID(p.LIB_ID(lib, name))
        fp.SetReference(ref)
        (board or self.bench).Add(fp)
        fp.SetPosition(p.VECTOR2I(0, 0))
        if face == 'B':
            fp.Flip(p.VECTOR2I(0, 0), p.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        return fp

    def shape(self, ref, face, rot):
        """{'rects': [avlu dikdörtgenleri], 'pads': [(bacak, x, y)]}"""
        key = (self.design[ref]['footprint'], face, rot)
        if key not in self.cache:
            p, mm = self.p, self.p.ToMM
            fp = self.footprint(ref, face, rot)
            layer = p.F_CrtYd if face == 'F' else p.B_CrtYd
            lines = []
            for d in fp.GraphicalItems():
                if d.GetLayer() == layer:
                    if d.GetShape() == p.SHAPE_T_RECT:
                        c = [(mm(v.x), -mm(v.y)) for v in d.GetRectCorners()]
                        lines += list(zip(c, c[1:] + c[:1]))
                    else:
                        lines.append(((mm(d.GetStart().x), -mm(d.GetStart().y)), (mm(d.GetEnd().x), -mm(d.GetEnd().y))))
            pads = [(q.GetNumber(), mm(q.GetPosition().x), -mm(q.GetPosition().y)) for q in fp.Pads() if q.IsOnCopperLayer() and q.GetNumber()]
            self.cache[key] = {'rects': [] if rot % 90 else bands(lines), 'pads': pads}
        return self.cache[key]


def bands(lines):
    """Eksene paralel çizgilerden oluşan avluyu yatay şeritlere (dikdörtgenlere) böler."""
    ys = sorted({round(p[1], 3) for line in lines for p in line})
    out = []
    for y0, y1 in zip(ys, ys[1:]):
        y = (y0 + y1) / 2
        xs = sorted(round(a[0], 3) for a, b in lines if abs(a[0] - b[0]) < 1e-3 and min(a[1], b[1]) < y < max(a[1], b[1]))
        assert len(xs) % 2 == 0 and xs, 'avlu kapalı değil'
        for x0, x1 in zip(xs[::2], xs[1::2]):
            if out and abs(out[-1][0] - x0) < 1e-3 and abs(out[-1][2] - x1) < 1e-3 and abs(out[-1][3] - y0) < 1e-3:
                out[-1] = (x0, out[-1][1], x1, y1)
            else:
                out.append((x0, y0, x1, y1))
    return out


# ---------------------------------------------------------------- yerleşim araması
def blocked():
    """Parça konamayan 0,1 mm'lik hücreler (kasa eksenleri)."""
    gx, gy = np.arange(round(CASE[0] * 10)) / 10 + 0.05, np.arange(round(CASE[1] * 10)) / 10 + 0.05
    shut = field(outline(), gx, gy) > -(EDGE_PART + 0.049)
    for poly in (CABLE, J4_YARD):
        shut |= field(poly, gx, gy) < 0.04
    x0, y0, x1, y1 = MODULE
    shut |= (gx[None, :] > x0) & (gx[None, :] < x1) & (gy[:, None] > y0) & (gy[:, None] < y1)
    for _, x, y in HOLES:
        shut |= np.hypot(gx[None, :] - x, gy[:, None] - y) < HOLE_KEEP + 0.04
    return shut


def search_input(design, lib, pinmap):
    """v14_place girdisi ve parça sırası."""
    module = {pad: (13.05 + x, 10.3 + y) for pad, x, y in lib.shape('U1', 'F', 90)['pads']}
    pad_of = {gpio: str(pad) for pad, gpio in schematic.MODULE.items()}
    loose = [n for n in pinmap['sinyaller'] if n not in LOCKED]
    refs = list(design)
    names = sorted({n for d in design.values() for n in d['pins'].values() if n and n not in (GND, V33)})
    index = {n: i for i, n in enumerate(names)}
    shut = blocked()
    out = [f'{shut.shape[1]} {shut.shape[0]} {round(SPREAD * 100)} {SPREAD_W}']
    out += [''.join('1' if v else '0' for v in row) for row in shut]
    out += [str(len(names)), ' '.join(str(WEIGHT.get(n, 1)) for n in names), str(len(refs))]
    cm = lambda v: round(v * 100)
    for ref in refs:
        face, x, y, rot = FIXED.get(ref, ('F', 42.0, 26.0, 0))
        zone = ZONES.get(ref, (0, 0, *CASE))
        turns = [rot] if ref in FIXED else [0, 90, 180, 270]
        out.append(' '.join(map(str, (int(ref in FIXED), round(x * 20) * 5, round(y * 20) * 5, 0, *map(cm, zone), cm(ESCAPE.get(ref, 0)), len(turns)))))
        for r in turns:
            s = lib.shape(ref, face, r)
            rects = s['rects'] if face == 'F' and ref not in ('U1', 'J4') else []
            out.append(' '.join(map(str, [len(rects), *(cm(v) for q in rects for v in q)])))
            pads = [(p, a, b) for p, a, b in s['pads']]
            nets = design[ref]['pins']
            rows = [len(pads)]
            for p, a, b in pads:
                net = nets.get(p)
                rows += [-1 if net not in index or (ref == 'U1' and net in loose) else index[net], cm(a), cm(b)]
            out.append(' '.join(map(str, rows)))
    order = list(module)
    out += [str(len(order))] + [f'{cm(module[p][0])} {cm(module[p][1])}' for p in order]
    out.append(str(len(loose)))
    taken = {pinmap['sinyaller'][n]['gpio'] for n in LOCKED} | set(pinmap['sabit'].values())
    for n in loose:
        item = pinmap['sinyaller'][n]
        ok = [order.index(pad_of[g]) for g in pinmap['kurallar'][item['kural']]['gpio'] if g in pad_of and g not in taken]
        out.append(' '.join(map(str, [index[n], order.index(pad_of[item['gpio']]), len(ok), *ok])))
    rows = []
    for a, b, w, limit in NEAR:
        ref, pin = a.split('.')
        k = [p for p, _, _ in lib.shape(ref, 'F', 0)['pads']].index(pin)
        if b[0] == '@':
            if b[1:] in loose:
                rows.append((refs.index(ref), k, -1, loose.index(b[1:]), w, limit))
            else:
                pad = pad_of[pinmap['sinyaller'][b[1:]]['gpio']]
                rows.append((refs.index(ref), k, refs.index('U1'), [p for p, _, _ in lib.shape('U1', 'F', 90)['pads']].index(pad), w, limit))
        else:
            other, pin = b.split('.')
            face, _, _, rot = FIXED.get(other, ('F', 0, 0, 0))
            rows.append((refs.index(ref), k, refs.index(other), [p for p, _, _ in lib.shape(other, face, rot)['pads']].index(pin), w, limit))
    out += [str(len(rows))] + [' '.join(map(str, r)) for r in rows]
    return '\n'.join(out) + '\n', refs, loose, order


def pieces(mask):
    """Kapalı hücreleri dikdörtgenlere toplar: [(x0, y0, x1, y1)], 0,1 mm."""
    live, out = {}, []
    for j in range(mask.shape[0] + 1):
        runs = set()
        if j < mask.shape[0]:
            edge = np.flatnonzero(np.diff(np.concatenate([[0], mask[j].astype(np.int8), [0]])))
            runs = set(zip(edge[::2].tolist(), edge[1::2].tolist()))
        for run in [r for r in live if r not in runs]:
            out.append((run[0], live.pop(run), run[1], j))
        for run in runs:
            live.setdefault(run, j)
    return out


def legalize(lib, place, reach=2.5, seconds=30, workers=4):
    """Aramanın bıraktığı küçük çakışmaları parçaları en az kaydırarak giderir (CP-SAT). Olmuyorsa None."""
    from ortools.sat.python import cp_model
    m = cp_model.CpModel()
    xs, ys = [], []

    def box(x0, y0, x1, y1):
        xs.append(m.new_fixed_size_interval_var(x0, x1 - x0, ''))
        ys.append(m.new_fixed_size_interval_var(y0, y1 - y0, ''))
    for x0, y0, x1, y1 in pieces(blocked()):
        box(x0 * 10, y0 * 10, x1 * 10, y1 * 10)
    var, cost = {}, []
    for ref, (face, x, y, rot) in place.items():
        if face != 'F' or ref in ('U1', 'J4'):
            continue
        rects = [[round(v * 100) for v in r] for r in lib.shape(ref, face, rot)['rects']]
        X, Y = round(x * 20), round(y * 20)
        if ref in FIXED:
            for r in rects:
                box(5 * X + r[0], 5 * Y + r[1], 5 * X + r[2], 5 * Y + r[3])
            continue
        n = round(reach * 20)
        zone = ZONES.get(ref, (0, 0, *CASE))
        vx = m.new_int_var(max(X - n, math.ceil(zone[0] * 20)), max(X - n, min(X + n, math.floor(zone[2] * 20))), '')
        vy = m.new_int_var(max(Y - n, math.ceil(zone[1] * 20)), max(Y - n, min(Y + n, math.floor(zone[3] * 20))), '')
        for r in rects:
            xs.append(m.new_fixed_size_interval_var(5 * vx + r[0], r[2] - r[0], ''))
            ys.append(m.new_fixed_size_interval_var(5 * vy + r[1], r[3] - r[1], ''))
        for v, at in ((vx, X), (vy, Y)):
            d = m.new_int_var(0, 2 * n, '')
            m.add_abs_equality(d, v - at)
            cost.append(d)
            m.add_hint(v, at)
        var[ref] = vx, vy
    m.add_no_overlap_2d(xs, ys)
    m.minimize(sum(cost))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds, s.parameters.num_workers, s.parameters.random_seed = seconds, workers, 14
    if s.solve(m) not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    return {ref: (f, s.value(var[ref][0]) / 20, s.value(var[ref][1]) / 20, rot) if ref in var else (f, x, y, rot) for ref, (f, x, y, rot) in place.items()}


def tool(name, folder):
    """C++ aracını derler (kaynak değişmediyse yeniden derlemez)."""
    source, out = Path(__file__).with_name(f'v14_{name}.cpp'), Path(folder) / f'v14_{name}'
    if not out.exists() or out.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(['g++', '-O3', '-march=native', '-o', str(out), str(source)], check=True)
    return out


def arrange(design, lib, pinmap, folder, seed, millions):
    """Bir yerleşim: ({ref: (yüz, x, y, dönüş)}, {işaret: gpio}, (çakışma mm², hat mm, uzak mm))."""
    text, refs, loose, order = search_input(design, lib, pinmap)
    src, dst = Path(folder) / f'yer-{seed}.txt', Path(folder) / f'yer-{seed}.out'
    src.write_text(text)
    subprocess.run([str(tool('place', folder)), str(src), str(dst), str(millions), str(seed)], check=True)
    lines = dst.read_text().split('\n')
    score = tuple(map(float, lines[0].split()))
    place = {}
    for ref, line in zip(refs, lines[1:]):
        x, y, k = map(int, line.split())
        place[ref] = FIXED.get(ref) or ('F', x / 100, y / 100, 90 * k)
    pins = {n: schematic.MODULE[int(order[int(v)])] for n, v in zip(loose, lines[1 + len(refs):])}
    return place, pins, score


def with_pins(pinmap, pins):
    new = json.loads(json.dumps(pinmap))
    for name, gpio in pins.items():
        new['sinyaller'][name]['gpio'] = gpio
    return new


def by_ref(pinmap):
    return {p['ref']: p for p in schematic.circuit(pinmap)}


# ---------------------------------------------------------------- KiCad kartı
def page(p, x, y):
    return p.VECTOR2I(p.FromMM(round(OX + x, 4)), p.FromMM(round(OY - y, 4)))


def make_board(design, lib, place, path):
    p = lib.p
    b = p.CreateEmptyBoard()
    b.SetCopperLayerCount(4)
    s, mm = b.GetDesignSettings(), p.FromMM
    s.SetBoardThickness(mm(THICKNESS))
    s.m_TrackMinWidth, s.m_MinClearance, s.m_MinConn = mm(0.127), mm(0.12), mm(0.12)
    s.m_ViasMinSize, s.m_MinThroughDrill, s.m_ViasMinAnnularWidth = mm(0.4), mm(0.3), mm(0.07)
    s.m_CopperEdgeClearance, s.m_HoleClearance, s.m_HoleToHoleMin = mm(0.2), mm(0.2), mm(0.2)
    s.m_SolderMaskMinWidth = mm(0.0)
    s.m_MinResolvedSpokes = 1                           # toprak pedlerinin çoğu düzleme kendi geçişiyle de iner
    b.GetAllNetClasses()['Default'].SetClearance(mm(0.12))
    nets = {}
    for part in design.values():
        for n in part['pins'].values():
            if n and n not in nets:
                nets[n] = p.NETINFO_ITEM(b, n)
                b.Add(nets[n])
    arcs = fillets()
    for i, (start, middle, end, _, _) in enumerate(arcs):
        arc, line = p.PCB_SHAPE(b, p.SHAPE_T_ARC), p.PCB_SHAPE(b, p.SHAPE_T_SEGMENT)
        arc.SetArcGeometry(page(p, *start), page(p, *middle), page(p, *end))
        line.SetStart(page(p, *end))
        line.SetEnd(page(p, *arcs[(i + 1) % len(arcs)][0]))
        for d in (arc, line):
            d.SetLayer(p.Edge_Cuts)
            d.SetWidth(mm(0.05))
            b.Add(d)
    for ref, (face, x, y, rot) in place.items():
        fp = lib.footprint(ref, face, rot, b)
        fp.SetPosition(page(p, x, y))
        fp.SetValue(design[ref]['value'])
        fp.SetPath(p.KIID_PATH(f"/{schematic.uid('sheet-' + design[ref]['sheet'])}/{schematic.uid(ref)}"))
        fp.SetDNP(design[ref]['dnp'])
        for pad in fp.Pads():
            net = design[ref]['pins'].get(pad.GetNumber())
            if net:
                pad.SetNet(nets[net])
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
    for ref, x, y in HOLES:
        fp = p.FOOTPRINT(b)
        fp.SetReference(ref)
        fp.SetFPID(p.LIB_ID(schematic.MINE, 'Vida_M1.6'))
        fp.SetAttributes(p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES | p.FP_BOARD_ONLY)
        pad = p.PAD(fp)
        pad.SetAttribute(p.PAD_ATTRIB_NPTH)
        pad.SetShape(p.PAD_SHAPE_CIRCLE)
        pad.SetSize(p.VECTOR2I(mm(HOLE_D), mm(HOLE_D)))
        pad.SetDrillSize(p.VECTOR2I(mm(HOLE_D), mm(HOLE_D)))
        pad.SetLayerSet(p.PAD.UnplatedHoleMask())
        fp.Add(pad)
        fp.SetPosition(page(p, x, y))
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        b.Add(fp)
        keep = p.ZONE(b)                                # vida başının ve yuvasının değdiği yer: bakır yok
        keep.SetIsRuleArea(True)
        keep.SetDoNotAllowTracks(True)
        keep.SetDoNotAllowVias(True)
        keep.SetDoNotAllowCopperPour(True)
        keep.SetDoNotAllowPads(False)
        keep.SetDoNotAllowFootprints(False)
        layers = p.LSET()
        layers.AddLayer(p.F_Cu)
        layers.AddLayer(p.B_Cu)
        keep.SetLayerSet(layers)
        keep.SetZoneName(f'{ref} vida')
        ring = keep.Outline()
        ring.NewOutline()
        for k in range(32):
            ring.Append(page(p, x + HOLE_KEEP * math.cos(math.pi * k / 16), y + HOLE_KEEP * math.sin(math.pi * k / 16)))
        b.Add(keep)
    b.BuildConnectivity()
    p.SaveBoard(str(path), b)
    return b


def pad_outline(p, pad, layer):
    poly = p.SHAPE_POLY_SET()
    pad.TransformShapeToPolygon(poly, layer, 0, p.FromMM(0.003), p.ERROR_OUTSIDE)
    line = poly.Outline(0)
    return [(p.ToMM(line.CPoint(i).x), p.ToMM(line.CPoint(i).y)) for i in range(line.PointCount())]


def cls(net):
    return 1 if net in POWER else 2 if net in MIDDLE else 3 if net in RF else 0


class Grid:
    """İz ızgarası, KiCad sayfası eksenlerinde. maps[sınıf * katman sayısı + katman] ve son harita (geçiş): 0 boş, n yalnız hat n, -1 kapalı."""

    def __init__(self, lib, b):
        p = self.p = lib.p
        pts = [(OX + x, OY - y) for x, y in outline()]
        self.x0, self.y0 = min(x for x, _ in pts), min(y for _, y in pts)
        self.w, self.h = round((max(x for x, _ in pts) - self.x0) / STEP) + 1, round((max(y for _, y in pts) - self.y0) / STEP) + 1
        self.gx, self.gy = self.x0 + STEP * np.arange(self.w), self.y0 + STEP * np.arange(self.h)
        self.half = [w / 2 for w in WIDTHS]
        self.layers = [b.GetLayerID(n) for n in LAYERS]
        self.names = sorted({str(pad.GetNetname()) for pad in b.GetPads() if pad.GetNetname()})
        self.index = {n: i + 1 for i, n in enumerate(self.names)}
        kinds, count = len(WIDTHS), len(LAYERS)
        self.maps = np.zeros((kinds * count + 1, self.h, self.w), np.int16)
        self.neck = np.zeros((kinds * count, self.h, self.w), np.int16)     # daralmış izin haritası
        self.near = {}                                  # (sınıf, katman, hat): kendi pedlerinin çevresi
        edge = field(pts, self.gx, self.gy)
        thin = [w / 2 for w in NECK]
        for maps, half in ((self.maps, self.half), (self.neck, thin)):
            for k, r in enumerate(half):
                maps[k * count:(k + 1) * count, edge > -(EDGE + r + SAFE)] = -1
        self.maps[-1, edge > -(EDGE + VIA_D / 2 + SAFE)] = -1
        for _, x, y in HOLES:
            away = np.hypot(self.gx[None, :] - OX - x, self.gy[:, None] - OY + y)
            self.maps[-1, away < HOLE_KEEP + VIA_D / 2 + SAFE] = -1
            for maps, half in ((self.maps, self.half), (self.neck, thin)):
                for k, r in enumerate(half):
                    maps[k * count:(k + 1) * count, away < HOLE_KEEP + r + SAFE] = -1
        self.terms = {n: [] for n in self.names}
        for fp in b.GetFootprints():
            for zone in fp.Zones():                     # kılıfın yasak bölgeleri (bobinin altı, anten)
                line = zone.Outline().Outline(0)
                pts = [(p.ToMM(line.CPoint(i).x), p.ToMM(line.CPoint(i).y)) for i in range(line.PointCount())]
                win, away = self.window(pts)
                if away.size:
                    for li, layer in enumerate(self.layers):
                        if zone.IsOnLayer(layer):
                            for maps, half in ((self.maps, self.half), (self.neck, thin)):
                                for k, r in enumerate(half):
                                    maps[k * count + li][win][away < r + SAFE] = -1
                    self.maps[-1][win][away < VIA_D / 2 + SAFE] = -1
        for pad in b.GetPads():
            if pad.GetAttribute() == p.PAD_ATTRIB_NPTH:
                continue
            for li, layer in enumerate(self.layers):
                if pad.IsOnLayer(layer):
                    self.pad(pad, li, layer, count, thin)
        self.wide = self.maps[:-1].copy()               # daraltılmamış harita: izin nerede tam enle çizileceğini söyler
        for (k, li, net), spots in self.near.items():   # kendi pedinin yanında dar izin haritası geçer
            m, thin_map = self.maps[k * count + li], self.neck[k * count + li]
            for win, on in spots:
                area, slim = m[win], thin_map[win]
                on = on & ((slim == 0) | (slim == net))
                area[on] = slim[on]
        if UNDER and any(fp.GetReference() == 'U10' for fp in b.GetFootprints()):       # alıcının altında sinyal ne B.Cu'dan ne In2'den geçer; geçişi de olmaz
            x0, y0, x1, y1 = UNDER
            under = (self.gx[None, :] > OX + x0) & (self.gx[None, :] < OX + x1) & (self.gy[:, None] > OY - y1) & (self.gy[:, None] < OY - y0)
            for li in (LAYERS.index('B.Cu'), LAYERS.index('In2.Cu')):
                for k in range(kinds):
                    for m in (self.maps[k * count + li], self.wide[k * count + li]):
                        m[under & (m == 0)] = self.index[GND]
            self.maps[-1][under & (self.maps[-1] == 0)] = self.index[GND]
        for fp in b.GetFootprints():                    # 1. uç işaretinin altına geçiş deliği gelmesin: boya deliğin üstünde durmaz
            for d in fp.GraphicalItems():
                if d.GetClass() == 'PCB_SHAPE' and d.GetLayer() in (p.F_SilkS, p.B_SilkS) and d.GetShape() in (p.SHAPE_T_CIRCLE, p.SHAPE_T_POLY):
                    poly = p.SHAPE_POLY_SET()
                    d.TransformShapeToPolygon(poly, d.GetLayer(), 0, p.FromMM(0.003), p.ERROR_OUTSIDE)
                    line = poly.Outline(0)
                    win, away = self.window([(p.ToMM(line.CPoint(i).x), p.ToMM(line.CPoint(i).y)) for i in range(line.PointCount())])
                    self.maps[-1][win][away < VIA_HOLE / 2 + SAFE] = -1

    def window(self, pts, margin=1.05):
        xs, ys = [x for x, _ in pts], [y for _, y in pts]
        i0, i1 = max(0, math.floor((min(xs) - margin - self.x0) / STEP)), min(self.w, math.ceil((max(xs) + margin - self.x0) / STEP) + 1)
        j0, j1 = max(0, math.floor((min(ys) - margin - self.y0) / STEP)), min(self.h, math.ceil((max(ys) + margin - self.y0) / STEP) + 1)
        win = (slice(j0, max(j0, j1)), slice(i0, max(i0, i1)))
        return win, field(pts, self.gx[win[1]], self.gy[win[0]])

    def pad(self, pad, li, layer, count, thin):
        key = (pad.GetParentFootprint().GetReference(), pad.GetNumber())
        net = self.index.get(str(pad.GetNetname()), -1)
        win, away = self.window(pad_outline(self.p, pad, layer))

        def block(m, on, value):
            area = m[win]
            area[on] = np.where((area[on] == 0) | (area[on] == value), value, -1)
        for maps, half in ((self.maps, self.half), (self.neck, thin)):
            for k, r in enumerate(half):
                block(maps[k * count + li], away < CLEAR + r + SAFE, net)
        block(self.maps[-1], away < CLEAR + VIA_D / 2 + SAFE, net)
        if net > 0 and (k := cls(self.names[net - 1])):
            self.near.setdefault((k, li, net), []).append((win, away < NECK_R))
        ring = away < VIA_PAD
        if key in EP:
            ring &= away > -(VIA_D / 2 + 0.05)
        self.maps[-1][win][ring] = -1
        if net > 0 and key not in {(ref, last) for ref, _, last, _ in LINKS}:
            inside = away <= -(WIDTHS[0] / 2 - 0.002)
            if not inside.any():
                inside = away <= 0
            j, i = np.nonzero(inside)
            cells = ((j + win[0].start) * self.w + i + win[1].start).tolist()
            many = HEAVY.get(key, 0)
            self.terms[self.names[net - 1]] += [(li, int(many > 0), cells)] * max(1, many)

    def data(self):
        kinds, count = len(WIDTHS), len(LAYERS)
        reach = [*self.half, VIA_D / 2]
        out = [struct.pack(f'<5i{count + 1}f', self.w, self.h, count, len(self.names), kinds, 12.0, *LAYER_COST)]
        out += [struct.pack('<f', (a + c + CLEAR + SAFE) / STEP) for a in reach for c in reach]
        out.append(self.maps.tobytes())
        plane = field([(OX + x, OY - y) for x, y in outline()], self.gx, self.gy) < -(EDGE + THIN / 2)
        plane &= self.maps[LAYERS.index('In2.Cu')] != -1                         # vida delikleri ve antenin altı
        if UNDER:
            for x0, y0, x1, y1 in (tuple(v + s * (INNER + THIN) for v, s in zip(island, (-1, -1, 1, 1))) for island in (UNDER, UNDER_RF)):    # In2'de alıcının altı toprak adasıdır
                plane &= ~((self.gx[None, :] > OX + x0) & (self.gx[None, :] < OX + x1) & (self.gy[:, None] > OY - y1) & (self.gy[:, None] < OY - y0))
        out.append(np.where(plane, self.index[V33], 0).astype(np.int16).tobytes())
        out.append(struct.pack(f'<i{kinds + 1}f', LAYERS.index('In2.Cu'), *((a + INNER + THIN / 2) / STEP for a in reach)))
        for n in self.names:
            first = CRITICAL.index(n) + 1 if n in CRITICAL else 0
            out.append(struct.pack('<4i', cls(n), {GND: 1, V33: 2}.get(n, 0), first, len(self.terms[n])))
            for li, direct, cells in self.terms[n]:
                out.append(struct.pack(f'<{len(cells) + 3}i', li, direct, len(cells), *cells))
        return b''.join(out)


def add_via(p, b, x, y, net):
    v = p.PCB_VIA(b)
    v.SetPosition(p.VECTOR2I(p.FromMM(round(x, 4)), p.FromMM(round(y, 4))))
    v.SetWidth(p.PADSTACK.ALL_LAYERS, p.FromMM(VIA_D))
    v.SetDrill(p.FromMM(VIA_HOLE))
    v.SetNet(net)
    b.Add(v)


def route(lib, b, folder, rounds, seed, name='iz'):
    """Yolları çeker ve karta ekler; (bağlantı, çekilemeyen, {hat: kart boşken bile ulaşılamayan}) döndürür."""
    p, grid = lib.p, Grid(lib, b)
    src, dst = Path(folder) / f'{name}.bin', Path(folder) / f'{name}.txt'
    src.write_bytes(grid.data())
    own = math.ceil((VIA_HOLE + HOLE_GAP) / STEP - 1e-9)
    subprocess.run([str(tool('route', folder)), str(src), str(dst), str(rounds), str(seed)], check=True, env={**os.environ, 'OWN': str(own)}, stderr=subprocess.DEVNULL)
    src.unlink()
    parts = {fp.GetReference(): fp for fp in b.GetFootprints()}
    for ref, first, last, width in LINKS:
        a, c = (parts[ref].FindPadByNumber(n) for n in (first, last))
        t = p.PCB_TRACK(b)
        t.SetStart(a.GetPosition())
        t.SetEnd(c.GetPosition())
        t.SetWidth(p.FromMM(width))
        t.SetLayer(b.GetLayerID('B.Cu' if parts[ref].IsFlipped() else 'F.Cu'))
        t.SetNet(a.GetNet())
        b.Add(t)
    at = lambda i, j: p.VECTOR2I(p.FromMM(round(grid.x0 + i * STEP, 4)), p.FromMM(round(grid.y0 + j * STEP, 4)))
    net, kind, result, shut, drawn, count = None, 0, (0, 0), {}, set(), len(LAYERS)
    for line in dst.read_text().splitlines():
        word, *rest = line.split()
        if word == 'hat':
            title = grid.names[int(rest[0]) - 1]
            net, kind, own_id = b.FindNet(title), cls(title), int(rest[0])
        elif word == 'yol':
            pts, start = [tuple(map(int, s.split(','))) for s in rest], 0
            slim = [grid.wide[kind * count + l][j, i] not in (0, own_id) for l, i, j in pts]     # burada iz daralır
            for k in range(1, len(pts)):                # doğrultu ya da en değişince parçayı kapat
                if k + 1 == len(pts) or slim[k] != slim[start] or slim[k + 1] != slim[k] or tuple(v - u for u, v in zip(pts[k - 1], pts[k])) != tuple(v - u for u, v in zip(pts[k], pts[k + 1])):
                    piece = (net.GetNetname(), *sorted((pts[start], pts[k])))
                    if pts[start][0] == pts[k][0] and pts[start] != pts[k] and piece not in drawn:
                        drawn.add(piece)
                        t = p.PCB_TRACK(b)
                        t.SetStart(at(*pts[start][1:]))
                        t.SetEnd(at(*pts[k][1:]))
                        t.SetWidth(p.FromMM((NECK if slim[start] or slim[k] else WIDTHS)[kind]))
                        t.SetLayer(grid.layers[pts[k][0]])
                        t.SetNet(net)
                        b.Add(t)
                    start = k
        elif word == 'gecis':
            i, j = map(int, rest[0].split(','))
            add_via(p, b, grid.x0 + i * STEP, grid.y0 + j * STEP, net)
        elif word == 'kapali':
            shut[grid.names[int(rest[0]) - 1]] = int(rest[1])
        elif word == 'toplam':
            result = tuple(map(int, rest))
    return (*result, shut), grid


def stitch(lib, b, grid, pitch=2.4):
    """Dış yüzlerdeki toprak dolgusunu iç düzleme bağlayan ek geçişler; boş yerlere, `pitch` aralıklı."""
    p, gnd = lib.p, b.FindNet(GND)
    free = (grid.maps[-1] == 0) | (grid.maps[-1] == grid.index[GND])
    for t in b.GetTracks():
        a = (p.ToMM(t.GetStart().x), p.ToMM(t.GetStart().y))
        if t.Type() == p.PCB_VIA_T:
            r = max(VIA_D / 2 + VIA_D / 2 + CLEAR, VIA_HOLE + HOLE_GAP) + SAFE
            c = a
        else:
            if t.GetNetname() == GND:
                continue
            r, c = p.ToMM(t.GetWidth()) / 2 + CLEAR + VIA_D / 2 + SAFE, (p.ToMM(t.GetEnd().x), p.ToMM(t.GetEnd().y))
        i0, i1 = (max(0, int((f(a[0], c[0]) + s * (r + 0.1) - grid.x0) / STEP)) for f, s in ((min, -1), (max, 1)))
        j0, j1 = (max(0, int((f(a[1], c[1]) + s * (r + 0.1) - grid.y0) / STEP)) for f, s in ((min, -1), (max, 1)))
        gx, gy = grid.gx[i0:i1 + 1][None, :], grid.gy[j0:j1 + 1][:, None]
        dx, dy = c[0] - a[0], c[1] - a[1]
        size = dx * dx + dy * dy
        k = np.clip(((gx - a[0]) * dx + (gy - a[1]) * dy) / size, 0, 1) if size else 0.0
        free[j0:j1 + 1, i0:i1 + 1] &= np.hypot(gx - a[0] - k * dx, gy - a[1] - k * dy) >= r
    count, n = 0, round(pitch / STEP)
    own = math.ceil((VIA_HOLE + HOLE_GAP + 0.3) / STEP)
    for j0 in range(0, grid.h, n):
        for i0 in range(0, grid.w, n):
            j, i = np.nonzero(free[j0:j0 + n, i0:i0 + n])
            if len(j):
                k = np.argmin(np.hypot(j - n / 2, i - n / 2))
                j, i = j0 + j[k], i0 + i[k]
                add_via(p, b, float(grid.x0 + i * STEP), float(grid.y0 + j * STEP), gnd)
                free[max(0, j - own):j + own + 1, max(0, i - own):i + own + 1] = False
                count += 1
    return count


def planes(lib, b, path):
    """In1 toprak, In2 3,3 V, dış yüzlerde toprak dolgusu. KiCad doldurur; kaydedilip yeniden açılan kart ister."""
    p, mm = lib.p, lib.p.FromMM
    rows = [('In1.Cu', GND, None), ('In2.Cu', V33, None), ('F.Cu', GND, None), ('B.Cu', GND, None)] + ([('In2.Cu', GND, UNDER), ('In2.Cu', GND, UNDER_RF)] if UNDER else [])
    for layer, net, box in rows:
        z = p.ZONE(b)
        z.SetLayer(b.GetLayerID(layer))
        z.SetNet(b.FindNet(net))
        z.SetZoneName(f'{layer} {net}')
        z.SetLocalClearance(mm(INNER))
        z.SetMinThickness(mm(THIN))
        z.SetPadConnection(p.ZONE_CONNECTION_THERMAL if not layer.startswith('In') else p.ZONE_CONNECTION_FULL)
        z.SetThermalReliefGap(mm(0.2))
        z.SetThermalReliefSpokeWidth(mm(0.2))
        ring = z.Outline()
        ring.NewOutline()
        for x, y in outline() if box is None else [(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])]:
            ring.Append(page(p, x, y))
        if box is None:
            ring.Inflate(-mm(EDGE), p.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.01))
        else:
            z.SetAssignedPriority(1)
            z.SetZoneName('alıcının altı' if box is UNDER else 'anten ucunun altı')
        b.Add(z)
    p.SaveBoard(str(path), b)
    b = p.LoadBoard(str(path))
    p.ZONE_FILLER(b).Fill(b.Zones())
    p.SaveBoard(str(path), b)
    return b


TEXT, LINE = 1.0, 0.15                                  # yazının boyu ve çizgisi: üreticinin basabildiği en küçük
NAMES = {  # parça: ped sırasına göre yazılar; ilk yazılan yeri kapar: teli ters bağlanınca bozulan önce
    'J9': ('V', '−', 'DA', 'CL'),
    'J1': ('−', '+5V', '−'), 'J2': ('+', 'T', '−'), 'J3': ('+', '−'), 'J5': ('+', '−'), 'J7': ('3V3', 'GND', 'D−', 'D+', 'EN', 'BT', 'TX', 'RX'),
}
TITLES = {'J1': 'SARJ', 'J2': 'PIL', 'J3': 'HOP', 'J5': 'ISIK', 'J6': 'MOTOR', 'J4': 'KAMERA 1', 'SW1': 'OKU', 'SW2': 'DUR', 'MK1': 'MIK', 'J8': 'ANT', 'J9': 'NABIZ', 'U10': 'GPS'}
SIGN = ('REHBER v14', 'B', 22.0, 13.0)                  # kartın adı ve yeri


def labels(lib, b, place):
    """Tel yerlerine, tuşlara ve kamera ucuna yazı: pedi, deliği, parçayı ve başka yazıyı örtmeyen en yakın boş yere. Yer bulamadıklarını döndürür."""
    p, mm, lost = lib.p, lib.p.FromMM, []
    step = 0.1
    pts = [(OX + x, OY - y) for x, y in outline()]
    x0, y0 = min(x for x, _ in pts) - 1, min(y for _, y in pts) - 1
    w, h = round((max(x for x, _ in pts) + 1 - x0) / step), round((max(y for _, y in pts) + 1 - y0) / step)
    gx, gy = x0 + step * (np.arange(w) + 0.5), y0 + step * (np.arange(h) + 0.5)
    shut = {}
    for side, copper, silk in (('F', p.F_Cu, p.F_SilkS), ('B', p.B_Cu, p.B_SilkS)):
        m = field(pts, gx, gy) > -0.35
        for _, x, y in HOLES:
            m |= np.hypot(gx[None, :] - OX - x, gy[:, None] - OY + y) < HOLE_D / 2 + 0.3
        for fp in b.GetFootprints():
            for box, away in [(q.GetBoundingBox(), 0.2) for q in fp.Pads() if q.IsOnLayer(copper)] + [(d.GetBoundingBox(), 0.1) for d in fp.GraphicalItems() if d.GetLayer() == silk]:
                i0, i1 = (round((p.ToMM(v) + s * away - x0) / step) for v, s in ((box.GetLeft(), -1), (box.GetRight(), 1)))
                j0, j1 = (round((p.ToMM(v) + s * away - y0) / step) for v, s in ((box.GetTop(), -1), (box.GetBottom(), 1)))
                m[max(0, j0):j1, max(0, i0):i1] = True
        for ref, (face, x, y, rot) in place.items():    # takılınca parçanın altında kalan yer
            if face == side and lib.design[ref]['lcsc']:
                for a0, b0, a1, b1 in [MODULE] if ref == 'U1' else [(x + r[0], y + r[1], x + r[2], y + r[3]) for r in lib.shape(ref, face, rot)['rects']]:
                    i0, i1, j0, j1 = (round(v / step) for v in (OX + a0 - x0, OX + a1 - x0, OY - b1 - y0, OY - b0 - y0))
                    m[max(0, j0):j1, max(0, i0):i1] = True
        if side == 'F':
            m |= field([(OX + x, OY - y) for x, y in J4_YARD], gx, gy) < 0
        shut[side] = m

    def write(text, side, x, y, reach, tag):
        """Yazının ortasını (x, y) çevresinde en yakın boş yere koyar."""
        t = p.PCB_TEXT(b)
        t.SetText(text)
        t.SetLayer(p.F_SilkS if side == 'F' else p.B_SilkS)
        t.SetTextSize(p.VECTOR2I(mm(TEXT), mm(TEXT)))
        t.SetTextThickness(mm(LINE))
        t.SetMirrored(side == 'B')
        best = None
        for turn in (0, 90):
            t.SetTextAngleDegrees(turn)
            t.SetPosition(p.VECTOR2I(mm(x), mm(y)))
            c = t.GetBoundingBox()
            tw, th = p.ToMM(c.GetWidth()) - 0.1, p.ToMM(c.GetHeight()) - 0.1
            dx, dy = p.ToMM(c.GetCenter().x) - x, p.ToMM(c.GetCenter().y) - y       # yazının kutusu dayanak noktasında ortalı olmayabilir
            nx, ny = math.ceil(tw / step / 2), math.ceil(th / step / 2)
            total = np.pad(np.cumsum(np.cumsum(shut[side], 0), 1), ((1, 0), (1, 0)))
            j, i = np.mgrid[ny:h - ny, nx:w - nx]
            full = total[j + ny, i + nx] - total[j - ny, i + nx] - total[j + ny, i - nx] + total[j - ny, i - nx]
            away = np.hypot(x0 + i * step - x, y0 + j * step - y) + (0.4 if turn else 0)
            away[full > 0] = 1e9
            k = np.unravel_index(np.argmin(away), away.shape)
            if away[k] < min(reach, best[0] if best else 1e9):
                best = away[k], turn, x0 + i[k] * step, y0 + j[k] * step, dx, dy, nx, ny
        if best is None:
            lost.append(tag)
            return
        _, turn, cx, cy, dx, dy, nx, ny = best
        t.SetTextAngleDegrees(turn)
        t.SetPosition(p.VECTOR2I(mm(round(float(cx - dx), 3)), mm(round(float(cy - dy), 3))))
        b.Add(t)
        i, j = round((cx - x0) / step), round((cy - y0) / step)
        shut[side][max(0, j - ny - 1):j + ny + 1, max(0, i - nx - 1):i + nx + 1] = True

    parts = {fp.GetReference(): fp for fp in b.GetFootprints()}
    for ref, names in NAMES.items():
        if ref in parts:
            for pad, text in zip(sorted(parts[ref].Pads(), key=lambda v: int(v.GetNumber())), names):
                write(text, 'B' if parts[ref].IsFlipped() else 'F', p.ToMM(pad.GetPosition().x), p.ToMM(pad.GetPosition().y), 3.0, f'{ref}.{pad.GetNumber()} {text}')
    for ref, text in TITLES.items():
        if ref in parts:
            fp = parts[ref]
            at = fp.GetPosition() if ref != 'J4' else next(q for q in fp.Pads() if q.GetNumber() == '1').GetPosition()
            write(text, 'B' if fp.IsFlipped() else 'F', p.ToMM(at.x), p.ToMM(at.y), 7.0, f'{ref} {text}')
    if SIGN:
        write(SIGN[0], SIGN[1], OX + SIGN[2], OY - SIGN[3], 12.0, 'ad')
    return lost


def drc(path, parity=False):
    """KiCad'in kendi denetimi: {'say': {'önem:tür': sayı}, 'cekilmemis': n, 'ham': json}."""
    out = Path(path).with_suffix('.drc.json')
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--severity-all', *(['--schematic-parity'] if parity else []), '-o', str(out), str(path)], check=True, capture_output=True)
    raw = json.loads(out.read_text(encoding='utf-8'))
    count = {}
    for v in raw['violations'] + raw.get('schematic_parity', []):
        key = f"{v['severity']}:{v['type']}"
        count[key] = count.get(key, 0) + 1
    return {'say': dict(sorted(count.items())), 'cekilmemis': len(raw['unconnected_items']), 'ham': raw}


def save(place, pins, path, **extra):
    rows = ',\n'.join('  ' + json.dumps({'ref': r, 'yuz': f, 'x': x, 'y': y, 'donus': rot}) for r, (f, x, y, rot) in place.items())
    head = json.dumps({**extra, 'bacaklar': pins}, ensure_ascii=False, indent=1)[1:-1].strip()
    Path(path).write_text('{\n ' + head + ',\n "parcalar": [\n' + rows + '\n ]\n}\n', encoding='utf-8')


def load(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    return {r['ref']: (r['yuz'], r['x'], r['y'], r['donus']) for r in data['parcalar']}, data['bacaklar']


def one(folder, seed, millions, rounds):
    """Tek deneme (ayrı süreçte): yerleştir, çek, doldur, denetle; tohum-<n>.* dosyalarını yazar."""
    pinmap = json.loads(schematic.PINMAP.read_text(encoding='utf-8'))
    lib = Library(by_ref(pinmap))
    place, pins, score = arrange(lib.design, lib, pinmap, folder, seed, millions)
    if score[0] > 0:
        place = legalize(lib, place) or place
    finish(folder, seed, lib, pinmap, place, pins, rounds, seed, score)


def again(source, folder, seed, rounds):
    """Bulunmuş bir yerleşimin yollarını başka tohumla yeniden çeker."""
    pinmap, info = json.loads(schematic.PINMAP.read_text(encoding='utf-8')), json.loads(Path(source).read_text(encoding='utf-8'))
    place, pins = load(source)
    finish(folder, f"{info['tohum']}-{seed}", Library(by_ref(pinmap)), pinmap, place, pins, rounds, seed, (info['cakisma_mm2'], info['hat_mm'], info['uzak']))


def finish(folder, name, lib, pinmap, place, pins, rounds, seed, score):
    """Yerleşimi karta çevirir: yollar, dikiş, yazı, dolgu, denetim."""
    design = lib.design = by_ref(with_pins(pinmap, pins))
    path = Path(folder) / f'tohum-{name}.kicad_pcb'
    save(place, pins, path.with_suffix('.json'), tohum=str(name), cakisma_mm2=score[0], hat_mm=score[1], uzak=score[2])
    b = make_board(design, lib, place, path)
    wired, grid = route(lib, b, folder, rounds, seed, f'iz-{name}')
    length = sum(lib.p.ToMM(t.GetLength()) for t in b.GetTracks() if t.Type() != lib.p.PCB_VIA_T)
    vias = sum(t.Type() == lib.p.PCB_VIA_T for t in b.GetTracks())
    more = stitch(lib, b, grid)
    lost = labels(lib, b, place)
    planes(lib, b, path)
    found = drc(path)
    print(json.dumps({'tohum': name, 'cakisma': score[0], 'hat': score[1], 'uzak': score[2], 'baglanti': wired[0], 'cekilemeyen': wired[1], 'kapali': wired[2], 'iz_mm': round(length), 'gecis': vias, 'dikis': more, 'yazisiz': lost,
                      'cekilmemis': found['cekilmemis'], 'drc': found['say']}, ensure_ascii=False))


def renew(path):
    """Kayıtlı kartın kılıflarını kitaplıktaki hâliyle değiştirir ve TOUCH parçalarını ekler; yollar ve yerler aynı kalır."""
    pinmap = json.loads(schematic.PINMAP.read_text(encoding='utf-8'))
    place, pins = load(PLACEMENT)
    lib = Library(by_ref(with_pins(pinmap, pins)))
    p = lib.p
    b = p.LoadBoard(str(BOARD))
    for net, layer, start, end, width in TOUCH:
        t = p.PCB_TRACK(b)
        t.SetStart(page(p, *start))
        t.SetEnd(page(p, *end))
        t.SetWidth(p.FromMM(width))
        t.SetLayer(b.GetLayerID(layer))
        t.SetNet(b.FindNet(net))
        if not any(o.GetStart() == t.GetStart() and o.GetEnd() == t.GetEnd() and o.GetLayer() == t.GetLayer() for o in b.GetTracks()):
            b.Add(t)
    for old in list(b.GetFootprints()):
        ref = old.GetReference()
        if ref not in place:                            # vida delikleri
            continue
        face, x, y, rot = place[ref]
        new = lib.footprint(ref, face, rot, b)
        new.SetPosition(page(p, x, y))
        assert new.GetPosition() == old.GetPosition(), ref
        new.SetValue(old.GetValue())
        new.SetPath(old.GetPath())
        new.SetDNP(old.IsDNP())
        nets = {q.GetNumber(): q.GetNet() for q in old.Pads()}
        for pad in new.Pads():
            if pad.GetNumber() and nets[pad.GetNumber()].GetNetname():
                pad.SetNet(nets[pad.GetNumber()])
        for text, was in ((new.Reference(), old.Reference()), (new.Value(), old.Value())):
            text.SetVisible(was.IsVisible())
        b.Delete(old)
    shutil.copyfile(BOARD.with_suffix('.kicad_pro'), path.with_suffix('.kicad_pro'))
    shutil.copyfile(PLACEMENT, path.with_suffix('.json'))
    p.SaveBoard(str(path), b, True)
    b = p.LoadBoard(str(path))
    p.ZONE_FILLER(b).Fill(b.Zones())
    p.SaveBoard(str(path), b, True)
    found = drc(path)
    print(json.dumps({'cekilmemis': found['cekilmemis'], 'bulgular': found['say']}, ensure_ascii=False))
    return int(bool(found['cekilmemis'] or any(k.startswith('error') for k in found['say'])))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def record(path):
    """Seçilen denemeyi projeye yazar: önce bacaklar ve şema, sonra yerleşim ve kart; sonra kartı şemayla birlikte denetler."""
    info = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
    place, pins = load(path.with_suffix('.json'))
    pinmap = with_pins(json.loads(schematic.PINMAP.read_text(encoding='utf-8')), pins)
    schematic.PINMAP.write_text(json.dumps(pinmap, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    if schematic.main(['--erc']):
        raise SystemExit('Şema denetimi temiz değil; kart yazılmadı.')
    save(place, pins, PLACEMENT, **{k: v for k, v in info.items() if k not in ('bacaklar', 'parcalar')})
    return publish(path, schematic.BOARDS['ana'], BOARD, RESULT)


def publish(path, board, target, result):
    """Kartı projeye koyar, boş bacaklara şemadaki adlarını verir, şemayla birlikte denetler, sonucu yazar."""
    import pcbnew as p
    rules = Path(path).with_suffix('.kicad_pro')
    if not rules.exists():                              # kurallar yanında durmazsa KiCad bakırı kendi varsayılanıyla doldurur
        shutil.copyfile(target.with_suffix('.kicad_pro'), rules)
    b, names = p.LoadBoard(str(path)), schematic.netlist(board)
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            name = names.get((fp.GetReference(), pad.GetNumber()), '')
            if name.startswith('unconnected-') and not pad.GetNetname():
                name = name.replace('/', '{slash}')            # KiCad kartta böyle yazar
                net = b.FindNet(name)
                if net is None:
                    net = p.NETINFO_ITEM(b, name)
                    b.Add(net)
                pad.SetNet(net)
    p.ZONE_FILLER(b).Fill(b.Zones())
    b.SetFileName(str(target))
    p.SaveBoard(str(target), b, True)                   # proje dosyasına dokunma: onu şema betiği yazar
    target.with_suffix('.kicad_prl').unlink(missing_ok=True)
    found = drc(target, parity=True)
    target.with_suffix('.drc.json').unlink()
    result.write_text(json.dumps({'durum': 'KiCad denetimi; kart üretilmedi, hiçbir şey ölçülmedi.', 'kicad': found['ham']['kicad_version'], 'kart_sha256': digest(target), 'cekilmemis': found['cekilmemis'], 'bulgular': found['say'],
                                  'uyarilar': sorted({f"{v['type']}: {' / '.join(i['description'] for i in v['items'])}" for v in found['ham']['violations'] + found['ham'].get('schematic_parity', [])})},
                                 ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({'cekilmemis': found['cekilmemis'], 'bulgular': found['say']}, ensure_ascii=False))
    return int(bool(found['cekilmemis'] or any(k.startswith('error') for k in found['say'])))


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--search', type=int, default=0, metavar='N', help='N ayrı tohumla yerleşim arar ve çeker')
    a.add_argument('--first', type=int, default=1, help='ilk tohum')
    a.add_argument('--millions', type=float, default=20, help='yerleşim araması: milyon hamle')
    a.add_argument('--rounds', type=int, default=120)
    a.add_argument('--out', type=Path)
    a.add_argument('--one', type=int, help='(iç kullanım) tek tohum')
    a.add_argument('--again', type=Path, nargs='+', metavar='JSON', help='bu yerleşimlerin her birini N ayrı tohumla yeniden çeker')
    a.add_argument('--record', type=Path, metavar='KART')
    a.add_argument('--renew', type=Path, metavar='KART', help='kayıtlı kartı güncel kılıflarla ve elle eklenen parçayla buraya yazar; sonra --record')
    args = a.parse_args()
    if args.renew:
        return renew(args.renew)
    if args.record:
        return record(args.record)
    if args.one is not None and args.again:
        return again(args.again[0], args.out, args.one, args.rounds)
    if args.one is not None:
        return one(args.out, args.one, args.millions, args.rounds)
    if args.search:
        args.out.mkdir(parents=True, exist_ok=True)
        for name in ('place', 'route'):
            tool(name, args.out)

        def run(job):
            seed, more = job
            r = subprocess.run([sys.executable, __file__, *more, '--one', str(seed), '--out', str(args.out), '--millions', str(args.millions), '--rounds', str(args.rounds)], capture_output=True, text=True)
            print(r.stdout.strip().splitlines()[-1] if r.returncode == 0 else f'{seed}: HATA {r.stderr[-600:]}', flush=True)
        with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 3)) as pool:
            list(pool.map(run, [(seed, more) for more in ([['--again', str(f)] for f in args.again] if args.again else [[]]) for seed in range(args.first, args.first + args.search)]))


if __name__ == '__main__':
    sys.exit(main())
