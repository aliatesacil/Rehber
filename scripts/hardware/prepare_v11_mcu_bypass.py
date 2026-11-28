#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Add MCU decoupling proximity to the unchanged clock/GNSS placement problem."""
from pathlib import Path
import hashlib, json, sys
import pcbnew as p

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'hardware/v10/research/functional-neighborhood'
OUT=ROOT/'hardware/v10/research/mcu-bypass-placement/whole-board-cp'
OUT.mkdir(parents=True,exist_ok=True)
problem=BASE/'whole-board-cp/problem.json'
d=json.loads(problem.read_text())
boardpath=BASE/'joint-placement/joint-xy-review.kicad_pcb'
# Use the same untransformed native inventory as the placement save stage;
# already-moved readback courts can differ by 1um after outward rounding.
packer=ROOT/'scripts/hardware/pack_v11_joint.py';sys.argv=[str(packer),'--compact-power']
ns={'__file__':str(packer)}
exec(compile(packer.read_text().split('best=None\nrequired_inside=')[0],str(packer),'exec'),ns)
b=ns['b'];fps=ns['fps']
entries={a['ref']:a for a in d['entries']}
def court(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 return [min(v.GetLeft() for v in bs)//1000,min(v.GetTop() for v in bs)//1000,
         -(-max(v.GetRight() for v in bs)//1000),-(-max(v.GetBottom() for v in bs)//1000)]
# Own project L1 targets, not distances specified by Espressif.
# C206 is the existing shared RF bulk candidate; effective capacitance,
# exact supply topology and RF/ground qualification remain separate.
rules=[('U201:20','C202:1','MCU_3V3',1500),
       ('U201:46','C203:1','MCU_3V3',1500),
       ('U201:55','C204:1','MCU_3V3',1500),
       ('U201:56','C205:1','MCU_3V3',1500),
       ('U201:2','C207:1','MCU_RF_3V3',1500),
       ('U201:3','C207:1','MCU_RF_3V3',1500),
       ('U201:29','C208:1','MCU_VDD_SPI',1500),
       ('U201:2','C206:1','MCU_RF_3V3',3000),
       ('U201:3','C206:1','MCU_RF_3V3',3000)]
points={}
for name in sorted({r[i] for r in rules for i in (0,1)}):
 ref,pin=name.split(':');f=fps[ref]
 q=next(q for q in f.Pads() if q.GetNumber()==pin)
 point=dict(ref=ref,pin=pin,net=q.GetNetname())
 if ref not in entries:
  assert any(v['ref']==ref for v in d['fixed'])
  point.update(fixed_um=[round(p.ToMM(q.GetPosition().x)*1000)-100000,round(p.ToMM(q.GetPosition().y)*1000)-100000],side=int(f.GetLayer()==p.B_Cu))
 else:
  entries[ref]['mandatory']=True;point.update(entry=ref,options=[])
  for o in entries[ref]['options']:
   member=next(m for m in o['members'] if m['ref']==ref)
   # The endpoints currently refer only to standalone parts. Reject accidental
   # group usage rather than dropping its offset or face transformation.
   assert len(o['members'])==1 and member['rect'][:2]==[0,0]
   clone=f.Duplicate();b.Add(clone)
   if ('B' if clone.GetLayer()==p.B_Cu else 'F')!=member['side']:clone.Flip(clone.GetPosition(),False)
   clone.SetOrientation(p.EDA_ANGLE(member['absolute_angle'],p.DEGREES_T))
   c=court(clone);pad=next(q for q in clone.Pads() if q.GetNumber()==pin)
   # Save stage places the rounded court 2um from the option origin. Its
   # rotated width can differ by 1um; verify containment, not nominal +4 equality.
   assert c[2]-c[0]+2<=o['w'] and c[3]-c[1]+2<=o['h'],ref
   point['options'].append(dict(offset_um=[round(p.ToMM(pad.GetPosition().x)*1000)-c[0]+2,round(p.ToMM(pad.GetPosition().y)*1000)-c[1]+2],side=int(member['side']=='B')))
   b.DeleteNative(clone)
 points[name]=point
for a,z,net,limit in rules:assert points[a]['net']==points[z]['net']==net
for name, point in points.items():
 if name in d['functional_points']:assert point==d['functional_points'][name],name
 d['functional_points'][name]=point
d['functional_pairs'].extend(dict(**{'from':a,'to':z},net=n,max_L1_um=v,same_face=True,numeric_limit_is_project_assumption=True) for a,z,n,v in rules)
d['functional_scope']='Clock/GNSS plus MCU decoupling same-face proximity only; no trace paths, ground loops, effective capacitance, RF, height or physical qualification'
d['functional_sources'].append('https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html#power-supply')
d['base_problem_sha256']=hashlib.sha256(problem.read_bytes()).hexdigest()
for path in [boardpath,ROOT/'hardware/v10/electrical/design.json',Path(__file__)]:d['source_sha256'][str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
out=OUT/'problem.json';out.write_text(json.dumps(d,indent=2)+'\n')
hint=json.loads((BASE/'whole-board-cp/verified-feasible-hint.json').read_text())
hint['problem_sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
hint['all_mandatory_present']=False;hint['feasible_for_functional_constraints']=False
hint['scope']='205/49 baseline hint only; now missing MCU mandatory capacitors and violating their proximity rules'
(OUT/'initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
print(len(rules),'pair constraints;',sum(a['mandatory'] for a in d['entries']),'mandatory entries; old hint explicitly NOT feasible')
