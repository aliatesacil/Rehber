#!/usr/bin/env python3
"""v14 kartlarının ölçülerini üreticinin ve IPC'nin yayımlanmış sınırlarıyla karşılaştırır (hardware/v14-anakart/STANDART_DENETIMI.md'nin sayıları).

  python scripts/hardware/v14_standard.py --record    kartları ve paneli KiCad ile ölçer, standart.json'u yazar (ortam v14_board.py'ninki)
  python scripts/hardware/v14_standard.py             kayıttaki sayıları sınırlarla karşılaştırır (KiCad istemez); aşan varsa 1 ile çıkar
Çizimden ölçü ve hesaptır: kart üretilmedi, akım ve sıcaklık ölçülmedi. IPC metinleri ücretlidir, okunmadı; formüller ikincil kaynaktandır.
"""
import argparse
import hashlib
import inspect
import itertools
import json
import math
from pathlib import Path
import sys

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v14_measure as measure  # noqa: E402
import v14_panel as panel  # noqa: E402
import v14_schematic as schematic  # noqa: E402

OUT = schematic.BASE / 'standart.json'
BOARDS = {'ana': schematic.BASE / 'kicad/rehber-v14.kicad_pcb', 'nabiz': schematic.BASE / 'kicad-nabiz/rehber-v14-nabiz.kicad_pcb'}
OUTER, INNER, PLATE = 0.035, 0.0152, 0.018              # bakır, mm: JLC04081H-7628 dış ve iç katman; delik kaplaması ortalaması (jlcpcb.com)
RISE = 10.0                                             # IPC-2221 formülünde izin verilen ısınma, °C
# (ölçü, en az, birim çarpanı yok): jlcpcb.com/capabilities/pcb-capabilities, 26 Aralık 2026'da okundu
VENDOR = {'iz_mm': 0.09, 'bosluk_mm': 0.09, 'gecis_delik_mm': 0.15, 'gecis_halka_mm': 0.05, 'delik_delik_mm': 0.2, 'delik_iz_mm': 0.2, 'ped_ped_mm': 0.15, 'maske_koprusu_mm': 0.10,
          'maske_iz_mm': 0.09, 'bakir_kenar_mm': 0.2, 'vida_deligi_mm': 0.2, 'yazi_cizgi_mm': 0.15, 'yazi_boyu_mm': 1.0}
STENCIL, RATIO = 0.10, 0.66                             # macun kalıbı, mm; açıklık/duvar oranı bunun altındaysa TI nikel kalıp istiyor (SLUA271C, ti.com/lit/pdf/slua271)
SPACING = {'ic': 0.05, 'dis': 0.1}                      # IPC-2221, 0–30 V: ikincil kaynak protoexpress.com/blog/ipc-2221-circuit-board-design


def heat(amp, layer, wide):
    """IPC-2221 formülüyle ısınma (°C): I = k·ΔT^0,44·A^0,725; uzun ve yalnız iz için, kısa izde gerçek daha azdır."""
    if layer == 'delik':
        area, k = math.pi * (wide - PLATE) * PLATE, 0.024               # delik duvarı iç katman sayıldı: kötü hâl
    else:
        area, k = wide * (OUTER if layer in ('F.Cu', 'B.Cu') else INNER), 0.048 if layer in ('F.Cu', 'B.Cu') else 0.024
    return (amp / (k * (area * 1550.0031) ** 0.725)) ** (1 / 0.44)


