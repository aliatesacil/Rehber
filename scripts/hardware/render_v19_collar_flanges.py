import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Actual failed/intermediate guard STL projections; never render as finished safe design."""
from pathlib import Path
import hashlib,json
import trimesh,cairosvg
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v19-collar-flanges';P=M;O=R/'hardware/v10/research/servo-collar-flanges';(M/'preview').mkdir(exist_ok=True)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="690" viewBox="0 0 1200 690"><rect width="1200" height="690" fill="#f1f5f9"/><g font-family="DejaVu Sans,sans-serif" fill="#19364b">']
files=[Path(__file__),O/'geometry-pilot-check.json']
def text(x,y,t,n=18):svg.append(f'<text x="{x}" y="{y}" font-size="{n}">{t}</text>')
def draw(mesh,x,col):
 for tri in mesh.triangles:
  # Crop projection to the camera/hinge region; actual mesh, no invented solids.
  if tri[:,1].max()<18:continue
  points=' '.join(f'{x+(v[1]-18)*14:.3f},{440-v[2]*14:.3f}'for v in tri)
  svg.append(f'<polygon points="{points}" fill="{col}"/>')
text(30,40,'REHBER • Muhafaza ve hareketli flanş pilotu',27)
text(30,77,'Ön örtü üst kenara; yanlar ve arka örtü alt çevreye bağlanır.',20)
text(30,111,'Yalnız nominal CAD; tolerans, kuvvet ve fiziksel güvenlik doğrulanmadı.',18)
for angle,x,label in [(0,65,'Kapalı • 0°'),(45,650,'Açık • 45°')]:
 text(x,155,label,22)
 f=P/'stl/fixed.stl';draw(trimesh.load_mesh(f),x,'#becbd7');files.append(f)
 f=M/'stl'/f'guard_{angle}.stl';draw(trimesh.load_mesh(f),x,'#e8a354');files.append(f)
 # Transform actual retained moving mesh with exact same hinge rotation.
 f=M/'stl/moving.stl';m=trimesh.load_mesh(f);m.apply_translation([0,-25.1,-6.35]);m.apply_transform(trimesh.transformations.rotation_matrix(angle*3.141592653589793/180,[1,0,0]));m.apply_translation([0,25.1,6.35]);draw(m,x,'#5e9dbb');files.append(f)
 for part in ['cup_left','cup_right']:
  f=M/'stl'/f'{part}.stl'
  if f.exists():draw(trimesh.load_mesh(f),x,'#aa739c');files.append(f)
 text(x,475,'Turuncu: ince örtü adayı',18)
 text(x,506,'Mavi: hareketli kamera taşıyıcısı',18)
text(30,560,'Mor: kapalı uç muhafazaları • turuncu: örtü ve hareketli flanşları.',19)
text(30,597,'Dört pilot açı ve montaj yolu incelenir; tüm bağlama ve dayanım şartları hâlâ açık.',18)
text(30,634,'STL YZ izdüşümü; görüntüde üst üste görünmek tek başına 3D çakışma kanıtı değildir.',16)
text(30,669,'Fiziksel sıkışma kuvveti, elastomer katlanması, yırtılma ve çevrim ömrü doğrulanmadı.',17)
svg.append('</g></svg>');p=M/'preview/collar-flanges.svg';p.write_text('\n'.join(svg)+'\n');png=M/'preview/collar-flanges.png';cairosvg.svg2png(url=str(p),write_to=str(png));files += [p,png]
(M/'preview/check.json').write_text(json.dumps(dict(status='COLLAR_FLANGE_PROJECTION_NOT_SAFETY_APPROVAL',visual_review_pending=True,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(set(files))}),indent=2)+'\n');print('Intermediateguardwithactualcontactoverlays rendered.',flush=True)
