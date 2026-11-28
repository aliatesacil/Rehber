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
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/guard-fit-mount';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
n=json.loads((O/'native-check.json').read_text());extra=json.loads((O/'fixed-scene-check.json').read_text());audit=json.loads((O/'mount-audit.json').read_text());before_file=R/'hardware/v10/research/camera-carrier-deck/native-check.json';before=json.loads(before_file.read_text());rows={q['label']:q for q in n['results']};old={q['label']:q for q in before['results']};ee={q['label']:q for q in extra['results']}
for a in [0.,22.5,45.]:assert rows['PCB_guard_'+str(a)]['status']=='EMPTY_RESERVATION_INTERSECTION'and rows['original_guard_removed_'+str(a)]['status']=='EMPTY_RESERVATION_INTERSECTION'
for a in [11.25,33.75]:assert ee['PCB_guard_'+str(a)]['status']=='EMPTY_RESERVATION_INTERSECTION'
assert rows['guard_backing_loss_witness']['status']=='EMPTY_RESERVATION_INTERSECTION'
for a in [0.,22.5,45.]:assert ee['guard_mesh_'+str(a)]['watertight']and ee['guard_mesh_'+str(a)]['winding_consistent']
X=lambda x:45+(x-22.5)*23;Y=lambda y:125+(y-22.5)*23
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="850" viewBox="0 0 1200 850"><rect width="1200" height="850" fill="white"/><g font-family="sans-serif" fill="#183347">',
'<text x="28" y="37" font-size="25">Öne alınan montaj: zar / kart örnek çakışmaları giderildi</text>',
'<text x="28" y="68" font-size="16">Zar yüzeyi kesilmedi; kenar birleşimine malzeme eklendi. Ana kartla çakışmalar ve fiziksel doğrulama hâlâ açık.</text>',
'<text x="35" y="108" font-size="17">Üstten izdüşüm; farklı yükseklikler üst üste görünür</text>'];assets=[]
def draw_mesh(file,color):
 m=trimesh.load_mesh(file,process=True);assets.append(file);geom=unary_union([p for tri in m.triangles if (p:=Polygon(tri[:,:2])).area>1e-9]);polys=sorted(list(geom.geoms)if geom.geom_type=='MultiPolygon'else[geom],key=lambda p:tuple(p.bounds))
 for p in polys:
  paths=[]
  for ring in [p.exterior,*sorted(p.interiors,key=lambda r:tuple(r.bounds))]:
   v=[(round(x,6),round(y,6))for x,y in list(ring.coords)[:-1]];i=min(range(len(v)),key=lambda i:v[i]);v=v[i:]+v[:i];v=min(v,[v[0],*reversed(v[1:])]);paths.append('M'+' '.join(f'{X(x):.3f},{Y(y):.3f}'for x,y in v)+'Z')
  svg.append(f'<path d="{" ".join(paths)}" fill="{color}" fill-rule="evenodd" stroke="#34495e" stroke-width=".7"/>')
draw_mesh(O/'native-probes/steel.stl','#cad1d7');draw_mesh(O/'native-probes/polymer.stl','#5585ad')
points=audit['native_outline_world_XY_mm']
for dy,color,dash in [(.65,'#999','stroke-dasharray="6 4"'),(0,'#1b8554','')]:
 path='M'+' '.join(f'{X(x):.3f},{Y(y+dy):.3f}'for x,y in points)+'Z';svg.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.5" {dash}/>')
for i,q in enumerate(audit['supports'],1):
 x,y=q['center_mm'];svg.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="13.8" fill="#ba513d"/><text x="{X(x)-5}" y="{Y(y)+5}" fill="white" font-size="14">{i}</text>')
svg.extend(['<text x="45" y="565" font-size="16">Yeşil: yeni PCB sınırı · kesikli: önceki konum</text>','<text x="45" y="595" font-size="16">Montaj Y yönünde -0,65 mm; native PCB değişmedi.</text>',
'<text x="710" y="120" font-size="19">Zar / PCB rezerv çakışması [mm³]</text>','<text x="710" y="160" font-size="17">Açı</text><text x="830" y="160" font-size="17">Önce</text><text x="1015" y="160" font-size="17">Sonra</text>'])
for i,a in enumerate([0.,22.5,45.]):
 y=205+i*45;v=old['PCB_guard_'+str(a)]['volume_mm3'];svg.append(f'<text x="710" y="{y}" font-size="18">{str(a).replace(".",",")}°</text><text x="830" y="{y}" font-size="18">{v:.6f}</text><text x="1015" y="{y}" font-size="18" fill="#1b8554">0</text>')
svg.extend(['<text x="710" y="350" font-size="16">11,25° ve 33,75° ek kontrolleri de boş.</text>','<text x="710" y="390" font-size="16">Eski zar hacmi çıkarılmadı; destek kaybı tanığı boş.</text>','<text x="710" y="430" font-size="16">Üç zar ağı kapalı / tutarlı dışa aktarıldı.</text>','<text x="710" y="460" font-size="15">Bu, fiziksel sızdırmazlık veya dayanım testi değildir.</text>',
'<text x="710" y="515" font-size="19" fill="#a64229">Ana PCB ile üç çakışma sürüyor</text>'])
for i,a in enumerate([0.,22.5,45.]):svg.append(f'<text x="710" y="{550+i*28}" font-size="16">{a:g}°: {rows["native_main_"+str(a)]["volume_mm3"]:.6f} mm³</text>')
svg.extend(['<text x="28" y="675" font-size="17">Menteşe çekirdeği korundu. Bağ bölgesi dışındaki kontrol, tam bağ yüzeyi / kuvvet kanıtı değildir.</text>','<text x="28" y="712" font-size="17">Zarın poz modelleri, malzemenin gerçek katlanmasını ve ömrünü kanıtlamaz. Ağırlık ölçülmedi.</text>','<text x="28" y="749" font-size="17">Ana kart kesimi / yerleşimi, gerçek FPC ve kamera bağlantısı ile üretim toleransları açık.</text>','<text x="28" y="812" font-size="17">47 × 41 × 9,85 mm / 60 g; batarya + servo + kapalı kamera ana gövdede. Hedef henüz tamamlanmadı.</text>','</g></svg>'])
out=O/'preview';out.mkdir(exist_ok=True);file=out/'guard-fit-layout.svg';file.write_text('\n'.join(svg)+'\n');png=file.with_suffix('.png');cairosvg.svg2png(url=str(file),write_to=str(png),background_color='white')
(O/'render-check.json').write_text(json.dumps({'status':'FORWARD_MOUNT_NATIVE_PROJECTION_AND_BEFORE_AFTER_NOT_SAFETY_APPROVAL','source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'native-check.json',O/'fixed-scene-check.json',O/'mount-audit.json',before_file,*assets]},'artifacts':{str(f.relative_to(R)):sha(f)for f in [file,png]},'physical_test':False,'goal_complete':False},indent=2)+'\n');print('rendered',png)
