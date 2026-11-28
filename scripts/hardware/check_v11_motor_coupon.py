#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check actual coupon nets, retained source lands and DRC scope; render native copper."""
from pathlib import Path
import hashlib,json,math,html
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/motor-dqn-candidate'
bp=O/'motor-bypass-coupon.kicad_pcb';b=p.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()};assert set(fps)=={'U501','C502','C501'}
source=p.LoadBoard(str(O/'rehber-pico1.kicad_pcb'));orig={f.GetReference():f for f in source.GetFootprints()}
for ref,f in fps.items():
 # The coupon may omit cap silk only; electrical pad geometry is exact.
 def pads(c,dx,dy):return sorted((q.GetNumber(),q.GetNetname(),q.GetPosition().x+dx,q.GetPosition().y+dy,tuple(q.GetSize()),q.GetShape(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin()) for q in c.Pads())
 assert pads(f,0,0)==pads(orig[ref],-195000000,-155000000)
 assert f.GetOrientationDegrees()==orig[ref].GetOrientationDegrees()
tracks=[t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA)];vias=[t for t in b.GetTracks() if isinstance(t,p.PCB_VIA)];assert len(tracks)==9 and len(vias)==3
for t in tracks:assert t.GetWidth() in [150000,200000] and t.GetLayer()==p.F_Cu and t.GetNetname() in ['GND','MOTOR_3V0','SYS']
for v in vias:assert v.GetDrillValue()==200000 and v.GetWidth(p.F_Cu)==400000 and v.GetNetname()=='GND'
for net,ref,pin in [('MOTOR_3V0','C502','1'),('SYS','C501','4')]:
 t=next(t for t in tracks if t.GetNetname()==net and t.GetWidth()==200000)
 a=next(q for q in fps['U501'].Pads() if q.GetNumber()==pin);z=next(q for q in fps[ref].Pads() if q.GetNumber()=='1')
 assert {tuple(t.GetStart()),tuple(t.GetEnd())}=={tuple(a.GetPosition()),tuple(z.GetPosition())}
# Endpoint graph checks verify EN/IN and all ground pads reach the intended
# local network; DRC alone cannot detect a deliberately omitted endpoint.
for net in ['SYS','MOTOR_3V0','GND']:
 edges={}
 for t in tracks:
  if t.GetNetname()!=net:continue
  a,z=tuple(t.GetStart()),tuple(t.GetEnd());edges.setdefault(a,set()).add(z);edges.setdefault(z,set()).add(a)
 if net=='GND':
  vv=[tuple(v.GetPosition()) for v in vias]
  for a in vv:edges.setdefault(a,set()).update(vv)
 points={tuple(q.GetPosition()) for f in fps.values() for q in f.Pads() if q.GetNumber() and q.GetNetname()==net}
 seen=set();todo=[next(iter(points))]
 while todo:
  a=todo.pop()
  if a in seen:continue
  seen.add(a);todo.extend(edges.get(a,set())-seen)
 assert points<=seen,net
zones=list(b.Zones());assert len(zones)==1 and zones[0].GetLayer()==p.B_Cu and zones[0].GetNetname()=='GND' and zones[0].IsFilled()
drc=json.loads((O/'reports/coupon-drc.json').read_text());assert not drc['violations'] and not drc['unconnected_items']
proj=json.loads((O/'motor-bypass-coupon.kicad_pro').read_text());assert not proj['board']['design_settings']['drc_exclusions']
assert next(n for n in proj['net_settings']['classes'] if n['name']=='Default')['clearance']==.2
# Verify each model orientation using native KiCad transforms of markers
# copied from actual via positions, relative to the native EP anchor.
problem=json.loads((O/'whole-board-cp/problem.json').read_text())
manifest=json.loads((O/'manifest.json').read_text())
entry=next(e for e in problem['entries'] if e['ref']=='U501')
for option,info in zip(entry['options'],manifest['group_options']):
 marker=fps['U501'].Duplicate()
 for i,v in enumerate(vias):
  pad=p.PAD(marker);pad.SetNumber('V'+str(i));pad.SetPosition(v.GetPosition());marker.Add(pad)
 center=p.VECTOR2I(p.FromMM(20),p.FromMM(20))
 if option['side']=='B':marker.Flip(center,False)
 marker.Rotate(center,p.EDA_ANGLE(option['rotation']*90,p.DEGREES_T))
 anchor=next(q for q in marker.Pads() if q.GetNumber()=='5').GetPosition()
 ax,ay=info['U501']['pads']['5']['xy_um']
 expected=[]
 for pad in marker.Pads():
  if pad.GetNumber().startswith('V'):
   x=round((pad.GetPosition().x-anchor.x)/1000)+ax;y=round((pad.GetPosition().y-anchor.y)/1000)+ay
   expected.append([x-402,y-402,x+402,y+402])
 opposite=[s for s in option['shadows'] if s['side']!=option['side']]
 assert sorted(s['rect'] for s in opposite)==sorted(expected)
 front=option['members']+[s for s in option['shadows'] if s['side']==option['side']]
 assert sum((s['rect'][2]-s['rect'][0])*(s['rect'][3]-s['rect'][1]) for s in front)==option['w']*option['h']
 for i,a in enumerate(front):
  for z in front[i+1:]:
   aa=a['rect'];zz=z['rect'];assert min(aa[2],zz[2])<=max(aa[0],zz[0]) or min(aa[3],zz[3])<=max(aa[1],zz[1])
assert fps['U501'].GetLocalClearance()==100000
assert proj['board']['design_settings']['rules']['min_clearance']==.1
# Every actual front track/via, including its copper clearance, stays inside
# the fully reserved group rectangle. Native group location is staging-only.
option=entry['options'][0];origin=manifest['group_options'][0]['U501']['pads']['5']['xy_um']
for t in tracks+vias:
 points=[t.GetPosition()] if isinstance(t,p.PCB_VIA) else [t.GetStart(),t.GetEnd()]
 width=t.GetWidth(p.F_Cu) if isinstance(t,p.PCB_VIA) else t.GetWidth()
 for pos in points:
  x=(pos.x-20000000)/1000+origin[0];y=(pos.y-20000000)/1000+origin[1];r=width/2000+200
  assert r<=x<=option['w']-r and r<=y<=option['h']-r
r=dict(scope='Three-part motor regulator local circuit only; SYS input, MOTOR_3V0 load and GND mainboard attachment not routed here.',components=3,tracks=9,through_vias=3,ground_plane='B.Cu',default_clearance_mm=.2,U501_local_clearance_mm=.1,track_mm=[.15,.2],via_diameter_mm=.4,via_drill_mm=.2,source_pad_geometry_preserved=True,
 DRC_violations=0,DRC_unconnected=0,DRC_exclusions=0,all8_native_orientations_via_shadows_verified=True,full_front_route_corridor_reserved=True,local_EN_and_EP_ground_connectivity_verified=True,
 ground_plane_connection_to_mainboard_qualified=False,full_fit_proven=False,physical_test=False,assembly_qualified=False,current_and_thermal_qualified=False,
 sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [bp,O/'reports/coupon-drc.json',O/'motor-bypass-coupon.kicad_pro',O/'RehberMotorSmall.pretty/C_0603_1608Metric_NoSilk.kicad_mod',Path(__file__),R/'scripts/hardware/build_v11_motor_coupon.py']})
(O/'reports/coupon-check.json').write_text(json.dumps(r,indent=2)+'\n')
print('Motor coupon: pad parity,9tracks/3vias,EN/EP connectivity,8orientation corridor/via guards,DRC0/0 PASS')
