import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Actual STL top projection with schematic numeric Z-stack, clearly marked."""
from pathlib import Path
import json,hashlib
import trimesh,cairosvg
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v16-servo-spec';load=lambda n:trimesh.load_mesh(M/'stl'/(n+'.stl'))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820"><rect width="1200" height="820" fill="#f1f5f9"/><g font-family="DejaVu Sans,sans-serif" fill="#183348">']
def text(x,y,s,n=18):svg.append(f'<text x="{x}" y="{y}" font-size="{n}">{s}</text>')
def rect(x,y,w,h,col):svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{col}"/>')
def draw(n,col):
 for tri in load(n).triangles:
  pts=' '.join(f'{55+v[0]*9:.3f},{155+v[1]*9:.3f}'for v in tri)
  svg.append(f'<polygon points="{pts}" fill="{col}"/>')
text(35,42,'REHBER • Batarya, servo ve kamera ana gövdede',27)
text(35,77,'Kapalı hedef 47 × 41 × 9,85 mm • kordon ve toka dahil 60 g sınırı',20)
text(55,126,'STL üst izdüşümü • sabit çatı gizlendi',19)
for n,col in [('base_assembly','#c4ced9'),('rear_plate','#9fadc0'),('nrf_rear','#ce7aa0'),('pin','#66788a'),('battery','#67a787'),('servo','#e4a451'),('moving','#5e9dbb')]:draw(n,col)
text(87,285,'BATARYA',19);text(87,315,'270 mAh aday',16);text(287,240,'SERVO',18);text(287,269,'6,5 mm zarf',15)
text(283,450,'HAREKETLİ',17);text(292,477,'KAMERA',17)
text(70,554,'19 × 28 × 7,1 mm batarya zarfı korundu.',17)
text(645,126,'Servo bölgesi Z kesiti • nominal ölçüler',19)
# Schematic cross-section: exact Z values, compressed/invented horizontal spans.
y=lambda z:650-z*45
for lo,hi,x,w,col in [(0,.3,680,290,'#9fadc0'),(.3,.37,700,250,'#d79b51'),(.7,2.15,735,180,'#ce7aa0'),(2.15,2.75,675,320,'#5b997d'),(2.95,9.45,680,300,'#e4a451'),(9.63,9.70,670,320,'#d79b51'),(9.70,9.85,660,340,'#9fadc0')]:rect(x,y(hi),w,(hi-lo)*45,col)
text(672,179,'Yerel metal çatı 0,15 mm + iç film 0,07 mm',17)
text(689,355,'SERVO • Z 2,95..9,45 mm',18)
text(693,391,'Garantili azami yükseklik henüz yok.',15)
text(1008,228,'0,18 mm',17);text(1008,251,'nominal boşluk',14)
text(1008,506,'PCB üstü',15);text(1008,529,'0,20 mm',17)
text(703,572,'nRF9151 alt yüz zarfı',16)
text(640,689,'Tolerans varsayımlı üst boşluk: 0,061 mm.',17)
text(35,728,'Ağırlık bütçesi 57,2 g; tartım yapılmadı. 67 büyük parça çakışma kontrolü geçti.',20)
text(35,761,'Tam 310 parçalı PCB / kablolar, kavrama, körük ve dinamik kamera FPC henüz sığma doğrulamasında yok.',16)
text(35,791,'Bu çizim üretim, sıkışma güvenliği veya dayanıklılık onayı değildir.',16)
svg.append('</g></svg>');p=M/'preview/internal-body.svg';p.write_text('\n'.join(svg)+'\n');cairosvg.svg2png(url=str(p),write_to=str(M/'preview/internal-body.png'))
files=[Path(__file__),p,M/'preview/internal-body.png']+[M/'stl'/(n+'.stl')for n in ['base_assembly','rear_plate','nrf_rear','pin','battery','servo','moving']]
(M/'preview/check.json').write_text(json.dumps(dict(status='STL_PROJECTION_AND_DECLARED_SCHEMATIC_STACK_RENDERED',visual_review_pending=True,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files}),indent=2)+'\n')
print('Actual STL top projection, schematicZsection rendered.',flush=True)
