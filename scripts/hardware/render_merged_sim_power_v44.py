import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Six native copper views beside the retained body reservation; no full-fit claim."""
from pathlib import Path
import json,re,html,hashlib,base64,subprocess
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-routing';assert not(O/'review-manifest.json').exists();D=O/'card';out=O/'preview';out.mkdir(exist_ok=True);n=json.loads((O/'native-check.json').read_text());assert n['native_ERC']==n['native_DRC']==n['native_unrouted']==0
layers=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'];drawings=[]
for layer in layers:
 f=out/(layer+'.svg');extra=',F.Fab'if layer=='F.Cu'else',B.Fab'if layer=='B.Cu'else''
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers',layer+extra+',Edge.Cuts','--exclude-drawing-sheet','--mode-single','-o',str(f),str(D/'rehber-merged-sim-power-routing.kicad_pcb')],capture_output=True,text=True);assert q.returncode==0 and f.exists();(out/(layer+'-export.log')).write_text(q.stdout+q.stderr)
 raw=re.sub(r'width="297[^"\n]+" height="210[^"\n]+" viewBox="[^"]+"','width="1020" height="420" viewBox="99.5 99.5 17 7"',f.read_text(),count=1);crop=out/(layer+'-crop.svg');crop.write_text(raw);cairosvg.svg2png(url=str(crop),write_to=str(crop.with_suffix('.png')));drawings.append(crop)
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1570" height="1050" viewBox="0 0 1570 1050"><rect width="1570" height="1050" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#173b4d">']
def txt(x,y,t,size=18,col='#173b4d'):s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{html.escape(t)}</text>')
def rect(x,y,w,h,c,stroke='#70848a',rx=0):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{c}" stroke="{stroke}" stroke-width="1.3"/>')
txt(30,40,'Birleşik eSIM / besleme kartı: yerel elektriksel kontroller geçti',27)
txt(30,76,'16 × 6 × 0,4 mm hedef · 6 bakır katmanı · 15 bileşen + 2 port · 62 korunmuş pad',20)
txt(30,110,'ERC 0 · DRC 0 · şema eşleşmesi 0 · kopuk bağlantı 0 · 11 işlevsel ağ bağlı',20,'#21653f')
txt(30,151,'Ana gövde rezervleri — farklı Z seviyelerinin izdüşümü',15)
k=9.3;X=lambda x:30+x*k;Y=lambda y:176+y*k
rect(X(0),Y(0),47*k,41*k,'#f4f8f9',rx=36);rect(X(1.9),Y(2.9),19*k,28*k,'#c8dfc4');txt(X(4),Y(16),'Batarya',17);rect(X(23.8),Y(3.6),21.2*k,15*k,'#efd2aa');txt(X(30),Y(11),'Servo',17);rect(X(23.15),Y(24.05),21.9*k,15.35*k,'#c5dce9');txt(X(25),Y(33),'Kapalı kamera',15);rect(X(21.48),Y(2),1.92*k,16*k,'#276d88','#174555')
txt(30,595,'Koyu mavi: dik kartın bileşen rezervi.',16)
txt(30,630,'Batarya, servo ve kapalı kamera ana gövdede.',16)
txt(30,665,'Beş eski nominal mekanik kontrolün geometri girdisi',15)
txt(30,690,'korundu; bu tüm ürünün sığma kanıtı değildir.',15,'#94501e')
txt(30,735,'Açık işler',20)
for i,t in enumerate(['Yeni B-yüz SIM / güç flexleri ve ana karta geçiş','0,4 mm HDI katman yapısı ve üretim onayı','Tutma, yalıtım, tolerans ve hücre şişme payı','Fiziksel hareket güvenliği, dayanıklılık ve pil testi']):txt(30,766+i*30,t,15,'#94501e')
for i,(layer,f)in enumerate(zip(layers,drawings)):
 x=510+(i%2)*515;y=152+(i//2)*245;txt(x+10,y,layer,19);rect(x,y+12,500,210,'#f9fbfc','#d4dfe2');enc=base64.b64encode(f.with_suffix('.png').read_bytes()).decode();s.append(f'<image x="{x+5}" y="{y+15}" width="490" height="202" href="data:image/png;base64,{enc}"/>')
txt(510,912,'Gerçek KiCad bakır çizimleri; kart yüzleri ve iç katmanlar aynı düz izdüşümde.',16)
txt(30,974,'Kapalı gövde hedefi 47 × 41 × 9,85 mm · kordon ve toka dahil en fazla 60 g.',22)
txt(30,1014,'Ana karttaki 8 güç parçası henüz taşınmadı. Tam sığma, ağırlık/dengesi, pil, kuvvet/ömür ve gerçek cihaz işlevleri doğrulanmadı.',16)
s.append('</g></svg>');f=out/'merged-routed-review.svg';f.write_text('\n'.join(s)+'\n');cairosvg.svg2png(url=str(f),write_to=str(f.with_suffix('.png')));sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
(O/'render-check.json').write_text(json.dumps({'status':'SIX_NATIVE_COPPER_LAYERS_LOCAL_PASS_NOT_HOST_OR_FULL_DEVICE','source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'native-check.json',D/'rehber-merged-sim-power-routing.kicad_pcb',*drawings]},'artifacts':{str(f.relative_to(R)):sha(f)for f in [f,f.with_suffix('.png')]},'physical_test':False,'goal_complete':False},indent=2)+'\n');print(f.with_suffix('.png'))
