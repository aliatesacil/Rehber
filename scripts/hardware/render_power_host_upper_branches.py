import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Four real native layer views and explicit unresolved body-placement/feed endpoints."""
from pathlib import Path
import json,re,hashlib,html,base64,subprocess,sys
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-host-routing';H=O/'host';assert not(O/'review-manifest.json').exists();out=O/'preview';out.mkdir(exist_ok=True);n=json.loads((O/'native-check.json').read_text());target=H/'rehber-v46-power-host.kicad_pcb';assert n['native_new_copper_DRC_all_track_errors']==0 and n['native_whole_DRC']==334;views=[];sources=[Path(__file__),O/'native-check.json',target]
for layer in ['F.Cu','In1.Cu','In2.Cu','B.Cu']:
 f=out/(layer+'.svg');extra=',F.Fab'if layer=='F.Cu'else',B.Fab'if layer=='B.Cu'else'';q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers',layer+extra+',Edge.Cuts','--exclude-drawing-sheet','--mode-single','-o',str(f),str(target)],capture_output=True,text=True);assert q.returncode==0;(out/(layer+'-export.log')).write_text(q.stdout+q.stderr);raw=re.sub(r'width="297[^"\n]+" height="210[^"\n]+" viewBox="[^"]+"','width="1020" height="871" viewBox="122 102 24 20.5"',f.read_text(),count=1);crop=out/(layer+'-crop.svg');crop.write_text(raw);cairosvg.svg2png(url=str(crop),write_to=str(crop.with_suffix('.png')));views.append(crop);sources.append(crop)
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1720" height="1490" viewBox="0 0 1720 1490"><rect width="1720" height="1490" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#173b4d">']
def txt(x,y,t,size=17,col='#173b4d'):s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{html.escape(t)}</text>')
def rect(x,y,w,h,c,stroke='#8ba0a7'):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" stroke="{stroke}" stroke-width="1.3"/>')
txt(30,40,'Üst ana kartın güç / dönüş / PG kolları bağlandı; bütün yerleşim tamamlanmadı',27)
txt(30,79,'Yeni 44 iz/via: ayrıntılı native DRC 0 · eski pad gruplarında bölünme yok · besleme ve dönüş hata örnekleri yakalandı',19,'#21653f')
txt(30,116,'Ana kartın tamamı: ERC 0 hata / 4 eski uyarı · raporlanan DRC 334 · native ratsnest 715',20,'#9b4b20')
txt(30,169,'Yerel sonuç',21)
for i,t in enumerate(['PRE → sağlık-host portu','OUT → ferrit girişi','GND → RF / sağlık dönüşü','PG → yerel pull-up']):txt(30,202+i*30,t,17,'#21653f')
txt(30,358,'Gövde zarfı ve açık uçlar',18)
k=3.2;ox=30;oy=384;rect(ox,oy,47*k,41*k,'#f4f8fa');lo,hi=n['new_copper_body_XY_bounds_mm'];rect(ox+lo[0]*k,oy+lo[1]*k,(hi[0]-lo[0])*k,(hi[1]-lo[1])*k,'#bdd9e6','#6295ab');txt(30,540,'Mavi: yeni bakırın XY kapsamı',14)
for ref,col in [('U201.D8','#a33926'),('U2.E2','#b47520')]:
 x,y=n['unrouted_endpoint_body_XY_mm'][ref];s.append(f'<circle cx="{ox+x*k}" cy="{oy+y*k}" r="5" fill="{col}"/>');txt(ox+x*k-20,oy+y*k-12,'PD4'if ref=='U201.D8'else'U2',14,col)
txt(30,590,'Açık bağlantılar',21,'#9b4b20')
for i,t in enumerate(['MCU PD4: X 77,7 mm','MCU PD5: X 77,3 mm','Alt buck → üst PRE beslemesi','Fiziksel SIM / güç flexi','Kalan veri ve tüm ana yollar']):txt(30,624+i*30,t,16,'#9b4b20')
txt(30,820,'Temizlik',21)
txt(30,854,'163 sarkık bakır öğesi',17);txt(30,884,'73 padsiz PRE / REQ adacığı',17);txt(30,914,'468 eski öğe aynen korundu',17);txt(30,944,'+ 29 iz / 15 via = 512 öğe',17)
txt(30,1010,'Yeni geometri',21)
txt(30,1043,f'Yabancı bakır: ≥ {n["new_copper_min_foreign_clearance_mm"]:.3f} mm',16);txt(30,1073,f'Delik aralığı: ≥ {n["new_via_min_hole_gap_mm"]:.3f} mm',16);txt(30,1103,f'Keepout payı: ≥ {n["new_copper_min_track_via_keepout_gap_mm"]:.3f} mm',16)
for i,(layer,f)in enumerate(zip(['F.Cu','In1.Cu','In2.Cu','B.Cu'],views)):
 x=350+(i%2)*680;y=166+(i//2)*598;txt(x+10,y,layer+' — üst bölge',19);rect(x,y+15,650,556,'#fbfcfd','#d4dfe2');enc=base64.b64encode(f.with_suffix('.png').read_bytes()).decode();s.append(f'<image x="{x+4}" y="{y+19}" width="642" height="548" href="data:image/png;base64,{enc}"/>')
txt(30,1402,'Batarya, servo ve kapalı kamera ana gövdede · hedef 47 × 41 × 9,85 mm / kordon ve toka dahil en fazla 60 g.',21)
txt(30,1444,'Üst bölgeye kırpılmış gerçek KiCad çizimleri. Tam sığma, kart / kamera çakışması, HDI / RF / akım, kütle, kuvvet / ömür ve pil ölçümü açık.',16)
s.append('</g></svg>');f=out/'upper-power-branches.svg';f.write_text('\n'.join(s)+'\n');subprocess.run([sys.executable,'-c','import cairosvg,sys;cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2])',str(f),str(f.with_suffix('.png'))],check=True);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();(O/'render-check.json').write_text(json.dumps({'status':'NATIVE_UPPER_BRANCHES_AND_EXPLICIT_UNROUTED_OFFBODY_MCU_AND_BUCK','source_sha256':{str(f.relative_to(R)):sha(f)for f in sources},'artifacts':{str(f.relative_to(R)):sha(f)for f in [f,f.with_suffix('.png')]},'physical_test':False,'goal_complete':False},indent=2)+'\n');print(f.with_suffix('.png'))
