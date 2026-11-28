import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native footprint and rule-area readback diagram, with unresolved DRC explicit."""
from pathlib import Path
import os,json,hashlib,html,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/render-camera-reserve-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p,cairosvg
from shapely.geometry import shape,Point,box
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/main-camera-reservation';assert not(O/'review-manifest.json').exists();out=O/'preview';out.mkdir(exist_ok=True);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
spec=json.loads((O/'build-check.json').read_text());check=json.loads((O/'native-check.json').read_text());board=O/'rehber-v39-camera-motion-reservation.kicad_pcb';B=p.LoadBoard(str(board));main=shape(spec['native_main_outline_XY_mm']);reserve=shape(spec['native_reservation_XY_mm']);remaining=shape(spec['remaining_candidate_XY_mm']);affected=set(check['new_rule_affected_component_refs'])
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="880" viewBox="0 0 1240 880"><rect width="1240" height="880" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#17364d">']
def text(x,y,t,size=17,color='#17364d'):svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(t)}</text>')
def polygon(g,color,stroke):
 pts=' '.join(f'{45+x*12:.4f},{120+y*12:.4f}'for x,y in g.exterior.coords);svg.append(f'<polygon points="{pts}" fill="{color}" stroke="{stroke}" stroke-width="1.3"/>')
text(28,37,'Ana kartta kamera hareket alanı artık native KiCad kuralı',25)
text(28,69,'Yasak bölge eklendi; fiziksel PCB kesimi ve mevcut bakır yollar henüz değiştirilmedi.',17)
polygon(main,'#dce9e3','#32634a');polygon(reserve,'#f6b9aa','#b14730')
inside=outside=0
for f in sorted(B.GetFootprints(),key=lambda f:f.GetReference()):
 x=p.ToMM(f.GetPosition().x)-100;y=p.ToMM(f.GetPosition().y)-100
 if not main.covers(Point(x,y)):outside+=1
 else:inside+=1
 if not(0<=x<=47 and 0<=y<=41):continue
 color='#ac261c'if f.GetReference()in affected else'#356d96';svg.append(f'<circle cx="{45+x*12:.4f}" cy="{120+y*12:.4f}" r="3" fill="{color}"/>')
text(45,647,'Yeşil: mevcut kart · kırmızı: ayrılması gereken alan',15)
text(45,674,'Noktalar: native parça merkezleri; yükseklik/yerleşim onayı değil.',14)
text(45,701,f'{outside} parça merkezi kart sınırı dışında; bu yakın planda hepsi görünmez.',14)
x=680
text(x,135,'Hareket modeli: 0°–45°',21)
for i,t in enumerate([f'Sürekli zarf: {spec["continuous_window_area_mm2"]:.2f} mm²',f'Kopuk adalar dahil ayrılan: {spec["native_reserved_area_mm2"]:.2f} mm²',f'Bağlı kalan aday alan: {spec["remaining_connected_area_mm2"]:.2f} mm²','4 bakır katmanında parça/pad/iz/via/dolgu yasağı',f'{check["sweep_readback_checks"]} poz–prizma okuma kontrolü geçti.']):text(x,174+i*32,t,16)
text(x,362,'Yeni kural 195 mevcut çakışmayı yakalıyor',20,'#b13724')
classes=check['new_rule_item_classes']
for i,t in enumerate([f'{len(affected)} farklı parça: gövde veya pad ihlali',f'{classes["track_or_via"]} iz/via ve {classes["copper_zone"]} dolgu alanı ihlali',f'DRC: 159 → {check["candidate_drc"]["violations"]}; ek hatalar gizlenmedi.','297 parça / 794 bakır öğesi aynen korundu.','729 çizilmemiş bağlantı sürüyor.','ERC: 0 hata / 4 eski uyarı; şema eşleşmesi: 0.']):text(x,402+i*32,t,16)
text(28,758,'Zarf, modellenen kutular için aralık sınırı içerir; gerçek parça yüksekliği ve üretim toleransı onaylı değil.',16)
text(28,792,'Ana kart hâlâ kesilmemiştir; tam sığma, parmak güvenliği, dayanım, 60 g ve pil süresi doğrulanmadı.',16)
text(28,831,'Batarya + servo + kapalı kamera ana gövdede · hedef 47 × 41 × 9,85 mm · tek asimetrik kordon',16)
svg.append('</g></svg>');file=out/'main-motion-reservation.svg';file.write_text('\n'.join(svg)+'\n');png=file.with_suffix('.png');cairosvg.svg2png(url=str(file),write_to=str(png))
# Native all-board export, retaining parked footprints for review.
native=out/'native-F-Cu.svg';q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers','F.Cu,Edge.Cuts','--mode-single','--page-size-mode','2','--exclude-drawing-sheet','-o',str(native),str(board)],capture_output=True,text=True,timeout=120);(out/'native-svg.log').write_text(q.stdout+q.stderr);assert q.returncode==0 and native.exists()
report={'status':'NATIVE_RULE_AREA_READBACK_DIAGRAM_WITH_UNRESOLVED_ERRORS_VISIBLE','native_footprint_centers_outside_main_outline':outside,'native_footprint_centers_inside_main_outline':inside,'all_footprints_in_native_SVG_parked_footprints_NOT_cropped':True,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'build-check.json',O/'native-check.json',board]},'artifacts':{str(f.relative_to(R)):sha(f)for f in [file,png,native]},'physical_test':False,'goal_complete':False}
(O/'render-check.json').write_text(json.dumps(report,indent=2)+'\n');print('rendered',png)
