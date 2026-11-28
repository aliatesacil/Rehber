#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Separate DFE252012F-R47M placement candidate; not power qualification."""
from pathlib import Path
import copy,csv,hashlib,json,os,re,shutil
import pcbnew as p
from kicad_sexpr import parse,emit,children
from placement_origins import allowed_origins
R=Path(__file__).resolve().parents[2]
S=R/'hardware/v10/research/camera3660-coherent-candidate'
A=R/'hardware/v10/research/aligned-controls'
O=R/'hardware/v10/research/lte-inductor-2520'
for v in [O,O/'reports',O/'whole-board-cp']:v.mkdir(parents=True,exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
rows=json.loads((S/'design.json').read_text());parts={q['ref']:q for q in rows}
lib=O/'footprints/RehberLteInductor.pretty'
source='https://pim.murata.com/asset/pim4/inductor/J(E)TE243A-0017_PDF_INDUCTOR'
parts['L2'].update(value='0.47uH DFE252012F-R47M=P2',footprint='RehberLteInductor:Murata_DFE252012F',source=source,
 note='Conditional smaller L2 candidate. Reference spec J(E)TE243A-0017D-01; 1.2mm max body; effective-L/current/thermal/transient qualification OPEN. Keep copper/vias out below core except electrodes. Not production approved.')
(O/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
changes=0
for f in S.glob('*.kicad_sch'):
 t=parse(f.read_text());dirty=False
 for sym in children(t,'symbol'):
  props={v[1]:v for v in children(sym,'property')}
  if props.get('Reference',[None,None,''])[2]=='L2':
   for key,field in [('Value','value'),('Footprint','footprint'),('Datasheet','source')]:props[key][2]=parts['L2'][field]
   dirty=True;changes+=1
 (O/f.name).write_text(emit(t)+'\n' if dirty else f.read_text())
assert changes==1
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')
for name in ['fp-lib-table','sym-lib-table']:
 t=(S/name).read_text()
 for uri in re.findall(r'\(uri "([^"]+)"\)',t):
  if '${KIPRJMOD}' in uri:
   target=Path(uri.replace('${KIPRJMOD}',str(S))).resolve()
   t=t.replace(uri,'${KIPRJMOD}/'+os.path.relpath(target,O))
 if name=='fp-lib-table':
  insert='(lib (name \"RehberLteInductor\") (type \"KiCad\") (uri \"${KIPRJMOD}/footprints/RehberLteInductor.pretty\") (options \"\") (descr \"Reviewed DFE252012F candidate\"))'
  pos=t.rfind(')');t=t[:pos]+insert+'\n'+t[pos:]
 (O/name).write_text(t)
b=p.LoadBoard(str(A/'rehber-controls-review.kicad_pcb'));assert len(b.GetTracks())==0
old=next(f for f in b.GetFootprints() if f.GetReference()=='L2')
f=p.FootprintLoad(str(lib),'Murata_DFE252012F');assert f
f.SetFPID(p.LIB_ID('RehberLteInductor','Murata_DFE252012F'));b.Add(f)
f.SetReference('L2');f.SetValue(parts['L2']['value']);f.SetPath(old.GetPath())
f.SetPosition(old.GetPosition())
if old.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
f.SetOrientationDegrees(old.GetOrientationDegrees())
nets={q.GetNumber():q.GetNet() for q in old.Pads()}
for q in f.Pads():q.SetNet(nets[q.GetNumber()])
b.DeleteNative(old)
label=p.PCB_TEXT(b);label.SetText('SMALL L2 CONDITIONAL CANDIDATE / FULL PLACEMENT AND POWER NOT QUALIFIED')
label.SetPosition(p.VECTOR2I(p.FromMM(123.5),p.FromMM(143)));label.SetTextSize(p.VECTOR2I(p.FromMM(.55),p.FromMM(.55)));label.SetLayer(p.Dwgs_User);b.Add(label)
p.SaveBoard(str(O/'rehber-pico1.kicad_pcb'),b)
with (O/'bom.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['ref','value','footprint','source','note']);w.writeheader()
 for row in rows:w.writerow({k:row.get(k,'') for k in w.fieldnames})

d=json.loads((A/'whole-board-cp/problem.json').read_text());before=copy.deepcopy(d)
e=next(e for e in d['entries'] if e['ref']=='U2');offsets=[]
assert not [v for v in d['functional_points'].values() if v.get('entry')=='U2']
for o in e['options']:
 m=next(v for v in o['members'] if v['ref']=='L2');a,c,z,t=m['rect'];x,y=(a+z)//2,(c+t)//2
 # Courtyard3.30x2.70 +.05 line stroke +.004 numerical guard.
 w,h=(2754,3354) if round(m['absolute_angle'])%180 else (3354,2754)
 m['rect']=[x-w//2,y-h//2,x+w//2,y+h//2]
 m['kind']='Murata DFE252012F courtyard, stroke,2um guard; conditional electrical candidate'
 allm=o['members']+o['shadows'];dx=min(v['rect'][0] for v in allm);dy=min(v['rect'][1] for v in allm)
 o['w']=max(v['rect'][2] for v in allm)-dx;o['h']=max(v['rect'][3] for v in allm)-dy
 for v in allm:
  a,c,z,t=v['rect'];v['rect']=[a-dx,c-dy,z-dx,t-dy]
 offsets.append([dx,dy])
d.update(scope='All241parts and128requiredRCs; aligned controls; conditional DFE252012F-R47M L2. Power and full fit NOT qualified.',native_candidate_folder=O.name,full_fit_proven=False,L2_electrically_qualified=False)
inputs=[A/'rehber-controls-review.kicad_pcb',A/'whole-board-cp/problem.json',S/'design.json',lib/'Murata_DFE252012F.kicad_mod',O/'source.json',Path(__file__)]
d['source_sha256'].update({str(f.relative_to(R)):sha(f) for f in inputs+[O/'rehber-pico1.kicad_pcb',O/'design.json']})
(O/'whole-board-cp/problem.json').write_text(json.dumps(d,indent=2)+'\n')
seed_dir=R/'hardware/v10/research/lte-small-inductor/whole-board-cp'
h=json.loads((seed_dir/'full-hint.json').read_text())
seed_model=json.loads((seed_dir/'problem.json').read_text())
seed_entry=next(v for v in seed_model['entries'] if v['ref']=='U2')
for v in h['placements']:
 if v['ref']=='U2':
  oldoption=seed_entry['options'][v['option']];newoption=e['options'][v['option']]
  oldcenter=next(q['rect'] for q in oldoption['members'] if q['ref']=='U2')
  newcenter=next(q['rect'] for q in newoption['members'] if q['ref']=='U2')
  v['x']+=(oldcenter[0]+oldcenter[2]-newcenter[0]-newcenter[2])//2
  v['y']+=(oldcenter[1]+oldcenter[3]-newcenter[1]-newcenter[3])//2
  choices=[]
  for l,t,r,bottom in allowed_origins(d,e,newoption):
   x=max(l,min(r,v['x']));y=max(t,min(bottom,v['y']))
   choices.append((abs(x-v['x'])+abs(y-v['y']),x,y))
  assert choices
  _,v['x'],v['y']=min(choices)
for k in ['violations','score','source_sha256','iterations']:h.pop(k,None)
h.update(problem_sha256=sha(O/'whole-board-cp/problem.json'),status='UNVALIDATED_FULL_HINT',full_fit_proven=False,applied=False,
 source_sha256={str(q.relative_to(R)):sha(q) for q in [seed_dir/'full-hint.json',seed_dir/'problem.json']})
(O/'whole-board-cp/initial-hint.json').write_text(json.dumps(h,indent=2)+'\n')
oldarea=sum((v['rect'][2]-v['rect'][0])*(v['rect'][3]-v['rect'][1]) for v in next(v for v in before['entries'] if v['ref']=='U2')['options'][0]['members'])/1e6
newarea=sum((v['rect'][2]-v['rect'][0])*(v['rect'][3]-v['rect'][1]) for v in e['options'][0]['members'])/1e6
manifest={'components':241,'logical_pin_nets':779,'changed_footprints':['L2'],'old_U2_group_area_mm2':oldarea,'new_U2_group_area_mm2':newarea,'reservation_reduction_mm2':oldarea-newarea,'source_sha256':{str(f.relative_to(R)):sha(f) for f in inputs},'power_qualified':False,'full_fit_proven':False,'required_firmware_folder':'release/firmware/pico1-wlp-ov3660-experimental','firmware_modified':False}
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('241parts retained; L2 changed; group reservation reduction',oldarea-newarea,'mm2; conditional only')
