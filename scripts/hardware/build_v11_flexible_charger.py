#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native audit of five U1 shapes and additive options for the full placement model."""
from pathlib import Path
import copy,hashlib,json,math,re,uuid
import pcbnew as p
from placement_rectangles import overlaps
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/lte-inductor-2520';D=R/'hardware/v10/research/hard-functional-clusters';O=R/'hardware/v10/research/charger-flexible-bootstrap'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
write=lambda f,d:f.write_text(json.dumps(d,indent=2)+'\n')
local=json.loads((O/'local/problem.json').read_text());assert sha(S/'rehber-pico1.kicad_pcb')==local['source_sha256']
b=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
refs={a['ref'] for a in local['parts']};assert refs=={'U1','L1','C1','C2','C3','C4','C5','C6','C7','C25'}
def court(f):
 layer=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd
 bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 v=[min(a.GetLeft() for a in bs),min(a.GetTop() for a in bs),max(a.GetRight() for a in bs),max(a.GetBottom() for a in bs)]
 return [n//1000-2 if i<2 else -(-n//1000)+2 for i,n in enumerate(v)]
def shape(sol,side,turn):
 copies={}
 for row in sol['positions']:
  f=fps[row['ref']].Duplicate();b.Add(f)
  if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
  if row['side']=='B':f.Flip(f.GetPosition(),False)
  f.SetOrientationDegrees(row['angle']);f.SetPosition(p.VECTOR2I(p.FromMM(row['x_mm']),p.FromMM(row['y_mm'])))
  if side=='B':f.Flip(p.VECTOR2I(0,0),False)
  if turn:f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(90*turn,p.DEGREES_T))
  copies[row['ref']]=f
 boxes={r:court(f) for r,f in copies.items()};xmin=min(a[0] for a in boxes.values());ymin=min(a[1] for a in boxes.values());xmax=max(a[2] for a in boxes.values());ymax=max(a[3] for a in boxes.values())
 members=[]
 for r,f in copies.items():
  a=boxes[r];members.append(dict(ref=r,rect=[a[0]-xmin,a[1]-ymin,a[2]-xmin,a[3]-ymin],side=('F' if f.GetLayer()==p.F_Cu else 'B'),absolute_angle=f.GetOrientationDegrees(),cell_parent='U1',kind='native courtyard with stroke and2um guard',rotate_relative=False))
 for i,a in enumerate(members):
  for c in members[:i]:assert a['side']!=c['side'] or not overlaps(a['rect'],c['rect']),(a,c)
 checks=[]
 for rule in local['pairs']:
  aps=[q for q in copies[rule['from_ref']].Pads() if q.GetNumber() in rule['from_pins']];cp=next(q for q in copies[rule['to_ref']].Pads() if q.GetNumber()==rule['to_pin'])
  assert aps and all(q.GetNetname()==cp.GetNetname()==rule['net'] for q in aps)
  assert (copies[rule['from_ref']].GetLayer()!=copies[rule['to_ref']].GetLayer())==rule['opposite_face']
  distance=min(math.hypot(p.ToMM(q.GetPosition().x-cp.GetPosition().x),p.ToMM(q.GetPosition().y-cp.GetPosition().y)) for q in aps)
  assert distance<=rule['XY_limit_mm'];checks.append(dict(rule=rule,distance_mm=distance))
 result=dict(side=side,rotation=turn,w=xmax-xmin,h=ymax-ymin,members=members,shadows=[])
 for f in copies.values():b.DeleteNative(f)
 return result,checks,[xmin/1000,ymin/1000,xmax/1000,ymax/1000]
d=json.loads((D/'whole-board-cp/problem.json').read_text());before=copy.deepcopy(d);entry=next(e for e in d['entries'] if e['ref']=='U1');assert len(entry['options'])==8
assert not any(v.get('entry')=='U1' for v in d['functional_points'].values())
audit=[];allfiles=sorted((O/'local').glob('shape-*.json'));files=[f for f in allfiles if json.loads(f.read_text())['status'] in ['FEASIBLE','OPTIMAL']]
for path in files:
 sol=json.loads(path.read_text());assert sol['status'] in ['FEASIBLE','OPTIMAL'];assert sol['problem_sha256']==sha(O/'local/problem.json');assert sol['native_source_sha256']==sha(S/'rehber-pico1.kicad_pcb')
 for side in ['F','B']:
  for turn in range(4):
   option,checks,bounds=shape(sol,side,turn)
   if side=='F' and turn==0:assert all(abs(a-c)<1e-8 for a,c in zip(bounds,sol['bounds_mm']))
   index=len(entry['options']);option['local_shape']=path.stem;entry['options'].append(option)
   area=sum((v['rect'][2]-v['rect'][0])*(v['rect'][3]-v['rect'][1]) for v in option['members'])/1e6
   assert abs(area-sum((v['rect'][2]-v['rect'][0])*(v['rect'][3]-v['rect'][1]) for v in entry['options'][0]['members'])/1e6)<1e-9
   audit.append(dict(option=index,shape=path.stem,side=side,rotation=turn,pair_checks=checks,bounds_mm=bounds,reserved_area_mm2=area))
