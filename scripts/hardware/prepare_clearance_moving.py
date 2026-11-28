import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Derivative of frozen compact65. J701 generic label, same nets, front orientation."""
from pathlib import Path
import os,json,hashlib,shutil,math,re
import numpy as np,trimesh
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sexpr import parse,emit,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/compact-moving-camera';O=R/'hardware/v10/research/front-socket-clearance-moving';O.mkdir(exist_ok=True)
assert not(O/'review-manifest.json').exists()
old='rehber-compact-moving-camera';name='rehber-clearance-moving-camera';sources={Path(__file__),R/'scripts/common/kicad_sexpr.py',S/'geometry.json',S/'seed.kicad_pcb'}
for f in S.iterdir():
 if f.is_dir()and f.name in ['MovingBridge.pretty','symbols']:
  shutil.copytree(f,O/f.name,dirs_exist_ok=True);sources|={q for q in f.rglob('*')if q.is_file()}
 elif f.suffix in ['.kicad_sch','.kicad_pro','.kicad_dru','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table']:
  dest=O/f.name.replace(old,name);text=f.read_text().replace(old,name)
  if f.name=='camera_connector.kicad_sch':
   tree=parse(text);count=0
   for symbol in children(tree,'symbol'):
    props={q[1]:q for q in children(symbol,'property')}
    if props['Reference'][2]=='J701':props['Value'][2]='5034802400 / FLAT CAMERA REVIEW';count+=1
   assert count==1;text=emit(tree)+'\n'
  dest.write_text(text);sources.add(f)
# Pin1 assembly marker remains in the shared library and board on Fab.
fp_path=O/'MovingBridge.pretty/RehberCamera__TI_DQN0004A_TPS7A20.kicad_mod'
text,n=re.subn(r'(\(fp_circle[\s\S]*?\(layer )"F.SilkS"',r'\1"F.Fab"',fp_path.read_text(),count=1);assert n==1
fp_path.write_text(text)
shutil.copyfile(S/'seed.kicad_pcb',O/'seed.kicad_pcb')
d=json.loads((S/'geometry.json').read_text());j=next(e for e in d['entries']if e['ref']=='J701');j['allowed_faces']=['F']
# Conservative swept projection at five material-envelope poses for front parts.
wire_study=R/'hardware/v10/research/camera-microcoax-study/study.json';sources.add(wire_study);boxes=[]
for row in json.loads(wire_study.read_text())['meshes']:
 f=R/row['path'];assert hashlib.sha256(f.read_bytes()).hexdigest()==row['SHA256'];sources.add(f)
 mesh=trimesh.load_mesh(f,process=True);mesh.apply_translation([3.56,0,0]);mesh.apply_transform(trimesh.transformations.rotation_matrix(-math.radians(row['angle_deg']),[1,0,0],point=[0,25.1,6.35]))
 vertices=[]
 for triangle in mesh.triangles:
  polygon=list(triangle)
  for level,sign in [(3.20,1),(4.00,-1)]:
   clipped=[]
   for a,b in zip(polygon,polygon[1:]+polygon[:1]):
    aa=sign*(a[2]-level)>=0;bb=sign*(b[2]-level)>=0
    if aa:clipped.append(a)
    if aa!=bb:clipped.append(a+(b-a)*((level-a[2])/(b[2]-a[2])))
   polygon=clipped
  vertices.extend(polygon)
 if vertices:boxes.append(np.array([np.min(vertices,axis=0),np.max(vertices,axis=0)]))
lo=np.min([b[0]for b in boxes],axis=0);hi=np.max([b[1]for b in boxes],axis=0)
rect=[math.floor((lo[0]-23.25-.15)*1000),math.floor((lo[1]-24.6-.15)*1000),math.ceil((hi[0]-23.25+.15)*1000),math.ceil((hi[1]-24.6+.15)*1000)]
assert rect[0]>5204
d['motion_keepout_um']=rect
parent=R/'hardware/v10/research/front-socket-moving-camera/review-manifest.json';sources.add(parent)
(O/'motion-keepout.json').write_text(json.dumps({'rect_um':rect,'method':'inverse-pose mesh clipped at project F slab3.20..4.00mm; union XY bounds plus0.15mm each side','angles_deg':[0,11.25,22.5,33.75,45],'continuous_sweep_or_tolerance_proof':False},indent=2)+'\n')
d['source_sha256']={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(sources)}
(O/'geometry.json').write_text(json.dumps(d,indent=2)+'\n');print('Prepared65; connector label only changes; native seed copper empty')
