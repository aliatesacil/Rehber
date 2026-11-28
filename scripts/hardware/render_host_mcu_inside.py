import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native B copper/fab/courtyards with a checked MCU overlay."""
from pathlib import Path
import re,json,subprocess,sys,base64,html
import cairosvg
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-mcu-inside';assert not(O/'review-manifest.json').exists();P=O/'preview';P.mkdir(exist_ok=True);target=O/'host/rehber-v47-mcu-inside.kicad_pcb';n=json.loads((O/'independent-check.json').read_text());raw=P/'B-native.svg';q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers','B.Cu,B.Fab,B.CrtYd,Edge.Cuts','--exclude-drawing-sheet','--mode-single','-o',str(raw),str(target)],capture_output=True,text=True);assert q.returncode==0;(P/'native-export.log').write_text(q.stdout+q.stderr)
s=re.sub(r'width="297[^"\n]+" height="210[^"\n]+" viewBox="[^"]+"','width="1030" height="600" viewBox="122 112 24 14"',raw.read_text(),count=1);l,t,r,b=n['MCU_courtyard_mm'];s=s.replace('</svg>',f'<rect x="{100+l}" y="{100+t}" width="{r-l}" height="{b-t}" fill="none" stroke="#0b9564" stroke-width="0.10"/></svg>');crop=P/'B-crop.svg';crop.write_text(s);cairosvg.svg2png(url=str(crop),write_to=str(crop.with_suffix('.png')))
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="900"><rect width="1300" height="900" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#173b4d">']
def txt(x,y,t,size=21,col='#173b4d'):s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{html.escape(t)}</text>')
txt(30,42,'İşlemci gövde içine alındı — yerleşim adayı v47',30);txt(30,78,'U201 · STM32U575 WLCSP90 · alt yüz (B) · gövde XY: 37,5 / 21,2 mm',22)
enc=base64.b64encode(crop.with_suffix('.png').read_bytes()).decode();s.append(f'<image x="30" y="106" width="1030" height="600" href="data:image/png;base64,{enc}"/>')
txt(1050,160,'Yeşil çerçeve:',17);txt(1050,188,'U201 sınırı',17,'#0b9564');txt(1050,235,'B katmanının',16);txt(1050,259,'üstten izdüşümü',16);txt(1050,306,'Gerçek KiCad',16);txt(1050,330,'bakır / Fab /',16);txt(1050,354,'courtyard',16)
txt(30,740,'İşlemci DRC: 0 · 90 bakır pad · mevcut 512 iz/via korunuyor',22,'#21653f');txt(30,777,f'4 sabit CAD sorgusu boş · 68 kamera hacminde 0–45° boyunca ayrım ≥ {n["minimum_continuous_camera_axis_separation_mm"]:.3f} mm',20,'#21653f');txt(30,817,'Besleme kapasitörleri ve MCU yolları tamamlanmadı. Ana kart: 334 DRC / 715 ratsnest.',20,'#a24b24');txt(30,854,'47 × 41 × 9,85 mm / ≤60 g hedefi sürüyor; tam sığma, fiziksel güvenlik, pil ve ölçümler doğrulanmadı.',18,'#a24b24');s.append('</g></svg>');f=P/'host-mcu-inside.svg';f.write_text('\n'.join(s)+'\n');subprocess.run([sys.executable,'-c','import cairosvg,sys;cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2])',str(f),str(f.with_suffix('.png'))],check=True);(O/'render-check.json').write_text(json.dumps({'status':'NATIVE_B_LAYER_AND_CHECKED_MCU_OVERLAY','source_sha256':{str(a.relative_to(R)):sha(a)for a in[Path(__file__),target,O/'independent-check.json']},'artifacts':{str(a.relative_to(R)):sha(a)for a in[raw,crop,f,f.with_suffix('.png')]},'physical_test':False,'goal_complete':False},indent=2)+'\n');print(f.with_suffix('.png'))
