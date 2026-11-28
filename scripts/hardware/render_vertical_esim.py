import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native-audited card location and height projections, with unresolved main work visible."""
from pathlib import Path
import os,json,hashlib,html,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/render-vertical-'+k.lower())
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/vertical-esim';assert not(O/'review-manifest.json').exists();out=O/'preview';out.mkdir(exist_ok=True);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();n=json.loads((O/'native-check.json').read_text());m=json.loads((O/'mechanical-check.json').read_text());l=json.loads((O/'link-check.json').read_text());ln=json.loads((O/'link-native-check.json').read_text());r=json.loads((O/'route-check.json').read_text());assert n['card_routing_complete_by_native_DRC_and_ratsnest']and m['all8_intersection_queries_empty']and m['five_exports_closed_and_consistent'];assert ln['flex_DRC']==0
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1420" height="1060" viewBox="0 0 1420 1060"><rect width="1420" height="1060" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#17364d">']
def text(x,y,t,size=17,color='#17364d'):svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(t)}</text>')
def rect(x,y,w,h,fill,stroke='#486779',rx=0):svg.append(f'<rect x="{x:.4f}" y="{y:.4f}" width="{w:.4f}" height="{h:.4f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
text(28,36,'Dik eSIM kartı: kasa tabanı oyulmadan nominal yerleşim',25)
text(28,68,'Batarya, servo ve kapalı kamera ana gövdede kalır. Bu çizim bütün kartın sığdığını veya üretime hazır olduğunu göstermez.',17)
scale=11;ox=40;oy=137;X=lambda x:ox+x*scale;Y=lambda y:oy+y*scale
text(40,111,'Üstten izdüşümü · farklı Z seviyeleri üst üste görünür',17)
rect(X(0),Y(0),47*scale,41*scale,'#f5f7f6','#69827b',55)
rect(X(1.9),Y(2.9),19*scale,28*scale,'#bad8bd','#5d8661')
text(X(4),Y(15),'Batarya',18)
rect(X(23.8),Y(3.6),21.2*scale,15*scale,'#f0d4ad','#a1783b')
text(X(29),Y(11),'Servo',18)
rect(X(23.15),Y(24.05),21.9*scale,15.35*scale,'#bed6e7','#547f9e')
text(X(25),Y(31),'Kapalı kamera /',15);text(X(27),Y(33.2),'taşıyıcı zarfı',15)
rect(X(21.65),Y(3),.4*scale,15*scale,'#28769b','#174b64')
for row in l['source_courtyard_height_rows']:
 u,v,U,V=row['native_XY_courtyard_mm'];h=row['mounted_height_screen_mm'];rect(X(22.05),Y(3+u),h*scale,(U-u)*scale,'#eeb15b','#9a6520')
for yy in [2.8,17.8]:rect(X(21.35),Y(yy),scale,.4*scale,'#9ca6af','#5c6871')
rect(X(22.05),Y(3.175),(25.129912-22.05)*scale,4*scale,'#c4a2ce','#7c5687')
text(40,623,'Mavi: dik PCB · turuncu: eSIM/pasif rezervleri',15)
text(40,649,'Mor: sabit esnek bağlantı · gri: nominal tutucu',15)
# X/Z projection, intentionally not a physical section at a single Y coordinate.
x0=40;z0=855;s=11;Z=lambda z:z0-z*s
text(40,699,'X/Z izdüşümü · modül yüksekliği',19)
rect(x0,Z(9.85),47*s,9.85*s,'#fafafa','#69827b')
rect(x0+1.9*s,Z(8.91),19*s,7.1*s,'#bad8bd','#5d8661')
rect(x0+23.8*s,Z(9.45),21.2*s,6.5*s,'#f0d4ad','#a1783b')
rect(x0+21.65*s,Z(9),.4*s,6*s,'#28769b','#174b64')
for row in l['source_courtyard_height_rows']:
 u,v,U,V=row['native_XY_courtyard_mm'];h=row['mounted_height_screen_mm'];rect(x0+22.05*s,Z(3+V),h*s,(V-v)*s,'#eeb15b','#9a6520')
for a in [2.8,17.8]:rect(x0+21.35*s,Z(9.15),s,.10*s,'#9ca6af')
text(40,883,'PCB: 15 × 6 × 0,4 mm · parçalar tek yüzde',16)
x=650;text(x,121,'Native elektrik kontrolleri',23)
for i,t in enumerate(['eSIM kartı: 8 referans · ERC 0 · DRC 0 · çizilmemiş 0','Statik flex: DRC 0 · 8/8 bağımsız hat bağlı','Yedi mevcut parça taşındı; değerler ve pin ağları aynı.',f'Ana kart: 291 referans · DRC {n["native"]["host"]["DRC"]} · {n["native"]["host"]["unrouted_edges"]} çizilmemiş bağlantı','Sağlık ve hareketli kamera kartları değiştirilmedi.']):text(x,164+i*34,t,17)
text(x,368,'Nominal mekanik kontroller',23)
for i,t in enumerate(['8 rezerv kesişimi boş; kasa, batarya ve servo korunur.','Yeni modülün üstü Z=9,00 mm; tutucu üstü 9,15 mm.',f'Rijit kamera hareketine eksen ayrımı: {m["rigid_camera_axis_separation_mm"]:.2f} mm',f'Flex aynı uzunlukta üç montaj yüksekliğinde incelendi.',f'En küçük lap örtüşmesi: {l["minimum_lap_overlap_mm"]:.3f} mm',f'En küçük iç bükülme yarıçapı: {l["minimum_inner_bend_radius_mm"]:.2f} mm (onaysız)']):text(x,411+i*34,t,17)
text(x,671,'Üretim ve sistem işleri açık',23,'#a34723')
for i,t in enumerate(['C932.2 GND via: dolgu/kapama ve lehim süreci onaysız.','Statik flex malzemesi, bükülme ve tutma kuvveti doğrulanmadı.','Ana kartın kesimi, kalan parça yerleşimi ve yolları bitmedi.','Bu kontroller gerçek pil süresi, nabız/SpO₂ veya OCR testi değil.']):text(x,714+i*34,t,16,'#934122')
text(28,949,'47 × 41 × 9,85 mm ve kordon/toka dahil 60 g hedefleri korunur; bütün ürünün sığması ve ağırlığı henüz doğrulanmadı.',17)
text(28,988,'Parmak sıkışması, dayanıklılık, gerçek montaj toleransları ve Türkiye eSIM/IMEI/operatör kabulü açık; fiziksel numune yok.',16)
text(28,1025,'Native referanslar: ana291 + eSIM8 + sağlık45 + kamera65 + flex üzerindeki2 terminal çizimi = 411.',16)
svg.append('</g></svg>');file=out/'vertical-esim-layout.svg';file.write_text('\n'.join(svg)+'\n');png=file.with_suffix('.png');cairosvg.svg2png(url=str(file),write_to=str(png))
# Export every real daughter copper layer independently; no hidden 3D-only PCB.
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';assets=[file,png]
for layer in ['F.Cu','In1.Cu','In2.Cu','B.Cu']:
 f=out/('card-'+layer.replace('.','-')+'.svg');q=subprocess.run([cli,'pcb','export','svg','--layers',layer+',Edge.Cuts','--mode-single','--page-size-mode','2','--exclude-drawing-sheet','-o',str(f),str(O/'card/rehber-vertical-esim.kicad_pcb')],capture_output=True,text=True,timeout=120);assert q.returncode==0 and f.exists();assets.append(f)
report={'status':'NATIVE_AUDITED_VERTICAL_SIM_PROJECTIONS_WITH_REMAINING_LIMITS_VISIBLE','source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'native-check.json',O/'mechanical-check.json',O/'link-check.json',O/'link-native-check.json',O/'route-check.json',O/'card/rehber-vertical-esim.kicad_pcb']},'artifacts':{str(f.relative_to(R)):sha(f)for f in assets},'physical_test':False,'goal_complete':False}
(O/'render-check.json').write_text(json.dumps(report,indent=2)+'\n');print('rendered',png)
