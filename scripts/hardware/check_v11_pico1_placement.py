#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native readback: all 242 geometries/nets, placed pads and functions."""
from pathlib import Path
import argparse,hashlib,json,math
import pcbnew as p
from review_folder import select_review_folder
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/pico1-candidate';OUT=SRC/'joint-placement'
ap=argparse.ArgumentParser();ap.add_argument('--board',type=Path);ap.add_argument('--output',type=Path);ap.add_argument('--review-folder');args=ap.parse_args()
STUDY=select_review_folder(ROOT,SRC,args.review_folder);OUT=STUDY/'joint-placement'
if args.review_folder in ('service-pad-candidate','supervisor-drv-candidate'):SRC=STUDY
paths=[SRC/'rehber-pico1.kicad_pcb',args.board or OUT/'rehber-pico1-placement.kicad_pcb']
boards=[p.LoadBoard(str(v)) for v in paths];maps=[{f.GetReference():f for f in b.GetFootprints()} for b in boards];old,fps=maps
report=json.loads((OUT/'placement.json').read_text());d=json.loads((STUDY/'whole-board-cp/problem.json').read_text())
assert report['problem_sha256']==hashlib.sha256((STUDY/'whole-board-cp/problem.json').read_bytes()).hexdigest()
assert report['source_board_sha256']==hashlib.sha256(paths[0].read_bytes()).hexdigest()
assert set(old)==set(fps) and len(fps)==242
def normalized(f):
 f=f.Duplicate()
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));f.SetPosition(p.VECTOR2I(0,0))
 pads=sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),q.GetOrientationDegrees(),q.GetShape(),q.GetAttribute(),tuple(q.GetDrillSize()),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads())
 courts=sorted((g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetWidth()) for g in f.GraphicalItems() if g.GetLayer()==p.F_CrtYd)
 zones=[]
 for z in f.Zones():
  poly=z.Outline();assert not poly.HasHoles()
  outlines=[tuple(tuple(poly.COutline(i).CPoint(j)) for j in range(poly.COutline(i).PointCount())) for i in range(poly.OutlineCount())]
  zones.append((z.GetLayerSet().FmtHex(),z.GetIsRuleArea(),z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),z.GetDoNotAllowPads(),z.GetDoNotAllowCopperPour(),z.GetDoNotAllowFootprints(),outlines))
 return str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),f.GetValue(),pads,courts,zones
for ref in fps:assert normalized(old[ref])==normalized(fps[ref]),ref
assert not list(boards[1].GetTracks()) and not list(boards[1].Zones())
rows={v['ref']:v for v in report['placements']};candidates=set(report['candidate_only_refs'])
inside=set(rows)&set(fps)-candidates
assert inside==set(report['inside_native_refs']) and set(fps)-inside==set(report['staged_native_refs'])
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
def box(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==layer]
 return [min(v.GetLeft() for v in bs)/1000-100000,min(v.GetTop() for v in bs)/1000-100000,max(v.GetRight() for v in bs)/1000-100000,max(v.GetBottom() for v in bs)/1000-100000]
boxes=report['placements']+report['shadows']
for i,a in enumerate(boxes):
 for z in boxes[i+1:]:assert a['side']!=z['side'] or not overlap(a['rect'],z['rect']),(a['ref'],z['ref'])
for ref in inside:
 f=fps[ref];a=rows[ref];actual=box(f);expected=a['rect']
 assert all(0<=v<=5.01 for v in [actual[0]-expected[0],actual[1]-expected[1],expected[2]-actual[2],expected[3]-actual[3]]),(ref,actual,expected)
 assert ('B' if f.GetLayer()==p.B_Cu else 'F')==a['side']
 if a['fixed']:
  assert tuple(f.GetPosition())==tuple(old[ref].GetPosition()) and f.GetOrientationDegrees()==old[ref].GetOrientationDegrees(),ref
for ref in set(fps)-inside:assert p.ToMM(fps[ref].GetPosition().x)>=160,ref
def pad(name):
 ref,pin=name.split(':');assert ref in inside
 return next(v for v in fps[ref].Pads() if v.GetNumber()==pin)
def distance(a,b):return math.hypot(p.ToMM(a.GetPosition().x-b.GetPosition().x),p.ToMM(a.GetPosition().y-b.GetPosition().y))
functional=[]
for rule in d['functional_pairs']:
 a,z=pad(rule['from']),pad(rule['to']);assert a.GetNetname()==z.GetNetname()==rule['net'] and a.GetParent().GetLayer()==z.GetParent().GetLayer()
 l1=p.ToMM(abs(a.GetPosition().x-z.GetPosition().x)+abs(a.GetPosition().y-z.GetPosition().y));assert l1<=rule['max_L1_um']/1000
 functional.append(dict(rule,actual_L1_mm=l1))
