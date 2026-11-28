import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Clean proven unused signal vias without changing footprints, widths or native rules."""
from pathlib import Path
import json,re,hashlib,ast,math,collections,subprocess,shutil
import pcbnew as p
import numpy as np,shapely
from shapely.geometry import Point,LineString,box
from shapely.ops import unary_union
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-routing';D=O/'card';assert not(O/'review-manifest.json').exists();target=D/'rehber-merged-sim-power-routing.kicad_pcb';before=O/'routed-before-cleanup.kicad_pcb';shutil.copyfile(target,before);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
helper=R/'scripts/hardware/check_power_blade_native.py';tree=ast.parse(helper.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='graph'],type_ignores=[]),str(helper),'exec'))
def blocks(raw):
 depth=0;quote=False;escape=False;start=0
 for i,ch in enumerate(raw):
  if quote:
   if escape:escape=False
   elif ch=='\\':escape=True
   elif ch=='"':quote=False
  elif ch=='"':quote=True
  elif ch=='(':
   depth+=1
   if depth==2:start=i
  elif ch==')':
   if depth==2:yield start,i+1,raw[start:i+1]
   depth-=1
def erase(raw,ids):
 for a,z,t in reversed(list(blocks(raw))):
  uid=re.search(r'\(uuid "([^"\n]+)"\)',t)
  if(t.startswith('(via')or t.startswith('(segment'))and uid and uid.group(1)in ids:raw=raw[:a]+raw[z:]
 return raw
def semantic_ids(raw):
 edits=[];seen=collections.Counter()
 for a,z,t in blocks(raw):
  if not(t.startswith('(via')or t.startswith('(segment')):continue
  key=re.sub(r'\(uuid "[^"\n]+"\)','',t);key=' '.join(key.split());n=seen[key];seen[key]+=1;uid=ident('merged-v44/copper/'+key+'/'+str(n));edits.append((a,z,re.sub(r'\(uuid "[^"\n]+"\)',lambda m:'(uuid "'+uid+'")',t)))
 for a,z,t in reversed(edits):raw=raw[:a]+t+raw[z:]
 return raw
def load(raw,path):
 path.write_text(raw);board=p.LoadBoard(str(path));p.ZONE_FILLER(board).Fill(board.Zones());g=graph(board);assert len(g)==14 and all(len(v)==1 for v in g.values())and board.GetConnectivity().GetUnconnectedCount(False)==0,g
 return board,g
def drc():
 q=subprocess.run([cli,'pcb','drc','--format','json','--schematic-parity','-o',str(D/'drc.json'),str(target)],capture_output=True,text=True,timeout=120);(D/'drc.log').write_text(q.stdout+q.stderr);assert q.returncode==0;v=json.loads((D/'drc.json').read_text());assert not v['unconnected_items']and not v['schematic_parity'];return v
raw=semantic_ids(target.read_text());b,g=load(raw,target);p.SaveBoard(str(target),b);initial=drc();assert not[v for v in initial['violations']if v['severity']=='error'],initial
removed=[];retained=[]
for iteration in range(16):
 v=drc();ids={x['items'][0]['uuid']for x in v['violations']if x['type']in ['via_dangling','track_dangling']and'GND'not in x['items'][0]['description']}
 if not ids:break
 raw=target.read_text();nb,ng=load(erase(raw,ids),O/'cleanup-probe.kicad_pcb');p.SaveBoard(str(target),nb);removed.extend({'uuid':u,'reason':'native_dangling_copper_and_all14_pad_nets_still_connected_after_refill'}for u in sorted(ids))
else:raise AssertionError('Dangling cleanup failed to converge')
# Some core helpers are unnecessary after adaptive routing. Only remove a
# warned co-located core if the native filled-copper graph proves it redundant.
handled=set()
for iteration in range(20):
 v=drc();todo=[x for x in v['violations']if x['type']=='holes_co_located'and tuple(sorted(t['uuid']for t in x['items']))not in handled]
 if not todo:break
 row=todo[0];handled.add(tuple(sorted(t['uuid']for t in row['items'])));core=next((t['uuid']for t in row['items']if t['description'].startswith('Blind/Buried Via')),None)
 if core is None:retained.append(row);continue
 raw=target.read_text()
 try:nb,ng=load(erase(raw,{core}),O/'cleanup-probe.kicad_pcb')
 except AssertionError:retained.append(row);continue
 p.SaveBoard(str(target),nb);removed.append({'uuid':core,'reason':'warned_co_located_core_is_redundant_all14_pad_nets_still_connected_after_refill'})
else:raise AssertionError('Stack cleanup failed to converge')
# Stagger essential core holes away from the laser stack. Keep the original
# native 0.5/0.3 core via, 0.3/0.1 lasers and all global clearance rules.
relocated=[]
def stagger(row):
 raw=target.read_text();core=next(t['uuid']for t in row['items']if t['description'].startswith('Blind/Buried Via'));file=O/'stagger-probe.kicad_pcb';file.write_text(erase(raw,{core}));nb=p.LoadBoard(str(file));oldboard=p.LoadBoard(str(target));old=next(t for t in oldboard.GetTracks()if t.m_Uuid.AsString()==core);net=old.GetNetname();origin=np.array([p.ToMM(old.GetPosition().x)-100,p.ToMM(old.GetPosition().y)-100]);width=.25 if net in ['PRE_3V8','NRF_MAIN_3V8']else .2 if net=='SIM_1V8'else .15;span=[p.In2_Cu,p.In3_Cu];foreign=[]
 def xy(v):return(p.ToMM(v.x)-100,p.ToMM(v.y)-100)
 items=[q for f in nb.GetFootprints()for q in f.Pads()]+list(nb.GetTracks())
 for l in span:
  gs=[]
  for t in items:
   if t.GetNetname()==net or not t.IsOnLayer(l):continue
   if isinstance(t,p.PAD):
    bb=t.GetBoundingBox();gs.append(box(p.ToMM(bb.GetLeft())-100,p.ToMM(bb.GetTop())-100,p.ToMM(bb.GetRight())-100,p.ToMM(bb.GetBottom())-100))
   elif isinstance(t,p.PCB_VIA):gs.append(Point(xy(t.GetPosition())).buffer(p.ToMM(t.GetWidth(l))/2))
   else:gs.append(LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(p.ToMM(t.GetWidth())/2))
  foreign.append(unary_union(gs))
 candidates=np.array([(round(origin[0]/.025)*.025+a*.025,round(origin[1]/.025)*.025+c*.025)for a in range(-60,61)for c in range(-60,61)])
 mask=(candidates[:,0]>=.756)&(candidates[:,0]<=15.244)&(candidates[:,1]>=.756)&(candidates[:,1]<=5.244)&(np.linalg.norm(candidates-origin,axis=1)<=1.5)
 for g in foreign:mask &= shapely.distance(shapely.points(candidates),g)>=.456
 for v in nb.GetTracks():
  if isinstance(v,p.PCB_VIA)and any(v.IsOnLayer(l)for l in span):mask &=np.linalg.norm(candidates-np.array(xy(v.GetPosition())),axis=1)>=.15+p.ToMM(v.GetDrillValue())/2+.256
 candidates=sorted(candidates[mask].tolist(),key=lambda q:(round(float(np.linalg.norm(np.array(q)-origin)),9),q))
 for q in candidates:
  line=LineString([origin.tolist(),q])
  if any(line.distance(g)<width/2+.206 for g in foreign):continue
  v=p.PCB_VIA(nb);v.SetPosition(p.VECTOR2I(p.FromMM(100+q[0]),p.FromMM(100+q[1])));v.SetViaType(p.VIATYPE_BLIND_BURIED);v.SetLayerPair(*span);v.SetDrill(p.FromMM(.3))
  for l in [p.F_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.B_Cu]:v.SetWidth(l,p.FromMM(.5))
  v.SetNet(nb.FindNet(net));nb.Add(v)
  for l in span:
   t=p.PCB_TRACK(nb);t.SetStart(old.GetPosition());t.SetEnd(v.GetPosition());t.SetWidth(p.FromMM(width));t.SetLayer(l);t.SetNet(nb.FindNet(net));nb.Add(t)
  p.ZONE_FILLER(nb).Fill(nb.Zones());gg=graph(nb);assert all(len(a)==1 for a in gg.values())and nb.GetConnectivity().GetUnconnectedCount(False)==0
  p.SaveBoard(str(target),nb);target.write_text(semantic_ids(target.read_text()));check=drc();assert not[a for a in check['violations']if a['severity']=='error'],check
  return {'net':net,'source_core_mm':origin.tolist(),'staggered_core_mm':q,'added_two_layer_stub_width_mm':width,'all14_pad_nets_still_connected':True}
 raise AssertionError(('No legal stagger location within 1.5mm',net,origin.tolist()))
for iteration in range(20):
 warnings=[v for v in drc()['violations']if v['type']=='holes_co_located']
 if not warnings:break
 relocated.append(stagger(warnings[0]))
else:raise AssertionError('Stack staggering did not converge')
final=drc();assert not[v for v in final['violations']if v['severity']=='error'];b=p.LoadBoard(str(target));g=graph(b);assert all(len(v)==1 for v in g.values())and b.GetConnectivity().GetUnconnectedCount(False)==0
snapshot=O/'cleanup-native-drc.json';shutil.copyfile(D/'drc.json',snapshot)
report={'status':'ROUTED_CONNECTIVITY_PRESERVED_UNUSED_VIAS_CLEANED_NOT_FABRICATION_ACCEPTANCE','removed_dangling_copper':removed,'staggered_essential_cores':relocated,'pre_stagger_essential_core_warnings':retained,'final_native_violations':collections.Counter(v['type']for v in final['violations']),'native_unconnected':0,'schematic_parity':0,'all14_pad_nets_preserved_including3_NC':True,'component_poses_and_pad_UUIDs_NOT_changed':True,'track_widths_and_native_rules_NOT_relaxed':True,'semantic_copper_UUIDs':True,'native_copper_items':len(b.GetTracks()),'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),helper,R/'scripts/common/kicad_sheet_writer.py',before,O/'route-check.json',target,snapshot]}}
(O/'cleanup-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