assert len(audit)==40
assert [e for e in before['entries'] if e['ref']!='U1']==[e for e in d['entries'] if e['ref']!='U1']
assert entry['options'][:8]==next(e for e in before['entries'] if e['ref']=='U1')['options']
# Retain all prior hints unchanged: adding choices never invalidates the seed.
cp=O/'whole-board-cp';cp.mkdir(exist_ok=True)
d.update(scope='All183entries/128requiredRCs; five native U1 shape alternatives added; no power/full-fit approval.',full_fit_proven=False)
sources=[Path(__file__),R/'scripts/hardware/export_v11_flexible_charger.py',R/'scripts/common/solve_v11_flexible_charger.py',D/'whole-board-cp/problem.json',O/'local/problem.json',*allfiles]
d['source_sha256'].update({str(f.relative_to(R)):sha(f) for f in sources})
write(cp/'problem.json',d)
h=json.loads((D/'whole-board-cp/full-hint.json').read_text())
for k in ['violations','score','iterations','source_sha256']:h.pop(k,None)
h.update(problem_sha256=sha(cp/'problem.json'),status='UNVALIDATED_FULL_HINT',applied=False,full_fit_proven=False,source_sha256={str(D.relative_to(R))+'/whole-board-cp/full-hint.json':sha(D/'whole-board-cp/full-hint.json')})
write(cp/'initial-hint.json',h)
# Standalone KiCad gallery: one F-side native group per shape, actual pin nets retained.
g=p.BOARD();netmap={}
for idx,path in enumerate(files):
 sol=json.loads(path.read_text());origin=p.VECTOR2I(p.FromMM(15+idx*20),p.FromMM(20))
 for row in sol['positions']:
  f=fps[row['ref']].Duplicate();g.Add(f)
  if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
  if row['side']=='B':f.Flip(f.GetPosition(),False)
  f.SetOrientationDegrees(row['angle']);f.SetPosition(p.VECTOR2I(origin.x+p.FromMM(row['x_mm']),origin.y+p.FromMM(row['y_mm'])))
  f.Reference().SetVisible(False);f.Value().SetVisible(False)
  text=p.PCB_TEXT(g);text.SetText(row['ref']);text.SetPosition(f.GetPosition());text.SetTextSize(p.VECTOR2I(p.FromMM(.25),p.FromMM(.25)));text.SetLayer(p.Dwgs_User);g.Add(text)
  for pad in f.Pads():
   name=pad.GetNetname()
   if name not in netmap:netmap[name]=p.NETINFO_ITEM(g,name);g.Add(netmap[name])
   pad.SetNet(netmap[name])
 label=p.PCB_TEXT(g);label.SetText('U1 '+str(idx+1)+' / C1 OPPOSITE FACE');label.SetPosition(p.VECTOR2I(origin.x,p.FromMM(11)));label.SetTextSize(p.VECTOR2I(p.FromMM(.45),p.FromMM(.45)));label.SetLayer(p.Dwgs_User);g.Add(label)
p.SaveBoard(str(O/'u1-shapes-review.kicad_pcb'),g)
path=O/'u1-shapes-review.kicad_pcb';path.write_text(re.sub(r'\(uuid "[^"]+"\)',lambda _: '(uuid "'+str(uuid.uuid4())+'")',path.read_text()))
# Repeated references are intentional in this gallery; it is not an electrical PCB.
report=dict(status='PASS_LOCAL_GEOMETRY_AND_PINS',variants=audit,added_options=40,total_U1_options=48,entries=183,independent_required_RC=128,twelve_local_rules_unchanged=True,C1_opposite_U1_preserved=True,other_entries_unchanged=True,original_eight_options_retained=True,full_fit_proven=False,power_qualified=False,applied_to_main_board=False,gallery_repeated_references_intentional=True,source_sha256={str(f.relative_to(R)):sha(f) for f in sources})
write(O/'local-check.json',report)
print('40 native variants: no internal courtyard collisions,480 pin checks; original183 entries and8U1options preserved')
