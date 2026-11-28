#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native four-stage power placement templates; no electrical loop approval."""
from pathlib import Path
import hashlib,json,math
import pcbnew as p
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');args=ap.parse_args()
root=Path(__file__).resolve().parents[2]
out=root/('hardware/v10/research/power-groups-compact' if args.compact_charger else 'hardware/v10/research/power-groups');out.mkdir(parents=True,exist_ok=True)
source=root/'hardware/v10/research/lte-bypass-packing/joint-placement/joint-xy-review.kicad_pcb'
b=p.LoadBoard(str(source));fps={f.GetReference():f for f in b.GetFootprints()}
# ref,x,y,angle,opposite face relative to IC; dimensions never changed.
configs={
 'U1':[('U1',0,0,0,False),('L1',4.15,-.4,90,False),
       ('C1',-.6,-.5,0,True),('C2',-3,-.4,180,False),
       ('C3',-2,-2.9,90,False),('C4',.15,-3.8,0,False),
       ('C5',.85,3.4,270,False),('C6',2.5,3.4,270,False),
       ('C7',-.8,3.4,270,False),('C25',.15,-2.4,0,False)],
 'U2':[('U2',0,0,0,False),('L2',3.42,0,90,False),
       ('C8',0,-3,90,False),('C9',0,4.06,0,False),
       ('C10',3.1,4.06,0,False),('C11',-2.6,1.3,270,False),('C12',.15,2.36,270,False)],
 'U3':[('U3',0,0,0,False),('C13',-2.1,-.25,180,False),
       ('C14',.6,-2.2,90,False),('C18',2.1,0,0,False),
       ('R11',2.1,1.3,0,False),('R12',-.7,-2,90,False)],
 'U4':[('U4',0,0,0,False),('L3',2.85,-.1,180,False),
       ('C19',-2.2,-.25,180,False),('C20',2.9,-2.25,0,False),
       ('C21',.15,-2.3,0,False),('R14',.65,2,270,False)],
}
# Endpoint lists allow duplicate-numbered native copper and multi-ball supplies.
def pair(a,pins,c,cp,net,limit,opposite=False):
 return dict(from_ref=a,from_pins=pins.split(','),to_ref=c,to_pin=cp,net=net,XY_limit_mm=limit,opposite_face=opposite)
