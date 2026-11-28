import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native placement drawing, explicitly separate from routed/fabricated assembly."""
from pathlib import Path
import json, re, html, hashlib, subprocess, base64
import cairosvg
R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/merged-sim-power-placement'
assert not (O/'review-manifest.json').exists()
out=O/'preview';out.mkdir(exist_ok=True)
n=json.loads((O/'placement-native-check.json').read_text())
assert n['placement_native_DRC']==0 and not n['routing_complete']
native=[]
for face in ['F','B']:
 f=out/(face+'.svg')
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers',face+'.Cu,'+face+'.Fab,Edge.Cuts','--exclude-drawing-sheet','--mode-single','-o',str(f),str(O/'card/unrouted.kicad_pcb')],capture_output=True,text=True)
 assert q.returncode==0 and f.exists()
 (out/(face+'-export.log')).write_text(q.stdout+q.stderr)
 raw=f.read_text();raw=re.sub(r'width="297[^"\n]+" height="210[^"\n]+" viewBox="[^"]+"','width="1020" height="420" viewBox="99.5 99.5 17 7"',raw,count=1)
 crop=out/(face+'-crop.svg');crop.write_text(raw);native.append(crop)
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1420" height="930" viewBox="0 0 1420 930"><rect width="1420" height="930" fill="#fff"/><g font-family="DejaVu Sans,sans-serif" fill="#173b4d">']
def text(x,y,t,size=18,col='#173b4d'):
 s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{html.escape(t)}</text>')
def rect(x,y,w,h,c,stroke='#6c7e84',rx=0):
 s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{c}" stroke="{stroke}" stroke-width="1.5"/>')
text(30,40,'Batarya, servo ve kapalı kamera ana gövdede',29)
text(30,73,'16 × 6 × 0,4 mm birleşik eSIM / besleme kartı · yerleşim adayı',20)
text(30,106,'Nominal mekanik ekran geçti; elektrik yolları ve yeni flex tamamlanmadı.',18,'#9a4c19')
text(30,150,'Üstten rezerv izdüşümleri — farklı Z seviyeleri',17)
k=11;X=lambda x:30+x*k;Y=lambda y:175+y*k
rect(X(0),Y(0),47*k,41*k,'#f5f8fa',rx=40)
rect(X(1.9),Y(2.9),19*k,28*k,'#c8dfc4');text(X(4),Y(16),'Batarya')
rect(X(23.8),Y(3.6),21.2*k,15*k,'#efd2aa');text(X(30),Y(11),'Servo')
rect(X(23.15),Y(24.05),21.9*k,15.35*k,'#c5dce9');text(X(26),Y(33),'Kapalı kamera',17)
rect(X(21.48),Y(2),1.92*k,16*k,'#276d88','#174555')
text(30,670,'Koyu mavi: yeni dik kartın nominal bileşen zarfı.',16)
text(30,702,'Eski SIM kartı yerine aday; iki kart birlikte takılmıyor.',16)
text(30,734,'Ana karttaki güç parçaları henüz taşınmadı.',16)
text(30,766,'Bu çizim bütün ürünün sığma veya montaj kanıtı değildir.',16,'#9a4c19')
for i,(f,label)in enumerate(zip(native,['F yüzü: 15 mevcut bileşen','B yüzü: SIM ve besleme portları'])):
 y=146+i*290;text(620,y,label,20)
 png=f.with_suffix('.png');cairosvg.svg2png(url=str(f),write_to=str(png));enc=base64.b64encode(png.read_bytes()).decode();s.append(f'<image x="610" y="{y+10}" width="770" height="265" href="data:image/png;base64,{enc}"/>')
text(620,750,'Şematik ERC 0 · yerleşim DRC 0 · 48 açık bağlantı grubu',17)
text(620,783,'17 referans / 62 pad kimliği ve bağlantı sözleşmesi korundu.',17)
text(620,816,'Eski ön yüz SIM flexi yeni arka yüz portuna uymaz.',17,'#9a4c19')
text(30,884,'Kapalı gövde hedefi: 47 × 41 × 9,85 mm · kordon ve toka dahil en fazla 60 g.',20)
text(30,914,'Tam sığma, hücre toleransı/şişme payı, ağırlık, pil süresi, dayanıklılık ve güvenli hareket henüz doğrulanmadı.',16)
s.append('</g></svg>');f=out/'merged-placement-review.svg';f.write_text('\n'.join(s)+'\n');cairosvg.svg2png(url=str(f),write_to=str(f.with_suffix('.png')))
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
(O/'render-check.json').write_text(json.dumps({'status':'PLACEMENT_ONLY_NOT_ROUTED_OR_FULL_SYSTEM','source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'placement-native-check.json',O/'card/unrouted.kicad_pcb',*native]},'artifacts':{str(f.relative_to(R)):sha(f)for f in [f,f.with_suffix('.png')]},'physical_test':False,'goal_complete':False},indent=2)+'\n')
print(f.with_suffix('.png'))