original=json.loads((ROOT/'hardware/v10/research/pico1-candidate/whole-board-cp/problem.json').read_text())['functional_pairs']
assert d['functional_pairs'][:5]==original and len(original)==5
if args.review_folder in ('esim-mff2-placement','esim-mff2-group','service-pad-candidate','supervisor-drv-candidate'):
 assert len(functional)==(8 if args.review_folder=='supervisor-drv-candidate' else 7)
 assert {(v['from'],v['to'],v['net'],v['max_L1_um']) for v in functional[5:7]}=={('U604:8','C614:1','LTE_SIM_VDD',1500),('U604:8','C615:1','LTE_SIM_VDD',2500)}
 assert candidates=={'J2','J701'} and {'U604','C614','C615'}<=inside
 for ref in ['C614','C615']:assert pad(ref+':2').GetNetname()=='GND'
 assert pad('U604:1').GetNetname()=='GND'
else:assert len(functional)==5
if args.review_folder=='supervisor-drv-candidate':
 assert d['functional_pairs'][7]==dict(**{'from':'U202:1','to':'C210:1'},net='MCU_3V3',max_L1_um=1200,same_face=True,numeric_limit_is_project_assumption=True)
 assert {'U202','C210'}<=inside and fps['U202'].GetValue()=='TPS3808G33DRVR'
 assert fps['U202'].GetLayer()==fps['C210'].GetLayer()==p.B_Cu
 assert {q.GetNumber():q.GetNetname() for q in fps['U202'].Pads() if q.GetNumber()}=={'1':'MCU_3V3','2':'MCU_3V3','3':'','4':'MCU_MR_N','5':'GND','6':'MCU_EN','7':'GND'}
 assert pad('C210:2').GetNetname()=='GND'
baseline=json.loads((ROOT/'hardware/v10/research/front-middle-placement/joint-placement/joint-xy.json').read_text())
power=[]
for cell in baseline['power_cells']['cells']:
 for rule in cell['pair_rules']:
  aps=[pad(rule['from_ref']+':'+pin) for pin in rule['from_pins']];cp=pad(rule['to_ref']+':'+rule['to_pin'])
  assert all(v.GetNetname()==rule['net'] for v in aps+[cp])
  value=min(distance(v,cp) for v in aps);assert value<=rule['XY_limit_mm']+1e-6
  assert (aps[0].GetParent().GetLayer()!=cp.GetParent().GetLayer())==rule['opposite_face']
  power.append(dict(rule,actual_distance_mm=value))
assert len(power)==30
byto={(r['to_ref'],r['to_pin']):r['actual_distance_mm'] for r in power}
assert byto['C25','1']<byto['C4','1'] and byto['C12','1']<min(byto[ref,'1'] for ref in ['C9','C10','C11'])
camera=[]
for i,u in enumerate(['U704','U705','U706','U707']):
 for j,pin in enumerate(['1','11']):
  net=('MCU_3V3' if pin=='1' else 'CAM_DOVDD') if u=='U707' else ('CAM_DOVDD' if pin=='1' else 'MCU_3V3')
  camera.append((u,pin,f'C{710+i*2+j}',net,1.2))
for i,rail in enumerate(['CAM_DOVDD','CAM_AVDD','CAM_DVDD']):camera.extend([(f'U{701+i}','4',f'C{701+i*3}','MCU_3V3',1.35),(f'U{701+i}','1',f'C{702+i*3}',rail,1.35)])
camera.extend([('U708','3','C718','CAM_DOVDD',1.5),('U708','7','C719','MCU_3V3',1.5)])
camera_results=[]
for u,pin,c,net,limit in camera:
 a,z=pad(u+':'+pin),pad(c+':1');assert a.GetNetname()==z.GetNetname()==net and pad(c+':2').GetNetname()=='GND'
 assert a.GetParent().GetLayer()==z.GetParent().GetLayer();value=distance(a,z);assert value<=limit
 camera_results.append(dict(ic=u,pin=pin,cap=c,actual_mm=value,limit_mm=limit))
assert len(camera_results)==16
lte=[]
for ref,limit in [('C15',2.5),('C16',2.5),('C17',2.5),('C601',1.6),('C602',1.6),('C603',1.6)]:
 a=pad(ref+':1');modem=[pad('U601:'+pin) for pin in ['42','43']]
 assert a.GetParent().GetLayer()==p.B_Cu and all(v.GetParent().GetLayer()==p.F_Cu for v in modem)
 assert all(v.GetNetname()=='LTE_3V8' for v in [a]+modem) and pad(ref+':2').GetNetname()=='GND'
 value=min(distance(a,v) for v in modem);assert value<=limit;lte.append(dict(ref=ref,actual_XY_mm=value,limit_mm=limit))
assembly=baseline['assembly_constraints']
for rule in assembly['height_constraints']:
 if args.review_folder=='supervisor-drv-candidate' and rule['ref']=='U202':
  h=d['supervisor_height_screen'];assert h['part']=='TPS3808G33DRVR' and h['allowed_sides']==['B']
  assert (h['max_package_mm'],h['solder_assumed_mm'],h['B_allocation_mm'])==(.8,.15,1.4)
  assert h['max_package_mm']+h['solder_assumed_mm']<h['B_allocation_mm'] and rows['U202']['side']=='B'
 else:assert rows[rule['ref']]['side'] in rule['allowed_sides']