pairs=[
 pair('U1','1','C1','1','CHG_BTST',1.2,True),pair('U1','16','C1','2','CHG_SW',1.2,True),
 pair('U1','2','C2','1','CHG_REGN',1.3),pair('U1','18','C3','1','CHARGE_5V',2.0),
 pair('U1','17','C25','1','CHG_PMID',1.6),pair('U1','15','C25','2','GND',1.6),
 pair('U1','17','C4','1','CHG_PMID',3.0),pair('U1','9','C5','1','SYS',1.8),
 pair('U1','9','C6','1','SYS',2.6),pair('U1','8','C7','1','BAT_PACK',2.0),
 pair('U1','16','L1','1','CHG_SW',4.1),pair('L1','2','C6','1','SYS',2.8),
 pair('U2','A2,A3','C8','1','SYS',1.5),pair('U2','E2,E3','C9','1','PRE_3V8',3.4),
 pair('U2','E2,E3','C10','1','PRE_3V8',3.8),pair('U2','E2,E3','C11','1','PRE_3V8',2.7),
 pair('U2','E2,E3','C12','1','PRE_3V8',1.2),pair('U2','B2,B3','L2','1','BB_LX1',3.2),
 pair('U2','D2,D3','L2','2','BB_LX2',3.2),
 pair('U3','1,2','C13','1','PRE_3V8',1.3),pair('U3','7','C14','1','LTE_CT',1.3),
 pair('U3','6','C18','1','LTE_3V8',1.2),pair('U3','5','R11','1','LTE_QOD',1.4),
 pair('U3','8','R12','1','LTE_CONNECT',2.0),
 pair('U4','2','C19','1','SYS',1.2),pair('U4','7','L3','1','MCU_SW',1.5),
 pair('L3','2','C20','1','MCU_3V3',2.7),pair('U4','8','C20','1','MCU_3V3',2.2),
 pair('U4','8','C21','1','MCU_3V3',2.0),pair('U4','5','R14','1','MCU_VSET',1.6),
]
def box(f):
 layer=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd
 bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 v=[min(a.GetLeft() for a in bs),min(a.GetTop() for a in bs),max(a.GetRight() for a in bs),max(a.GetBottom() for a in bs)]
 return [n//1000-2 if i<2 else -(-n//1000)+2 for i,n in enumerate(v)]
def overlap(a,c):return a[0]<c[2] and c[0]<a[2] and a[1]<c[3] and c[1]<a[3]
def distance(a,c):return math.hypot(p.ToMM(a.GetPosition().x-c.GetPosition().x),p.ToMM(a.GetPosition().y-c.GetPosition().y))
if args.compact_charger:
 compaction_hashes={}
 for ref,directory in [('U1','charger-compaction'),('U2','u2-compaction'),('U3','u3-compaction'),('U4','u4-compaction')]:
  solution_path=root/f'hardware/v10/research/power-groups/{directory}/solution.json'
  solution=json.loads(solution_path.read_text());assert solution['status'] in ['OPTIMAL','FEASIBLE']
  assert hashlib.sha256((root/'hardware/v10/research/power-groups/gallery/power-groups-review.kicad_pcb').read_bytes()).hexdigest()==solution['native_source_sha256']
  configs[ref]=[(a['ref'],a['x_mm'],a['y_mm'],a['angle'],a['side']=='B') for a in solution['positions']]
  compaction_hashes[ref]=hashlib.sha256(solution_path.read_bytes()).hexdigest()
cells=[]
for parent,config in configs.items():
 refs={a[0] for a in config};rules=[r for r in pairs if r['from_ref'] in refs and r['to_ref'] in refs];variants={}
 for side in ['F','B']:
  for rotate in range(4):
   copies={}
   for ref,x,y,angle,opposite in config:
    f=fps[ref].Duplicate();b.Add(f)
    if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
    f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T));f.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(y)))
    if opposite:
     f.Flip(f.GetPosition(),False);f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T))
    if side=='B':f.Flip(p.VECTOR2I(0,0),False)
    if rotate:f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(90*rotate,p.DEGREES_T))
    copies[ref]=f
   boxes={ref:box(f) for ref,f in copies.items()};xmin=min(a[0] for a in boxes.values());ymin=min(a[1] for a in boxes.values());xmax=max(a[2] for a in boxes.values());ymax=max(a[3] for a in boxes.values())
   members=[]
   for ref,f in copies.items():
    a=boxes[ref];actual_side='F' if f.GetLayer()==p.F_Cu else 'B'
    members.append(dict(ref=ref,rect=[a[0]-xmin,a[1]-ymin,a[2]-xmin,a[3]-ymin],side=actual_side,absolute_angle=f.GetOrientationDegrees()))
   for i,a in enumerate(members):
    for c in members[i+1:]:assert a['side']!=c['side'] or not overlap(a['rect'],c['rect']),(parent,side,rotate,a['ref'],c['ref'])
   checks=[]
   for rule in rules:
    af,cf=copies[rule['from_ref']],copies[rule['to_ref']]
    aps=[q for q in af.Pads() if q.GetNumber() in rule['from_pins']];cp=next(q for q in cf.Pads() if q.GetNumber()==rule['to_pin'])
    assert aps and all(q.GetNetname()==rule['net']==cp.GetNetname() for q in aps),rule
    assert (af.GetLayer()!=cf.GetLayer())==rule['opposite_face']
    dist=min(distance(a,cp) for a in aps);assert dist<=rule['XY_limit_mm'],(parent,side,rotate,rule,dist)
    checks.append(dict(rule=rule,distance_mm=dist))
   variants[f'{side}:{int(rotate)}']=dict(w=xmax-xmin,h=ymax-ymin,members=members,pair_checks=checks)
   for f in copies.values():b.DeleteNative(f)
 cells.append(dict(ref=parent,members_refs=sorted(refs-{parent}),capacitors=sorted(r for r in refs if r.startswith('C')),variants=variants,pair_rules=rules))
report=dict(scope='Four power placement groups; same/opposite face geometry only, not loop/thermal/routing qualification',source_board_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),source_board=str(source.relative_to(root)),cells=cells,numeric_targets_are_design_choices=True,all_footprints_and_values_unchanged=True,bootstrap_C1_opposite_U1=True,full_fit_proven=False,physical_test=False)
if args.compact_charger:report['power_compaction_solution_sha256']=compaction_hashes
(out/'cells.json').write_text(json.dumps(report,indent=2)+'\n')
print('4 groups,32face/rotation variants;',len(pairs),'pair rules')
for cell in cells:print(cell['ref'],cell['variants']['F:0']['w']/1000,cell['variants']['F:0']['h']/1000,'mm',len(cell['members_refs'])+1,'parts')
