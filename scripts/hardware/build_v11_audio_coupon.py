#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Local motor supply coupon; no external input/load routing or whole-device fit."""
from pathlib import Path
import json
from kicad_sexpr import parse,child
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/audio-wlp-candidate'
def top_blocks(text):
 depth=0;quoted=False;escape=False;start=None;out=[]
 for i,c in enumerate(text):
  if quoted:
   if escape:escape=False
   elif c=='\\':escape=True
   elif c=='"':quoted=False
   continue
  if c=='"':quoted=True
  elif c=='(':
   depth+=1
   if depth==2:start=i
  elif c==')':
   if depth==2:out.append(text[start:i+1])
   depth-=1
 return out
for size in ['0603_1608','0402_1005']:
 cap_source=R/('hardware/v10/research/pico1-candidate/footprints/Capacitor_SMD.pretty/C_'+size+'Metric.kicad_mod')
 blocks=[]
 for raw in top_blocks(cap_source.read_text()):
  node=parse(raw)
  if node[0].startswith('fp_') and child(node,'layer') and child(node,'layer')[1]=='F.SilkS':continue
  blocks.append(raw)
 (O/('RehberAudioSmall.pretty/C_'+size+'Metric_NoSilk.kicad_mod')).write_text('(footprint "C_'+size+'Metric_NoSilk"\n'+'\n'.join(blocks)+'\n)\n')
source=p.LoadBoard(str(O/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in source.GetFootprints()}
b=p.BOARD();b.SetCopperLayerCount(2)
for net in sorted({q.GetNetname() for ref in ['U401','C402','C401'] for q in fps[ref].Pads() if q.GetNetname()}):b.Add(p.NETINFO_ITEM(b,net))
for ref in ['U401','C402','C401']:
 original=fps[ref]
 if ref.startswith('C'):
  capname='C_'+('0603_1608' if ref=='C401' else '0402_1005')+'Metric_NoSilk'
  c=p.FootprintLoad(str(O/'RehberAudioSmall.pretty'),capname);b.Add(c)
  c.SetReference(ref);c.SetValue(original.GetValue());c.SetFPID(p.LIB_ID('RehberAudioSmall',capname))
  c.SetOrientationDegrees(original.GetOrientationDegrees());c.SetPosition(original.GetPosition())
 else:c=original.Duplicate();b.Add(c)
 c.SetPosition(c.GetPosition()+p.VECTOR2I(p.FromMM(-195),p.FromMM(-170)))
 nets={q.GetNumber():q.GetNetname() for q in original.Pads() if q.GetNumber()}
 for q in c.Pads():
  if q.GetNumber():q.SetNet(b.FindNet(nets[q.GetNumber()]))
 c.Reference().SetVisible(False);c.Value().SetVisible(False)
fp={f.GetReference():f for f in b.GetFootprints()}
def xy(a):return p.VECTOR2I(p.FromMM(20+a[0]),p.FromMM(20+a[1]))
def track(net,start,end,width=.15):
 t=p.PCB_TRACK(b);t.SetStart(xy(start));t.SetEnd(xy(end));t.SetWidth(p.FromMM(width));t.SetLayer(p.F_Cu);t.SetNet(b.FindNet(net));b.Add(t)
# Capacitor supply pads face upwards; exact native pad locations are used.
def localpad(ref,num):
 q=next(q for q in fp[ref].Pads() if q.GetNumber()==num)
 return (p.ToMM(q.GetPosition().x)-20,p.ToMM(q.GetPosition().y)-20)
# NSMD ball entries use <=0.10mm copper; widen away from the ball.
track('SYS',(0,0),(0,-.4),.1) # B2 to A2:6dB gain without inner-ball escape
track('SYS',(0,-.4),(0,-.8),.1)
track('SYS',(0,-.8),(0,-1.1),.2)
for ref,x in [('C402',-1.6),('C401',1.8)]:
 track('SYS',(0,-1.1),(x,-1.1),.2)
 track('SYS',(x,-1.1),localpad(ref,'1'),.2)
track('GND',(0,.4),(0,.8),.1)
track('GND',(0,.8),(0,1.1),.2)
for start,end in [(localpad('C402','2'),(-1.1,.95)),(localpad('C401','2'),(1,.95))]:track('GND',start,end,.2)
for end in [(0,1.1),(-1.1,.95),(1,.95)]:
 v=p.PCB_VIA(b);v.SetPosition(xy(end));v.SetWidth(p.F_Cu,p.FromMM(.4));v.SetDrill(p.FromMM(.2));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(b.FindNet('GND'));b.Add(v)
for a,z in [((-3,-3),(3,-3)),((3,-3),(3,3)),((3,3),(-3,3)),((-3,3),(-3,-3))]:
 sh=p.PCB_SHAPE();sh.SetShape(p.SHAPE_T_SEGMENT);sh.SetStart(xy(a));sh.SetEnd(xy(z));sh.SetLayer(p.Edge_Cuts);sh.SetWidth(p.FromMM(.05));b.Add(sh)
zone=p.ZONE(b);zone.SetLayer(p.B_Cu);zone.SetNet(b.FindNet('GND'));zone.SetLocalClearance(p.FromMM(.15));zone.SetPadConnection(p.ZONE_CONNECTION_FULL);zone.SetMinThickness(p.FromMM(.15));poly=zone.Outline();poly.NewOutline()
for a in [(-2.75,-2.75),(2.75,-2.75),(2.75,2.75),(-2.75,2.75)]:v=xy(a);poly.Append(v.x,v.y)
b.Add(zone)
path=O/'audio-bypass-coupon.kicad_pcb';p.SaveBoard(str(path),b)
# KiCad's filler needs a reloaded board in this headless environment.
b=p.LoadBoard(str(path));p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(path),b)
proj=json.loads((O/'rehber-pico1.kicad_pro').read_text());rules=proj['board']['design_settings']['rules'];rules.update(min_clearance=.1,min_track_width=.1,min_via_diameter=.4,min_through_hole_diameter=.2,min_hole_clearance=.2,min_copper_edge_clearance=.25,solder_mask_min_width=.05)
proj['board']['design_settings']['drc_exclusions']=[]
(O/'audio-bypass-coupon.kicad_pro').write_text(json.dumps(proj,indent=2)+'\n')
print('Local audio3part coupon:11tracks/3vias/B-ground; external I2S/SD/output/supply excluded')
