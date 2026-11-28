import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib,math,subprocess,os
import trimesh,cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/static-main-flex-reservation';D=O/'preview';D.mkdir(exist_ok=True)
report=O/'screen-check.json';d=json.loads(report.read_text());stl=O/'static-flex-reservation.stl';scad=R/'mechanical/v48-static-main-flex-reservation/static_main_flex.scad'
q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(stl),'-D','probe=0',str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=180)
stl.with_suffix('.log').write_text(q.stdout+q.stderr)
assert q.returncode==0 and 'WARNING:'not in q.stderr and 'ERROR:'not in q.stderr,q.stderr
m=trimesh.load_mesh(stl,process=True);assert m.is_watertight
# Connectivity without optional trimesh graph dependencies.
parent=list(range(len(m.vertices)))
def root(x):
 while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
 return x
for f in m.faces:
 for a,b in zip(f,[f[1],f[2],f[0]]):parent[root(int(a))]=root(int(b))
assert len({root(i)for i in range(len(parent))})==1
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="820"><rect width="1440" height="820" fill="#f7f9fc"/><g font-family="DejaVu Sans,sans-serif" fill="#24374a">']
def text(x,y,t,size=19):s.append(f'<text x="{x}" y="{y}" font-size="{size}">{t}</text>')
def poly(points,fill,stroke='#8a9aaa',opacity=1):s.append('<polygon points="'+' '.join(f'{a:.3f},{b:.3f}'for a,b in points)+f'" fill="{fill}" fill-opacity="{opacity}" stroke="{stroke}" stroke-width=".35"/>')
def project(v):x,y,z=v;return(440+13*(x-y)*math.sqrt(3)/2,180+13*((x+y)/2-z))
text(45,45,'Ana gövdede sabit esnek bağlantı güzergâhı',30)
text(45,80,'CAD rezervi: çalışan elektrik bağlantısı veya üretim onayı değildir.',20)
cell=trimesh.creation.box(extents=[19,28,7.1]);cell.apply_translation([1.55+9.5,3.1+14,1.81+3.55]);faces=[]
for mesh,color,alpha in[(cell,'#bdcbd7',.55),(m,'#d78b20',1)]:
 for f in mesh.faces:
  tri=mesh.vertices[f];faces.append((float(tri.mean(axis=0).sum()),[project(q)for q in tri],color,alpha))
for _,pts,color,alpha in sorted(faces,key=lambda q:q[0]):poly(pts,color,'#99704a'if color=='#d78b20'else'#9caebd',alpha)
text(55,610,'Gri: batarya; sarı: katlanmış FPC rezervi.',19)
text(55,644,'Batarya CAD değişikliği: −0,35 mm X / +0,20 mm Y.',18)
text(55,677,'Kasa, menteşe desteği ve kordon değiştirilmedi.',18)
text(790,145,'Geometri kontrolü',26)
for i,t in enumerate(['7 sabit CAD sorgusunda kesişim yok.','68 kamera rezervi, 45 hareket aralığı.','Hesaplanan en küçük kamera payı: 1,05 mm.','Batarya tamamen ana gövdede kalıyor.']):text(790,190+36*i,t,19)
text(790,375,'Elektrik ve montaj hâlâ açık',25)
for i,t in enumerate(['27 alt-bölge parçası / 26 ortak elektrik hattı.','FPC uçları 16 B-yüzü yerleşim alanıyla örtüşüyor.','Padler, izler ve kart ayrımı henüz uygulanmadı.','0,10 mm FPC / R=1 mm: tarama varsayımı.','Akım, gerinim, yalıtım ve tutma doğrulanmadı.']):text(790,420+36*i,t,18)
text(45,765,'Dış hedef: 47 × 41 × 9,85 mm; kordon/toka dahil ≤60 g. Tam sığma, kütle ve fiziksel testler açık.',19)
s+=['</g></svg>'];svg=''.join(s);(D/'static-flex-reservation.svg').write_text(svg);cairosvg.svg2png(bytestring=svg.encode(),write_to=str(D/'static-flex-reservation.png'))
out={'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in[report,stl,scad,stl.with_suffix('.log'),Path(__file__).resolve()]},'mesh_watertight':True,'mesh_connected_components':1,'mesh_volume_mm3':float(m.volume),'mesh_bounds_mm':m.bounds.tolist(),'mesh_geometry_not_manufactured_laminate':True,'physical_test':False}
(O/'render-check.json').write_text(json.dumps(out,indent=2)+'\n')
