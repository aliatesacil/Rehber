import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Place new host lap against actual native copper and courtyards, not empty-body inference."""
from pathlib import Path
import json,hashlib,subprocess
import pcbnew as p,numpy as np,shapely
from shapely.geometry import box,Point,LineString
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-power-host';H=O/'host';assert not(O/'review-manifest.json').exists();target=H/'rehber-v45-power-host.kicad_pcb';b=p.LoadBoard(str(target));port=next(f for f in b.GetFootprints()if f.GetReference()=='J2101');before=O/'initial-port-position.kicad_pcb';before.write_bytes(target.read_bytes());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();xy=lambda v:(p.ToMM(v.x)-100,p.ToMM(v.y)-100)
centres=np.array([(round(x,3),round(y,3))for x in np.arange(25.5,35.001,.05)for y in np.arange(8.5,12.901,.05)]);valid=np.ones(len(centres),dtype=bool);courts=[]
for f in b.GetFootprints():
 if f.GetReference()=='J2101'or f.GetLayer()!=p.F_Cu:continue
 gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==p.F_CrtYd]or[f.GetBoundingBox(False,False)];courts.append(box(min(p.ToMM(a.GetLeft())-100 for a in gs),min(p.ToMM(a.GetTop())-100 for a in gs),max(p.ToMM(a.GetRight())-100 for a in gs),max(p.ToMM(a.GetBottom())-100 for a in gs)))
cu=[]
for f in b.GetFootprints():
 if f.GetReference()=='J2101':continue
 for q in f.Pads():
  if q.IsOnLayer(p.F_Cu):
   bb=q.GetBoundingBox();cu.append((q.GetNetname(),box(p.ToMM(bb.GetLeft())-100,p.ToMM(bb.GetTop())-100,p.ToMM(bb.GetRight())-100,p.ToMM(bb.GetBottom())-100)))
for q in b.GetTracks():
 if not q.IsOnLayer(p.F_Cu):continue
 g=Point(xy(q.GetPosition())).buffer(p.ToMM(q.GetWidth(p.F_Cu))/2)if isinstance(q,p.PCB_VIA)else LineString([xy(q.GetStart()),xy(q.GetEnd())]).buffer(p.ToMM(q.GetWidth())/2);cu.append((q.GetNetname(),g))
court_union=unary_union(courts).buffer(.05);valid &=~shapely.intersects(shapely.box(centres[:,0]-.65,centres[:,1]-4.8,centres[:,0]+.65,centres[:,1]+4.8),court_union);after_court=int(valid.sum())
for pad in port.Pads():
 net=pad.GetNetname();v=(int(pad.GetNumber())-6.5)*.8;foreign=unary_union([g for n,g in cu if n!=net]).buffer(.206)
 valid &=~shapely.intersects(shapely.box(centres[:,0]-.5,centres[:,1]+v-.275,centres[:,0]+.5,centres[:,1]+v+.275),foreign)
solutions=sorted(centres[valid].tolist(),key=lambda q:(round(abs(q[0]-25.8)+.4*abs(q[1]-12.1),5),q));assert solutions,'No valid upper-bank F port candidate on modeled grid';x,y=solutions[0];port.SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)));p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(target),b);q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','drc','--format','json','--schematic-parity','-o',str(H/'drc.json'),str(target)],capture_output=True,text=True,timeout=180);(H/'drc.log').write_text(q.stdout+q.stderr);assert q.returncode==0
v=json.loads((H/'drc.json').read_text());selected=[z for z in v['violations']if any('J2101'in t['description']for t in z['items'])];assert not selected,selected
report={'status':'NEW_HOST_PORT_NATIVE_SELECTED_DRC_ZERO_NOT_ROUTED_OR_FULL_DEVICE_FIT','grid_mm':.05,'candidate_count':len(centres),'courtyard_candidates':after_court,'foreign_copper_valid_candidates':len(solutions),'chosen_anchor_body_mm':[x,y],'first10_candidates':solutions[:10],'source_rules_NOT_relaxed':True,'source_copper_and_retained_components_NOT_changed':True,'selected_J2101_native_DRC':0,'whole_host_native_DRC':len(v['violations']),'whole_host_native_unconnected_groups':len(v['unconnected_items']),'schematic_parity':len(v['schematic_parity']),'native_host_copper_items':len(b.GetTracks()),'bare_port_height0p17_mm_and_servo_clearance_NOT_physical_qualification':True,'host_port_to_net_routes_and_flex_NOT_done':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),before,O/'build-check.json',target,H/'drc.json']}};(O/'port-placement-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
