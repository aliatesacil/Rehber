#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Use real six-pad service geometry, retaining a full opposite-face support area."""
from pathlib import Path
import hashlib,json
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/service-pad-candidate';OUT=SRC/'whole-board-cp';OUT.mkdir(exist_ok=True)
base=ROOT/'hardware/v10/research/esim-mff2-group/whole-board-cp/problem.json';d=json.loads(base.read_text())
bp=SRC/'rehber-pico1.kicad_pcb';b=p.LoadBoard(str(bp));f0=next(f for f in b.GetFootprints() if f.GetReference()=='J201');entry=next(a for a in d['entries'] if a['ref']=='J201');old=entry['options'];entry['options']=[]
for side in ['F','B']:
 for rotation,angle in enumerate([0,90,180,-90]):
  f=f0.Duplicate();b.Add(f)
  if ('B' if f.GetLayer()==p.B_Cu else 'F')!=side:f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T));layer=p.B_CrtYd if side=='B' else p.F_CrtYd
  bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
  w=-(-max(v.GetRight() for v in bs)//1000)-min(v.GetLeft() for v in bs)//1000+4
  h=-(-max(v.GetBottom() for v in bs)//1000)-min(v.GetTop() for v in bs)//1000+4
  entry['options'].append(dict(side=side,rotation=rotation,w=w,h=h,members=[dict(ref='J201',rect=[0,0,w,h],side=side,kind='custom service contacts and probe-side approach reserve',rotate_relative=False,absolute_angle=angle)],shadows=[dict(ref='J201',kind='fixture_support',side='B' if side=='F' else 'F',rect=[0,0,w,h])]))
  b.DeleteNative(f)
d.update(scope='242-part PICO1 with real MFF2 cell and custom6pad service; opposite-side support included; J2/J701 still envelopes',native_candidate_folder='service-pad-candidate',base_problem_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),service_fixture_qualified=False)
d['source_sha256'].update({str(v.relative_to(ROOT)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [base,bp,SRC/'design.json',SRC/'manifest.json',SRC/'source.json',Path(__file__)]})
p=OUT/'problem.json';p.write_text(json.dumps(d,indent=2)+'\n');digest=hashlib.sha256(p.read_bytes()).hexdigest()
h=json.loads((base.parent/'initial-hint.json').read_text());h['placements']=[v for v in h['placements'] if v['ref']!='J201'];h.update(problem_sha256=digest,unplaced=sorted({a['ref'] for a in d['entries']}-{v['ref'] for v in h['placements']}),all_mandatory_present=False,scope='Prior PICO coordinates only; native MFF2 cell and rebuilt service interface omitted; not feasible')
(OUT/'initial-hint.json').write_text(json.dumps(h,indent=2)+'\n')
def area(o):return sum((m['rect'][2]-m['rect'][0])*(m['rect'][3]-m['rect'][1]) for m in o['members']+o['shadows'])/1e6
r=dict(scope='Local summed two-face reservation difference, not whole-board fit or manufacturability',old_service_and_drill_shadow_mm2=area(old[0]),new_service_and_support_shadow_mm2=area(entry['options'][0]),difference_mm2=area(old[0])-area(entry['options'][0]),new_courtyard_plus_guard_mm=[entry['options'][0]['w']/1000,entry['options'][0]['h']/1000],opposite_face_support_included=True,full_fit_proven=False)
(OUT/'area-change.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
