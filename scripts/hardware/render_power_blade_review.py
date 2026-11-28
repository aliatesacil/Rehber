import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Show native electrical artwork beside explicitly rejected mechanical proposals."""
from pathlib import Path
import json,html,base64,hashlib
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-blade-prototype';assert not(O/'review-manifest.json').exists();out=O/'preview';out.mkdir(exist_ok=True);n=json.loads((O/'native-check.json').read_text());m=json.loads((O/'mechanical-check.json').read_text());c=json.loads((O/'contour/allocation-check.json').read_text());assert n['native_DRC']==0 and not m['all9_new_queries_empty']and not c['all4_fixed_reservation_queries_empty']
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1420" height="1080" viewBox="0 0 1420 1080"><rect width="1420" height="1080" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#193b50">']
def txt(x,y,t,size=17,col='#193b50'):svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{html.escape(t)}</text>')
def rect(x,y,w,h,color,stroke='#557080',rx=0):svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{color}" stroke="{stroke}" stroke-width="1.2"/>')
txt(30,38,'Besleme kartı: elektrik prototipi hazır, üç mekanik yerleşim reddedildi',25)
txt(30,70,'Batarya, servo ve kapalı kamera ana gövdede kalır. Bu aday üretime veya ana sisteme seçilmedi.',18)
txt(36,115,'Üstten zarf izdüşümü · farklı Z seviyeleri üst üste',17)
s=11;X=lambda x:36+x*s;Y=lambda y:148+y*s
rect(X(0),Y(0),47*s,41*s,'#f5f8f8','#6d8585',42)
rect(X(1.9),Y(2.9),19*s,28*s,'#c8dfc4','#62835d');txt(X(4),Y(16),'Batarya',18)
rect(X(23.8),Y(3.6),21.2*s,15*s,'#eed1ab','#9b7138');txt(X(30),Y(10),'Servo',18)
rect(X(23.15),Y(24.05),21.9*s,15.35*s,'#c3d9e6','#547b96');txt(X(26),Y(33),'Kapalı kamera',17)
rect(X(21.65),Y(3),1.75*s,15*s,'#6d9db3','#2d5c75')
rect(X(21.15),Y(18.7),1.75*s,12*s,'#f2aaa4','#ad3e35')
rect(X(21.05),Y(21.65),1.95*s,6.9*s,'none','#a2231d')
txt(36,642,'Kırmızı: reddedilen yan kart / menteşe muhafazası.',16,'#a23e27')
txt(36,668,'İlk enine yerleşim de servo kavramasıyla çakıştı.',16,'#a23e27')
txt(36,706,'Ana kart, eSIM, sağlık ve kamera projeleri değiştirilmedi.',16)
txt(36,733,'Yeni prototipteki 8 parça henüz ana karttan çıkarılmadı.',16)
txt(650,115,'Gerçek KiCad F.Cu / F.Fab / Edge.Cuts çizimi',20)
raw=(out/'native-F-Cu.svg').read_bytes();encoded=base64.b64encode(raw).decode();svg.append(f'<image x="650" y="138" width="715" height="360" href="data:image/svg+xml;base64,{encoded}"/>')
txt(650,535,'12 × 6,2 × 0,4 mm · 9 referans · 7 ağ',19)
txt(650,567,'ERC 0 · DRC 0 · çizilmemiş 0 · şema eşleşmesi 0',18)
txt(650,599,'GND dönüş via’sı lazer via’ya çevrilince kopma yakalandı.',16)
txt(650,631,'U3 GND via/pasta örtüşmesi: dolgu/kapama onaysız.',16,'#a23e27')
txt(650,683,'Mekanik kapılar GEÇMEDİ',21,'#a23e27')
case=next(q for q in m['results']if q['probe']==1);old=m['initial_transverse_placement_REJECTED'];foot=next(q for q in c['results']if q['probe']==1)
for i,t in enumerate([f'Enine kart / kavrama: {old["volume_mm3"]:.3f} mm³',f'Yan kart / kasa: {case["volume_mm3"]:.3f} mm³','Yan kart / koruyucu: beş pilot açıda pozitif kesişim',f'Çentikli boş kontur / taşıyıcı ayak: {foot["volume_mm3"]:.3f} mm³']):txt(650,716+i*29,t,16,'#a23e27')
# Actual native-readback polygon; red rectangle is the overlap bounding box.
txt(36,795,'Boş çentikli kontur: devre yerleştirilmedi',18)
scale=19;ox=72;oy=985;pts=' '.join(f'{ox+u*scale},{oy-v*scale}'for u,v in c['native_outline_points_mm']);svg.append(f'<polygon points="{pts}" fill="#dbe7e9" stroke="#416c7c" stroke-width="1.5"/>')
rect(ox+4*scale,oy-1.80492*scale,3.2*scale,1.80492*scale,'#e9a29d','#9e3028')
txt(340,856,'Kırmızı: ayakla çakışmanın sınır kutusu',15,'#a23e27')
txt(340,887,f'Alt köprü: {c["center_neck_native_width_mm"]:.3f} mm',15)
txt(340,916,'Geçiş, rota kapasitesi ve dayanım doğrulanmadı.',15)
txt(36,1042,'47 × 41 × 9,85 mm / kordon ve toka dahil 60 g; tam sığma, pil süresi, kuvvet, ömür ve gerçek sağlık ölçümü açık.',17)
svg.append('</g></svg>');f=out/'power-blade-review.svg';f.write_text('\n'.join(svg)+'\n');cairosvg.svg2png(url=str(f),write_to=str(f.with_suffix('.png')))
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();(O/'render-check.json').write_text(json.dumps({'status':'ACTUAL_NATIVE_PCB_AND_REJECTED_GEOMETRY_DIAGNOSTIC_NOT_PRODUCT_RENDER','source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),O/'native-check.json',O/'mechanical-check.json',O/'contour/allocation-check.json',out/'native-F-Cu.svg']},'artifacts':{str(p.relative_to(R)):sha(p)for p in [f,f.with_suffix('.png')]},'physical_test':False,'goal_complete':False},indent=2)+'\n');print(f.with_suffix('.png'))
