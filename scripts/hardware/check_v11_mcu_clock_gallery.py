#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native twelve-part gallery geometry and supply pad audit."""
from pathlib import Path
import hashlib,json,math
import pcbnew as p
from functional_placement import check_functional_solution
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/mcu-bypass-vdda2';g=OUT/'gallery'
d=json.loads((ROOT/'hardware/v10/research/mcu-bypass-placement/whole-board-cp/clock-vdda2-problem.json').read_text());r=json.loads((ROOT/'hardware/v10/research/mcu-bypass-placement/whole-board-cp/solution-clock-vdda2-fixed.json').read_text());assert r['problem_sha256']==hashlib.sha256((ROOT/'hardware/v10/research/mcu-bypass-placement/whole-board-cp/clock-vdda2-problem.json').read_bytes()).hexdigest();check_functional_solution(d,r)
bp=g/'mcu-clock.kicad_pcb';b=p.LoadBoard(str(bp));original=p.LoadBoard(str(ROOT/'hardware/v10/research/functional-neighborhood/joint-placement/joint-xy-review.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()};old={f.GetReference():f for f in original.GetFootprints()};assert set(fps)=={'U201','C202','C203','C204','C205','C206','C207','C208','Y201','L202','C212','C213'}
def sig(f):
 f=f.Duplicate()
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));f.SetPosition(p.VECTOR2I(0,0))
 return f.GetValue(),f.GetFPID().GetLibNickname(),f.GetFPID().GetLibItemName(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),q.GetShape(),q.GetOrientationDegrees()) for q in f.Pads())
for ref,f in fps.items():assert sig(f)==sig(old[ref]),ref
courts={}
for ref,f in fps.items():
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd;bs=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer()==layer]
 courts[ref]=[min(q.GetLeft() for q in bs),min(q.GetTop() for q in bs),max(q.GetRight() for q in bs),max(q.GetBottom() for q in bs)]
for ar,a in courts.items():
 for zr,z in courts.items():
  if ar>=zr or fps[ar].GetLayer()!=fps[zr].GetLayer():continue
  assert not (a[0]<z[2] and z[0]<a[2] and a[1]<z[3] and z[1]<a[3]),(ar,zr)
a,z=courts['U201'],courts['Y201'];gap=max(z[0]-a[2],a[0]-z[2],z[1]-a[3],a[1]-z[3])/1e6
assert gap>=2.0
rows=[]
for rule in d['functional_pairs']:
 pads=[]
 for name in (rule['from'],rule['to']):
  ref,pin=name.split(':');pads.append(next(q for q in fps[ref].Pads() if q.GetNumber()==pin))
 a,z=pads;assert a.GetNetname()==z.GetNetname()==rule['net'];assert a.GetParent().GetLayer()==z.GetParent().GetLayer()
 dx=p.ToMM(a.GetPosition().x-z.GetPosition().x);dy=p.ToMM(a.GetPosition().y-z.GetPosition().y);length=abs(dx)+abs(dy);assert length<=rule['max_L1_um']/1000
 rows.append(dict(rule,actual_L1_mm=length,actual_Euclidean_mm=math.hypot(dx,dy)))
assert len(rows)==14
report=dict(scope='Isolated MCU supply andclock;242otherparts absent from gallery, retained in full design. Not full fit.',native_pairs=rows,native_footprints=12,native_geometry_values_nets_preserved=True,no_courtyard_overlap=True,clock_courtyard_gap_mm=gap,board_sha256=hashlib.sha256(bp.read_bytes()).hexdigest(),physical_test=False,full_fit_proven=False)
(g/'functional-check.json').write_text(json.dumps(report,indent=2)+'\n');print('12nativefootprints,14clockandsupplypairs,nooverlaps PASS; isolated only')
