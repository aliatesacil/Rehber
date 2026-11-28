import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Draw XZ slice from actual STL triangles, rather than illustrative geometry."""
from pathlib import Path
import json,hashlib,html
import numpy as np,trimesh,cairosvg
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v22-input-feedback';O=R/'hardware/v10/research/input-feedback-fit'
# Same physical Y plane for all meshes. No mesh graph engine required.
y=20.4;scale=66;left=70;top=85
px=lambda x:left+(x-28)*scale
pz=lambda z:top+(10-z)*scale
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1150" height="760" viewBox="0 0 1150 760"><rect width="1150" height="760" fill="#101925"/><g font-family="DejaVu Sans,sans-serif" fill="#edf4fc">','<text x="40" y="35" font-size="22">Konum sensörü ve mıknatıs tutucusu — v22 aday kesiti</text>','<text x="40" y="60" font-size="13">STL üçgenlerinden X–Z kesiti, Y=20,4 mm; nominal giriş X=34 mm. Boyutlar mm.</text>']
for z in range(3,11):
 svg.append(f'<path d="M {px(28)} {pz(z)} H {px(42)}" stroke="#263446"/><text x="34" y="{pz(z)+4}" font-size="12">{z}</text>')
for x in range(28,43,2):svg.append(f'<path d="M {px(x)} {pz(10)} V {pz(2.5)}" stroke="#263446"/><text x="{px(x)-9}" y="{pz(2.5)+22}" font-size="12">{x}</text>')
spec=[(R/'mechanical/v21-slip-clutch/stl/input.stl','#f1bb5e','Giriş kolu'),(M/'stl/sensors.stl','#52dfa9','Sensör rezervleri'),(M/'stl/capacitors.stl','#96beff','Kondansatör rezervleri'),(M/'stl/cup.stl','#e38753','Alt tutucu'),(M/'stl/cap.stl','#ecac87','Kapak'),(M/'stl/seam.stl','#ffeb88','Çevre bağı'),(M/'stl/topbond.stl','#f8edba','Kol altı bağı'),(M/'stl/potting.stl','#9695ed','Dolgu hacmi'),(M/'stl/magnet.stl','#fa6b85','Mıknatıs')]
counts={}
for path,color,label in spec:
 m=trimesh.load_mesh(path);segments=[]
 for t in m.triangles:
  pts=[]
  for a,b in [(t[0],t[1]),(t[1],t[2]),(t[2],t[0])]:
   da=a[1]-y;db=b[1]-y
   if abs(da)<1e-9:pts.append(a)
   if da*db<0:pts.append(a+(b-a)*(-da)/(db-da))
  unique=[]
  for p in pts:
   if not any(np.linalg.norm(p-q)<1e-8 for q in unique):unique.append(p)
  if len(unique)==2:segments.append(unique)
 counts[str(path.relative_to(R))]=len(segments)
 for a,b in segments:svg.append(f'<path d="M {px(a[0]):.3f} {pz(a[2]):.3f} L {px(b[0]):.3f} {pz(b[2]):.3f}" stroke="{color}" stroke-width="2" fill="none"/>')
for x in [32.75,37.25]:svg.append(f'<circle cx="{px(x)}" cy="{pz(3)}" r="4" fill="#fff"/><path d="M {px(x)} {pz(3)} V {pz(5.5)}" stroke="#9babbf" stroke-dasharray="4 4"/>')
svg.append(f'<text x="{px(35.5)}" y="{pz(4.4)}" font-size="14">2,50 nominal manyetik aralık*</text>')
for i,(_,color,label)in enumerate(spec):
 row=i//3;col=i%3;xx=50+col*350;yy=635+row*25
 svg.append(f'<path d="M {xx} {yy} h22" stroke="{color}" stroke-width="4"/><text x="{xx+32}" y="{yy+4}" font-size="13">{html.escape(label)}</text>')
svg+=['<text x="40" y="724" font-size="12">* Aktif Z=3,00 proje varsayımı; sensör konumu/toleransı ve gerçek manyetik alan doğrulanmadı.</text>','<text x="40" y="746" font-size="12">Rezervler gerçek PCB yerleşimi değildir. Tam 358 parça, FPC, bağlar, dayanıklılık ve toplam ağırlık açık.</text>','</g></svg>']
f=O/'section.svg';f.write_text('\n'.join(svg));cairosvg.svg2png(url=str(f),write_to=str(O/'section.png'))
files=[Path(__file__)]+[p for p,_,_ in spec]
(O/'render-check.json').write_text(json.dumps({'method':'Triangle-plane intersection; no conceptual substitute geometry','section_Y_mm':y,'segment_counts':counts,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files},'goal_complete':False},indent=2)+'\n');print(f)
