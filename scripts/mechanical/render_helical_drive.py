import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Project actual cam/yoke/carrier meshes; drawing is a mechanical cutaway."""
from pathlib import Path
import math,numpy as np,trimesh,cairosvg
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v20-helical-drive';P=M/'preview';P.mkdir(exist_ok=True)
base={n:trimesh.load_mesh(M/'stl'/(n+'.stl'))for n in ['cam','yoke','carrier-final']}
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="780" viewBox="0 0 1300 780"><rect width="1300" height="780" fill="#f3f6fa"/><g font-family="DejaVu Sans,sans-serif" fill="#173047"><text x="35" y="45" font-size="25">Doğrusal servo → helisel kam → kamera taşıyıcısı</text><text x="35" y="82" font-size="17">Nominal aktarım adayı; gerçek slider bağlantısı / kuvvet sınırlayıcı / enerjisiz tutma açık</text>']
def draw(angle,offset):
 meshes={n:m.copy()for n,m in base.items()};rot=trimesh.transformations.rotation_matrix(math.radians(angle),[1,0,0])
 for n in ['cam','carrier-final']:
  meshes[n].apply_translation([0,-25.1,-6.35]);meshes[n].apply_transform(rot);meshes[n].apply_translation([0,25.1,6.35])
 meshes['yoke'].apply_translation([3*math.radians(angle),0,0])
 def project(v):
  x,y,z=v-[33,24,6.35];return offset+235+12*(.866*x-.5*y),430-12*(z+.32*x+.55*y)
 for n,col,opacity in [('carrier-final','#6d9db9',.16),('cam','#c99726',1),('yoke','#546878',1)]:
  triangles=sorted(meshes[n].triangles,key=lambda t:t.mean(axis=0)[0]+t.mean(axis=0)[1])
  for tri in triangles:
   points=' '.join(f'{a:.2f},{b:.2f}'for a,b in [project(v)for v in tri]);svg.append(f'<polygon points="{points}" fill="{col}" opacity="{opacity}"/>')
 svg.append(f'<text x="{offset+35}" y="140" font-size="23">{angle}° | giriş stroku {3*math.radians(angle):.3f} mm</text>')
draw(0,0);draw(45,650)
svg += ['<text x="35" y="625" font-size="18">Altın: kam • gri: giriş köprüsü ve takipçi • saydam mavi: kesilmiş taşıyıcı</text>','<text x="35" y="664" font-size="17">Mekanizma görünüşü: kamera, sabit kasa ve örtü gösterilmez; bunlar pilot çakışma kontrollerine dahildir.</text>','<text x="35" y="703" font-size="17">x = 34 mm + 3 mm/rad × açı → 45° için 2,356 mm; servo katalog stroku 9 mm.</text>','<text x="35" y="742" font-size="17">Bu çizim parmak sıkışma güvenliği, dayanıklılık veya tam354 parça sığma onayı değildir.</text></g></svg>']
(P/'helical-drive.svg').write_text(''.join(svg));cairosvg.svg2png(url=str(P/'helical-drive.svg'),write_to=str(P/'helical-drive.png'));print('Actual mesh cutaway rendered.')
