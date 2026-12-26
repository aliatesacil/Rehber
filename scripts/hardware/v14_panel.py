#!/usr/bin/env python3
"""v14 kartlarını tek üretim panelinde toplar: 5 mm ray, freze yuvası, ısırıklı köprü, nişan ve takım deliği.

  v14_panel.py --out klasör     panel, gerber, delik, konum ve parça dosyaları; yalnız yerelde, hiçbir yere yüklenmez
Ölçüler üreticinin dizgi panelinden istedikleridir (hardware/v14-anakart/arastirma/uretim/OZET.md). KiCad ortamı v14_board.py'ninkidir.
Köprünün delikleri kartın dışında kalır; koparınca kalan çapak eğeyle alınır. Kart üretilmedi.
"""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import v14_bom as bom
import v14_schematic as schematic

RAIL, SLOT, LEAST = 5.0, 2.0, 70.0                      # ray eni, freze yuvası, panelin en kısa kenarı
TAB, BITES, BITE, PITCH = 5.0, 6, 0.5, 0.8              # köprü eni (JLCPCB: ısırıklı köprü ≥5 mm); köprüdeki deliklerin sayısı, çapı ve aralığı
FIDUCIAL, TOOLING = 3.85, 2.0                           # nişanın kenara uzaklığı; takım deliğinin çapı
# Kartlar: (ad, panelde sol alt köşe, yandan taşan parçaların payı (sol, 0, sağ, 0)); payın altı da boşaltılır
PLACES = [('ana', (0.0, 0.0), (6.6, 0.0, 0.0, 0.0)), ('nabiz', (7.5, 26.0), (0.0, 0.0, 0.0, 0.0))]    # nabız kartı ana kartın pil köşesinde
TABS = {'ana': [(16.0, 'alt'), (34.5, 'üst'), (55.0, 'sağ', 28.0), (12.0, 'üst')], 'nabiz': [(5.2, 'alt'), (5.2, 'üst')]}
TITLE = 'REHBER v14'
# Üretim dokunuşları: kart dosyasında yoktur, yalnız paneldeki kopyaya eklenir (kart eksenleri, mm)
INK = 0.15                                              # yazı katmanının en ince çizgisi (JLCPCB sınırı); kılıfların 0,12 mm çizgileri panelde buna çıkar
CAPS, CAP, SLIVER = {'U1': '41', 'U2': '17', 'U7': '17'}, 0.5, 0.1     # ısı pedindeki açık geçişlerin üstüne Ø0,5 mm maske kapağı; 0,1 mm'den ince açıklık bırakılmaz
MASK = {'U3': 0.04}                                     # kılıfın 0,05'lik maske payı komşu bakıra 0,089 mm bırakıyordu (sınır 0,09); fabrika 1:1'e kadar kabul ediyor
FRAMES = {"J9'un eksi pedi": [((43.30, 25.75), (43.30, 28.35)), ((43.30, 28.35), (45.36, 28.35)), ((45.36, 28.35), (45.36, 25.75))],      # alt yüzdeki çerçeveler
          'pil uçları (J2)': [((41.08, 28.90), (41.08, 31.50)), ((41.08, 31.50), (48.12, 31.50)), ((48.12, 31.50), (48.12, 28.90))]}
# Kart dosyasında PIL ve T motor uçlarının, MOTOR pilin artı ucunun yanında duruyor: okuyan pili motora lehimleyebilir. T'nin sığacağı yer yok.
LABELS = {'PIL': (37.85, 30.0), 'MOTOR': (50.0, 32.35), 'T': None}


def contour(p, board):
    """Kartın dış hattı (sayfa eksenlerinde, mm)."""
    poly = p.SHAPE_POLY_SET()
    if not board.GetBoardPolygonOutlines(poly):
        raise SystemExit(f'{board.GetFileName()}: dış hat kapalı değil')
    line = poly.Outline(0)
    return Polygon([(p.ToMM(line.CPoint(i).x), p.ToMM(line.CPoint(i).y)) for i in range(line.PointCount())])


def windows(pad, vias):
    """Isı pedinin maske açıklığı: geçişlerin üstü kapalı, dar kıymıklar da."""
    left = pad.difference(unary_union([Point(v).buffer(CAP / 2, 16) for v in vias])).buffer(-SLIVER / 2, join_style='mitre').buffer(SLIVER / 2, join_style='mitre')
    return list(getattr(left, 'geoms', [left]))


