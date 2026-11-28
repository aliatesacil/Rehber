import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Geometry from TI DPW0005A (visually reviewed) and YFP0004 (text review)."""
from pathlib import Path
import math,json
from shapely.geometry import Polygon
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/power-footprints';L=O/'RehberVitalsPower.pretty';L.mkdir(exist_ok=True)
q=lambda x:json.dumps(str(x))
def header(name,body,court,description):
 x,y=body;cx,cy=court
 return [f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',f'(descr {q(description)})',f'(property "Reference" "REF**" (at 0 {-cy-.4}) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))',f'(property "Value" "{name}" (at 0 {cy+.4}) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))',f'(fp_rect (start {-x/2} {-y/2}) (end {x/2} {y/2}) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))',f'(fp_rect (start {-cx} {-cy}) (end {cx} {cy}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))']
def poly_pad(num,x,y,layer,poly):
 pts=' '.join(f'(xy {a:.6f} {b:.6f})'for a,b in list(poly.exterior.coords)[:-1])
 return f'(pad "{num}" smd custom (at {x} {y}) (size .08 .08) (layers "{layer}") (options (clearance outline) (anchor rect)) (primitives (gr_poly (pts {pts}) (width 0) (fill yes))))'
name='TI_DPW0005A_LVC1G07';s=header(name,[.85,.85],[.9,.65],'TI DPW0005A 4223102/D03/2022 SMD lands. Source PDF pages3,23,24,25 visually reviewed. Centre pin3 GND; no via imposed. Assembly/escape unqualified.')
# Top-left signal mask/paste: outer two corners R.05, inner bevel0.16 and vertical stub0.06.
pts=[(-.16,-.11),(.21,-.11),(.21,-.05),(.05,.11),(-.16,.11)]
pts += [(-.16+.05*math.cos(math.radians(a)),.06+.05*math.sin(math.radians(a)))for a in range(90,181,5)]
pts += [(-.21,-.06)]
pts += [(-.16+.05*math.cos(math.radians(a)),-.06+.05*math.sin(math.radians(a)))for a in range(180,271,5)]
base=Polygon(pts);assert base.is_valid
signal={}
for pin,x,y,sx,sy in [('1',-.39,-.24,1,1),('2',-.39,.24,1,-1),('4',.39,.24,-1,-1),('5',.39,-.24,-1,1)]:
 mask=Polygon([(a*sx,b*sy)for a,b in base.exterior.coords]);cu=mask.buffer(.05,quad_segs=16)
 for num,layer,poly in [(pin,'F.Cu',cu),('','F.Mask',mask),('','F.Paste',mask)]:s.append(poly_pad(num,x,y,layer,poly))
 signal[pin]=dict(xy=[x,y],Cu_bounds=list(cu.bounds),mask_bounds=list(mask.bounds))
# Source: mask square0.25/paste0.24,45deg; Cu +0.05 all around is project minimum choice.
for num,layer,size,radius in [('3','F.Cu',.35,.1),('','F.Mask',.25,.05),('','F.Paste',.24,.05)]:
 s.append(f'(pad "{num}" smd roundrect (at 0 0 45) (size {size} {size}) (layers "{layer}") (roundrect_rratio {radius/size:.9f}))')
s.append(')');(L/(name+'.kicad_mod')).write_text('\n'.join(s)+'\n')
name='TI_YFP0004_TPS22916';s=header(name,[.81,.81],[.7,.7],'TI YFP0004 drawing4223507/A01/2017. Cu diameter.23,paste.25R.05,pitch.4. Mask radial margin.03 project choice; visual PDF review pending; assembly/escape unqualified.')
for pin,x,y in [('A1',-.2,-.2),('A2',.2,-.2),('B1',-.2,.2),('B2',.2,.2)]:
 s.append(f'(pad "{pin}" smd circle (at {x} {y}) (size .23 .23) (layers "F.Cu" "F.Mask") (solder_mask_margin .03))')
 s.append(f'(pad "" smd roundrect (at {x} {y}) (size .25 .25) (layers "F.Paste") (roundrect_rratio .2))')
s.append(')');(L/(name+'.kicad_mod')).write_text('\n'.join(s)+'\n')
(O/'land-geometry.json').write_text(json.dumps(dict(DPW_signal=signal,DPW_Cu_mask_expansion_project_mm=.05,DPW_ground_Cu_mask_paste_sizes_mm=[.35,.25,.24],DPW_ground_rotation_deg=45,DPW_ground_pin='3',DPW_no_via_added=True,YFP_pitch_mm=.4,YFP_Cu_diameter_mm=.23,YFP_paste_size_mm=.25,YFP_mask_expansion_project_mm=.03,assembly_qualified=False),indent=2)+'\n')
print('DPW SMD/Cu/paste and YFP footprints generated;manufacturing unqualified.')
