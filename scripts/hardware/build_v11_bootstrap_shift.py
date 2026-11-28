#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Preserve the complete circuit; move the opposite-face bootstrap cap 0.4mm.

This is a placement candidate, not a routed or production-qualified charger.
"""
from pathlib import Path
import copy, hashlib, json, math, os, re, shutil
import pcbnew as p

R = Path(__file__).resolve().parents[2]
S = R/'hardware/v10/research/audio-wlp-candidate'
O = R/'hardware/v10/research/bootstrap-shift-candidate'
for folder in ['whole-board-cp', 'reports']:
    (O/folder).mkdir(parents=True, exist_ok=True)
for name in ['design.json', 'candidate.net.xml', 'rehber-pico1.kicad_pro']:
    shutil.copyfile(S/name, O/name)
for source in S.glob('*.kicad_sch'):
    shutil.copyfile(source, O/source.name)
for name in ['fp-lib-table', 'sym-lib-table']:
    data = (S/name).read_text()
    for uri in re.findall(r'\(uri "([^"]+)"\)', data):
        if '${KIPRJMOD}' in uri:
            resolved = Path(uri.replace('${KIPRJMOD}', str(S))).resolve()
            data = data.replace(uri, '${KIPRJMOD}/'+os.path.relpath(resolved, O))
    (O/name).write_text(data)
b = p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'))
fps = {f.GetReference(): f for f in b.GetFootprints()}
assert len(fps) == 241 and fps['C1'].GetLayer() == p.F_Cu
fps['C1'].Move(p.VECTOR2I(0, p.FromMM(.4)))
for item in b.GetDrawings():
    if isinstance(item, p.PCB_TEXT):
        item.SetText('241-PART BOOTSTRAP PLACEMENT CANDIDATE\nC1 SHIFTED 0.4mm; AUDIO WLP REQUIRES 6dB FIRMWARE\nFULL PLACEMENT AND ROUTING INCOMPLETE')
p.SaveBoard(str(O/'rehber-pico1.kicad_pcb'), b)

def bbox(c):
    boxes = [g.GetBoundingBox() for g in c.GraphicalItems()
             if g.GetLayer() in [p.F_CrtYd, p.B_CrtYd]]
    return [min(v.GetLeft() for v in boxes)/1000,
            min(v.GetTop() for v in boxes)/1000,
            max(v.GetRight() for v in boxes)/1000,
            max(v.GetBottom() for v in boxes)/1000]

d = json.loads((S/'whole-board-cp/problem.json').read_text())
entry = next(e for e in d['entries'] if e['ref'] == 'U1')
old = copy.deepcopy(entry)
center = fps['U1'].GetPosition()
for option in entry['options']:
    copies = []
    for member in option['members']:
        c = fps[member['ref']].Duplicate()
        # Saved board uses B, rotation2. First undo that transform.
        c.Rotate(center, p.EDA_ANGLE(-180, p.DEGREES_T))
        c.Flip(center, False)
        if option['side'] == 'B':
            c.Flip(center, False)
        c.Rotate(center, p.EDA_ANGLE(option['rotation']*90, p.DEGREES_T))
        copies.append(c)
    rects = [bbox(c) for c in copies]
    parent = next(m for m in option['members'] if m['ref'] == 'U1')
    parent_box = rects[next(i for i,c in enumerate(copies) if c.GetReference() == 'U1')]
    left, top = parent_box[0]-parent['rect'][0]-2, parent_box[1]-parent['rect'][1]-2
    dx, dy = 0, -400
    for _ in range(option['rotation']):
        dx, dy = dy, -dx
    for c, rect, member in zip(copies, rects, option['members']):
        local = [rect[0]-left, rect[1]-top, rect[2]-left, rect[3]-top]
        assert member['absolute_angle'] == c.GetOrientationDegrees()
        assert member['side'] == ('B' if c.GetLayer() == p.B_Cu else 'F')
        if member['ref'] == 'C1':
            a,z,c,v = member['rect']
            member['rect'] = [a+dx,z+dy,c+dx,v+dy]
            member['kind'] = 'native courtyard +2um guard; bootstrap moved 0.4mm'
        a,z,c,v = member['rect']
        assert a <= local[0] and z <= local[1] and c >= local[2] and v >= local[3], (member['ref'],local,member['rect'])
        assert 0 <= a < c <= option['w'] and 0 <= z < v <= option['h']
    assert not option['shadows']
manifest = dict(scope='C1 placement only; all 241 parts and 779 connected pin nets retained',
                source_candidate='audio-wlp-candidate', changed_refs=['C1'],
                native_delta_mm=[0, .4], unchanged_native_refs=240,
                old_U1_options=old['options'], bootstrap_opposite_face=True,
                source_url='https://www.ti.com/lit/ds/symlink/bq25628.pdf',
                source_section='11.1 PCB Layout Guidelines, item6: opposite side, vias to BTST and SW',
                route_and_via_feasibility_proven=False, full_fit_proven=False,
                required_firmware_folder='release/firmware/pico1-wlp-audio6',
                source_sha256={str(v.relative_to(R)): hashlib.sha256(v.read_bytes()).hexdigest()
                               for v in [S/'rehber-pico1.kicad_pcb', S/'whole-board-cp/problem.json', Path(__file__)]})
(O/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
d.update(scope='Full 241-part circuit; C1 shifted0.4mm to clear current camera neck in seed pose',
         native_candidate_folder=O.name, full_fit_proven=False,
         base_problem_sha256=hashlib.sha256((S/'whole-board-cp/problem.json').read_bytes()).hexdigest())
d['source_sha256'].update({str(v.relative_to(R)): hashlib.sha256(v.read_bytes()).hexdigest()
                          for v in [O/'rehber-pico1.kicad_pcb', O/'manifest.json', Path(__file__)]})
(O/'whole-board-cp/problem.json').write_text(json.dumps(d, indent=2)+'\n')
hint = json.loads((S/'whole-board-cp/initial-hint.json').read_text())
hint.update(problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest(),
            scope='Historical partial hints; C1 shift only; not a full feasible placement')
(O/'whole-board-cp/initial-hint.json').write_text(json.dumps(hint, indent=2)+'\n')
print('241 parts; C1 only moved +0.4mm Y; eight native U1 variants generated.')
