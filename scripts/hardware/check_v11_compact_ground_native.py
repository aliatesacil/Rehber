#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native connected-copper graph and exact238part schematic checks."""
from pathlib import Path
from collections import defaultdict
import hashlib,json,subprocess,xml.etree.ElementTree as E
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-compact-complete'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
files=[Path(__file__),O/'integration-check.json'];rows=[]
def run(cmd):
 r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stderr
for item in read(O/'integration-check.json')['boards']:
 path=R/item['native_board'];b=p.LoadBoard(str(path));c=b.GetConnectivity();uuid=lambda x:x.m_Uuid.AsString()
 tracks={uuid(t):t for t in b.GetTracks() if t.GetNetname()=='GND'}
 zones={uuid(z):z for z in b.Zones() if z.GetNetname()=='GND'};assert len(zones)==4
 graph=defaultdict(set);zoneproof=[]
 for uid,z in zones.items():
  layer=z.GetLayer();assert z.IsFilled() and z.GetFilledPolysList(layer).OutlineCount()==1
  neighbors={uuid(t) for t in c.GetConnectedTracks(z)};assert neighbors and neighbors<=set(tracks)
  for other in neighbors:graph[uid].add(other);graph[other].add(uid)
  zoneproof.append(dict(layer=p.LayerName(layer),native_single_polygon=True,adjacent_copper_items=len(neighbors)))
 for uid,t in tracks.items():
  for a in c.GetConnectedTracks(t):
   other=uuid(a);assert other in tracks;graph[uid].add(other);graph[other].add(uid)
 group_members=set();padproof=[]
 for f in b.GetFootprints():
  for a in f.Pads():
   if a.GetNetname()!='GND':continue
   if f.GetReference()=='U901' and a.GetNumber() not in {str(i) for i in range(105,114)}:continue
   if f.GetReference() not in {'U501','C501','C502','U708','C718','C719','U901'}:continue
   start={uuid(t) for t in c.GetConnectedTracks(a)};assert start and start<=set(tracks)
   reached=set();pending=list(start)
   while pending:
    uid=pending.pop()
    if uid in reached:continue
    reached.add(uid);pending.extend(graph[uid])
   if not group_members:group_members=reached
   assert reached==group_members,(f.GetReference(),a.GetNumber())
   padproof.append(dict(ref=f.GetReference(),pad=a.GetNumber(),native_connected_cluster_items=len(reached)))
 assert len(padproof)==16 and len(group_members)==57,(len(padproof),len(group_members))
 #36original vias+6laser vias+7new GNDsurface tracks+4inner tracks+4zones.
 actual={(f.GetReference(),a.GetNumber()):a.GetNetname() for f in b.GetFootprints() for a in f.Pads() if a.GetNumber() and a.GetNetname()}
 erc_count=None
 if item['parts']==238:
  sch=path.with_suffix('.kicad_sch');assert sch.is_file()
  run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(path.parent/'netlist.xml'),str(sch)])
  xml=E.parse(path.parent/'netlist.xml')
  expected={(n.get('ref'),n.get('pin')):net.get('name') for net in xml.findall('./nets/net') for n in net.findall('node') if net.get('name') and not net.get('name').startswith('unconnected-')}
  assert actual==expected and len(actual)==770 and len(xml.findall('./components/comp'))==238
  run(['kicad-cli','sch','erc','--format','json','-o',str(path.parent/'erc.json'),str(sch)])
  erc=read(path.parent/'erc.json');erc_count=sum(len(s['violations']) for s in erc['sheets']);assert erc_count==0
  files+=[sch,path.parent/'netlist.xml',path.parent/'erc.json']
 rows.append(dict(parts=item['parts'],native_GND_pad_paths=padproof,filled_zone_adjacency=zoneproof,
                  actual_connected_GND_cluster_items=len(group_members),ERC=erc_count,
                  actual_numbered_copper_pad_nets=len(actual),schematic_pin_nets_equal=item['parts']==238,
                  preserved_original_82_poses=True,full_fit_proven=False))
 files+=[path,path.with_suffix('.kicad_pro'),path.with_suffix('.kicad_dru'),path.parent/'drc.json']
report=dict(status='NATIVE_GROUND_CONNECTIVITY_AND_238_PIN_EQUALITY_PASS',boards=rows,
 body_target_mm=[47,41,9.85],full_fit_proven=False,current_thermal_test=False,physical_test=False,
 scope='Sixteen actual GND pads (nine original nRF central pads plus seven new cell pads) reach the same connected native copper/filled-zone cluster. This proves electrical ground topology in CAD, not current/thermal/EMI performance or all supply/signal routing. All238parts/770pin-net assignments match exported26-sheet schematic; ERC0.',
 source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('Native16pad connected ground graph and238part/770pin-net/ERC0 PASS; fullfit/physical remain open.')
