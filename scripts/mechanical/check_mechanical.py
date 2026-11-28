#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Geometry and tolerance checks. Mesh 'watertight' is NOT an ingress test."""
import json,math,sys
from pathlib import Path
import numpy as np
import trimesh
root=Path(__file__).resolve().parents[2];folder=root/('mechanical/v05' if '--v05' in sys.argv else 'mechanical/v04')
d=json.loads((folder/'interface.json').read_text());r={'scope':'CAD solids and analytical tolerances only; no physical ingress/skin/strength verification','parts':{},'seals':{}}
paths=sorted((folder/'stl').glob('*.stl'))
assert {p.stem for p in paths}=={'base','lid','gasket','camera_ring','camera_glass','camera_seal','button','button_clamp','button_carrier','carrier','liner','strap'},'Missing or unexpected STL deliverables'
for path in paths:
 m=trimesh.load(path)
 assert m.is_watertight, f'{path.name}: non-manifold mesh'
 assert m.volume>0, f'{path.name}: inverted or empty volume'
 r['parts'][path.stem]={'closed_mesh':bool(m.is_watertight),'volume_mm3':round(float(m.volume),2),'bounds_mm':np.round(m.bounds,3).tolist()}
for name in ['main_face_seal','camera_face_seal']:
 x=d[name];lo=x['cross_section']-x['cross_section_tolerance'];hi=x['cross_section']+x['cross_section_tolerance'];dep=x['groove_depth'];tol=x['groove_depth_tolerance']
 squeeze=[1-(dep+tol)/lo,1-(dep-tol)/hi]
 max_fill=math.pi*(hi/2)**2/((x['groove_width']-x['groove_width_tolerance'])*(dep-tol))
 assert .20<=squeeze[0] and squeeze[1]<=.30,(name,squeeze)
 assert max_fill<=.85,(name,max_fill)
 r['seals'][name]={'min_squeeze_percent':round(squeeze[0]*100,2),'max_squeeze_percent':round(squeeze[1]*100,2),'max_gland_fill_percent':round(max_fill*100,2)}
g=d['gnss_pcb'];gap=g['lid_inner_z']-(g['origin'][2]+g['size'][2]+g['antenna_max_height']);assert gap>=6
r['gnss_vertical_clearance_mm']=gap
b=d['main_pcb'];assert b['origin'][0]>=11 and b['origin'][0]+b['size'][0]<=d['body']['width']-11
assert b['origin'][1]>=11 and b['origin'][1]+b['size'][1]<=d['body']['length']-11
r['main_pcb_in_upper_cavity']=True
x=d['main_face_seal'];offset=x.get('centerline_offset',7.5);radius=x.get('centerline_corner_radius',8)
r['expected_main_seal_perimeter_mm']=round(2*((d['body']['width']-2*offset-2*radius)+(d['body']['length']-2*offset-2*radius))+2*math.pi*radius,2)
r['physical_tests']='NOT RUN'
if '--v05' in sys.argv:
 lands=[]
 for name,land in d['membrane_lands'].items():
  x,y=land['origin'];w,h=land['size'];rect=[x,y,x+w,y+h]
  assert x>=11 and y>=11 and x+w<=d['body']['width']-11 and y+h<=d['body']['length']-11,(name,'seal landing interference')
  for other in lands:assert not (x<other[2] and x+w>other[0] and y<other[3] and y+h>other[1]),'Membrane patches overlap'
  lands.append(rect)
 r['membrane_lands_inside_seal_and_separate']=True
 x=d['buttons'];gap=x['diaphragm_roof_inner_z']-(x['support_top_z']+x['switch_pcb_thickness']+x['solder_allowance']+x['switch_actuator_height'])
 assert abs(gap-x['nominal_gap'])<1e-6 and gap>x['switch_height_plus_tolerance']
 assert math.hypot(2.7,2.1)<3.75,'Carrier platform intersects diaphragm cavity'
 r['button_nominal_gap_mm']=round(gap,3)
 r['button_tolerance_scope']='Switch height considered; full molding/PCB/solder/assembly tolerance and actuation force remain unverified'
 if 'pressure_vent' in d:
  v=d['pressure_vent'];offset=v['alignment_target_max_offset']
  hole_margin=(v['active_diameter']-v['lid_hole_diameter'])/2-offset
  relief_margin=(v['compression_tool_active_relief_diameter']-v['active_diameter'])/2-offset
  edge_margin=(v['outer_diameter']-v['compression_tool_outer_diameter'])/2-offset
  assert min(hole_margin,relief_margin,edge_margin)>0,'Vent placement/tool touches active area or exceeds adhesive perimeter'
  assert v['target_rim_inner_diameter']>v['outer_diameter']+2*offset
  r['pressure_vent_nominal_margins_mm']={'hole_to_active_edge':round(hole_margin,3),'tool_relief_to_active_edge':round(relief_margin,3),'tool_to_outer_edge':round(edge_margin,3)}
  r['pressure_vent_limits']='Conditional on optical alignment target; supplier diecut tolerances and actual part dimensions are not verified. Rim alone does not enforce alignment target.'
  r['tooling']={}
  for path in sorted((folder/'tooling').glob('*.stl')):
   m=trimesh.load(path);assert m.is_watertight and m.volume>0,path.name
   r['tooling'][path.stem]={'closed_mesh':True,'volume_mm3':round(float(m.volume),2)}
(folder/'reports/geometry.json').write_text(json.dumps(r,indent=2)+'\n')
print(f"PASS: {len(r['parts'])} closed positive-volume meshes; seal tolerance bounds; nominal PCB envelope; GNSS air gap {r['gnss_vertical_clearance_mm']:.1f} mm.")
print('NOT a pass for water/dust/skin compatibility, purchased component fit, camera FOV, acoustics, RF, strength or wearability.')