def currents(path):
    """{hat: [(akım, katman ya da 'delik', genişlik, uzunluk)]}: besleme yollarının akımı, bütün yükler birden çekerken, iz iz."""
    m = measure.m
    source = inspect.getsource(m.network)               # dirençlerin yanında her kenarın genişliğini de ister: işlevin kopyası, dosyaya dokunmaz
    for old, new in (("ohm / 2) for layer in sorted(layers)]", "ohm / 2, ('delik', v['hole'], 0.0)) for layer in sorted(layers)]"),
                     ("edges.append((middle, end, ohm / 2))", "edges.append((middle, end, ohm / 2, ('delik', v['hole'], 0.0)))"),
                     ("copper[key] = min(copper.get(key, math.inf), RHO * math.dist(a, b) * 1e-3 / area)",
                      "copper[key] = (RHO * math.dist(a, b) * 1e-3 / area, (t['layer'], round(own_width(t, a, b, tracks), 3), math.dist(a, b)))"),
                     ("edges += [(*key, ohm) for key, ohm in copper.items()]", "edges += [(*key, *v) for key, v in copper.items()]"),
                     ("[(find(a), find(b), ohm) for a, b, ohm in edges]", "[(find(a), find(b), ohm, k) for a, b, ohm, k in edges]")):
        if source.count(old) != 1:
            raise SystemExit(f'v84_rev_a_measure.network değişmiş: {old}')
        source = source.replace(old, new)
    space = dict(m.__dict__)
    exec(compile(source, 'network', 'exec'), space)
    data, out = measure.read(path), {}
    for net in {row[1] for row in measure.SUPPLY} - {'GND'}:            # toprak düzlemdir
        edges, pads, _ = space['network'](data, net)
        ids, where = {}, {}
        for n in [*(n for e in edges for n in e[:2]), *pads.values()]:
            ids.setdefault(n, len(ids))
        for i, n in pads.items():
            where.setdefault((data['pads'][i]['ref'], data['pads'][i]['no']), []).append(ids[n])
        ends = np.array([[ids[a], ids[b]] for a, b, _, _ in edges])
        g = np.array([1 / max(o, 1e-7) for _, _, o, _ in edges])
        amps = np.zeros(len(edges))
        for _, _, a, b, amp in (r for r in measure.SUPPLY if r[1] == net):
            y, i = np.eye(len(ids)) * 1e-9, np.zeros(len(ids))
            high, low = ([n for key in keys for n in where[key]] for keys in (a, b))
            links = [(*e, k) for e, k in zip(ends, g)] + [(q[0], n, 1e6) for q in (high, low) for n in q[1:] if n != q[0]]
            for p, q, k in links:
                y[p, p] += k
                y[q, q] += k
                y[p, q] -= k
                y[q, p] -= k
            i[high[0]], y[low[0]], y[low[0], low[0]] = amp, 0, 1
            v = np.linalg.solve(y, i)
            amps += g * (v[ends[:, 0]] - v[ends[:, 1]])
        out[net] = [(abs(float(i)), *kind) for i, (_, _, _, kind) in zip(amps, edges)]
    return out


def shapes(p, board):
    """(dolgular, pedler): dolgu bakırı {katman: [(hat, şekil)]}; ped başına bakır, maske ve macun açıklığı, fabrikaya çizildiği gibi."""
    mm = p.ToMM
    at = lambda v: (mm(v.x), mm(v.y))
    ring = lambda line: [(mm(line.CPoint(i).x), mm(line.CPoint(i).y)) for i in range(line.PointCount())]

    def drawn(q, layer, x=0, y=None):                   # KiCad açıklığı büyütürken köşe oranını korur; dik köşe pay kadar yuvarlanır
        w, h = mm(q.GetSize().x + 2 * x), mm(q.GetSize().y + 2 * (x if y is None else y))
        if q.GetShape() not in (p.PAD_SHAPE_CIRCLE, p.PAD_SHAPE_RECT, p.PAD_SHAPE_ROUNDRECT, p.PAD_SHAPE_OVAL):
            return Polygon(ring(q.GetEffectivePolygon(layer, p.ERROR_INSIDE).Outline(0))).buffer(mm(x), join_style='mitre')
        r = max(0.0, mm(x)) if q.GetShape() == p.PAD_SHAPE_RECT else min(w, h) * (q.GetRoundRectRadiusRatio() if q.GetShape() == p.PAD_SHAPE_ROUNDRECT else 0.5)
        body = LineString([(-(w / 2 - r), 0), (w / 2 - r, 0)]) if h <= 2 * r + 1e-9 else LineString([(0, -(h / 2 - r)), (0, h / 2 - r)]) if w <= 2 * r + 1e-9 else box(r - w / 2, r - h / 2, w / 2 - r, h / 2 - r)
        return affinity.translate(affinity.rotate((Point(0, 0) if max(w, h) <= 2 * r + 1e-9 else body).buffer(r, 64) if r else body, -q.GetOrientationDegrees(), origin=(0, 0)), *at(q.ShapePos(layer)))
    fills, pads = {layer: [] for layer in board.GetEnabledLayers().CuStack()}, []
    for z in board.Zones():
        for layer in () if z.GetIsRuleArea() else [k for k in fills if z.IsOnLayer(k)]:
            s = z.GetFilledPolysList(layer)
            fills[layer] += [(z.GetNetname(), Polygon(ring(s.Outline(i)), [ring(s.Hole(i, h)) for h in range(s.HoleCount(i))]).buffer(0)) for i in range(s.OutlineCount())]
    for fp in board.GetFootprints():
        for q in (q for q in fp.Pads() if q.GetAttribute() != p.PAD_ATTRIB_NPTH):
            for layer, mask, paste in ((p.F_Cu, p.F_Mask, p.F_Paste), (p.B_Cu, p.B_Mask, p.B_Paste)):
                metal = drawn(q, layer) if q.IsOnLayer(layer) else None
                capped = layer == p.F_Cu and q.GetNumber() == panel.CAPS.get(fp.GetReference())       # açıklığı paneldeki kapaklı çokgendir; burada bütünü sayılır
                opened = metal and (capped or q.IsOnLayer(mask)) and drawn(q, layer, q.GetSolderMaskExpansion(mask))
                grow = q.GetSolderPasteMargin(paste)
                if metal or q.IsOnLayer(paste):
                    pads.append((q.GetNetname(), layer, metal, opened or None, drawn(q, layer, grow.x, grow.y) if q.IsOnLayer(paste) else None, fp.GetReference()))
    return fills, pads


