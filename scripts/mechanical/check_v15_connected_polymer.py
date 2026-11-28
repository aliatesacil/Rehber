import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v15-nrf-pocket';p=M/'stl/polymer_fixed.stl';m=trimesh.load_mesh(p);parents=list(range(len(m.faces)))
def root(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
for a,b in m.face_adjacency:
 a,b=root(a),root(b)
 if a!=b:parents[b]=a
groups={}
for i in range(len(parents)):groups.setdefault(root(i),[]).append(i)
solids=[dict(volume_mm3=float(s.volume),bounds_mm=s.bounds.tolist())for f in groups.values()for s in [m.submesh([f],append=True)]]
positive=[s for s in solids if s['volume_mm3']>0];assert len(positive)==1 and m.is_watertight
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(M/'reports/polymer-connectivity-check.json').write_text(json.dumps(dict(status='PASS_ONE_CONNECTED_POLYMER_CASE_AND_BEARING_SUPPORT_SOLID',components=solids,positive_components=1,rear_pocket_does_not_disconnect_existing_supports=True,metal_plate_adhesive_retention_unqualified=True,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in [Path(__file__),p,M/'rehber_nrf_pocket.scad']}),indent=2)+'\n');print('PASS rearpocket polymercase+supports still oneconnected positive solid;bondphysicalretention notproved.',flush=True)