def finish(p, board):
    """Bellekteki karta üretim dokunuşlarını ekler: maske kapakları, U3'ün maske payı, alt yüzün çerçeveleri ve yazılarının yeri, ince yazı çizgilerinin kalınlığı."""
    at = lambda v: (p.ToMM(v.x), p.ToMM(v.y))
    holes = [at(t.GetPosition()) for t in board.GetTracks() if isinstance(t, p.PCB_VIA)]
    for fp in board.GetFootprints():
        for d in fp.GraphicalItems():
            if isinstance(d, p.PCB_SHAPE) and d.GetLayer() in (p.F_SilkS, p.B_SilkS) and 0 < d.GetWidth() < p.FromMM(INK):
                d.SetWidth(p.FromMM(INK))
        for pad in fp.Pads():
            if fp.GetReference() in MASK:
                pad.SetLocalSolderMaskMargin(p.FromMM(MASK[fp.GetReference()]))
            if pad.GetNumber() != CAPS.get(fp.GetReference()) or not pad.IsOnLayer(p.F_Mask):
                continue
            grow, b = p.ToMM(pad.GetSolderMaskExpansion(p.F_Mask)), pad.GetBoundingBox()
            shape = box(p.ToMM(b.GetLeft()), p.ToMM(b.GetTop()), p.ToMM(b.GetRight()), p.ToMM(b.GetBottom())).buffer(grow, join_style='mitre')
            layers = pad.GetLayerSet()
            layers.RemoveLayer(p.F_Mask)
            pad.SetLayerSet(layers)
            for piece in windows(shape, [h for h in holes if shape.contains(Point(h))]):
                poly = p.SHAPE_POLY_SET()
                poly.NewOutline()
                for inner, ring in enumerate((piece.exterior, *piece.interiors), -1):       # -1: dış kenar
                    if inner >= 0:
                        poly.NewHole()
                    for x, y in list(ring.coords)[:-1]:
                        poly.Append(p.FromMM(x), p.FromMM(y), -1, inner)
                poly.Fracture()                         # kart dosyası delikli çokgen tutmaz
                s = p.PCB_SHAPE(board, p.SHAPE_T_POLY)
                s.SetPolyShape(poly)
                s.SetLayer(p.F_Mask)
                s.SetWidth(0)
                s.SetFilled(True)
                board.Add(s)
    if not board.FindFootprintByReference('J9'):
        return
    page = lambda v: p.VECTOR2I(p.FromMM(schematic_x('ana') + v[0]), p.FromMM(schematic_y('ana') - v[1]))
    for text in [d for d in board.GetDrawings() if d.GetLayer() == p.B_SilkS and isinstance(d, p.PCB_TEXT) and d.GetText() in LABELS]:
        if LABELS[text.GetText()]:
            text.SetPosition(page(LABELS[text.GetText()]))
        else:
            board.Delete(text)
    for a, b in [line for frame in FRAMES.values() for line in frame]:
        s = p.PCB_SHAPE(board, p.SHAPE_T_SEGMENT)
        s.SetStart(page(a))
        s.SetEnd(page(b))
        s.SetLayer(p.B_SilkS)
        s.SetWidth(p.FromMM(INK))
        board.Add(s)


def place(p, out, board, name, dx, dy):
    """Kartın bütün öğelerini panele kopyalar; hat adlarının başına kartın adı gelir."""
    nets = {}
    for title, net in board.GetNetInfo().NetsByName().items():
        if str(title):
            nets[str(title)] = p.NETINFO_ITEM(out, f'{name}/{title}')
            out.Add(nets[str(title)])
    move = p.VECTOR2I(p.FromMM(dx), p.FromMM(dy))
    for item in [*board.GetFootprints(), *board.GetTracks(), *board.Zones(), *board.GetDrawings()]:
        if item.GetLayer() == p.Edge_Cuts:
            continue
        new = item.Duplicate().Cast()
        new.Move(move)
        if isinstance(new, p.FOOTPRINT):
            for zone in list(new.Zones()):              # kılıfın yasak bölgeleri kartta denetlendi; panelin çerçevesine taşanı boşuna uyarır
                new.Remove(zone)
            new.SetReference(f'{name}-{item.GetReference()}' if name != 'ana' else item.GetReference())
            for pad in new.Pads():
                if pad.GetNetname():
                    pad.SetNet(nets[str(pad.GetNetname())])
        elif isinstance(new, p.BOARD_CONNECTED_ITEM) and str(item.GetNetname()):
            new.SetNet(nets[str(item.GetNetname())])
        out.Add(new)


