import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Show native incomplete host and checked local card, without hiding whole-host defects."""
from pathlib import Path
import json,re,hashlib,html,base64,subprocess,sys
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-power-host';H=O/'host';C=R/'hardware/v10/research/merged-sim-power-routing/card';assert not(O/'review-manifest.json').exists();out=O/'preview';out.mkdir(exist_ok=True);n=json.loads((O/'native-check.json').read_text());m=json.loads((O/'mechanical-check.json').read_text());assert n['host_native_DRC']==366 and n['new_host_port_selected_DRC']==0 and m['all4_reservation_queries_empty'];host=H/'rehber-v45-power-host.kicad_pcb';card=C/'rehber-merged-sim-power-routing.kicad_pcb';sources=[Path(__file__),O/'native-check.json',O/'mechanical-check.json',host,card];views=[]
for tag,path,layers,view in [('host-F',host,'F.Cu,F.Fab,Edge.Cuts','99.5 99.5 48 42'),('port-F',host,'F.Cu,F.Fab','126.1 102.8 3.2 11.4'),('card-F',card,'F.Cu,F.Fab,Edge.Cuts','99.5 99.5 17 7'),('card-B',card,'B.Cu,B.Fab,Edge.Cuts','99.5 99.5 17 7')]:
 f=out/(tag+'.svg');q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers',layers,'--exclude-drawing-sheet','--mode-single','-o',str(f),str(path)],capture_output=True,text=True);assert q.returncode==0;(out/(tag+'-export.log')).write_text(q.stdout+q.stderr);raw=re.sub(r'width="297[^"\n]+" height="210[^"\n]+" viewBox="[^"]+"','width="1020" height="'+str(round(1020*float(view.split()[3])/float(view.split()[2])))+'" viewBox="'+view+'"',f.read_text(),count=1);crop=out/(tag+'-crop.svg');crop.write_text(raw);cairosvg.svg2png(url=str(crop),write_to=str(crop.with_suffix('.png')));views.append(crop);sources.append(crop)
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1590" height="1080" viewBox="0 0 1590 1080"><rect width="1590" height="1080" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#173b4d">']
def txt(x,y,t,size=18,col='#173b4d'):s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{html.escape(t)}</text>')
def pic(f,x,y,w,h):
 enc=base64.b64encode(f.with_suffix('.png').read_bytes()).decode();s.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{enc}"/>')
txt(30,40,'Güç kartının ana karta taşınması: devre bölündü, bağlantılar henüz açık',26)
txt(30,78,'8 eski bileşen / 22 pad tam bir kez taşındı · 90 yalnız-iç-ağ bakırı kaldırıldı · 704 eski bakır öğesi korundu',18)
txt(30,112,'Ana kart: 284 referans · ERC 0 hata / 4 eski uyarı · DRC 366 · native ratsnest 735',19,'#9b4b20')
txt(30,155,'Gerçek ana kart F.Cu — gövde alanına kırpılmış',19);pic(views[0],30,170,550,480)
txt(600,155,'Yeni J2101',19);pic(views[1],600,180,235,450)
txt(885,155,'Birleşik kart F.Cu — yerel ERC / DRC / kopukluk 0',18);pic(views[2],875,175,675,270)
txt(885,480,'Birleşik kart B.Cu — mevcut iki port',18);pic(views[3],875,495,675,270)
txt(30,680,'Yeni port [27,7; 8,5] mm: seçili native DRC 0.',18,'#21653f')
txt(30,712,'Dört nominal mekanik rezerv sorgusu boş; servo Z payı 0,24 mm.',17,'#21653f')
txt(30,754,'Ana kart tamamlanmadı',22,'#9b4b20')
for i,t in enumerate(['Yeni port yolları ve fiziksel SIM / güç flexi yok.','Taşıma sonrası 7 sarkık iz + 3 sarkık via uyarısı oluştu.','Gövde dışındaki bileşenler bu kırpılmış görünümün dışında.','PCB / kamera hareket çakışması ve tam yerleşim açık.']):txt(30,787+i*29,t,17,'#9b4b20')
txt(885,810,'1482 eski pad kimliği ve bağlantı sözleşmesi korundu.',17)
txt(885,843,'Yeni port çiftiyle toplam 1506 benzersiz pad.',17)
txt(885,876,'Eski pad gruplarında bakır bölünmesi / birleşmesi yok.',17)
txt(885,909,'Bu, iki kartın fiziksel olarak bağlandığı anlamına gelmez.',16,'#9b4b20')
txt(30,982,'Batarya, servo ve kapalı kamera ana gövdede · 47 × 41 × 9,85 mm / kordon ve toka dahil en fazla 60 g hedef.',20)
txt(30,1024,'Varsayılan ana inceleme v41 korunur. Tam sığma, ağırlık/dengesi, HDI/akım/montaj, güvenli kuvvet/ömür, pil ve gerçek işlevler doğrulanmadı.',15)
s.append('</g></svg>');f=out/'host-migration-review.svg';f.write_text('\n'.join(s)+'\n');subprocess.run([sys.executable,'-c','import cairosvg,sys;cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2])',str(f),str(f.with_suffix('.png'))],check=True);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();(O/'render-check.json').write_text(json.dumps({'status':'ACTUAL_NATIVE_HOST_INCOMPLETE_NEW_PORT_CLEAR_AND_LOCAL_CARD_PASS','source_sha256':{str(f.relative_to(R)):sha(f)for f in sources},'artifacts':{str(f.relative_to(R)):sha(f)for f in [f,f.with_suffix('.png')]},'physical_test':False,'goal_complete':False},indent=2)+'\n');print(f.with_suffix('.png'))
