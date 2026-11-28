import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib,cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/ov5640-short-module';assert not(O/'review-manifest.json').exists()
profile=json.loads((O/'profile.json').read_text());native=json.loads((O/'native-check.json').read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert native['empty_intersections']==10 and native['positive_collisions']==5
X=lambda x:45+(x-22)*25;Y=lambda y:115+(y-20)*25
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="780" viewBox="0 0 1200 780"><rect width="1200" height="780" fill="white"/><g font-family="sans-serif" fill="#163347">',
'<text x="30" y="37" font-size="25">Kısa kamera profili: kablo alanı açılıyor, soket yerleşimi henüz çözülmedi</text>',
'<text x="30" y="67" font-size="16">Üstten XY izdüşümü. Kamera düz; FPC kalınlığı proje varsayımı. PCB veya montaj onayı değildir.</text>']
def rect(x,y,w,h,fill,stroke,dash=''):
 return f'<rect x="{X(x)}" y="{Y(y)}" width="{w*25}" height="{h*25}" fill="{fill}" stroke="{stroke}" stroke-width="2" {dash}/>'
for x in [23,28,33,38,43]:svg.append(f'<path d="M{X(x)} 115V625" stroke="#ddd"/><text x="{X(x)-8}" y="650" font-size="14">{x}</text>')
for y in [20,25,30,35,40]:svg.append(f'<path d="M45 {Y(y)}H640" stroke="#ddd"/><text x="15" y="{Y(y)+4}" font-size="14">{y}</text>')
svg.append(rect(23.5,26.4,21.2,12.5,'none','#bbb','stroke-dasharray="6 5"'))
svg.extend([rect(36.225,27.9,8.6,8.6,'#f6c58e','#8b5418'),rect(27.55,28.925,8.675,6.55,'#fce7cb','#8b5418'),rect(23.5,25.9125,4.05,12.575,'#fce7cb','#8b5418'),rect(28,21.58,6.72,7.04,'#b4e1e5','#166f79')])
svg.append(f'<text x="{X(29)}" y="{Y(25)}" font-size="16">Kablo zarfı</text>')
svg.append(f'<text x="{X(37)}" y="{Y(32)}" font-size="16">Başlık</text>')
svg.append(f'<text x="{X(28)}" y="{Y(33)}" font-size="16">Boyun</text>')
labels=[(130,'5 örnek açıda kamera/kablo kesişimi boş'),(170,'5 örnek açıda kasa/kablo kesişimi boş'),(210,'Eski tam kutuyla 5 çakışma korunuyor'),(270,'Bunlar yalnız seçili rezerv sorgularıdır.'),(310,'Uçlar, tutucular ve taşıyıcı sınanmadı.'),(370,'Mevcut J701 soketi B yüzünde kalıyor.'),(410,'Düz kamera bu sokete bağlı değil.'),(450,'90° soket için kart Y bütçesi en az 15,15 mm;'),(480,'mevcut hareketli kart yalnız 13,60 mm.'),(540,'Kamera SKU/lens ve beslemeler açık.'),(580,'Ana kart ve firmware değiştirilmedi.')]
for y,label in labels:svg.append(f'<text x="690" y="{y}" font-size="17">{label}</text>')
svg.extend(['<text x="515" y="675" font-size="15">X [mm]</text>','<text x="30" y="716" font-size="17">Kesikli kutu eski kamera rezervidir. Mavi dikdörtgen, yana alınmış dinamik kablonun üstten dış sınırıdır.</text>','<text x="30" y="752" font-size="17">47 × 41 × 9,85 mm / 60 g ve batarya + servo + kapalı kameranın ana gövdede olması şartları korunur.</text>','</g></svg>'])
out=O/'preview';out.mkdir(exist_ok=True);f=out/'profile-plan.svg';f.write_text('\n'.join(svg)+'\n');png=f.with_suffix('.png');cairosvg.svg2png(url=str(f),write_to=str(png),background_color='white')
(O/'render-check.json').write_text(json.dumps({'status':'CONDITIONAL_TOP_PROJECTION_RENDERED_NOT_ASSEMBLY_PROOF','source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),O/'profile.json',O/'native-check.json']},'artifacts':{str(p.relative_to(R)):sha(p)for p in [f,png]},'physical_test':False,'goal_complete':False},indent=2)+'\n')
print('rendered',f)
