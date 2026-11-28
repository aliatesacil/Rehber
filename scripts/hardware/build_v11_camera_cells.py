#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Generate rigid TXU0104+two bypass-capacitor placement templates from KiCad."""
import argparse,hashlib,json,math
from pathlib import Path
import pcbnew as p
ap=argparse.ArgumentParser();ap.add_argument('--power-control',action='store_true');ap.add_argument('--ldo-caps',action='store_true');args=ap.parse_args()
if args.ldo_caps:args.power_control=True
root=Path(__file__).resolve().parents[2];out=root/('hardware/v10/research/camera-power-groups' if args.power_control else 'hardware/v10/research/camera-bypass');out.mkdir(parents=True,exist_ok=True)
source=root/('hardware/v10/research/camera-bypass/joint-placement/joint-xy-review.kicad_pcb' if args.power_control else 'hardware/v10/research/passive-pool/joint-placement/joint-xy-review.kicad_pcb')
if args.ldo_caps:
 out=root/'hardware/v10/research/camera-ldo-packing';out.mkdir(parents=True,exist_ok=True)
 source=root/'hardware/v10/research/camera-ldo-caps/joint-placement/joint-xy-review.kicad_pcb'
b=p.LoadBoard(str(source));fps={f.GetReference():f for f in b.GetFootprints()}
def box(f):
 layer=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd
 bs=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==layer]
 v=[min(a.GetLeft() for a in bs),min(a.GetTop() for a in bs),max(a.GetRight() for a in bs),max(a.GetBottom() for a in bs)]
 return [n//1000-2 if i<2 else -(-n//1000)+2 for i,n in enumerate(v)]
configs=[]
for index in range(4):
 configs.append(dict(ref=f'U{704+index}',caps=[f'C{710+index*2}',f'C{711+index*2}'],pins=['1','11'],positions=[(-.60,-2.32,90),(.60,-2.32,90)],limit=1.2,kind='TXU0104'))
if args.power_control:
 for index in range(3):
  configs.append(dict(ref=f'U{701+index}',caps=[f'C{701+index*3}',f'C{702+index*3}'],pins=['4','1'],positions=[(.82,-2.31,90),(-.82,-2.31,90)],limit=1.35,kind='TPS7A20 input/output'))
 configs.append(dict(ref='U708',caps=['C718','C719'],pins=['3','7'],positions=[(-3.275,.25,180),(3.275,-.25,0)],limit=1.5,kind='TCA9406'))
if args.ldo_caps:
 for config in configs:
  if config['ref'] in {'U701','U702','U703'}:
   config['positions'][1]=(-.82,-1.935,90) # preserve output-pad datum after1.55->0.80mm pad pitch change
cells=[]
for config in configs:
 u=config['ref'];caps=config['caps'];variants={} 
 for side in ['F','B']:
  for rotate in [False,True]:
   copies=[]
   for ref,x,y,angle in [(u,0,0,0)]+[(ref,*position) for ref,position in zip(caps,config['positions'])]:
    f=fps[ref].Duplicate();b.Add(f)
    if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
    f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T));f.SetPosition(p.VECTOR2I(p.FromMM(x if side=='F' else -x),p.FromMM(y)))
    if side=='B':f.Flip(f.GetPosition(),False)
    if rotate:f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(90,p.DEGREES_T))
    copies.append(f)
   boxes=[box(f) for f in copies];xmin=min(a[0] for a in boxes);ymin=min(a[1] for a in boxes)
   xmax=max(a[2] for a in boxes);ymax=max(a[3] for a in boxes)
   members=[]
   for f,a in zip(copies,boxes):members.append(dict(ref=f.GetReference(),rect=[a[0]-xmin,a[1]-ymin,a[2]-xmin,a[3]-ymin],absolute_angle=f.GetOrientationDegrees()))
   for i,rect in enumerate(boxes):
    for other in boxes[i+1:]:assert not (rect[0]<other[2] and other[0]<rect[2] and rect[1]<other[3] and other[1]<rect[3])
   distances=[]
   for cap,pin in zip(copies[1:],config['pins']):
    up=next(q for q in copies[0].Pads() if q.GetNumber()==pin);cp=next(q for q in cap.Pads() if q.GetNumber()=='1');assert up.GetNetname()==cp.GetNetname()
    distance=math.hypot(p.ToMM(up.GetPosition().x-cp.GetPosition().x),p.ToMM(up.GetPosition().y-cp.GetPosition().y));assert distance<config['limit'],(u,side,rotate,pin,[(p.ToMM(q.GetPosition().x),p.ToMM(q.GetPosition().y)) for q in (up,cp)],distance)
    distances.append(distance)
   variants[f'{side}:{int(rotate)}']=dict(w=xmax-xmin,h=ymax-ymin,members=members,power_pad_center_distances_mm=distances)
   for f in copies:b.DeleteNative(f)
 cells.append(dict(ref=u,capacitors=caps,power_pins=config['pins'],design_distance_limit_mm=config['limit'],kind=config['kind'],capacitor_values=[fps[r].GetValue() for r in caps],variants=variants))
d=dict(scope='Geometric grouping of four TXU0104 reference footprints with their eight existing100nF capacitors; no routing/impedance validation',source_board_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),source_url='https://www.ti.com/lit/ds/symlink/txu0104.pdf',source_revision='SCES937B February2025;section8.4.1,page26',manufacturer_requirement='Place bypass capacitors close to both supply pins;0.1uF recommended. No numeric distance limit stated.',design_distance_limit_mm=1.2,distance_limit_basis='Chosen geometric placement target, not a TI guaranteed electrical limit',nominal_capacitance_nF=100,capacitors_shrunk=False,courtyard_clearances_shrunk=False,capacitance_bias_qualified=False,loop_impedance_qualified=False,cells=cells)
if args.power_control:
 d.update(scope='Eight rigid camera IC groups:four translators,three LDOs and SCCB;16 supply/capacitor pairs;not routed or qualified',design_distance_limit_mm=None,nominal_capacitance_nF=None)
 d['additional_sources']=[dict(url='https://www.ti.com/lit/ds/symlink/tps7a20.pdf',revision='SBVS338H July2024',section='7.4.1',page=31,requirement='Keep input/output capacitors close; use copper for thermal performance; avoid thermal via under DQN exposed pad'),dict(url='https://www.ti.com/lit/ds/symlink/tca9406.pdf',revision='SCPS221G November2018',section='11.1',page=23,requirement='Keep supply bypass close to VCCA,VCCB and GND;short signal traces')]
 d['limitations']=['Numeric distance targets1.2/1.35/1.5mm are design choices,not manufacturer limits.','Ground return,thermal copper,actual effective capacitance and complete routing not qualified.','FFC supply bypass C703/C706/C709 not included.']
if args.ldo_caps:
 d['scope']='Eight rigid camera groups with three conditional0402 output capacitors; no electrical qualification'
 d['capacitors_shrunk']=True
 d['conditional_output_capacitors']=['C702','C705','C708']
 d['limitations'].append('TDK0402 output candidates only; effectiveC and ESR are unqualified. Input capacitors unchanged.')
(out/'cells.json').write_text(json.dumps(d,indent=2)+'\n');print(len(cells),'cells;',len(cells)*4,'face/rotation variants;',len(cells)*2,'supply pairs checked')
