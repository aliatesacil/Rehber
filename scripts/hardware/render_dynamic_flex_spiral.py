import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Actual STL section through the middle of the strip width."""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh,cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/dynamic-flex-spiral';M=R/'mechanical/v23-dynamic-flex';xplane=28.45
px=lambda y:70+(y-21.9)*72
py=lambda z:85+(9.9-z)*72
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="680" viewBox="0 0 1000 680"><rect width="1000" height="680" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#213344">','<text x="35" y="33" font-size="23">Sabit uzunluklu spiral dinamik bölüm adayı</text>','<text x="35" y="60" font-size="13">Gerçek STL kesiti: X=28,45 mm. Bu çizim tam kamera kablosu veya boş kasa kanıtı değildir.</text>']
for z in range(3,11):svg.append(f'<path d="M70 {py(z)} H550" stroke="#e0e6ec"/><text x="42" y="{py(z)+4}" font-size="12">{z}</text>')
for y in range(22,29):svg.append(f'<path d="M{px(y)} 80 V590" stroke="#e0e6ec"/><text x="{px(y)-6}" y="615" font-size="12">{y}</text>')
files=[Path(__file__),O/'screen.json'];counts={}
for tag,color in [('0p0','#257db1'),('45p0','#db792a')]:
 p=M/'stl'/('flex_'+tag+'.stl');files.append(p);m=trimesh.load_mesh(p);n=0
 for t in m.triangles:
  points=[]
  for a,b in [(t[0],t[1]),(t[1],t[2]),(t[2],t[0])]:
   da=a[0]-xplane;db=b[0]-xplane
   if da*db<0:points.append(a+(b-a)*(-da)/(db-da))
  if len(points)==2:
   a,b=points;svg.append(f'<path d="M{px(a[1]):.3f} {py(a[2]):.3f} L{px(b[1]):.3f} {py(b[2]):.3f}" stroke="{color}" stroke-width="1.6"/>');n+=1
 counts[tag]=n
svg+=['<text x="610" y="130" font-size="17">Mavi: 0° / Turuncu: 45°</text>','<text x="610" y="172" font-size="15">Nötr çizgi: 13,2613 mm</text>','<text x="610" y="204" font-size="15">Genişlik: 6,5 mm</text>','<text x="610" y="236" font-size="15">Varsayılan kalınlık: 0,10 mm</text>','<text x="610" y="268" font-size="15">İç / dış uç: R1,5 / R2,7</text>','<text x="610" y="326" font-size="13">Uç teğetleri korunur; kesit burulmaz.</text>','<text x="610" y="358" font-size="13">Katman / bakır / yorulma seçilmedi.</text>','<text x="610" y="390" font-size="13">Kamera taşıyıcısı için port gerekebilir.</text>','<text x="610" y="422" font-size="13">Uç kabloları ve soket henüz yok.</text>','<text x="70" y="645" font-size="13">Y (mm); düşey eksen Z (mm). Gövdeye yerleşim ve bütün hareket için çakışma kabulü yoktur.</text>','</g></svg>']
p=O/'section.svg';p.write_text('\n'.join(svg));cairosvg.svg2png(url=str(p),write_to=str(O/'section.png'))
(O/'render-check.json').write_text(json.dumps({'section_X_mm':xplane,'method':'Actual STL triangle-plane intersections','segments':counts,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files},'goal_complete':False},indent=2)+'\n');print(p)
