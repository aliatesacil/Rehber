import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native intersections of the candidate dynamic section against current CAD."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,subprocess,json,hashlib
import trimesh
import numpy as np
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-flex-leads';M=R/'mechanical/v24-flex-leads';logs=M/'reports';logs.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
files=[Path(__file__),M/'rehber_camera_flex_leads.scad',M/'probe.scad',O/'screen.json']+list((M/'stl').glob('*.stl'))+[R/'mechanical/v22-input-feedback/rehber_input_feedback.scad',R/'mechanical/v21-slip-clutch/rehber_slip_clutch.scad',R/'mechanical/v20-helical-drive/rehber_helical_drive.scad',R/'mechanical/v20-helical-drive/stl/carrier-final.stl',R/'mechanical/v23-dynamic-flex/stl/carrier-ported.stl',R/'mechanical/v19-collar-flanges/rehber_collar_flanges.scad',R/'mechanical/v16-servo-spec/rehber_servo_spec.scad']
initial={str(p.relative_to(R)):sha(p)for p in files}
env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu'}
poses=[0,11.25,22.5,33.75,45]
def run(job):
 p,a=job;tag=f'p{p}_{a}'.replace('.','p');dest=logs/(tag+'.stl')
 if dest.exists():dest.unlink()
 r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(dest),'-D',f'angle={a}','-D',f'probe={p}',str(M/'probe.scad')],env=env,capture_output=True,text=True,timeout=180);text=r.stdout+r.stderr;(logs/(tag+'.log')).write_text(text)
 assert 'ERROR:'not in text,(tag,text)
 if r.returncode==1 and'Current top level object is empty.'in text:assert not dest.exists();state='EMPTY';volume=0
 else:
  assert r.returncode==0 and dest.exists(),(tag,text);m=trimesh.load_mesh(dest,process=False);tri=m.triangles-m.vertices[0];volume=abs(float(np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6));state='CURRENT_MATERIAL_INTERSECTION'if volume>1e-6 else'CURRENT_SURFACE_CONTACT'
 result={'probe':p,'angle_deg':a,'status':state,'intersection_volume_mm3':volume,'bounds_mm':None if state=='EMPTY' else m.bounds.tolist(),'warnings':'WARNING:'in text};print(tag,state,volume,flush=True);return result
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(run,[(p,a)for p in range(11)for a in poses]))
assert len(rows)==55 and all(sha(R/f)==h for f,h in initial.items())
result={'status':'CUSTOM_CAMERA_LEADS_EXPLORATORY_NATIVE_PILOT_NOT_RELEASED','native_checks':55,'results':rows,'positive_intersections_are_UNRESOLVED_not_qualified_contacts':True,'pilot_only_not_continuous_collision_proof':True,'camera_head_is_only_a_prospective_nominal8x8_box':True,'lead_geometry_present_but_copper_contacts_strain_relief_and_complete_PCB_absent':True,'area_credit_applied_mm2':0,'physical_test':False,'goal_complete':False,'source_sha256':initial}
(O/'native-check.json').write_text(json.dumps(result,indent=2)+'\n');print('DONE55 native pilots; see unresolved material intersections.')
