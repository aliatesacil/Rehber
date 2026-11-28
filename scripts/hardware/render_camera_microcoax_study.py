import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,math,hashlib
import numpy as np,cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-microcoax-study';assert not(O/'review-manifest.json').exists()
d=json.loads((O/'study.json').read_text());n=json.loads((O/'native-check.json').read_text());out=O/'preview';out.mkdir(exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
X=lambda y:60+(y-20)*36
Y=lambda z:575-(z-2.5)*52
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">',
 '<rect width="1200" height="720" fill="white"/><g font-family="sans-serif" fill="#173041">',
 '<text x="30" y="38" font-size="25">Kamera mikrokoaksiyel bağlantı araştırması — yerleşim kabul edilmedi</text>',
 '<text x="30" y="67" font-size="16">Şematik Y/Z izdüşümü; X gösterilmez. Eğriler dinamik bölümün merkezidir; uçlar ve tutucular yoktur.</text>']
svg.append(f'<rect x="{X(26.4)}" y="{Y(9.45)}" width="{12.5*36}" height="{5.3*52}" fill="#fbdcd1" stroke="#a64322" stroke-width="2"/>')
svg.append(f'<text x="{X(28.4)}" y="{Y(5.4)}" font-size="18">Korunan tam kamera rezervi</text>')
svg.append(f'<text x="{X(28.4)}" y="{Y(4.9)}" font-size="16">Gerçek modül mesh’i değildir</text>')
for y in [20,25,30,35,40]:
 x=X(y);svg.append(f'<path d="M{x} {Y(2.5)}V{Y(10.5)}" stroke="#ddd"/><text x="{x-8}" y="605" font-size="14">{y}</text>')
for z in [3,5,7,9,10]:
 y=Y(z);svg.append(f'<path d="M60 {y}H780" stroke="#ddd"/><text x="26" y="{y+5}" font-size="14">{z}</text>')
svg.append(f'<path d="M60 {Y(9.85)}H780" stroke="#555" stroke-dasharray="7 4"/><text x="380" y="{Y(9.85)-10}" font-size="14">9,85 mm kapalı gövde sınırı</text>')
for angle,color in [(0.,'#146799'),(22.5,'#00805a'),(45.,'#91439b')]:
 row=next(r for r in d['rows']if r['angle_deg']==angle);t=np.linspace(0,1,513);T=2*math.pi+math.pi/8-math.radians(angle)
 phi=-math.pi/2-math.pi/8+math.radians(angle)+T*t+math.radians(247.5)
 radius=2.15+1.25*(3*t*t-2*t**3)+row['shape_coefficient_mm']*np.sin(math.pi*t)**2
 points=' '.join(f'{X(y):.4f},{Y(z):.4f}'for y,z in zip(25.1+radius*np.cos(phi),6.35+radius*np.sin(phi)))
 svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"/>')
 svg.append(f'<text x="850" y="{140+angle*2}" fill="{color}" font-size="18">{angle:g}° dinamik bölüm</text>')
items=[(290,'28 mikrokoaks: 13 güç + 13 GND + 2 UART'),(325,'93 örnek poz: en küçük iç R ≈ 2,044 mm'),(360,'5 kamera rezerv çakışması; kasa 5 pozda boş'),(395,'Mevcut sabit port, gövdenin dışında'),(430,'40 mm kablo bütçesi mevcut portlara bağlı değil'),(465,'Lehim / tutucu / güç kaynağı / ömür açık')]
for y,label in items:svg.append(f'<text x="815" y="{y}" font-size="15">{label}</text>')
svg.extend(['<text x="690" y="632" font-size="15">Y [mm]</text>',
 '<text x="30" y="670" font-size="17">Katalogdaki tek kablo testi, bu özel demetin veya bilekliğin çevrim ömrünü kanıtlamaz.</text>',
 '<text x="30" y="700" font-size="17">Ana KiCad ve firmware değişmedi; kamera modülü profili ve port yerleşimi çözülmeden aday kabul edilmez.</text>',
 '</g></svg>'])
path=out/'routing-study.svg';path.write_text('\n'.join(svg)+'\n');png=path.with_suffix('.png');cairosvg.svg2png(url=str(path),write_to=str(png),background_color='white')
report={'status':'DYNAMIC_CENTER_CURVES_AND_PRESERVED_CAMERA_BOX_PROJECTION_RENDERED',
 'projection_is_NOT_3D_clearance_proof':True,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'study.json',O/'native-check.json']},
 'artifacts':{str(f.relative_to(R)):sha(f)for f in [path,png]},'physical_test':False,'goal_complete':False}
(O/'render-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
