#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native6-microvia EX1 escape; isolated, conditional fabrication study."""
from pathlib import Path
import hashlib,json,shutil,subprocess
import pcbnew as p

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'hardware/v10/research/nrf9151-compact-io'
OUT=ROOT/'hardware/v10/research/nrf9151-compact-io-escape'
OUT.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
name='compact-io-escape';sources=[SRC/'compact-io-review.kicad_pcb',SRC/'compact-io-review.kicad_pro',SRC/'review.json',Path(__file__)]
before={str(f.relative_to(ROOT)):sha(f) for f in sources}
old=p.LoadBoard(str(SRC/'compact-io-review.kicad_pcb'))
b=p.BOARD();b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(p.FromMM(.6))
f=next(f for f in old.GetFootprints() if f.GetReference()=='U101').Duplicate()
f.SetPosition(p.VECTOR2I(p.FromMM(10),p.FromMM(10)));f.Reference().SetVisible(False);b.Add(f)
netobjects={}
for a in f.Pads():
 name_net=a.GetNetname().removeprefix('NEW_')
 if not name_net:a.SetNetCode(0);continue
 if name_net not in netobjects:netobjects[name_net]=p.NETINFO_ITEM(b,name_net);b.Add(netobjects[name_net])
 a.SetNet(netobjects[name_net])
pads={a.GetNumber():a for a in f.Pads()}
groupname='PCAL6416AEX1_HDI_BREAKOUT';g=p.PCB_GROUP(b);g.SetName(groupname);b.Add(g)
inner={'B3':[(0,-3)],'B4':[(1.5,-.4),(3,-1.1)],'C2':[(-3,0)],
       'C3':[(1.5,0),(3,.8)],'D2':[(-.4,1.5),(-.9,3)],'D4':[(.4,1.5),(.9,3)]}
port_lib=OUT/'RehberPorts.pretty';port_lib.mkdir(exist_ok=True)
for mod,diameter in [('LocalPort',.2),('ViaPort',.7)]:
 (port_lib/(mod+'.kicad_mod')).write_text(f'''(footprint "{mod}" (version 20241229) (generator "pcbnew") (layer "F.Cu")
 (attr smd exclude_from_bom exclude_from_pos_files)
 (property "Reference" "PORT" (at 0 -1) (layer "F.Fab") (hide yes) (effects (font (size .8 .8) (thickness .12))))
 (property "Value" "LOCAL_ROUTING_PORT" (at 0 1) (layer "F.Fab") (hide yes) (effects (font (size .8 .8) (thickness .12))))
 (pad "1" smd circle (at 0 0) (size {diameter} {diameter}) (layers "F.Cu" "F.Mask") (solder_mask_margin 0)))
''')
rows=[]
for number,a in pads.items():
 if not a.GetNetname():continue
 x=(a.GetPosition().x-p.FromMM(10))/1e6;y=(a.GetPosition().y-p.FromMM(10))/1e6
 if number in inner:
  v=p.PCB_VIA(b);v.SetPosition(a.GetPosition());v.SetViaType(p.VIATYPE_MICROVIA)
  v.SetLayerPair(p.F_Cu,p.In1_Cu);v.SetWidth(p.F_Cu,p.FromMM(.25));v.SetDrill(p.FromMM(.1));v.SetNet(a.GetNet())
  b.Add(v);g.AddItem(v);layer=p.In1_Cu;points=inner[number];end=points[-1]
 else:
  layer=p.F_Cu
  if number.startswith('A'):end=(x,-2)
  elif number.startswith('E'):end=(x,2)
  elif number.endswith('1'):end=(-2,y)
  elif number.endswith('5'):end=(2,y)
  else:raise AssertionError(number)
  points=[end]
 start=a.GetPosition();track_ids=[]
 for point in points:
  track=p.PCB_TRACK(b);track.SetStart(start);track.SetEnd(p.VECTOR2I(p.FromMM(10+point[0]),p.FromMM(10+point[1])))
  track.SetWidth(p.FromMM(.1));track.SetLayer(layer);track.SetNet(a.GetNet());b.Add(track)
  track_ids.append(str(track.m_Uuid.AsString()));start=track.GetEnd()
 port=p.FootprintLoad(str(port_lib),'ViaPort' if number in inner else 'LocalPort')
 port.SetReference('P_'+number);port.SetPosition(start);port.SetFPID(p.LIB_ID('RehberPorts','ViaPort' if number in inner else 'LocalPort'));b.Add(port)
 next(iter(port.Pads())).SetNet(a.GetNet())
 if number in inner:
  outer=p.PCB_VIA(b);outer.SetPosition(start);outer.SetViaType(p.VIATYPE_THROUGH);outer.SetLayerPair(p.F_Cu,p.B_Cu)
  outer.SetWidth(p.F_Cu,p.FromMM(.6));outer.SetDrill(p.FromMM(.3));outer.SetNet(a.GetNet());b.Add(outer)
 rows.append(dict(pad=number,net=a.GetNetname(),layer=p.LayerName(layer),end_relative_mm=list(end),track_uuids=track_ids,microvia=number in inner,port_reference='P_'+number))
