import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib
import trimesh,cairosvg
from shapely.geometry import Polygon
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-carrier-deck';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
n=json.loads((O/'native-check.json').read_text());b=json.loads((O/'build-check.json').read_text());c=json.loads((O/'coil-profile.json').read_text());rows={q['label']:q for q in n['results']}
assert rows['retained_hinge_core_difference']['status']=='EMPTY_RESERVATION_INTERSECTION'
X=lambda x:50+(x-23)*25;Y=lambda y:140+(y-23)*25
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="850" viewBox="0 0 1200 850"><rect width="1200" height="850" fill="white"/><g font-family="sans-serif" fill="#173347">',
'<text x="30" y="38" font-size="25">Kamera taşıyıcısı adayı — koruyucu zarla uyum henüz çözülmedi</text>',
'<text x="30" y="70" font-size="16">Native STL üstten izdüşümü ve patlatılmış katman şeması; fiziksel güvenlik / dayanım / tam sığma onayı değildir.</text>',
'<text x="40" y="112" font-size="18">Üstten görünüm: düşey kablo geçişi bu izdüşümde görünmez</text>']
assets=[]
def draw_mesh(path,color):
 mesh=trimesh.load_mesh(path,process=True);assets.append(path);polys=[]
 for tri in mesh.triangles:
  p=Polygon(tri[:,:2])
  if p.area>1e-9:polys.append(p)
 geom=unary_union(polys);parts=sorted(list(geom.geoms)if geom.geom_type=='MultiPolygon'else[geom],key=lambda p:tuple(p.bounds))
 for p in parts:
  text=[]
  for ring in [p.exterior,*sorted(p.interiors,key=lambda r:tuple(r.bounds))]:
   coords=[(round(x,6),round(y,6))for x,y in list(ring.coords)[:-1]];k=min(range(len(coords)),key=lambda k:coords[k]);a=coords[k:]+coords[:k];b=[a[0],*reversed(a[1:])];coords=min(a,b);text.append('M'+' '.join(f'{X(x):.3f},{Y(y):.3f}'for x,y in coords)+'Z')
  svg.append(f'<path d="{" ".join(text)}" fill="{color}" fill-rule="evenodd" stroke="#34495e" stroke-width=".7"/>')
draw_mesh(O/'native-probes/steel.stl','#c4ccd2');draw_mesh(O/'native-probes/polymer.stl','#5485af');draw_mesh(R/c['meshes'][0]['path'],'#63c8ce')
for i,(x,y)in enumerate(b['support_centers_mm'],1):svg.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="15" fill="#ba513d"/><text x="{X(x)-5}" y="{Y(y)+5}" fill="white" font-size="14">{i}</text>')
svg.extend(['<text x="50" y="590" font-size="16">Mavi: polimer çerçeve · gri: metal plaka</text>','<text x="50" y="620" font-size="16">Turkuaz: kapalı kablo zarfı · kırmızı: PCB destekleri</text>'])
layers=[('Polimer / kamera montaj yüzeyi','4,15 mm ve üzeri',140,55,'#5485af'),('İnce bağ katmanı','4,10–4,15 mm',225,12,'#e9c66e'),('Metal plaka','3,90–4,10 mm',285,22,'#c4ccd2'),('Yalıtkan film','3,85–3,90 mm',355,12,'#b7c78d'),('Üç yalıtkan ara parça','3,35–3,85 mm',415,42,'#ba513d'),('PCB bağ katmanı','3,25–3,35 mm',510,12,'#e9c66e')]
for label,z,y,h,color in layers:
 svg.append(f'<rect x="730" y="{y}" width="350" height="{h}" fill="{color}" stroke="#506576"/><text x="730" y="{y-9}" font-size="16">{label}</text><text x="1090" y="{y+h}" font-size="13">{z}</text>')
svg.extend(['<text x="730" y="565" font-size="15">Düşey aralıklar açıklama için büyütüldü.</text>',
'<text x="30" y="686" font-size="17">Menteşe çekirdeği aynı; taşıyıcı modelinin birleşik mesh’i tek bağlı hacimdir.</text>',
'<text x="30" y="721" font-size="17">Koruyucu zar/kart çakışmaları ve zarın yerel desteği açık. Yapışma alanı, yapışma dayanımı değildir.</text>',
'<text x="30" y="756" font-size="17">Malzeme ve yoğunluk seçilmedi: hacim azalması, daha düşük ağırlık kanıtı değildir.</text>',
'<text x="30" y="811" font-size="17">47 × 41 × 9,85 mm / 60 g; batarya + servo + kapalı kamera ana gövdede. Tam hedef henüz doğrulanmadı.</text>',
'</g></svg>'])
out=O/'preview';out.mkdir(exist_ok=True);f=out/'deck-layout.svg';f.write_text('\n'.join(svg)+'\n');png=f.with_suffix('.png');cairosvg.svg2png(url=str(f),write_to=str(png),background_color='white')
(O/'render-check.json').write_text(json.dumps({'status':'NATIVE_XY_PROJECTION_AND_LAYER_DIAGRAM_NOT_SAFETY_ACCEPTANCE','source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'native-check.json',O/'build-check.json',O/'coil-profile.json',*assets]},'artifacts':{str(f.relative_to(R)):sha(f)for f in [f,png]},'physical_test':False,'goal_complete':False},indent=2)+'\n');print('rendered',png)
