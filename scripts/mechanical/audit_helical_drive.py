import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native facet inradii, STL exchange repair, unchanged parents and envelope."""
from pathlib import Path
import os,json,hashlib,subprocess,math
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v20-helical-drive';O=R/'hardware/v10/research/helical-drive';d=json.loads((O/'pilot-check.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for f,h in d['source_sha256'].items():assert sha(R/f)==h,f
assert d['Boolean_checks']==55 and len(d['results'])==55 and not d['positive_collisions']
assert sum(x['status']=='SERVO_ENVELOPE_DATUM_SURFACE_ONLY_UNQUALIFIED'for x in d['results'])==5
assert all(x['intersection_mm3']==0 for x in d['results'])
env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu'};cli='/tmp/rehber-build-tools/kicad/usr/bin/openscad'
inradii={}
for facets,radius in [(12,.075),(16,.17)]:
 source=M/'reports'/f'sphere{facets}.scad';source.write_text(f'sphere(r={radius},$fn={facets});\n');target=source.with_suffix('.stl');r=subprocess.run([cli,'-o',str(target),str(source)],env=env,capture_output=True,text=True);assert r.returncode==0 and 'ERROR:'not in r.stderr
 mesh=trimesh.load_mesh(target);n=mesh.face_normals;dist=np.einsum('ij,ij->i',n,mesh.triangles[:,0]);assert (dist>0).all() and mesh.is_watertight and mesh.is_winding_consistent
 # ASCII STL rounding can make a nominally planar quad's triangles differ
 # slightly. Check a1nm export bound and independently prove origin winding.
 halfspace_error=float(np.max(n@mesh.vertices.T-dist[:,None]));assert halfspace_error<1e-6
 t=mesh.triangles;aa,bb,cc=t[:,0],t[:,1],t[:,2];la=np.linalg.norm(aa,axis=1);lb=np.linalg.norm(bb,axis=1);lc=np.linalg.norm(cc,axis=1)
 numerator=np.einsum('ij,ij->i',aa,np.cross(bb,cc));denominator=la*lb*lc+np.einsum('ij,ij->i',aa,bb)*lc+np.einsum('ij,ij->i',bb,cc)*la+np.einsum('ij,ij->i',cc,aa)*lb
 winding=float(np.sum(2*np.arctan2(numerator,denominator))/(4*math.pi));assert abs(winding-1)<1e-7
 minimum=float(dist.min());assert minimum>=.9*radius
 inradii[str(facets)]={'radius_mm':radius,'min_native_facet_distance_mm':minimum,'assumed_lower_bound_mm':.9*radius,'STL_halfspace_rounding_error_mm':halfspace_error,'origin_winding_number':winding}
repair=json.loads((O/'STL-cleanup.json').read_text());a=trimesh.load_mesh(M/'reports/carrier-native-before-cleanup.stl');b=trimesh.load_mesh(M/'stl/carrier-final.stl')
assert sha(M/'stl/carrier-final.stl')==repair['output_SHA256'] and sha(M/'reports/carrier-native-before-cleanup.stl')==repair['native_input_SHA256']
assert {tuple(v)for v in a.vertices}=={tuple(v)for v in b.vertices}
assert np.array_equal(a.bounds,b.bounds) and abs(float(a.volume-b.volume))<1e-7 and b.is_watertight and b.area_faces.min()>1e-12
parent=trimesh.load_mesh(R/'mechanical/v19-collar-flanges/stl/closed_body.stl');bounds=parent.bounds.copy()
for name in ['cam','yoke','carrier-final']:
 m=trimesh.load_mesh(M/'stl'/(name+'.stl'));bounds[0]=np.minimum(bounds[0],m.bounds[0]);bounds[1]=np.maximum(bounds[1],m.bounds[1])
assert np.allclose(bounds,[[0,0,0],[47,41,9.85]],atol=1e-6)
report={'status':'NATIVE_FACET_REPAIR_ENVELOPE_AND_FROZEN_INPUT_AUDIT','pilot_checks':55,'positive_collisions':0,'unqualified_servo_datum_surface_contacts':5,'native_tool_sphere_inradii':inradii,'carrier_STL_repair_vertices_moved':0,'carrier_STL_repair_volume_changed_mm3':float(b.volume-a.volume),'carrier_STL_zero_area_faces_remaining':int(sum(b.area_faces<1e-12)),'closed_aggregate_outer_bounds_mm':bounds.tolist(),'servo_slider_attachment_force_limiter_retention_and_unpowered_hold_qualified':False,'manufacturing_and_full354_body_fit_qualified':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),O/'pilot-check.json',O/'STL-cleanup.json',M/'stl/carrier-final.stl',R/'mechanical/v19-collar-flanges/stl/closed_body.stl']}}
(O/'independent-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='source_sha256'}))