def bridges(shape, tabs):
    """Köprüler [(çokgen, delik merkezleri)]: kartın kenarından dışarı SLOT + 0,4 mm."""
    x0, y0, x1, y1 = shape.bounds
    out = []
    for at in tabs:
        side = at[1]
        far = 200.0
        ray = {'alt': LineString([(at[0], y1 + far), (at[0], y0 - far)]), 'üst': LineString([(at[0], y0 - far), (at[0], y1 + far)]),
               'sağ': LineString([(x1 + far, at[-1] if len(at) > 2 else 0), (x0 - far, at[-1] if len(at) > 2 else 0)]), 'sol': LineString([(x0 - far, at[-1] if len(at) > 2 else 0), (x1 + far, at[-1] if len(at) > 2 else 0)])}[side]
        hit = shape.exterior.intersection(ray)
        spots = [hit] if hit.geom_type == 'Point' else list(getattr(hit, 'geoms', []))
        first = min(spots, key=lambda q: math.dist((q.x, q.y), ray.coords[0]))
        nx, ny = {'alt': (0, 1), 'üst': (0, -1), 'sağ': (1, 0), 'sol': (-1, 0)}[side]
        tx, ty = -ny, nx
        h, reach = TAB / 2, SLOT + 0.4
        out.append((Polygon([(first.x + a * tx * h - b * nx * 0.2 + c * nx * reach, first.y + a * ty * h - b * ny * 0.2 + c * ny * reach) for a, b, c in ((-1, 1, 0), (1, 1, 0), (1, 0, 1), (-1, 0, 1))]),
                    [(first.x + k * PITCH * tx + nx * (BITE / 2 + 0.05), first.y + k * PITCH * ty + ny * (BITE / 2 + 0.05)) for k in (i - (BITES - 1) / 2 for i in range(BITES))]))
    return out


def hole(p, out, x, y, size, ref):
    fp = p.FOOTPRINT(out)
    fp.SetReference(ref)
    fp.SetAttributes(p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES | p.FP_BOARD_ONLY)
    pad = p.PAD(fp)
    pad.SetAttribute(p.PAD_ATTRIB_NPTH)
    pad.SetShape(p.PAD_SHAPE_CIRCLE)
    pad.SetSize(p.VECTOR2I(p.FromMM(size), p.FromMM(size)))
    pad.SetDrillSize(p.VECTOR2I(p.FromMM(size), p.FromMM(size)))
    pad.SetLayerSet(p.PAD.UnplatedHoleMask())
    fp.Add(pad)
    fp.SetPosition(p.VECTOR2I(p.FromMM(x), p.FromMM(y)))
    for text in (fp.Reference(), fp.Value()):
        text.SetVisible(False)
    out.Add(fp)


def fiducial(p, out, x, y, ref):
    fp = p.FOOTPRINT(out)
    fp.SetReference(ref)
    fp.SetAttributes(p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES | p.FP_BOARD_ONLY)
    pad = p.PAD(fp)
    pad.SetAttribute(p.PAD_ATTRIB_SMD)
    pad.SetShape(p.PAD_SHAPE_CIRCLE)
    pad.SetSize(p.VECTOR2I(p.FromMM(1.0), p.FromMM(1.0)))
    layers = p.LSET()
    layers.AddLayer(p.F_Cu)
    layers.AddLayer(p.F_Mask)
    pad.SetLayerSet(layers)
    pad.SetLocalSolderMaskMargin(p.FromMM(0.5))
    fp.Add(pad)
    fp.SetPosition(p.VECTOR2I(p.FromMM(x), p.FromMM(y)))
    for text in (fp.Reference(), fp.Value()):
        text.SetVisible(False)
    out.Add(fp)


