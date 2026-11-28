#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare rectangular-cell model against independently rendered CGAL solids."""
from pathlib import Path
import hashlib,json
import trimesh
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'mechanical/v11/acoustic-study'
r=json.loads((OUT/'space.json').read_text());checks=[]
assert hashlib.sha256((ROOT/'mechanical/v11/interface.json').read_bytes()).hexdigest()==r['source_sha256']
for c,name in [(.25,'free-space-025.stl'),(.5,'free-space-050.stl')]:
 m=trimesh.load(OUT/name);expected=next(x for x in r['cases'] if x['clearance_each_side_mm']==c)
 assert m.is_watertight and m.is_winding_consistent
 assert abs(m.volume/1000-expected['total_model_free_cm3'])<1e-6
 # Face connectivity via shared mesh edges; independent of voxel/cell neighbour graph.
 parent=list(range(len(m.faces)))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 owners={}
 for i,face in enumerate(m.faces):
  for a,b in zip(face,list(face[1:])+[face[0]]):
   e=tuple(sorted((int(a),int(b))))
   if e in owners:parent[find(i)]=find(owners[e])
   else:owners[e]=i
 groups={}
 for i in range(len(m.faces)):groups.setdefault(find(i),[]).append(i)
 volumes=[]
 for indices in groups.values():
  part=trimesh.Trimesh(vertices=m.vertices,faces=m.faces[indices],process=True)
  assert part.is_watertight and part.volume>0
  volumes.append(part.volume/1000)
 assert len(groups)==expected['free_components']
 assert abs(max(volumes)-expected['largest_component_cm3'])<1e-6
 assert any(abs(v-expected['lateral_probe_component_cm3'])<1e-6 for v in volumes)
 checks.append(dict(clearance_mm=c,mesh_file=name,watertight=True,volume_cm3=m.volume/1000,
  model_cm3=expected['total_model_free_cm3'],volume_matches=True,mesh_components=len(groups),component_volumes_cm3=sorted(volumes),connectivity_matches_cell_model=True))
(OUT/'solid-check.json').write_text(json.dumps(dict(independent_OpenSCAD_volume_check=checks,physical_test=False,scope='Declared rectangular air model only; not an acoustic or complete-fit test'),indent=2)+'\n')
print(json.dumps(checks,indent=2))