def geometry(p, path):
    """Kartın en dar yerleri, mm; üretim dokunuşlarıyla (v14_panel.finish), dolgu bakırı dahil."""
    board, mm = p.LoadBoard(str(path)), p.ToMM
    at = lambda v: (mm(v.x), mm(v.y))
    outline = panel.contour(p, board).exterior
    panel.finish(p, board)
    tracks = [(t.GetNetname(), t.GetLayer(), LineString([at(t.GetStart()), at(t.GetEnd())]), mm(t.GetWidth())) for t in board.GetTracks() if not isinstance(t, p.PCB_VIA)]
    vias = [(t.GetNetname(), Point(at(t.GetPosition())), mm(t.GetDrillValue()), mm(t.GetWidth(p.F_Cu))) for t in board.GetTracks() if isinstance(t, p.PCB_VIA)]
    fills, every = shapes(p, board)
    pads, parts = [q for q in every if q[2]], {}
    for q in pads:
        parts.setdefault((q[5], q[1]), []).append(q[2])
    pairs = [(a, b) for a, b in itertools.combinations(pads, 2) if a[1] == b[1]]
    copper = [(n, l, s.buffer(w / 2)) for n, l, s, w in tracks]
    poured = [(n, layer, s) for layer, rows in fills.items() for n, s in rows]
    metal = copper + poured + [q[:3] for q in pads]
    near = []                                           # bütün bakır: iz, geçiş, ped, dolgu
    for layer in fills:
        rows = [(n, s) for n, l, s in metal if l == layer] + [(n, s.buffer(w / 2, 64)) for n, s, _, w in vias]
        find = STRtree([s for _, s in rows])
        near += [s.distance(rows[j][1]) for i, (n, s) in enumerate(rows) for j in find.query(s.buffer(0.3)) if j > i and rows[j][0] != n]
    screws = [Point(at(q.GetPosition())).buffer(mm(q.GetDrillSize().x) / 2, 64) for fp in board.GetFootprints() for q in fp.Pads() if q.GetAttribute() == p.PAD_ATTRIB_NPTH]
    stencil = {}
    for q in every:
        if q[4]:
            stencil[q[5]] = min(stencil.get(q[5], 9.0), q[4].area / (q[4].length * STENCIL))
    silk = [d for fp in board.GetFootprints() for d in [*fp.GraphicalItems(), fp.Reference(), fp.Value()] if d.IsOnLayer(p.F_SilkS) or d.IsOnLayer(p.B_SilkS)]
    silk += [d for d in board.GetDrawings() if d.IsOnLayer(p.F_SilkS) or d.IsOnLayer(p.B_SilkS)]
    texts = [d for d in silk if hasattr(d, 'GetTextHeight') and d.IsVisible()]
    lines = [mm(d.GetWidth()) for d in silk if isinstance(d, p.PCB_SHAPE) and d.GetWidth() > 0]
    out = {'iz_mm': min(t[3] for t in tracks), 'bosluk_mm': min(near), 'gecis_delik_mm': min(v[2] for v in vias), 'gecis_halka_mm': min((v[3] - v[2]) / 2 for v in vias),
           'delik_delik_mm': min(a[1].distance(b[1]) - (a[2] + b[2]) / 2 for a, b in itertools.combinations(vias, 2)), 'delik_iz_mm': min(v[1].distance(t[2]) - v[2] / 2 for v in vias for t in copper + poured if t[0] != v[0]),
           'ped_ped_mm': min(a[2].distance(b[2]) for a, b in pairs if a[0] != b[0]),
           'maske_koprusu_mm': min(a[3].distance(b[3]) for a, b in pairs if a[3] and b[3] and a[0] != b[0]),
           'maske_iz_mm': min((q[3].distance(t[2]) for q in pads if q[3] for t in metal if t[1] == q[1] and t[0] != q[0]), default=9.0),
           'bakir_kenar_mm': min([outline.distance(t[2]) for t in metal] + [outline.distance(v[1]) - v[3] / 2 for v in vias]),
           'yazi_cizgi_mm': min(lines + [mm(t.GetTextThickness()) for t in texts], default=None), 'yazi_boyu_mm': min((mm(t.GetTextHeight()) for t in texts), default=None),
           'gecis_sayisi': len(vias), 'kalip_orani': {k: round(v, 3) for k, v in sorted(stencil.items(), key=lambda kv: kv[1]) if v < RATIO + 0.02}}
    if screws:
        out['vida_deligi_mm'] = min(h.distance(t[2]) for h in screws for t in metal)
    flat = {'U2', 'U3', 'U4', 'U7', 'U9', 'U11', 'U20'}
    gaps = sorted((min(i.distance(j) for i in a for j in b), x[0], y[0]) for (x, a), (y, b) in itertools.combinations(parts.items(), 2) if x[1] == y[1] == p.F_Cu)
    close = [g for g in gaps if g[0] < 1.0 and {g[1], g[2]} & flat]     # JLCPCB'nin önerisi QFN ile her şey arası 1,0 mm (zorunlu değil)
    out['qfn_komsu_mm'], out['qfn_komsu'], out['qfn_1mm_yakin'] = close[0][0], '–'.join(close[0][1:]), len(close)
    out['parca_arasi_mm'], out['parca_arasi'] = gaps[0][0], '–'.join(gaps[0][1:])
    return {k: round(v, 3) if isinstance(v, float) else v for k, v in out.items()}


