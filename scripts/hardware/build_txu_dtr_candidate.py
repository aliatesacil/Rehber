#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Keep a reviewable DTR land/stencil candidate separate from the active PCB.

Optional import: --land-svg FILE --paste-svg FILE --source-pdf FILE
SVGs must be pdftocairo exports of SCES937B PDF pages 41 and 42.
The vector trace is reference geometry, not a vendor-certified CAD footprint.
Normal builds only need the checked-in JSON, Python and the local pcbnew runtime.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/v10/research/txu-dtr-candidate'
NAME = 'TI_DTR0012A_TXU0104_REFERENCE_ONLY'
SCALE = 25.4 / (72 * 40)  # PDF points, drawing scale 40:1
CENTERS = {1:(-.515,-.69),2:(-.22,-.37),3:(-.5,0),4:(-.22,.37),
           5:(-.515,.69),6:(0,.85),7:(.515,.69),8:(.22,.37),
           9:(.5,0),10:(.22,-.37),11:(.515,-.69),12:(0,-.85)}

def contours(path, color, y_range):
    """Sample cubic paths, joining only endpoints within 1.33 micrometres."""
    curves = []
    for el in ET.parse(path).getroot().iter():
        if el.get('stroke') != color:
            continue
        a,b,c,d,tx,ty = map(float, re.findall(r'-?\d+(?:\.\d+)?(?:e[+-]?\d+)?', el.get('transform')))
        if not y_range[0] < ty < y_range[1]:
            continue
        tok = re.findall(r'[MLCZ]|-?\d+(?:\.\d+)?(?:e[+-]?\d+)?', el.get('d'))
        pts = []; i = 0
        while i < len(tok):
            cmd = tok[i]; i += 1
            if cmd in ('M','L'):
                x,y = map(float,tok[i:i+2]); i += 2
                pts.append((a*x+c*y+tx,b*x+d*y+ty))
            elif cmd == 'C':
                xy = list(map(float,tok[i:i+6])); i += 6
                q = [pts[-1]] + [(a*x+c*y+tx,b*x+d*y+ty) for x,y in zip(xy[::2],xy[1::2])]
                for j in range(1,17):
                    t = j/16
                    pts.append(tuple((1-t)**3*q[0][k] + 3*(1-t)**2*t*q[1][k]
                                     + 3*(1-t)*t*t*q[2][k] + t**3*q[3][k] for k in (0,1)))
            else:
                raise ValueError(f'Unexpected SVG command: {cmd}')
        curves.append(pts)
    result = []
    while curves:
        line = curves.pop(0)
        while math.dist(line[0],line[-1]) > .15:
            dist,i,end = min((math.dist(line[-1],ps[end]),i,end)
                            for i,ps in enumerate(curves) for end in (0,-1))
            assert dist <= .15, ('Unclosed source outline',dist)
            nxt = curves.pop(i)
            if end == -1: nxt.reverse()
            line.extend(nxt[1:])
        line[-1] = line[0]
        result.append(line[:-1])
    assert len(result) == 12, len(result)
    return result

def import_source(land, paste, pdf):
    result = {'source_url':'https://www.ti.com/lit/ds/symlink/txu0104.pdf',
              'document':'SCES937B; DTR0012A drawing 4226527/B 04/2021',
              'source_pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
              'pdf_pages':{'copper':41,'paste':42},
              'method':'PDF vector centerline trace; 16 samples per cubic. Not production CAD.',
              'assembly_approved':False, 'active_design_changed':False, 'pads':{}}
    for kind,path,color,yr,origin in [
        ('copper',land,'rgb(0%, 49.798584%, 100%)',(145,400),(301.8,273.6)),
        ('paste',paste,'rgb(100%, 0%, 0%)',(180,440),(308.79,311.82))]:
        seen = set()
        for ps in contours(path,color,yr):
            ps = [[round((x-origin[0])*SCALE,6),round((y-origin[1])*SCALE,6)] for x,y in ps]
            center = tuple((min(v[k] for v in ps)+max(v[k] for v in ps))/2 for k in (0,1))
            pin = min(CENTERS, key=lambda n:math.dist(center,CENTERS[n]))
            assert pin not in seen and math.dist(center,CENTERS[pin]) < .025
            seen.add(pin)
            result['pads'].setdefault(str(pin),{'anchor_mm':CENTERS[pin]})[kind] = ps
        assert seen == set(CENTERS)
    (OUT/'source-geometry.json').write_text(json.dumps(result,indent=2)+'\n')

def build():
    data = json.loads((OUT/'source-geometry.json').read_text())
    lib = OUT/'RehberCandidates.pretty'; lib.mkdir(exist_ok=True)
    lines = [f'(footprint "{NAME}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
             '(descr "REFERENCE ONLY: TI SCES937B DTR0012A copper and separate stencil traced from PDF; assembly approval pending; not active BOM.")',
             '(fp_text reference "REF**" (at 0 -2) (layer "F.SilkS") (effects (font (size .7 .7) (thickness .1))))',
             f'(fp_text value "{NAME}" (at 0 2) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))',
             '(fp_rect (start -.5 -.85) (end .5 .85) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))',
             '(fp_rect (start -.975 -1.325) (end .975 1.325) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
             '(fp_circle (center -.9 -.9) (end -.85 -.9) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))']
    for n in range(1,13):
        pad = data['pads'][str(n)]; x,y = pad['anchor_mm']
        for kind in ('copper','paste'):
            number = str(n) if kind == 'copper' else ''
            layers = '"F.Cu" "F.Mask"' if kind == 'copper' else '"F.Paste"'
            pts = ' '.join(f'(xy {px-x:.6f} {py-y:.6f})' for px,py in pad[kind])
            lines.append(f'(pad "{number}" smd custom (at {x} {y}) (size .02 .02) (layers {layers}) '
                         f'(solder_mask_margin .025) (options (clearance outline) (anchor circle)) '
                         f'(primitives (gr_poly (pts {pts}) (width 0) (fill yes))))')
    (lib/(NAME+'.kicad_mod')).write_text('\n'.join(lines)+'\n)\n')
    # A standalone KiCad board makes the candidate inspectable without altering
    # the routed design or its libraries. No fabrication output is generated.
    import pcbnew as p
    b = p.BOARD()
    fp = p.FootprintLoad(str(lib),NAME)
    assert fp is not None
    fp.SetReference('U_DTR'); fp.SetValue('TXU0104DTRR / REFERENCE ONLY')
    fp.SetPosition(p.VECTOR2I(p.FromMM(100),p.FromMM(100))); b.Add(fp)
    p.SaveBoard(str(OUT/'txu-dtr-review.kicad_pcb'),b)
    print('Created reference-only DTR library and standalone review board; active design unchanged.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--land-svg',type=Path); parser.add_argument('--paste-svg',type=Path)
    parser.add_argument('--source-pdf',type=Path)
    args = parser.parse_args(); OUT.mkdir(parents=True,exist_ok=True)
    if any((args.land_svg,args.paste_svg,args.source_pdf)):
        assert all((args.land_svg,args.paste_svg,args.source_pdf))
        import_source(args.land_svg,args.paste_svg,args.source_pdf)
    build()
