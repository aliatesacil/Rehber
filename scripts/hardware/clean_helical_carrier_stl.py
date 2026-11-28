import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Retriangulate exact collinear STL faces without moving any vertex.

The inherited carrier exports zero-area triangles on existing recess edges.
Remove each collinear ABC face and split its neighboring long-edge ACD face
into ABD/BCD. Unlike dropping bad faces this keeps a closed identical surface.
"""
from pathlib import Path
import json,hashlib,argparse
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v20-helical-drive';O=R/'hardware/v10/research/helical-drive'
parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,default=M/'stl/carrier-final.stl');parser.add_argument('--backup',type=Path,default=M/'reports/carrier-native-before-cleanup.stl');parser.add_argument('--report',type=Path,default=O/'STL-cleanup.json');args=parser.parse_args()
p=args.input;raw=p.read_bytes();backup=args.backup
if backup.exists():
 assert backup.read_bytes()==raw,'Use a fresh output directory; preserve the original export witness'
else:backup.write_bytes(raw)
m=trimesh.load_mesh(p);vertices=m.vertices.copy();faces=m.faces.tolist();before_volume=float(m.volume);before_bounds=m.bounds.copy();repairs=[]
while True:
 triangles=vertices[np.asarray(faces)];areas=np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)/2
 bad=np.where(areas<1e-12)[0]
 if not len(bad):break
 i=int(bad[0]);f=faces[i]
 pairs=[(np.linalg.norm(vertices[f[a]]-vertices[f[b]]),f[a],f[b],f[3-a-b])for a,b in [(0,1),(1,2),(0,2)]]
 _,a,c,b=max(pairs);ab=vertices[b]-vertices[a];ac=vertices[c]-vertices[a]
 assert np.linalg.norm(np.cross(ab,ac))<1e-9 and 0<float(np.dot(ab,ac)/np.dot(ac,ac))<1
 neighbors=[j for j,g in enumerate(faces)if j!=i and a in g and c in g];assert len(neighbors)==1
 j=neighbors[0];g=faces[j];d=next(v for v in g if v not in [a,c]);new=[]
 # Follow the neighbor's existing winding, splitting its directed edge.
 for k in range(3):
  u,v=g[k],g[(k+1)%3]
  if {u,v}=={a,c}:new=[[u,b,d],[b,v,d]];break
 assert new
 faces=[g for k,g in enumerate(faces)if k not in [i,j]]+new
 repairs.append({'removed_collinear_face':f,'split_neighbor':g,'new_faces':new,'middle_vertex':int(b),'position_mm':vertices[b].tolist()})
 assert len(repairs)<=16
out=trimesh.Trimesh(vertices=vertices,faces=faces,process=False)
assert out.is_watertight and out.is_winding_consistent and np.array_equal(out.vertices,vertices)
assert np.allclose(out.bounds,before_bounds,atol=0,rtol=0) and abs(float(out.volume)-before_volume)<1e-7
p.write_text(trimesh.exchange.stl.export_stl_ascii(out))
again=trimesh.load_mesh(p);assert again.is_watertight and again.is_winding_consistent and again.area_faces.min()>1e-12
d={'status':'COLLINEAR_FACE_RETRIANGULATION_ONLY','zero_area_faces_repaired':len(repairs),'vertices_moved':0,'bounds_unchanged':True,'volume_difference_mm3':float(out.volume)-before_volume,'repairs':repairs,'native_input_SHA256':hashlib.sha256(raw).hexdigest(),'output_SHA256':hashlib.sha256(p.read_bytes()).hexdigest(),'physical_geometry_change':False,'production_qualification':False};args.report.write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({k:v for k,v in d.items()if k!='repairs'}))
