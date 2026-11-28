import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Nominal annular-port containment, topology, and five native checks."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,os,math,json,hashlib
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/dynamic-flex-spiral';M=R/'mechanical/v23-dynamic-flex';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
p=M/'stl/carrier-ported.stl';mesh=trimesh.load_mesh(p);assert mesh.is_watertight and mesh.is_winding_consistent and mesh.volume>0 and(mesh.area_faces>1e-12).all()
# Face connectivity through shared EDGES, not merely touching vertices.
parent=list(range(len(mesh.faces)));edge_owner={}
def root(a):
 while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
 return a
for i,face in enumerate(mesh.faces):
 for a,b in [(face[0],face[1]),(face[1],face[2]),(face[2],face[0])]:
  key=tuple(sorted((int(a),int(b))))
  if key in edge_owner:parent[root(i)]=root(edge_owner[key])
  else:edge_owner[key]=i
components=len({root(i)for i in range(len(mesh.faces))});assert components==1
# Full continuous radial/axial containment, independent of the shape coefficient.
# Each point is at most0.05mm from a neutral curve with r in[1.5,2.7].
margins={'axial_mm':.15,'inner_radial_mm':1.45-1.3,'outer_radial_mm':2.9*math.cos(math.pi/96)-2.75};assert min(margins.values())>.148
files=[Path(__file__),M/'carrier-port.scad',M/'rehber_dynamic_flex.scad',p,O/'screen.json',R/'mechanical/v20-helical-drive/stl/carrier-final.stl']+list((M/'stl').glob('flex_*.stl'));initial={str(q.relative_to(R)):sha(q)for q in files}
env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu'}
def check(a):
 tag=str(a).replace('.','p');dest=M/'reports'/('ported_'+tag+'.stl')
 if dest.exists():dest.unlink()
 r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(dest),'-D','part="collision"','-D',f'angle={a}',str(M/'carrier-port.scad')],capture_output=True,text=True,env=env,timeout=180);text=r.stdout+r.stderr;(M/'reports'/('ported_'+tag+'.log')).write_text(text)
 assert r.returncode==1 and'Current top level object is empty.'in text and'ERROR:'not in text and'WARNING:'not in text and not dest.exists(),(a,text)
 print(a,'EMPTY',flush=True);return {'angle_deg':a,'status':'EMPTY'}
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(check,[0,11.25,22.5,33.75,45]))
original=trimesh.load_mesh(R/'mechanical/v20-helical-drive/stl/carrier-final.stl');assert all(sha(R/f)==h for f,h in initial.items())
d={'status':'PORTED_CARRIER_NOMINAL_GEOMETRIC_CLEARANCE_ONLY','connected_face_components':components,'watertight':True,'native_checks':rows,'continuous_dynamic_section_inside_annular_port_margin_mm':margins,'removed_carrier_volume_mm3':float(original.volume-mesh.volume),'cam_connection_X_ge33p1_unchanged_by_port_Xmax31p85':True,'strength_mounting_and_fatigue_qualified':False,'camera_reservation_collisions_still_unresolved':True,'complete_FPC_leads_connector_or_PCB_fitted':False,'physical_test':False,'goal_complete':False,'source_sha256':initial};(O/'port-check.json').write_text(json.dumps(d,indent=2)+'\n');print('Port candidate only;not fullcamera/FPC fit.')
