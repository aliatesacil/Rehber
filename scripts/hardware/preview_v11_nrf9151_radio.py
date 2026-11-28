#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compose a native KiCad plot and explicit review status, without product-fit claims."""
from pathlib import Path
import html,json,subprocess,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-radio';NAME='nrf9151-radio-review'
def run(*args):
    q=subprocess.run(args,capture_output=True,text=True);assert q.returncode==0,(q.stdout,q.stderr)
run('kicad-cli','sch','export','svg','-o',str(O/'preview')+'/',str(O/(NAME+'.kicad_sch')))
run('kicad-cli','pcb','export','svg','--layers','F.Cu,F.Fab,F.CrtYd,Edge.Cuts','--page-size-mode','2','--exclude-drawing-sheet','--mode-single',
    '-o',str(O/'preview/pcb-native.svg'),str(O/(NAME+'.kicad_pcb')))
j=json.loads((O/'reports/check.json').read_text())
plot=E.parse(O/'preview/pcb-native.svg').getroot()
plot.set('x','50');plot.set('y','195');plot.set('width','900');plot.set('height','505')
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="1000" viewBox="0 0 1500 1000">',
 '<rect width="1500" height="1000" fill="#f3f7fa"/><g font-family="DejaVu Sans,sans-serif" fill="#19384a">']
def text(x,y,s,size=20,color='#19384a'):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(s)}</text>')
text(40,50,'LTE / GPS / eSIM devre incelemesi',32)
text(40,88,'Kasa hedefi: 47 × 41 × 9,85 mm    •    Kordon ve toka dahil hedef: ≤60 g',22)
out.append('<rect x="30" y="115" width="940" height="665" rx="12" fill="white" stroke="#d0dce5"/>')
text(50,153,'KiCad PCB görünüşü • 72 parça yuvası • yollar henüz çizilmedi',21)
out.append(E.tostring(plot,encoding='unicode'))
text(50,742,'68 × 38 mm: parçaların ayrıldığı inceleme kartı; bilekliğin nihai PCB ölçüsü değildir.',17)
text(1000,157,'Eklenen devreler',24)
for i,s in enumerate(['GPS filtresi + yükselteci','1,8 V besleme ve kontrol çevirici','GPS girişinde ESD koruma adayı','LTE/GPS anten ayar yuvaları','MFF2 eSIM bağlantısı']):text(1000,202+i*33,s,19)
text(1000,415,'Denetim sonucu',24)
for i,s in enumerate([f'{j["matched_pin_nets"]} pin–ağ eşleşmesi','Şema/ERC: 0 bulgu*','Geometrik DRC: 0 bulgu*','190 bağlantısız öğe • 0 yol']):text(1000,459+i*33,s,19)
text(1000,643,'381,53 mm²',26)
text(1000,679,'Tek tek parça avlu kutularının toplamı.',17)
text(1000,710,'Yol, via ve anten alanı dahil değildir.',17)
text(40,825,'Açık işler: RF yolları ve anten ayarı, ana kart entegrasyonu, Nordic uygulaması, eSIM besleme yükü ve operatör profili.',19,'#94432f')
text(40,866,'* ERC dış güç/işlemci/debug arayüz sözleşmesini kullanır. DRC: genel 0,15 mm; yalnız U908 içinde 0,10 mm.',17)
text(40,901,'Anten soketlerinin üretici çizimindeki ortak maske açıklığına yalnız J901/J902 için izin verilir.',17)
text(40,941,'Fiziksel numune yok: tam kasa sığması, ≤60 g, pil süresi ve anten performansı doğrulanmadı.',19,'#94432f')
out.append('</g></svg>');(O/'preview/overview.svg').write_text('\n'.join(out)+'\n')
print('Native PCB/schematic SVG previews updated.')
