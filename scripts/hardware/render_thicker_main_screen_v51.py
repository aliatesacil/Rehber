import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/thicker-main-core-screen';D=O/'preview';D.mkdir(exist_ok=True)
a=json.loads((O/'material-check.json').read_text());b=json.loads((O/'bridge-check.json').read_text());S=12
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="760" viewBox="0 0 1360 760"><rect width="1360" height="760" fill="#f7f9fc"/><g font-family="DejaVu Sans,sans-serif" fill="#23384a">']
def text(x,y,t,size=18):s.append(f'<text x="{x}" y="{y}" font-size="{size}">{t}</text>')
def rect(x,y,w,h,fill,stroke='#607686'):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}"/>')
text(45,42,'0,6 mm PCB: gövde içi yerleşim kontrolü',29)
for x0,pts,title in [(55,a['native_outline_mm'],'Mevcut ana kart — kabul edilmedi'),(740,b['outline_mm'],'Köprü hipotezi — kabul edilmedi')]:
 y0=130;text(x0,100,title,22)
 rect(x0,y0,47*S,41*S,'white','#ccd5df')
 for x in range(0,48,5):s.append(f'<path d="M{x0+x*S},{y0}v{41*S}" stroke="#e9edf2"/>')
 for y in range(0,42,5):s.append(f'<path d="M{x0},{y0+y*S}h{47*S}" stroke="#e9edf2"/>')
 rect(x0+1.9*S,y0+2.9*S,19*S,28*S,'#dbe5ee');text(x0+35,y0+150,'Batarya ana gövdede',16)
 p=' '.join(f'{x0+x*S},{y0+y*S}'for x,y in pts);s.append(f'<polygon points="{p}" fill="#8ac5d3" fill-opacity=".7" stroke="#19788c" stroke-width="2"/>')
 if x0==55:
  rect(x0+23.048*S,y0+24.048*S,21.954*S,14.954*S,'#f6ba8d','#bf6d37');text(x0+25*S,y0+29*S,'Kamera yasak alanı',16);text(x0+25*S,y0+32*S,'Kart malzemesi burada',15)
  text(x0,660,'Basit kesim yalnız 0,048 mm boyun bırakıyor.',17)
 else:
  rect(x0+21.2*S,y0+23.5*S,1.5*S,3.2*S,'#cf3648','#a62032');text(x0+25*S,y0+26*S,'Kasa desteğiyle',16);text(x0+25*S,y0+28.2*S,'3,99 mm³ örtüşme',16)
  text(x0,660,'1,6 mm köprü kasa desteğine çarpıyor.',17)
text(45,710,'CAD rezerv kontrolü; fiziksel test veya üretim onayı değildir. PCB geometrisi değiştirilmedi.',17)
text(45,739,'Batarya, servo ve kapalı kamera ana gövdede. Hedef: 47 × 41 × 9,85 mm / kordon ve tokayla ≤60 g.',16)
s+=['</g></svg>'];svg=''.join(s);(D/'outline-screen.svg').write_text(svg);cairosvg.svg2png(bytestring=svg.encode(),write_to=str(D/'outline-screen.png'))
report={'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in[O/'material-check.json',O/'bridge-check.json',Path(__file__).resolve()]},'output_png':str((D/'outline-screen.png').relative_to(R))}
(O/'render-check.json').write_text(json.dumps(report,indent=2)+'\n')
