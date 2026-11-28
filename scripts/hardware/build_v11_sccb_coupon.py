#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Local bypass-route coupon; no external SCCB routing or whole-device fit."""
from pathlib import Path
import json
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/sccb-yzp-candidate'
source=p.LoadBoard(str(O/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in source.GetFootprints()}
b=p.BOARD();b.SetCopperLayerCount(2)
for net in sorted({q.GetNetname() for ref in ['U708','C718','C719'] for q in fps[ref].Pads() if q.GetNetname()}):b.Add(p.NETINFO_ITEM(b,net))
for ref in ['U708','C718','C719']:
 c=fps[ref].Duplicate();b.Add(c);c.SetPosition(c.GetPosition()+p.VECTOR2I(p.FromMM(-195),p.FromMM(-140)))
 for q in c.Pads():
  if q.GetNumber():q.SetNet(b.FindNet(q.GetNetname()))
fp={f.GetReference():f for f in b.GetFootprints()}
for c in fp.values():
 c.Reference().SetVisible(False);c.Value().SetVisible(False)
 for g in list(c.GraphicalItems()):
  if g.GetLayer() in [p.F_SilkS,p.B_SilkS]:c.Remove(g)
 if c.GetReference().startswith("C"):
  c.SetFPID(p.LIB_ID("RehberSccb","C_0402_1005Metric_NoSilk"))
  p.FootprintSave(str(O/"RehberSccb.pretty"),c)
def xy(a):return p.VECTOR2I(p.FromMM(20+a[0]),p.FromMM(20+a[1]))
def track(net,start,end):
 t=p.PCB_TRACK(b);t.SetStart(xy(start));t.SetEnd(xy(end));t.SetWidth(p.FromMM(.15));t.SetLayer(p.F_Cu);t.SetNet(b.FindNet(net));b.Add(t)
# No inner-ball escape is needed on this two-column array. Supply paths go
# directly outwards to the two retained100nF caps; GND uses three through vias.
track('CAM_DOVDD',(-.25,.25),(-1.3,.02));track('MCU_3V3',(.25,-.25),(1.3,-.02))
for start,end in [((-.25,-.25),(-.85,-.65)),((-1.3,.98),(-.75,.98)),((1.3,-.98),(.75,-.98))]:
 track('GND',start,end)
 v=p.PCB_VIA(b);v.SetPosition(xy(end));v.SetWidth(p.F_Cu,p.FromMM(.4));v.SetDrill(p.FromMM(.2));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(b.FindNet('GND'));b.Add(v)
for a,z in [((-3,-3),(3,-3)),((3,-3),(3,3)),((3,3),(-3,3)),((-3,3),(-3,-3))]:
 sh=p.PCB_SHAPE();sh.SetShape(p.SHAPE_T_SEGMENT);sh.SetStart(xy(a));sh.SetEnd(xy(z));sh.SetLayer(p.Edge_Cuts);sh.SetWidth(p.FromMM(.05));b.Add(sh)
zone=p.ZONE(b);zone.SetLayer(p.B_Cu);zone.SetNet(b.FindNet('GND'));zone.SetLocalClearance(p.FromMM(.15));zone.SetPadConnection(p.ZONE_CONNECTION_FULL);zone.SetMinThickness(p.FromMM(.15));poly=zone.Outline();poly.NewOutline()
for a in [(-2.75,-2.75),(2.75,-2.75),(2.75,2.75),(-2.75,2.75)]:v=xy(a);poly.Append(v.x,v.y)
b.Add(zone)
path=O/'sccb-bypass-coupon.kicad_pcb';p.SaveBoard(str(path),b)
# KiCad's filler needs a reloaded board in this headless environment.
b=p.LoadBoard(str(path));p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(path),b)
proj=json.loads((O/'rehber-pico1.kicad_pro').read_text());rules=proj['board']['design_settings']['rules'];rules.update(min_clearance=.15,min_track_width=.15,min_via_diameter=.4,min_through_hole_diameter=.2,min_hole_clearance=.2,min_copper_edge_clearance=.25,solder_mask_min_width=.05)
proj['board']['design_settings']['drc_exclusions']=[]
(O/'sccb-bypass-coupon.kicad_pro').write_text(json.dumps(proj,indent=2)+'\n')
print('Local3part bypass coupon:5tracks/3throughvias/B-ground plane; signal I/O not routed')