def record():
    import pcbnew as p
    out = {'durum': 'Çizimden ölçü ve hesap; kart üretilmedi.', 'kartlar': {}}
    for name, path in BOARDS.items():
        out['kartlar'][name] = {'kart_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), **geometry(p, path)}
    worst = {}
    for net, rows in currents(BOARDS['ana']).items():
        for amp, layer, wide, long in rows:
            if amp > 0.05 and heat(amp, layer, wide) > worst.get((net, layer == 'delik'), (0,))[0]:
                worst[net, layer == 'delik'] = (heat(amp, layer, wide), amp, layer, wide)
        for hole in (False, True):
            if w := worst.get((net, hole)):
                run = round(sum(long for amp, layer, wide, long in rows if (layer, wide) == w[2:] and amp > 0.9 * w[1]), 1)
                out.setdefault('isinma', []).append({'hat': net, 'yer': w[2], 'genislik_mm': round(float(w[3]), 3), 'akim_a': round(w[1], 2), 'boy_mm': run, 'artis_c': round(w[0], 1)})
    out['isinma'].sort(key=lambda r: -r['artis_c'])
    out['panel'] = {'ray_mm': panel.RAIL, 'freze_mm': panel.SLOT, 'kopru_mm': panel.TAB, 'isirik_mm': panel.BITE, 'isirik_arasi_mm': round(panel.PITCH - panel.BITE, 2), 'nisan_kenar_mm': panel.FIDUCIAL,
                    'takim_deligi_mm': panel.TOOLING, 'en_kisa_kenar_mm': panel.LEAST}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def faults(data):
    """Üreticinin sınırını aşan ölçüler."""
    return [f'{name}: {k} {v[k]} < {least}' for name, v in data['kartlar'].items() for k, least in VENDOR.items() if v.get(k) is not None and v[k] < least - 5e-4]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--record', action='store_true')
    if ap.parse_args().record:
        record()
    data = json.loads(OUT.read_text(encoding='utf-8'))
    for name, path in BOARDS.items():
        if data['kartlar'][name]['kart_sha256'] != hashlib.sha256(path.read_bytes()).hexdigest():
            raise SystemExit(f'{path.name} değişti: --record ile yeniden ölçün')
    print(json.dumps(data, ensure_ascii=False, indent=1))
    bad = faults(data)
    print('\n'.join('SINIR AŞILDI ' + b for b in bad) or 'Üretici sınırını aşan ölçü yok.')
    return int(bool(bad))


if __name__ == '__main__':
    sys.exit(main())