for rule in baseline['motor_egress_constraints']['terminations']:
 ref=rule['ref'];f=fps[ref];assert f.GetLayer()==p.B_Cu
 actual=box(f);area=[v*1000 for v in rule['region_mm']]
 assert area[0]<=actual[0]<=actual[2]<=area[2] and area[1]<=actual[1]<=actual[3]<=area[3]
 a,z=pad(ref+':1'),pad(ref+':2');assert a.GetPosition().x==z.GetPosition().x and abs(abs(p.ToMM(a.GetPosition().y-z.GetPosition().y))-2.5)<1e-6
 for q in [a,z]:assert not q.GetLayerSet().Contains(p.F_Paste) and not q.GetLayerSet().Contains(p.B_Paste)
# Check native drill shadows and RF connector centre keepouts against envelopes.
holes=0;rf=0;support=0
for sh in report['shadows']:
 f=fps[sh['ref']];assert sh['side']==('F' if f.GetLayer()==p.B_Cu else 'B')
 if sh['kind']=='RF':
  cx,cy=f.GetPosition().x/1000-100000,f.GetPosition().y/1000-100000
  w,h=(1580,1500) if round(f.GetOrientationDegrees())%180==90 else (1500,1580)
  expected=[cx-w/2,cy-h/2,cx+w/2,cy+h/2];assert all(abs(a-z)<=.001 for a,z in zip(expected,sh['rect']));rf+=1
 elif sh['kind']=='fixture_support':
  assert args.review_folder in ('service-pad-candidate','supervisor-drv-candidate') and sh['ref']=='J201'
  assert sh['rect']==rows['J201']['rect'] and len(list(f.Pads()))==6
  for q in f.Pads():assert tuple(q.GetDrillSize())==(0,0) and not q.GetLayerSet().Contains(p.F_Paste) and not q.GetLayerSet().Contains(p.B_Paste)
  support+=1
 elif sh['kind']=='hole':
  matches=[]
  for q in f.Pads():
   if not q.GetDrillSize().x:continue
   assert q.GetDrillSize().x==q.GetDrillSize().y
   rad=q.GetDrillSize().x/2000+assembly['hole_clearance_mm']*1000
   cx,cy=q.GetPosition().x/1000-100000,q.GetPosition().y/1000-100000
   matches.append(all(abs(a-z)<=1.001 for a,z in zip([cx-rad,cy-rad,cx+rad,cy+rad],sh['rect'])))
  assert sum(matches)==1;holes+=1
assert rf==3
assert (holes,support)==((0,1) if args.review_folder in ('service-pad-candidate','supervisor-drv-candidate') else (3,0))
poly=json.loads((ROOT/'mechanical/v11/interface.json').read_text())['board']['outline_xy']
def in_board(x,y):
 flag=False
 for (ax,ay),(bx,by) in zip(poly,poly[1:]+poly[:1]):
  if min(ax,bx)-1e-6<=x<=max(ax,bx)+1e-6 and min(ay,by)-1e-6<=y<=max(ay,by)+1e-6 and abs((x-ax)*(by-ay)-(y-ay)*(bx-ax))<1e-6:return True
  if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:flag=not flag
 return flag
checked=0
for ref in inside:
 for q in fps[ref].Pads():
  boxq=q.GetBoundingBox();checked+=1
  for x in [boxq.GetLeft(),boxq.GetRight()]:
   for y in [boxq.GetTop(),boxq.GetBottom()]:assert in_board(p.ToMM(x)-100,p.ToMM(y)-100),(ref,q.GetNumber(),x,y)
result=dict(scope='Native XY/pad/net and selected functional/assembly checks; not fabrication or full fit',native_geometries_and_nets_preserved=242,footprint_keepout_zones_preserved=True,inside=len(inside),staged=242-len(inside),pads_checked=checked,
 functional_pairs=functional,power_pairs=power,camera_pairs=camera_results,LTE_pairs=lte,RF_shadows_checked=rf,drill_shadows_checked=holes,fixture_support_shadows_checked=support,height_side_rules_checked=6 if args.review_folder=='supervisor-drv-candidate' else 5,motor_egress_checked=2,
 full_height_audit=False,interface_envelopes_only=sorted(candidates),routes=0,full_fit_proven=False,physical_test=False,
 board_sha256=hashlib.sha256(paths[1].read_bytes()).hexdigest(),problem_sha256=report['problem_sha256'])
(args.output or OUT/'readback-check.json').write_text(json.dumps(result,indent=2)+'\n')
print(f'242 native geometries/nets; {len(inside)} inside / {242-len(inside)} staged; {checked} pads; {len(functional)} functional,30 power,16 camera,6 LTE checks PASS')
