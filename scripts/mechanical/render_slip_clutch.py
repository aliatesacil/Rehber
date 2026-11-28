import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Render the actual candidate STL meshes and a magnified spring section."""
from pathlib import Path
import numpy as np,trimesh,cairosvg
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v21-slip-clutch';P=M/'preview';P.mkdir(exist_ok=True)
names=['frame','spring_loaded','spring_free','root_pack','lower_shoe','upper_shoe','output']
meshes={n:trimesh.load_mesh(M/'stl'/(n+'.stl'))for n in names}
colors={'frame':'#bd7835','spring_loaded':'#d74765','spring_free':'#9b51b2','root_pack':'#596c80','lower_shoe':'#374858','upper_shoe':'#374858','output':'#169f9a'}
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="920" viewBox="0 0 1400 920"><rect width="1400" height="920" fill="#f1f5f9"/><g font-family="DejaVu Sans,sans-serif" fill="#173047"><text x="35" y="45" font-size="26">Kamera kapağı için kayabilir yaylı kavrama adayı</text><text x="35" y="78" font-size="17">Gerçek STL izdüşümleri • Kalibre edilmiş kuvvet sınırı veya üretim onayı değildir</text>']
def panel(dx,left,title):
 projected=[];triangles=[]
 for name in names:
  if name=='spring_free':continue
  v=meshes[name].triangles.copy()
  if name!='output':v[:,:,0]+=dx
  x,y,z=v[:,:,0],v[:,:,1],v[:,:,2]
  p=np.stack([.866*x-.5*y,-z-.32*x-.55*y],axis=-1)
  projected.append(p.reshape(-1,2));triangles.append((name,p,v.mean(axis=1)))
 allp=np.concatenate(projected);lo=allp.min(axis=0);hi=allp.max(axis=0);scale=min(580/(hi[0]-lo[0]),330/(hi[1]-lo[1]));origin=np.array([left+25,135])-scale*lo
 s.append(f'<text x="{left+25}" y="115" font-size="20">{title}</text>')
 for name,p,centers in triangles:
  for i in np.argsort(centers[:,2]+.05*centers[:,1]):
   pts=' '.join(f'{a:.2f},{b:.2f}'for a,b in p[i]*scale+origin)
   s.append(f'<polygon points="{pts}" fill="{colors[name]}" stroke="{colors[name]}" stroke-width=".12"/>')
panel(0,10,'Kapalı konum: giriş = çıkış = 34 mm')
panel(5.5,710,'Kayma örneği: giriş 39,5 / çıkış 34 mm')
s.append('<text x="35" y="510" font-size="17">Turuncu: giriş çerçevesi • pembe: yay • koyu: pabuçlar • turkuaz: çıkış rayı ve takipçi</text>')
s.append('<text x="35" y="545" font-size="19">Yay bölgesi, Y–Z yan kesit (Z büyütülmüş; üst bağlantı kolu kesilmiştir)</text>')
s.append('<defs><clipPath id="section"><rect x="45" y="575" width="920" height="215"/></clipPath></defs><g clip-path="url(#section)">')
for name in ['frame','output','root_pack','lower_shoe','upper_shoe','spring_loaded','spring_free']:
 for tri in meshes[name].triangles:
  if tri[:,1].max()>22.15 or tri[:,1].min()<18.65:continue
  pts=' '.join(f'{55+(y-18.7)*260:.2f},{780-(z-7.5)*180:.2f}'for x,y,z in tri)
  s.append(f'<polygon points="{pts}" fill="{colors[name]}" opacity="{.5 if name=="spring_free" else .85}"/>')
s+=['</g>','<text x="1010" y="610" font-size="18">Yay: 1,5 × 2 × 0,10 mm</text>','<text x="1010" y="650" font-size="17">Ön sehim: 0,072 mm</text>','<text x="1010" y="685" font-size="17">Mor: yüksüz yay</text>','<text x="1010" y="720" font-size="17">Pembe: nominal yüklü yay</text>','<text x="35" y="835" font-size="17">0,25 N kayma yalnız varsayımsal sürtünme hesabıdır; malzeme, tutucu, aşınma ve gerçek kuvvet ölçümü açık.</text>','<text x="35" y="875" font-size="17">Kamera/kasa/servo bu detay görünüşünde gizlidir. Batarya, servo ve kamera ana gövdede kalır.</text></g></svg>']
(P/'slip-clutch.svg').write_text(''.join(s));cairosvg.svg2png(url=str(P/'slip-clutch.svg'),write_to=str(P/'slip-clutch.png'));print('Actual STL views rendered.')
