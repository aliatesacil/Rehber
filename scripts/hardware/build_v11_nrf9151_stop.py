#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""A new STOP axis shared by case, native PCB and the complete placement model."""
from pathlib import Path
import copy,hashlib,json,re,subprocess
import pcbnew as p
R=Path(__file__).resolve().parents[2];BASE=R/'hardware/v10/research/nrf9151-placement'
SRC=R/'hardware/v10/research/nrf9151-mainboard';OLD=R/'mechanical/v11/aligned-controls'
O=BASE/'relocated-stop';M=R/'mechanical/v11/nrf9151-controls'
for q in [O,O/'reports',M]:q.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
dump=lambda f,j:f.write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
a=read(OLD/'interface.json');old=copy.deepcopy(a);q=next(q for q in a['controls'] if q['ref']=='SW202')
x,y=25.,19.;dx=x-q['xy_mm'][0];dy=y-q['xy_mm'][1];q['xy_mm']=[x,y]
q['anchor']['x']+=round(dx*1000);q['anchor']['y']+=round(dy*1000)
for k in ['F_reserve_mm','B_support_mm']:q[k]=[round(v+(dx if i%2==0 else dy),6) for i,v in enumerate(q[k])]
q['cap_hole_window_min_ligament_mm']=round(26.1-y-2.6,6);assert q['cap_hole_window_min_ligament_mm']>=.5
a.update(native_review_board=str((O/'rehber-nrf-controls-review.kicad_pcb').relative_to(R)),
    scope='STOP axis changed only; unchanged window/body/straps. Controls-only mechanical study, complete electronics not represented in assembly.',
    old_stop_xy_mm=[43,22.9],stop_xy_mm=[x,y],full_fit_proven=False)
dump(M/'interface.json',a)
s=(OLD/'rehber_controls.scad').read_text();s,n=re.subn(r'control_xy=\[.*?;', 'control_xy='+str([q['xy_mm'] for q in a['controls']])+';',s,count=1)
assert n==1;(M/'rehber_controls.scad').write_text(s)
b=p.LoadBoard(str(SRC/'rehber-nrf9151-mainboard.kicad_pcb'));assert not b.GetTracks()
f=next(f for f in b.GetFootprints() if f.GetReference()=='SW202');f.SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)))
p.SaveBoard(str(O/'rehber-nrf-controls-review.kicad_pcb'),b)
(O/'rehber-nrf-controls-review.kicad_pro').write_text((SRC/'rehber-nrf9151-mainboard.kicad_pro').read_text())
import os
text=(SRC/'fp-lib-table').read_text()
for uri in re.findall(r'\(uri "([^\"]+)"\)',text):
    dest=Path(uri.replace('${KIPRJMOD}',str(SRC))).resolve()
    text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(dest,O))
(O/'fp-lib-table').write_text(text)
d=read(BASE/'problem.json');e=next(e for e in d['entries'] if e['ref']=='SW202')
e['region']=[round(v*1000) for v in q['F_reserve_mm']]
d.update(scope='All238physical footprints, corrected camera connector, STOP at25/19mm, unchanged window/body/straps; all other model constraints retained.',
    control_interface_file=str((M/'interface.json').relative_to(R)),control_review_board=str((O/'rehber-nrf-controls-review.kicad_pcb').relative_to(R)),
    native_centered_refs=['SW201','SW202'],native_centered_scope='Place these footprint origins at the member rectangle centre; expanded guide rectangle is not the native courtyard origin.',
    full_fit_proven=False)
for f in [BASE/'problem.json',M/'interface.json',M/'rehber_controls.scad',O/'rehber-nrf-controls-review.kicad_pcb',Path(__file__)]:d['source_sha256'][str(f.relative_to(R))]=sha(f)
dump(O/'problem.json',d)
h=read(BASE/'initial-hint.json');pose=next(v for v in h['placements'] if v['ref']=='SW202');pose.update(q['anchor'])
h['problem_sha256']=sha(O/'problem.json');h['scope']='Updated STOP anchor only; otherwise unchanged invalid full-board hint.';dump(O/'initial-hint.json',h)
for part in ['base','lid','board','caps','guides','supports']:
    run=subprocess.run(['openscad','-o',str(M/(part+'.stl')),'-D','part="'+part+'"',str(M/'rehber_controls.scad')],capture_output=True,text=True)
    assert run.returncode==0 and 'ERROR' not in run.stderr and 'WARNING' not in run.stderr,(part,run.stderr)
print('STOP relocated43/22.9 ->25/19mm in case, native238part PCB and entire185entry model. Window/body/straps unchanged.')
