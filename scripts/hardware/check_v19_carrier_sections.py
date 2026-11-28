import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Sample actual carrier sections; do not infer global minimum or strength."""
from pathlib import Path
import hashlib,json
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v19-collar-flanges';O=R/'hardware/v10/research/servo-collar-flanges';p=M/'stl/carrier.stl';m=trimesh.load_mesh(p);rows=[]
for y in [26.5,27,30,35,38,38.8]:
 lines=trimesh.intersections.mesh_plane(m,[0,1,0],[0,y,0])
 for z in [4.5,5,6,8,9.8]:
  xs=[]
  for a,b in lines:
   if min(a[2],b[2])<z<max(a[2],b[2]):xs.append(float(a[0]+(b[0]-a[0])*(z-a[2])/(b[2]-a[2])))
  xs=sorted(set(round(x,7)for x in xs));assert len(xs)==4,(y,z,xs)
  widths=[xs[1]-xs[0],xs[3]-xs[2]];assert all(.29999<=w<=.32 for w in widths),(y,z,widths)
  rows.append(dict(y_mm=y,z_mm=z,boundaries_x_mm=xs,left_right_wall_mm=widths))
files=[Path(__file__),p,M/'rehber_collar_flanges.scad']
d=dict(status='ACTUAL_SECTION_SAMPLES_REPLACE_UNSUPPORTED_0P05MM_ESTIMATE',samples=rows,wall_values_checked=60,minimum_sampled_wall_mm=min(w for q in rows for w in q['left_right_wall_mm']),sampled_minimum_not_global_minimum_or_manufacturing_allowable=True,previous_point05_assumption_retracted=True,reason='SideflangeupperseatsoccurbeforeY25.85;opticalcavitybeginsY26.35.ScalarXsubtractionalonewasnotanactualwallsection.',complete_mesh_thickness_corner_ligament_fatigue_or_strength_analysis=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files})
(O/'carrier-section-check.json').write_text(json.dumps(d,indent=2)+'\n');print('60sampledwallvalues>=0.30mm;old0.05estimatewithdrawn;noglobalstrengthclaim.')
