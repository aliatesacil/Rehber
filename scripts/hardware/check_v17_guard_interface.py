import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent scan; partial guard contacts are failures, never broad safety proof."""
from pathlib import Path
import json,hashlib,math,collections
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v17-guard-interface';O=R/'hardware/v10/research/servo-guard-interface';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
p=O/'guard-interface-check.json';d=read(p)
for n,h in d['source_sha256'].items():assert sha(R/n)==h,n
old=read(M/'attempt04-all-bottom/baseline-check.json')
for n,h in old['source_sha256'].items():assert sha(R/n)==h,n
rows=d['pose_sweep_results'];assert len(rows)==120 and len({(q['part'],q['angle_deg'])for q in rows})==120
angles=list(range(0,46,5));files=[Path(__file__),p,M/'attempt04-all-bottom/baseline-check.json'];zero=[];contacts=[];errors=[]
for q in rows:
 name=q['part']+'_'+str(q['angle_deg']);log=M/'reports'/(name+'-build.txt');s=log.read_text();files.append(log)
 if 'ERROR:' in s:errors.append(dict(name=name,reason='CGAL_ERROR'));continue
 dest=M/'stl'/(name+'.stl')
 if q['status']=='EMPTY_POSITIVE_VOLUME':assert not dest.exists()and'Current top level object is empty.' in s;zero.append(name);continue
 m=trimesh.load_mesh(dest);files.append(dest)
 assert abs(float(m.volume)-q['volume_mm3'])<1e-10 and m.is_watertight==q['watertight'],name
 if q['part']=='guard':assert m.is_watertight and m.volume>0;continue
 if abs(m.volume)>1e-8:contacts.append(q)
 else:zero.append(name)
for angle in angles:
 m=trimesh.load_mesh(M/'stl'/f'guard_{angle}.stl');assert m.is_watertight and m.volume>0
 assert q['angle_deg'] in angles
m=trimesh.load_mesh(M/'stl/guard_0.stl');assert np.all(m.bounds[0]>=0)and np.all(m.bounds[1]<=[47,41,9.85+1e-6])
assert not d['full_guard_feasible'] and not d['goal_complete']
# Model-independent endpoint distances directly recomputed; not materialstrain.
A=np.array(d['fixed_seam_corner_mm']);B=np.array(d['moving_seam_corner_mm']);base=np.linalg.norm(B-A,axis=1);maxima=np.zeros(len(B))
for q in d['corner_span_samples']:
 t=math.radians(q['angle_deg']);c,s=math.cos(t),math.sin(t);b=B.copy();dy=B[:,1]-25.1;dz=B[:,2]-6.35;b[:,1]=25.1+dy*c-dz*s;b[:,2]=6.35+dy*s+dz*c
 lengths=np.linalg.norm(b-A,axis=1);assert np.allclose(lengths,q['corner_lengths_mm'],atol=1e-12);maxima=np.maximum(maxima,lengths)
assert np.allclose(maxima/base-1,d['maximum_corner_extension_ratio_to_closed'],atol=1e-12)
# All previous stages are untouched; native circuit & firmware are same byte artifacts.
Bdir=R/'hardware/v10/research';parent=read(Bdir/'servo-spec-correction/validation.json');prior={}
for name in parent['prior_manifest_names']+['servo-spec-correction']:
 for n,h in read(Bdir/name/'validation.json')['source_sha256'].items():assert n not in prior or prior[n]==h,n;prior[n]=h
for n,h in prior.items():assert sha(R/n)==h,n
by=collections.Counter(q['part'] for q in contacts)
out=dict(status='INDEPENDENT_GUARD_STUDY_AUDIT_COMPLETE_NOT_A_PASS_FOR_SAFE_GUARD',prior_unique_hashes_preserved=len(prior),current_pose_checks=120,angles_deg=angles,positive_contact_counts=dict(by),empty_or_zero_depth_results=len(zero),boolean_errors=errors,closed_guard_bounds_mm=m.bounds.tolist(),closed_geometric_skin_volume_mm3=float(m.volume),rest_geometric_mass_using_typical_density_g=float(m.volume)*1.04/1000,mass_not_measured_or_dynamically_conserved=True,hybrid_seam_FRONT_top_OTHER_sides_bottom=True,baseline_all_bottom_contacts=old['contact_count'],new_contacts=len(contacts),new_contact_count_comparison_is_not_safety_or_feasibility_score=True,current_native310_and_firmware_unchanged=True,body_budget_g_still_unmeasured=57.2,actual_material_strain_thickness_fold_selfcontact_assembly_seal_retention_or_force_unqualified=True,servo_holding_linkage_clutch_dynamicFPC_or_wholePCB_not_complete=True,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(set(files))})
(O/'independent-check.json').write_text(json.dumps(out,indent=2)+'\n');print('Independentaudit:',dict(by),'contacts;',len(errors),'booleanerrors;',len(prior),'prior hashes preserved. GoalNOTcomplete.',flush=True)
