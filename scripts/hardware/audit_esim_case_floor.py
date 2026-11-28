import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Localize the retained native case intersections, without cutting material for fit."""
from pathlib import Path
import json,hashlib,collections
import numpy as np,trimesh
from shapely.geometry import box
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/esim-camera-clearance';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();height=json.loads((O/'height-check.json').read_text());f=O/'height-probes/case.stl';mesh=trimesh.load_mesh(f,process=True);assert mesh.is_watertight and mesh.is_winding_consistent
parent=list(range(len(mesh.faces)));edges={}
def root(a):
 while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
 return a
for i,face in enumerate(mesh.faces):
 for a,b in zip(face,np.roll(face,-1)):
  key=tuple(sorted((int(a),int(b))))
  if key in edges:parent[root(i)]=root(edges[key])
  else:edges[key]=i
groups=collections.defaultdict(list)
for i in range(len(mesh.faces)):groups[root(i)].append(i)
components=[]
for indices in groups.values():
 m=trimesh.Trimesh(vertices=mesh.vertices,faces=mesh.faces[indices],process=True);assert m.is_watertight and m.is_winding_consistent;lo,hi=m.bounds;xy=box(lo[0],lo[1],hi[0],hi[1]);refs=[q['ref']for q in height['rows']if box(*q['courtyard_XY_mm']).buffer(2e-6,join_style=2).covers(xy)];assert len(refs)==1,refs;components.append({'ref':refs[0],'bounds_mm':m.bounds.tolist(),'volume_mm3':round(abs(float(m.volume)),9),'watertight':True,'winding_consistent':True})
byref=collections.defaultdict(float)
for q in components:byref[q['ref']]+=q['volume_mm3']
assert abs(sum(byref.values())-abs(float(mesh.volume)))<1e-8
esim=next(q for q in components if q['ref']=='U910');floor=max(q['bounds_mm'][1][2]for q in components if q['ref']=='U910');bottom_min=1.96;gap=.10;Amax=1.0;extra=.05
report={'status':'REJECT_CURRENT_B_MFF2_PLACEMENT_CASE_INTERFERENCE_RETAINED_NOT_ADOPTED','case_overlap_total_mm3':round(abs(float(mesh.volume)),9),'case_overlap_by_ref_mm3':{k:round(v,9)for k,v in sorted(byref.items())},'components':sorted(components,key=lambda q:(q['ref'],q['bounds_mm'])),'U910_case_floor_top_observed_in_overlap_mm':floor,'project_main_bottom_min_mm':bottom_min,'project_desired_floor_clearance_mm':gap,'derived_max_mounted_height_at_that_floor_mm':round(bottom_min-floor-gap,9),'ST_published_package_A_max_mm':Amax,'project_extra_assembly_standoff_mm_NOT_vendor_requirement':extra,'U910_mounted_height_screen_mm':Amax+extra,'derived_height_budget_deficit_including_project_gap_mm':round(Amax+extra-(bottom_min-floor-gap),9),'actual_reservation_intrusion_Z_mm':round(floor-(bottom_min-Amax-extra),9),'minimum_main_bottom_for_this_part_and_project_gap_mm':floor+Amax+extra+gap,'raising_whole_main_board_would_reduce_F_servo_headroom_and_require_new_motion_checks':True,'no_case_material_removed_and_no_B_height_reduced_to_get_a_pass':True,'next_design_options_NOT_implemented':['MFF2 and its local circuit on F outside servo/battery/camera swept volumes; verify fanout and SIM routing','Reinforced composite local floor extension with actual retention/insulation/bond/strength/mass analysis; keep closed body limit'],'all_other_component_height_screens_still_unqualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(q.relative_to(R)):sha(q)for q in [Path(__file__),O/'height-check.json',O/'height-policy.json',f]}}
(O/'floor-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','case_overlap_total_mm3','case_overlap_by_ref_mm3','derived_height_budget_deficit_including_project_gap_mm']}))
