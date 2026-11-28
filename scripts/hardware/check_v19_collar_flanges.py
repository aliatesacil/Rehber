import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent pilot scope check. Never converts discrete CAD clearance to safety."""
from pathlib import Path
import hashlib,json
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v19-collar-flanges';O=R/'hardware/v10/research/servo-collar-flanges';P=R/'mechanical/v18-end-shrouds';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=O/'geometry-pilot-check.json';d=json.loads(p.read_text());old=json.loads((R/'hardware/v10/research/servo-end-shrouds/geometry-pilot-check.json').read_text())
for n,h in d['source_sha256'].items():assert sha(R/n)==h,n
assert len(d['rows'])==72 and len({q['name']for q in d['rows']})==72
files=[Path(__file__),p];contacts=[];errors=[]
for q in d['rows']:
 log=M/'reports'/(q['name']+'-build.txt');s=log.read_text();files.append(log)
 if 'ERROR:' in s:errors.append(q['name']);continue
 if q['status']=='EMPTY':assert 'Current top level object is empty.'in s;continue
 f=M/'stl'/(q['name']+'.stl');files.append(f);m=trimesh.load_mesh(f)
 assert abs(m.volume-q['volume_mm3'])<1e-9
 if q['status']=='ZERO_DEPTH_CONTACT':assert abs(m.volume)<1e-8
 if q in d['pilot_unresolved_results']:contacts.append(q['name'])
load=lambda n:trimesh.load_mesh(M/'stl'/(n+'.stl'))
carrier=load('carrier');assert carrier.is_watertight and carrier.volume>0
parents=list(range(len(carrier.faces)))
def root(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
for a,b in carrier.face_adjacency:
 a,b=root(a),root(b)
 if a!=b:parents[b]=a
components=len({root(i)for i in range(len(parents))});assert components==1
assert abs(carrier.bounds[0,0]-23.15)<1e-5 and abs(carrier.bounds[1,0]-45.05)<1e-5
assert abs(carrier.bounds[0,0]-load('cup_left').bounds[1,0]-.15)<1e-5
assert abs(load('cup_right').bounds[0,0]-carrier.bounds[1,0]-.15)<1e-5
assert np.allclose(load('closed_body').bounds,[[0,0,0],[47,41,9.85]],atol=2e-5)
# Baseline pilot failed these witnesses; unchanged question is checked again.
prev=[q['name']for q in old['pilot_unresolved_results']];assert prev==['unbacked_edge_0','unbacked_edge_15','unbacked_edge_30','unbacked_edge_45']
out=dict(status='INDEPENDENT_COLLAR_FLANGE_PILOT_AUDIT_NOT_PHYSICAL_QUALIFICATION',results=72,angles_deg=[0,15,30,45],CGAL_errors=errors,remaining_pilot_contacts=contacts,previous_unbacked_edge_failures=prev,current_unbacked_edges=[q['name']for q in d['rows']if q['part']=='unbacked_edge'and q['status']not in ['EMPTY','ZERO_DEPTH_CONTACT']],carrier_connected_components=components,carrier_bounds_mm=carrier.bounds.tolist(),axial_clearance_nominal_each_side_mm=.15,clearance_X_invariant_under_hinge_rotation=True,raw_guard_collar_witness_only_not_all_new_flange_bonds=True,full_angle_clearance_under_tolerances_elastic_deformation_or_force_NOT_proven=True,previous_point05_scalar_estimate_retracted=True,actual_sampled_wall_check="carrier-section-check.json",global_minimum_wall_not_proven=True,thin_features_manufacturing_strength_fatigue_or_retention_not_qualified=True,health_sensors_not_in_mass_or_native_PCB=True,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(set(files))})
(O/'independent-check.json').write_text(json.dumps(out,indent=2)+'\n');print('Audit:errors',errors,'remainingcontacts',contacts,'onecarriercomponent;notphysicalsafetyproof.',flush=True)