for start,end in [((6,6),(14,6)),((14,6),(14,14)),((14,14),(6,14)),((6,14),(6,6))]:
 s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_SEGMENT);s.SetLayer(p.Edge_Cuts);s.SetWidth(p.FromMM(.05));s.SetStart(p.VECTOR2I(*(p.FromMM(v) for v in start)));s.SetEnd(p.VECTOR2I(*(p.FromMM(v) for v in end)));b.Add(s)
path=OUT/(name+'.kicad_pcb');p.SaveBoard(str(path),b)
project=read(SRC/'compact-io-review.kicad_pro')
# Retain all prior default clearances, edge limits, annular/hole constraints.
(OUT/(name+'.kicad_pro')).write_text(json.dumps(project,indent=2)+'\n')
pad="A.Type == 'Pad' && A.memberOfFootprint('U101')"
via=f"A.isMicroVia() && A.memberOfGroup('{groupname}')"
pair="(A.Type == 'Pad' && A.memberOfFootprint('U101') && B.isMicroVia() && B.memberOfGroup('PCAL6416AEX1_HDI_BREAKOUT')) || (B.Type == 'Pad' && B.memberOfFootprint('U101') && A.isMicroVia() && A.memberOfGroup('PCAL6416AEX1_HDI_BREAKOUT')) || (A.isMicroVia() && B.isMicroVia() && A.memberOfGroup('PCAL6416AEX1_HDI_BREAKOUT') && B.memberOfGroup('PCAL6416AEX1_HDI_BREAKOUT'))"
(OUT/(name+'.kicad_dru')).write_text(f'''(version 1)
# Conditional0.1mm laser holes, filled and capped. No track/other-part relaxation.
(rule "EX1 internal pad pairs"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U101') && B.memberOfFootprint('U101')")
 (constraint clearance (min 0.15mm)))
(rule "EX1 pad/microvia or local microvia pairs"
 (condition "{pair}") (constraint clearance (min 0.15mm))
 (constraint hole_clearance (min 0.2mm)))
(rule "Six EX1 microvia rings"
 (condition "{via}") (constraint annular_width (min 0.075mm))
 (constraint via_diameter (min 0.25mm)))
''')
shutil.copytree(SRC/'RehberCompactIO.pretty',OUT/'RehberCompactIO.pretty',dirs_exist_ok=True)
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "RehberCompactIO") (type "KiCad") (uri "${KIPRJMOD}/RehberCompactIO.pretty") (options "") (descr "Conditional EX1 escape")) (lib (name "RehberPorts") (type "KiCad") (uri "${KIPRJMOD}/RehberPorts.pretty") (options "") (descr "Local study ports, not product parts")))\n')
run=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(OUT/'drc.json'),str(path)],capture_output=True,text=True);assert run.returncode==0,run.stderr
drc=read(OUT/'drc.json');check=p.LoadBoard(str(path));assert len(list(check.GetFootprints()))==22
via_items=[t for t in check.GetTracks() if isinstance(t,p.PCB_VIA)]
tracks=[t for t in check.GetTracks() if not isinstance(t,p.PCB_VIA)]
assert len(via_items)==12 and len(tracks)==25
c=check.GetConnectivity();checked=[];items={t.m_Uuid.AsString():t for t in check.GetTracks()}
connected=lambda item:[items[t.m_Uuid.AsString()] for t in c.GetConnectedTracks(item)]
chip=next(f for f in check.GetFootprints() if f.GetReference()=='U101')
for a in chip.Pads():
 if not a.GetNetname():continue
 adjacent=connected(a);local_v=[t for t in adjacent if isinstance(t,p.PCB_VIA)]
 if a.GetNumber() in inner:
  assert len(local_v)==1,a.GetNumber();v=local_v[0]
  assert v.GetViaType()==p.VIATYPE_MICROVIA and v.TopLayer()==p.F_Cu and v.BottomLayer()==p.In1_Cu
  assert v.GetWidth(p.F_Cu)==p.FromMM(.25) and v.GetDrill()==p.FromMM(.1)
  escaped=[t for t in connected(v) if not isinstance(t,p.PCB_VIA) and t.GetLayer()==p.In1_Cu]
 else:
  assert not local_v
  escaped=[t for t in adjacent if not isinstance(t,p.PCB_VIA) and t.GetLayer()==p.F_Cu]
 assert len(escaped)==1 and escaped[0].GetNetname()==a.GetNetname(),a.GetNumber()
 assert escaped[0].GetWidth()==p.FromMM(.1)
 reached=set();todo=adjacent[:]
 while todo:
  t=todo.pop();uid=t.m_Uuid.AsString()
  if uid in reached:continue
  reached.add(uid);assert t.GetNetname()==a.GetNetname();todo.extend(connected(t))
 route=next(r for r in rows if r['pad']==a.GetNumber())
 assert set(route['track_uuids'])=={u for u in reached if not isinstance(items[u],p.PCB_VIA)}
 port=next(f for f in check.GetFootprints() if f.GetReference()==route['port_reference'])
 port_links={t.m_Uuid.AsString() for t in connected(next(iter(port.Pads())))}
 assert port_links and port_links<=reached,a.GetNumber()
 assert len(reached)==len(route['track_uuids'])+(2 if a.GetNumber() in inner else 0)
 checked.append(dict(pad=a.GetNumber(),net=a.GetNetname(),native_pad_via_track_path=True,port_native_path=True,reachable_copper_items=len(reached)))
