#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native MCU/cap review: original intersecting hint, repaired seed, search output."""
from pathlib import Path
import hashlib,json,math,re,uuid
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/hard-functional-clusters';C=O/'whole-board-cp'
source=R/'hardware/v10/research/lte-inductor-2520/rehber-pico1.kicad_pcb';b=p.LoadBoard(str(source));original={f.GetReference():f for f in b.GetFootprints()};g=p.BOARD();nets={}
d=json.loads((C/'problem.json').read_text());es={e['ref']:e for e in d['entries']};refs=['U201','C201','C202']
def court(f):
 layer=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd;bs=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==layer]
 a=[min(v.GetLeft() for v in bs),min(v.GetTop() for v in bs),max(v.GetRight() for v in bs),max(v.GetBottom() for v in bs)]
 return [v//1000-2 if i<2 else -(-v//1000)+2 for i,v in enumerate(a)]
def text(s,x,y,size):
 t=p.PCB_TEXT(g);t.SetText(s);t.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(y)));t.SetTextSize(p.VECTOR2I(p.FromMM(size),p.FromMM(size)));t.SetLayer(p.Dwgs_User);g.Add(t)
files=[R/'hardware/v10/research/lte-flexible-power/whole-board-cp/initial-hint.json',C/'initial-hint.json',C/'full-hint.json'];checks=[]
for k,file in enumerate(files):
 h=json.loads(file.read_text());chosen={v['ref']:v for v in h['placements'] if v['ref'] in refs};origin=(10000+k*18000-min(v['x'] for v in chosen.values()),10000-min(v['y'] for v in chosen.values()));group={}
 for ref in refs:
  pose=chosen[ref];o=es[ref]['options'][pose['option']];member=o['members'][0];assert member['ref']==ref and len(o['members'])==1 and not o['shadows']
  f=original[ref].Duplicate();g.Add(f)
  if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
  if member['side']=='B':f.Flip(f.GetPosition(),False)
  f.SetOrientationDegrees(member['absolute_angle']);f.SetPosition(p.VECTOR2I(0,0));box=court(f);a,c,z,t=member['rect'];assert [box[2]-box[0],box[3]-box[1]]==[z-a,t-c]
  f.SetPosition(p.VECTOR2I((pose['x']+a+origin[0]-box[0])*1000,(pose['y']+c+origin[1]-box[1])*1000))
  assert court(f)==[pose['x']+a+origin[0],pose['y']+c+origin[1],pose['x']+z+origin[0],pose['y']+t+origin[1]]
  for q in f.Pads():
   name=q.GetNetname()
   if name not in nets:nets[name]=p.NETINFO_ITEM(g,name);g.Add(nets[name])
   q.SetNet(nets[name])
  f.Reference().SetVisible(False);f.Value().SetVisible(False);group[ref]=f;text(ref,p.ToMM(f.GetPosition().x),p.ToMM(f.GetPosition().y),.35)
 for rule in d['functional_pairs']:
  pa=d['functional_points'][rule['from']];pb=d['functional_points'][rule['to']]
  if pa.get('entry') not in refs or pb.get('entry') not in refs:continue
  aa=next(q for q in group[pa['ref']].Pads() if q.GetNumber()==pa['pin']);bb=next(q for q in group[pb['ref']].Pads() if q.GetNumber()==pb['pin']);assert aa.GetNetname()==bb.GetNetname()==rule['net']
  # Native nanometre pad coordinates, compared against rounded-model guard.
  dist=(abs(aa.GetPosition().x-bb.GetPosition().x)+abs(aa.GetPosition().y-bb.GetPosition().y))/1e6
  assert dist<=rule['max_L1_um']/1000
  checks.append(dict(view=k,rule=rule,native_L1_mm=dist))
 text(['BEFORE: COLLISION','REPAIRED SEED','SEARCH: CLUSTER CLEAR'][k],14+k*18,6,.48)
text('LOCAL REVIEW / NOT A COMPLETE PCB',32,24,.6)
# Repeated references are intentional; distinct native UUIDs are mandatory.
path=O/'mcu-cluster-review.kicad_pcb';p.SaveBoard(str(path),g);path.write_text(re.sub(r'\(uuid "[^"]+"\)',lambda _: '(uuid "'+str(uuid.uuid4())+'")',path.read_text()))
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
(O/'native-cluster-check.json').write_text(json.dumps(dict(status='PASS_NATIVE_GEOMETRY_AND_PIN_DISTANCE',gallery_parts=9,pin_checks=checks,original_view_intentionally_intersects=True,full_fit_proven=False,source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),source,C/'problem.json',*files]},gallery_sha256=sha(path)),indent=2)+'\n');print('9nativefootprints;9nativepad-distancechecks pass')
