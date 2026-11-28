#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""KiCad mechanical block study. NO pads, pins, nets or routing; never fabricate."""
from pathlib import Path
import json,math
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v09';d=json.loads((root/'mechanical/v09/interface.json').read_text())
b=p.BOARD();b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(p.FromMM(.6))
def pos(x,y):return p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y))
def line(a,c,layer):
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(pos(*a));s.SetEnd(pos(*c));s.SetWidth(p.FromMM(.08));s.SetLayer(layer);b.Add(s)
def rect(x,y,w,h,layer):
 for a,c in [((x,y),(x+w,y)),((x+w,y),(x+w,y+h)),((x+w,y+h),(x,y+h)),((x,y+h),(x,y))]:line(a,c,layer)
def text(value,x,y,layer=p.Dwgs_User,size=.65):
 t=p.PCB_TEXT(b);t.SetText(value);t.SetPosition(pos(x,y));t.SetTextSize(p.VECTOR2I(p.FromMM(size),p.FromMM(size)));t.SetTextThickness(p.FromMM(.1));t.SetLayer(layer);b.Add(t)
# Rounded 43x37 outline: short facets preserve the actual inside-body reservation.
points=[]
for cx,cy,start in [(42.5,4.5,-90),(42.5,36.5,0),(4.5,36.5,90),(4.5,4.5,180)]:
 for step in range(17):
  a=math.radians(start+step*90/16);points.append((cx+2.5*math.cos(a),cy+2.5*math.sin(a)))
for a,c in zip(points,points[1:]+points[:1]):line(a,c,p.Edge_Cuts)
rect(0,0,47,41,p.Eco1_User)
for item in d['items']:
 x,y,z=item['origin'];w,h,depth=item['size'];layer=p.B_Fab if z<4.45 else p.F_Fab
 rect(x,y,w,h,layer);text(item['ref'],x+w/2,y+h/2,layer,.6)
text('v09 / MECHANICAL BLOCK STUDY ONLY',23.5,-5,size=1)
text('47 x 41 x 9.85 mm body / 60 g mass TARGET',23.5,-3,size=.8)
text('NO SCHEMATIC, PADS, NETS OR COPPER ROUTING',23.5,44,size=.8)
text('CAM + BAT + ANTENNAS + HAPTICS UNSOURCED',23.5,46,size=.8)
text('PCB 43 x 37 x 0.6 / 6 layers proposed',23.5,48,size=.8)
for k,item in enumerate(d['items']):text(item['ref']+': '+item['name'],26,52+k*2,size=.6)
p.SaveBoard(str(out/'rehber-v09-fit.kicad_pcb'),b)
(out/'rehber-v09-fit.kicad_pro').write_text(json.dumps({'meta':{'filename':'rehber-v09-fit.kicad_pro','version':1}},indent=2)+'\n')
r=p.LoadBoard(str(out/'rehber-v09-fit.kicad_pcb'));assert len(list(r.GetTracks()))==0 and len(list(r.GetFootprints()))==0
assert r.GetCopperLayerCount()==6
report={'file_parse_pass':True,'scope':'Mechanical block study ONLY; zero footprints/pads/nets/tracks intentionally','board_outline_mm':[43,37],'thickness_mm':p.ToMM(r.GetDesignSettings().GetBoardThickness()),'electrical_design_ready':False}
(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