assert all(sha(ROOT/f)==h for f,h in before.items())
report=dict(status='NATIVE_ESCAPE_CHECKED' if not drc['violations'] else 'NATIVE_ESCAPE_DRC_REQUIRES_REPAIR',
 body_target_mm=[47,41,9.85],product_components=1,diagnostic_port_footprints=21,connected_pads=21,microvias=6,outer_port_through_vias=6,tracks=25,
 copper_layers=6,nominal_board_thickness_mm=.6,track_width_mm=.1,microvia_pad_mm=.25,microvia_hole_mm=.1,annular_ring_mm=.075,
 layers=['F.Cu','In1.Cu'],DRC_violations=len(drc['violations']),unconnected=len(drc['unconnected_items']),
 native_connectivity=checked,routes=rows,default_track_and_other_component_clearance_unchanged=True,
 required_max_outer_dielectric_mm=.1,stackup_qualified=False,filled_capped_via_in_pad_required=True,
 fabricator_accepted=False,firmware_changed=False,active_board_changed=False,full_fit_proven=False,physical_test=False,
 scope='All21 assigned pads have local escape paths and separate diagnostic routing ports; six inner signal pads use F-to-In1 laser microvias plus external through-via ports. Supply/GND pairs are not joined, capacitors/full circuit absent. Ports are not product connectors.0.6mm stackup not yet authored/approved.',
 source_sha256=before,
 sources=[dict(url='https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq',updated='2026-09-07',basis='0.1mm laser holes;filled planarized blind vias;ring>=0.075mm;hole-edge spacing>=0.24mm;AR<=1:1. Exact0.6mm stackup/0.08mm mask bridge not accepted.'),dict(url='https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html',basis='isMicroVia,memberOfGroup,annular_width,clearance and hole_clearance rules.')])
(OUT/'escape-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('Native21pad escapes,6microvias/25tracks;DRC',len(drc['violations']),'open',len(drc['unconnected_items']))
for v in drc['violations'][:8]:print(v['type'],v['description'])
