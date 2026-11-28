#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native power graphs and negative local-process rule probes."""
from pathlib import Path
from collections import defaultdict
import hashlib,json,subprocess
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-joint-layout/dtq-bypass';N=O/'negative';N.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();uid=lambda x:x.m_Uuid.AsString();rows=[];files=[Path(__file__),O/'fp-lib-table']
for side in ['front','back']:
 path=O/('dtq-bypass-'+side+'.kicad_pcb');b=p.LoadBoard(str(path));conn=b.GetConnectivity();proof=[]
 assert len(list(b.GetFootprints()))==3 and len([t for t in b.GetTracks() if isinstance(t,p.PCB_VIA)])==5
 for net,count in [('GND',3),('NRF_GPIO_3V3',3),('LNA_1V8',2)]:
  tracks={uid(t):t for t in b.GetTracks() if t.GetNetname()==net};zones={uid(z):z for z in b.Zones() if z.GetNetname()==net};graph=defaultdict(set)
  for a,t in tracks.items():
   for v in conn.GetConnectedTracks(t):
    z=uid(v);assert z in tracks;graph[a].add(z);graph[z].add(a)
  for a,t in zones.items():
   layer=t.GetLayer();assert t.IsFilled() and t.GetFilledPolysList(layer).OutlineCount()==1
   for v in conn.GetConnectedTracks(t):
    z=uid(v);assert z in tracks;graph[a].add(z);graph[z].add(a)
  cluster=None;seen=0
  for f in b.GetFootprints():
   for pad in f.Pads():
    if not pad.GetNumber() or pad.GetNetname()!=net:continue
    pending=[uid(t) for t in conn.GetConnectedTracks(pad)];assert pending;reached=set()
    while pending:
     z=pending.pop()
     if z in reached:continue
     reached.add(z);pending.extend(graph[z])
    if cluster is None:cluster=reached
    assert reached==cluster,(side,net,f.GetReference(),pad.GetNumber());seen+=1
  assert seen==count;proof.append(dict(net=net,actual_pad_paths=seen,native_cluster_items=len(cluster)))
 pads={(f.GetReference(),a.GetNumber()):a.GetPosition() for f in b.GetFootprints() for a in f.Pads() if a.GetNumber()}
 anchors=[]
 for pin,cap in [('1','C921'),('6','C922')]:
  a,z=pads[('U909',pin)],pads[(cap,'1')];dist=abs(a.x-z.x)+abs(a.y-z.y);assert dist<=1498000;anchors.append(dict(chip_pin=pin,capacitor=cap,native_L1_mm=dist/1e6,project_max_with_guard_mm=1.498))
 d=read(O/(side+'-drc.json'));assert not d['violations'] and not d['unconnected_items'];rows.append(dict(side=side,power_pad_paths=proof,native_supply_proximity=anchors,DRC=0,unconnected=0))
 files += [path,path.with_suffix('.kicad_pro'),path.with_suffix('.kicad_dru'),O/(side+'-drc.json')]
(N/'fp-lib-table').write_text((O/'fp-lib-table').read_text().replace('${KIPRJMOD}/../','${KIPRJMOD}/../../'))
path=O/'dtq-bypass-front.kicad_pcb';rules=path.with_suffix('.kicad_dru').read_text();probes=[]
for name in ['without-lead-rule','shift-lead-25um','via-hole-conflict']:
 b=p.LoadBoard(str(path));dest=N/(name+'.kicad_pcb')
 if name=='shift-lead-25um':
  t=next(t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA) and t.GetStart()==p.VECTOR2I(p.FromMM(19.8),p.FromMM(20)));t.Move(p.VECTOR2I(0,p.FromMM(-.025)))
 if name=='via-hole-conflict':
  t=next(t for t in b.GetTracks() if isinstance(t,p.PCB_VIA) and t.GetPosition()==p.VECTOR2I(p.FromMM(20.82),p.FromMM(20.45)));t.SetPosition(p.VECTOR2I(p.FromMM(20.65),p.FromMM(20)))
 p.SaveBoard(str(dest),b);dest.with_suffix('.kicad_pro').write_bytes(path.with_suffix('.kicad_pro').read_bytes());dest.with_suffix('.kicad_dru').write_text(rules.split('# Only two lead segments')[0] if name=='without-lead-rule' else rules)
 drc=N/(name+'.json');res=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(drc),str(dest)],capture_output=True,text=True);assert res.returncode==0,res.stderr;d=read(drc)
 assert d['violations'],name
 if name=='without-lead-rule':assert len(d['violations'])==2 and all(v['type']=='clearance' and "0.2000" in v['description'] for v in d['violations'])
 if name=='shift-lead-25um':assert any(v['type']=='clearance' and '0.1000' in v['description'] for v in d['violations'])
 if name=='via-hole-conflict':assert any(v['type']=='hole_clearance' for v in d['violations'])
 probes.append(dict(probe=name,rejected=True,violations=len(d['violations']),types=sorted({v['type'] for v in d['violations']})))
 files += [dest,dest.with_suffix('.kicad_pro'),dest.with_suffix('.kicad_dru'),drc]
files.append(N/'fp-lib-table')
record=dict(status='TWO_NATIVE_DTQ_POWER_GRAPHS_AND_NEGATIVE_RULE_PROBES_PASS',boards=rows,probes=probes,two_lead_rule_is_conditional_process_requirement=True,internal_lead_clearance_mm=.1,all_other_track_clearance_mm=.2,hole_clearance_mm=.25,
 scope='Eight actual power/ground pad paths in each3part cell. A/B signal pads are external unrouted interfaces. Three negative native probes confirm local rule0.1mm minimum and unchanged hole0.25mm constraints. No global track rule relaxation.100um copper and five filled/planarized outer-adjacent0.25/0.1mm laser vias require fabricator qualification. Full-board escape reservations/routes not applied; no fullfit/current/thermal/assembly/runtime claim.',fabricator_accepted=False,full_fit_proven=False,physical_test=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(O/'native-check.json').write_text(json.dumps(record,indent=2)+'\n');print('Two8pad native power graphs/3negative rule probes PASS; process conditional.')
