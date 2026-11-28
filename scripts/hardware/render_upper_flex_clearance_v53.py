import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native F/B KiCad SVG crops, selected-part labels and FPC projection only."""
from pathlib import Path
import json,re,subprocess,sys,base64,html
import pcbnew as p
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/upper-flex-clearance';P=O/'preview';P.mkdir(exist_ok=True);pcb=O/'host/rehber-v53-upper-flex.kicad_pcb';d=json.loads((O/'native-check.json').read_text());assert not d['selected_DRC'];b=p.LoadBoard(str(pcb));sources=[Path(__file__),pcb,O/'native-check.json'];views=[]
for side,layer in [('F',p.F_Cu),('B',p.B_Cu)]:
 out=P/(side+'-native.svg');q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers',side+'.Cu,'+side+'.CrtYd,Edge.Cuts','--exclude-drawing-sheet','--mode-single','-o',str(out),str(pcb)],capture_output=True,text=True);assert q.returncode==0,q.stderr
 raw=re.sub(r'width="297[^"\n]+" height="210[^"\n]+" viewBox="[^"]+"','width="680" height="375" viewBox="122.4 118.7 12.6 6.95"',out.read_text(),count=1)
 end=re.search(r'<svg\b[^>]*>',raw,re.S).end();raw=raw[:end]+'<g opacity=".65">'+raw[end:];overlay=['</g>']
 if side=='B':overlay+=['<rect x="121.79" y="119.8" width="11.81" height="3.4" fill="#e09a2d" fill-opacity=".17" stroke="#b4710b" stroke-width=".025"/>','<text x="128" y="120.25" font-family="DejaVu Sans" font-size=".25" fill="#965d00">FPC üst kanat izdüşümü</text>']
 for ref in['U101','R403','C23']:
  f=next(f for f in b.GetFootprints()if f.GetReference()==ref)
  if f.GetLayer()!=layer:continue
  x,y=p.ToMM(f.GetPosition().x),p.ToMM(f.GetPosition().y);overlay.append(f'<rect x="{x-.53}" y="{y-.28}" width="1.06" height=".33" fill="white"/><text x="{x}" y="{y-.03}" text-anchor="middle" font-family="DejaVu Sans" font-size=".27" fill="#123953">{ref}</text>')
 raw=raw.replace('</svg>',''.join(overlay)+'</svg>');crop=P/(side+'-crop.svg');crop.write_text(raw);subprocess.run([sys.executable,'-c','import cairosvg,sys;cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2],background_color="white")',str(crop),str(crop.with_suffix('.png'))],check=True);views.append(crop)
s=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1460" height="760"><rect width="1460" height="760" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#173b4d">']
def text(x,y,t,size=20):s.append(f'<text x="{x}" y="{y}" font-size="{size}">{html.escape(t)}</text>')
text(35,42,'Üst FPC alanı için gerçek KiCad yerleşimi — v53',29)
text(35,83,'U101 ve R403 ön yüze alındı; C23, 100 nF / 16 V TDK 0201 parçaya dönüştürüldü.',20)
for i,(side,view)in enumerate(zip(['F — ön yüz','B — arka yüz'],views)):
 x=35+i*710;text(x,127,side,23);uri=base64.b64encode(view.with_suffix('.png').read_bytes()).decode();s.append(f'<image x="{x}" y="150" width="680" height="375" xlink:href="data:image/png;base64,{uri}"/>')
text(35,570,'Üç seçili parçada DRC 0. Diğer 281 footprint ve 545 bakır öğesi aynı; kaynak bağlantı grupları korunur.',20)
text(35,610,'Üst kanatta courtyard örtüşmesi 0; alt kanatta 13 yerleşim çatışması sürüyor.',21)
text(35,650,'Kartın tamamı: 334 DRC / 705 ratsnest. Gerçek FPC uçları, izleri ve kart ayrımı henüz tamamlanmadı.',20)
text(35,704,'0,4 mm araştırma PCB’si; HDI üretim onayı ve tam gövde sığması yok. Fiziksel test yapılmadı.',19)
s+=['</g></svg>'];out=P/'upper-flex-clearance.svg';out.write_text(''.join(s));subprocess.run([sys.executable,'-c','import cairosvg,sys;cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2])',str(out),str(out.with_suffix('.png'))],check=True)
(O/'render-check.json').write_text(json.dumps({'source_sha256':{str(f.relative_to(R)):sha(f)for f in sources+views},'native_layer_exports':True,'FPC_is_projection_not_routed_copper':True,'physical_test':False},indent=2)+'\n')
