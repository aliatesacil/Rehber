import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Actual F/B copper with local17-body and protected Hall reservation overlays."""
from pathlib import Path
import json,subprocess,re,html,base64,sys
import pcbnew as p,cairosvg
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-core-cluster';H=O/'host';P=O/'preview';assert not(O/'review-manifest.json').exists();P.mkdir(exist_ok=True);target=H/'rehber-v48-core-cluster.kicad_pcb';n=json.loads((O/'independent-check.json').read_text());m=json.loads((O/'mechanical-check.json').read_text());assert n['native_selected17_core_all_track_DRC']==0 and m['all4_fixed_queries_empty']and m['all17_camera_surface_gaps_ge0p2'];b=p.LoadBoard(str(target));fs={f.GetReference():f for f in b.GetFootprints()};views=[];sources=[Path(__file__),target,O/'independent-check.json',O/'mechanical-check.json',O/'component-placement.json']
for side in['F','B']:
 f=P/(side+'-native.svg');q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers',side+'.Cu,'+side+'.CrtYd,Edge.Cuts','--exclude-drawing-sheet','--mode-single','-o',str(f),str(target)],capture_output=True,text=True);assert q.returncode==0;(P/(side+'-export.log')).write_text(q.stdout+q.stderr);raw=re.sub(r'width="297[^"\n]+" height="210[^"\n]+" viewBox="[^"]+"','width="760" height="402" viewBox="129 117 15.5 8.2"',f.read_text(),count=1);over=[]
 if side=='F':
  for x,y,X,Y in[(31.6,19.25,33.9,21.55),(36.1,19.25,38.4,21.55),(29.8,19.7,31.2,21.1),(38.8,19.7,40.2,21.1)]:over.append(f'<rect x="{100+x}" y="{100+y}" width="{X-x}" height="{Y-y}" fill="#f0a340" fill-opacity="0.16" stroke="#b87518" stroke-width="0.025"/>')
 for q in m['parts']:
  if q['side']!=side:continue
  l,t=q['lo'][:2];r,u=q['hi'][:2];over.append(f'<rect x="{100+l}" y="{100+t}" width="{r-l}" height="{u-t}" fill="none" stroke="#16825c" stroke-width="0.035"/>');label=q['ref'];over.append(f'<rect x="{100+(l+r)/2-.40}" y="{100+t-.27}" width=".80" height=".24" fill="white" fill-opacity=".94"/><text x="{100+(l+r)/2}" y="{100+t-.07}" text-anchor="middle" font-size="0.20" font-family="DejaVu Sans,sans-serif" fill="#126044">{label}</text>')
 raw=raw.replace('</svg>','\n'.join(over)+'</svg>');crop=P/(side+'-crop.svg');crop.write_text(raw);subprocess.run([sys.executable,'-c','import cairosvg,sys;cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2])',str(crop),str(crop.with_suffix('.png'))],check=True);views.append(crop);sources.append(crop)
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1640" height="1010"><rect width="1640" height="1010" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#173b4d">']
def txt(x,y,t,size=22,col='#173b4d'):s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{html.escape(t)}</text>')
txt(30,43,'İşlemci ve 16 kapasitör — gerçek KiCad yerleşimi v48',31);txt(30,82,'Yeni ayak izleri / parça numaraları şemaya ve PCB’ye uygulandı. Ana kartın tamamı bitmedi.',22)
for i,(side,f)in enumerate(zip(['F','B'],views)):
 x=30+i*810;txt(x,136,side+' yüzü — üstten izdüşüm',23);s.append(f'<rect x="{x}" y="153" width="775" height="418" fill="#fbfcfd" stroke="#d3dde0"/>');enc=base64.b64encode(f.with_suffix('.png').read_bytes()).decode();s.append(f'<image x="{x+7}" y="160" width="760" height="402" href="data:image/png;base64,{enc}"/>')
txt(30,613,'Yeşil: seçili parçaların CAD rezervasyonu · Turuncu: korunan Hall sensörü / kapasitör rezervasyonları',20)
txt(30,665,'Seçili 17 parçada ayrıntılı DRC 0 · ERC 0 hata / 4 eski uyarı · şema eşleşmesi 0',23,'#21653f');txt(30,708,'512 mevcut bakır öğesi ve 1444 pad sözleşmesi korundu · eski pad bağlantı gruplarında bölünme yok',21,'#21653f');txt(30,751,f'4 sabit CAD sorgusu boş · 68 kamera hacmi, sürekli 0–45° · hesaplanan en küçük pay {m["min_camera_certified_surface_gap_mm"]:.3f} mm',21,'#21653f')
txt(30,806,f'Bütün ana kart: {n["native_whole_DRC_ratsnest"][0]} DRC / {n["native_whole_DRC_ratsnest"][1]} ratsnest. MCU beslemesi, HDI çıkışları ve kalan yollar açık.',21,'#a24b24');txt(30,849,'12 × 100 nF: 0201 / 16 V · 2 × 2,2 µF: 0402 / 10 V · 2 × 1 µF: 0402 / 25 V · üretici: TDK',21);txt(30,903,'47 × 41 × 9,85 mm / ≤60 g hedefi sürüyor; tam ürün sığması ve fiziksel güvenlik doğrulanmadı.',21,'#a24b24');txt(30,946,'Azami paket boyutları + proje montaj paylarıyla yerel kontrol. Etkin kapasite / ESR, gerçek montaj, kuvvet / ömür, pil ve HR / SpO₂ açık.',18,'#a24b24');s.append('</g></svg>');f=P/'host-core-cluster.svg';f.write_text('\n'.join(s)+'\n');subprocess.run([sys.executable,'-c','import cairosvg,sys;cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2])',str(f),str(f.with_suffix('.png'))],check=True);(O/'render-check.json').write_text(json.dumps({'status':'ACTUAL_F_B_NATIVE_AND_SOURCE_CHECKED_LOCAL_CORE17_RESERVATIONS','source_sha256':{str(a.relative_to(R)):sha(a)for a in sources},'artifacts':{str(a.relative_to(R)):sha(a)for a in[f,f.with_suffix('.png')]},'physical_test':False,'goal_complete':False},indent=2)+'\n');print(f.with_suffix('.png'))