def assemble(p, boards, path):
    """boards: {ad: kart dosyası}. Paneli yazar; {panel_mm, kartlar} döndürür."""
    out = p.CreateEmptyBoard()
    out.SetCopperLayerCount(4)
    out.GetDesignSettings().SetBoardThickness(p.FromMM(0.8))
    shapes, voids, ties = [], [], []
    for name, (px, py), over in PLACES:
        if name not in boards:
            continue
        src = p.LoadBoard(str(boards[name]))
        finish(p, src)
        shape = contour(p, src)
        x0, _, _, y1 = shape.bounds
        dx, dy = px - x0, -py - y1                      # panelde y yukarı verilir, sayfada aşağı
        place(p, out, src, name, dx, dy)
        moved = affinity.translate(shape, dx, dy)
        a, b, c, d = moved.bounds
        shapes.append(moved)
        voids.append(moved.buffer(SLOT))
        for width, strip in ((over[0], box(a, b, a + 1, d)), (over[2], box(c - 1, b, c, d))):       # yalnız taşan parçanın önündeki kenar kadar
            if width:
                _, low, _, high = moved.intersection(strip).bounds
                voids.append(box(a - width, low - SLOT, a, high + SLOT) if width == over[0] else box(c, low - SLOT, c + width, high + SLOT))
        ties += bridges(moved, [((t[0] + dx + schematic_x(name), *t[1:]) if t[1] in ('alt', 'üst') else (t[0], t[1], dy + schematic_y(name) - t[2])) for t in TABS[name]])
    empty = unary_union(voids)
    x0, y0, x1, y1 = empty.bounds
    grow_x, grow_y = max(0, LEAST - (x1 - x0) - 2 * RAIL), max(0, LEAST - (y1 - y0) - 2 * RAIL)
    frame = box(x0 - RAIL, y0 - RAIL - grow_y, x1 + RAIL + grow_x, y1 + RAIL)
    left = frame.difference(empty).union(unary_union(shapes + [t for t, _ in ties]))
    left = left.buffer(0.002).buffer(-0.002)
    if left.geom_type != 'Polygon':
        raise SystemExit(f'panel tek parça değil: {len(left.geoms)}')
    for ring in (left.exterior, *left.interiors):
        pts = list(ring.simplify(0.003).coords)
        for a, b in zip(pts, pts[1:]):
            s = p.PCB_SHAPE(out, p.SHAPE_T_SEGMENT)
            s.SetStart(p.VECTOR2I(p.FromMM(a[0]), p.FromMM(a[1])))
            s.SetEnd(p.VECTOR2I(p.FromMM(b[0]), p.FromMM(b[1])))
            s.SetLayer(p.Edge_Cuts)
            s.SetWidth(p.FromMM(0.05))
            out.Add(s)
    n = 0
    for _, spots in ties:
        for x, y in spots:
            n += 1
            hole(p, out, x, y, BITE, f'K{n}')
    fx0, fy0, fx1, fy1 = frame.bounds
    for k, (x, y) in enumerate(((fx0 + 2.5, fy0 + 2.5), (fx1 - 2.5, fy0 + 2.5), (fx0 + 2.5, fy1 - 2.5), (fx1 - 2.5, fy1 - 2.5))):
        hole(p, out, x, y, TOOLING, f'T{k + 1}')
    for k, (x, y) in enumerate(((fx0 + 10, fy0 + FIDUCIAL), (fx1 - 10, fy0 + FIDUCIAL), (fx0 + 10, fy1 - FIDUCIAL))):   # üç nişan: panel ters konursa makine anlar
        fiducial(p, out, x, y, f'FID{k + 1}')
    p.SaveBoard(str(path), out)
    return {'panel_mm': [round(fx1 - fx0, 2), round(fy1 - fy0, 2)], 'kartlar': sorted(boards)}


def schematic_x(name):
    """Kart eksenindeki x ile sayfa eksenindeki x arasındaki kayma."""
    import v14_board
    return v14_board.OX


def schematic_y(name):
    import v14_board
    return v14_board.OY


def files(path, folder):
    """Gerber, delik ve konum dosyaları (kicad-cli)."""
    layers = 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'
    (folder / 'gerber').mkdir(exist_ok=True)
    for args in (['gerbers', '--layers', layers, '-o', f'{folder}/gerber/', str(path)], ['drill', '-o', f'{folder}/gerber/', str(path)],
                 ['pos', '--format', 'csv', '--units', 'mm', '--side', 'front', '--exclude-dnp', '-o', str(folder / 'konum.csv'), str(path)]):
        subprocess.run(['kicad-cli', 'pcb', 'export', *args], check=True, capture_output=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--kart', action='append', default=[], metavar='AD=DOSYA', help='kayıtlı kart yerine başka dosya')
    a = ap.parse_args(argv)
    import pcbnew
    a.out.mkdir(parents=True, exist_ok=True)
    given = dict(k.split('=', 1) for k in a.kart)
    boards = {name: given.get(name) or board.out / f'{board.project}.kicad_pcb' for name, board in schematic.BOARDS.items()}
    path = a.out / 'panel.kicad_pcb'
    info = assemble(pcbnew, boards, path)
    shutil.copyfile(schematic.BOARDS['ana'].out / f"{schematic.BOARDS['ana'].project}.kicad_pro", path.with_suffix('.kicad_pro'))    # üretim sınırları ana kartınkiyle aynı
    files(path, a.out)
    bom.main(['--jlc', str(a.out)])
    print(json.dumps(info, ensure_ascii=False))


if __name__ == '__main__':
    sys.exit(main())
