#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Top-layer GNSS traces outside module interior, solid bottom ground + stitching."""
from pathlib import Path
import pcbnew as p
path=Path(__file__).resolve().parents[2]/'hardware/v02/gnss/rehber.kicad_pcb'
b=p.LoadBoard(str(path))
assert not list(b.GetTracks()),'Regenerate --gnss before routing'
net={v.GetNetname():v.GetNetCode() for v in b.GetNetsByNetcode().values()}
def xy(x,y):return p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y))
def trace(n,points,w=.3):
 for a,c in zip(points,points[1:]):
  t=p.PCB_TRACK(b);t.SetStart(xy(*a));t.SetEnd(xy(*c));t.SetLayer(p.F_Cu);t.SetWidth(p.FromMM(w));t.SetNetCode(net[n]);b.Add(t)
trace('VBAT',[(18,46),(18,44),(4,44),(4,3),(24,3),(24,5.05),(25.7625,5.05)],.5)
trace('VBAT',[(24,5.05),(23,5.05),(23,6.95),(21,6.95)],.5)
trace('GPS_EN',[(23.08,46),(23.08,41),(7,41),(7,9),(24,9),(24,6.95),(25.7625,6.95)])
trace('GPS_EN',[(7,9),(7,6),(9.0875,6)])
trace('GPS_3V3',[(28.0375,5.05),(31,5.05),(31,10),(10,10),(10,23.1),(18.4,23.1)],.6)
trace('GPS_3V3',[(31,6.95),(34,6.95)],.6)
trace('GPS_3V3',[(26.9,10),(26.9,13),(25.95,13),(25.95,15),(26.9,16),(26.9,18.4)],.6)
trace('GPS_3V3',[(14.05,23.1),(14.05,21)],.6)
trace('GPS_TX',[(31.6,25),(40,25),(40,42),(25.62,42),(25.62,46)])
trace('GPS_RX',[(31.6,23.1),(43,23.1),(43,45),(28.16,45),(28.16,46)])
# Continuous bottom plane, top ground around the module. No signal routing beneath its interior.
for layer in (p.F_Cu,p.B_Cu):
 z=p.ZONE(b);z.SetLayer(layer);z.SetNetCode(net['GND']);z.SetLocalClearance(p.FromMM(.2));z.SetThermalReliefGap(p.FromMM(.25));z.SetThermalReliefSpokeWidth(p.FromMM(.3));z.SetPadConnection(p.ZONE_CONNECTION_FULL)
 z.Outline().NewOutline()
 for x,y in [(0.5,.5),(49.5,.5),(49.5,49.5),(.5,49.5)]:z.Outline().Append(xy(x,y).x,xy(x,y).y)
 b.Add(z)
# Ground pins have nearby vias; stitched perimeter doesn't cross top-side signals.
places=[(18.4,21.2),(18.4,26.9),(18.4,28.8),(21.2,31.6),(28.8,31.6),(31.6,28.8),(31.6,21.2),(28.8,18.4),(21.2,18.4)]
# Vias adjacent to, rather than in, SMT pads avoid solder wicking.
for x,y in places:
 if x<20:tx,ty=x-2,y
 elif x>30:tx,ty=x+2,y
 elif y<20:tx,ty=x,y-2
 else:tx,ty=x,y+2
 trace('GND',[(x,y),(tx,ty)],.5)
 v=p.PCB_VIA(b);v.SetPosition(xy(tx,ty));v.SetWidth(p.F_Cu,p.FromMM(.65));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNetCode(net['GND']);b.Add(v)
for x,y in [(x,y) for x in (2,48) for y in range(2,49,5)]+[(x,y) for y in (2,48) for x in range(7,48,5)]+[(25.7625,6),(21,5.05),(34,5.05),(15.95,21),(27.85,15),(10.9125,6)]:
 # Last entries are in ground pads; move them outside the footprint body.
 if (x,y)==(25.7625,6):x=23.8;y=6
 elif (x,y)==(21,5.05):x=19.5
 elif (x,y)==(34,5.05):x=35.5
 elif (x,y)==(15.95,21):x=15.95;y=19.5
 elif (x,y)==(27.85,15):x=29.5
 elif (x,y)==(10.9125,6):x=12.5
 v=p.PCB_VIA(b);v.SetPosition(xy(x,y));v.SetWidth(p.F_Cu,p.FromMM(.65));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNetCode(net['GND']);b.Add(v)
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(path),b)
print('GNSS routed; ground planes filled')
