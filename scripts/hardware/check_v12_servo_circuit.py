#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Export actual schematic netlist/ERC/DRC, then compare every board pin-net."""
from pathlib import Path
import hashlib,json,os,subprocess,xml.etree.ElementTree as E
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-camera-circuit';F=O/'full-candidate';name='rehber-v12-servo';spec=json.loads((O/'circuit-spec.json').read_text())
cad='/tmp/rehber-build-tools/kicad';exe=cad+'/usr/bin/kicad-cli'
for d in ['config','cache','data']:(Path('/tmp/rehber-lid-cli')/d).mkdir(parents=True,exist_ok=True)
prefix=['bwrap','--ro-bind','/','/','--bind',str(R),str(R),'--bind','/tmp','/tmp','--tmpfs','/usr/share','--ro-bind',cad+'/usr/share/kicad','/usr/share/kicad','--setenv','XDG_CONFIG_HOME','/tmp/rehber-lid-cli/config','--setenv','XDG_DATA_HOME','/tmp/rehber-lid-cli/data','--setenv','XDG_CACHE_HOME','/tmp/rehber-lid-cli/cache',exe]
for args in [['sch','export','netlist','--format','kicadxml','-o',str(F/'netlist.xml'),str(F/(name+'.kicad_sch'))],['sch','erc','--format','json','-o',str(F/'erc.json'),str(F/(name+'.kicad_sch'))],['pcb','drc','--format','json','-o',str(F/'drc.json'),str(F/(name+'.kicad_pcb'))]]:
 r=subprocess.run(prefix+args,capture_output=True,text=True);(O/(args[0]+'-'+args[1]+'-log.txt')).write_text(r.stdout+r.stderr);assert r.returncode==0,(args,r.stdout,r.stderr)
board=p.LoadBoard(str(F/(name+'.kicad_pcb')));fps={f.GetReference():f for f in board.GetFootprints()};assert len(fps)==spec['total_native_parts']==310
parent=p.LoadBoard(str(R/'hardware/v10/research/stm32u575-usb-vbus/full-candidate/rehber-v11-u575-usb-vbus.kicad_pcb'))
def physical(f):
 return (f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),sorted((q.GetNumber(),q.GetPosition().x,q.GetPosition().y,q.GetSize().x,q.GetSize().y,q.GetOffset().x,q.GetOffset().y,q.GetShape(),q.GetDrillSize().x,q.GetDrillSize().y)for q in f.Pads()))
for f in parent.GetFootprints():
 ref=f.GetReference();check_fp=fps[ref];assert physical(f)==physical(check_fp),ref
 oldpads=list(f.Pads());newpads=list(check_fp.Pads());assert len(oldpads)==len(newpads)
 for a,b in zip(oldpads,newpads):
  if ref=='U201' and a.GetNumber()in spec['MCU_allocation']:continue
  assert a.GetNumber()==b.GetNumber() and a.GetNetname()==b.GetNetname(),(ref,a.GetNumber())
def tracks(b):return sorted((t.GetClass(),t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetWidth(p.F_Cu)if isinstance(t,p.PCB_VIA)else t.GetWidth(),t.GetLayer(),t.GetNetname(),t.GetDrill()if isinstance(t,p.PCB_VIA)else 0)for t in b.GetTracks())
assert tracks(parent)==tracks(board)
def edges(b):return sorted((d.GetShape(),d.GetStart().x,d.GetStart().y,d.GetEnd().x,d.GetEnd().y,d.GetWidth())for d in b.GetDrawings()if d.GetLayer()==p.Edge_Cuts)
assert edges(parent)==edges(board)
x=E.parse(F/'netlist.xml').getroot();nets={}
for net in x.findall('./nets/net'):
 for node in net.findall('node'):nets[(node.get('ref'),node.get('pin'))]=net.get('name')
count=0
for f in fps.values():
 for pad in f.Pads():
  if not pad.GetNumber():continue
  key=(f.GetReference(),pad.GetNumber());actual=pad.GetNetname();expected=nets.get(key)
  if expected is not None and not expected.startswith('unconnected-'):assert actual==expected,(key,actual,expected);count+=1
  elif expected is None or expected.startswith('unconnected-'):assert not actual or actual.startswith('unconnected-'),(key,actual,expected)
for ball,item in spec['MCU_allocation'].items():assert nets[('U201',ball)]==item['net'],ball
source=json.loads((O/'footprint-sources.json').read_text())
for pad in fps['U1401'].Pads():
 n=pad.GetNumber();land=source['TPS63802_lands'][n];local=pad.GetFPRelativePosition()
 assert abs(local.x/1e6-land['center_mm'][0])<1e-6 and abs(local.y/1e6-land['center_mm'][1])<1e-6,n
 assert abs(pad.GetSize().x/1e6-land['size_mm'][0])<1e-6 and abs(pad.GetSize().y/1e6-.25)<1e-6,n
 assert abs(pad.GetRoundRectCornerRadius()/1e6-.05)<2e-6,n
assert {q.GetNumber()for q in fps['U1401'].Pads()}=={str(n)for n in range(1,11)}
ground=next(q for q in fps['U1403'].Pads()if q.GetNumber()=='9');assert [ground.GetSize().x,ground.GetSize().y]==[1500000,1750000]
rules=[z for z in board.Zones()if z.GetIsRuleArea()and z.GetDoNotAllowFootprints()and z.GetLayer()==p.F_Cu];assert rules
board.BuildConnectivity();board.GetConnectivity().RecalculateRatsnest();unrouted_graph=board.GetConnectivity().GetUnconnectedCount(False)
erc=json.loads((F/'erc.json').read_text());erc_count=sum(len(s['violations'])for s in erc['sheets']);drc=json.loads((F/'drc.json').read_text())
result=dict(status='PIN_NET_AND_REVIEW_FOOTPRINT_CHECK_PASS',parts=len(fps),added_parts=58,MCU_new_pins=12,pin_nets_checked=count,ERC=erc_count,DRC=len(drc['violations']),DRC_report_unconnected_items=len(drc['unconnected_items']),connectivity_graph_unrouted_edges=unrouted_graph,DRC_report_count_is_not_full_connectivity_count=True,previous_252_physical_pads_assigned_nets_tracks_edges_checked_after_reload=True,front_servo_footprint_keepout_enforced=True,TPS63802_all_ten_lands_checked=True,TPS3431_ground_land_checked=True,physical_test=False,firmware_bound=False,placement_valid=False,product_ready=False)
(O/'candidate-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
(O/'preview').mkdir(exist_ok=True)
for sheet in ['lid_supply','lid_interlock','lid_sense','lid_adc_isolation']:
 r=subprocess.run(prefix+['sch','export','svg','-o',str(O/'preview')+'/',str(F/(sheet+'.kicad_sch'))],capture_output=True,text=True);assert r.returncode==0,(sheet,r.stdout,r.stderr)
print('Four new native electrical sheet SVGs exported.',flush=True)
