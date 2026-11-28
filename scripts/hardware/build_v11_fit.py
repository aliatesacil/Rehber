#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native KiCad mechanical placement study, no electrical circuitry claimed."""
from pathlib import Path
import json
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v11';(out/'preview').mkdir(parents=True,exist_ok=True)
d=json.loads((root/'mechanical/v11/interface.json').read_text())
b=p.BOARD();b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(p.FromMM(d['board']['thickness']))
def pos(x,y):return p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y))
def line(a,c,layer):
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(pos(*a));s.SetEnd(pos(*c));s.SetWidth(p.FromMM(.05));s.SetLayer(layer);b.Add(s)
def poly(pts,layer):
 for a,c in zip(pts,pts[1:]+pts[:1]):line(a,c,layer)
def rect(x,y,w,h,layer):poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],layer)
def text(value,x,y,layer=p.Dwgs_User,size=.6):
 t=p.PCB_TEXT(b);t.SetText(value);t.SetPosition(pos(x,y));t.SetTextSize(p.VECTOR2I(p.FromMM(size),p.FromMM(size)));t.SetTextThickness(p.FromMM(.09));t.SetLayer(layer);b.Add(t)
poly(d['board']['outline_xy'],p.Edge_Cuts);rect(0,0,47,41,p.Eco1_User)
for a in d['items']:
 x,y,z=a['origin'];w,h,_=a['size'];layer=p.B_Fab if z<2.6 and a['ref'] not in ['BAT','HAPTIC_L','HAPTIC_R'] else p.F_Fab
 rect(x,y,w,h,layer);text(a['ref'],x+w/2,y+h/2,layer)
text('v11 / 47 x 41 x 9.85 mm / <=60 g TARGET',23.5,-6,size=.9)
text('CATALOG PART LAYOUT - NOT A FABRICATION PCB',23.5,-4,size=.75)
rect(22.2,21.25,17.3,5,p.Dwgs_User)
text('FPC R3 / z3.9..8.45 / CANDIDATE',31,25.75,size=.42)
text('L-shaped PCB z=2.6..3.2; cell in side bay',23.5,44,size=.7)
text('CAM flex/connector, cell pack tolerance, RF and complete circuit OPEN',23.5,46,size=.65)
for i,a in enumerate(d['items']):text(a['ref']+': '+a['name'],23.5,50+2*i,size=.55)
p.SaveBoard(str(out/'rehber-v11-fit.kicad_pcb'),b)
(out/'rehber-v11-fit.kicad_pro').write_text(json.dumps({'meta':{'filename':'rehber-v11-fit.kicad_pro','version':1}},indent=2)+'\n')
r=p.LoadBoard(str(out/'rehber-v11-fit.kicad_pcb'))
assert len(r.GetFootprints())==len(r.GetTracks())==0
(out/'validation.json').write_text(json.dumps(dict(file_parse_pass=True,scope='mechanical placement, no pads/nets/routes',outline_polygon_mm=d['board']['outline_xy'],board_area_mm2=abs(sum(x1*y2-x2*y1 for (x1,y1),(x2,y2) in zip(d['board']['outline_xy'],d['board']['outline_xy'][1:]+d['board']['outline_xy'][:1])))/2,electrical_design_ready=False),indent=2)+'\n')
print('KiCad mechanical study generated and reloaded')
