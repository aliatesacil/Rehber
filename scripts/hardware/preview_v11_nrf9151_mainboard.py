#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native complete-circuit views with explicit staged/unrouted status."""
from pathlib import Path
import argparse,html,json,subprocess,xml.etree.ElementTree as E
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-mainboard'
NAME='rehber-nrf9151-mainboard'
parser=argparse.ArgumentParser();parser.add_argument('--raster-python',help='Python interpreter with CairoSVG; optional PNG export')
args=parser.parse_args()
def run(*args):
    q=subprocess.run(args,capture_output=True,text=True);assert q.returncode==0,(q.stdout,q.stderr)
run('kicad-cli','sch','export','svg','-o',str(O/'preview')+'/',str(O/(NAME+'.kicad_sch')))
b=p.LoadBoard(str(O/(NAME+'.kicad_pcb')))
boxes=[f.GetBoundingBox(False,False) for f in b.GetFootprints()]
x1=p.ToMM(min(x.GetLeft() for x in boxes))-2;y1=p.ToMM(min(x.GetTop() for x in boxes))-2
x2=p.ToMM(max(x.GetRight() for x in boxes))+2;y2=p.ToMM(max(x.GetBottom() for x in boxes))+2
plots=[]
for face,x in [('F',45),('B',670)]:
    file=O/f'preview/pcb-{face}-native.svg'
    run('kicad-cli','pcb','export','svg','--layers',f'{face}.Cu,{face}.Fab,{face}.CrtYd,Edge.Cuts',
        '--page-size-mode','1','--exclude-drawing-sheet','--mode-single','-o',str(file),str(O/(NAME+'.kicad_pcb')))
    plot=E.parse(file).getroot();plot.set('viewBox',f'{x1} {y1} {x2-x1} {y2-y1}')
    plot.set('x',str(x));plot.set('y','230');plot.set('width','590');plot.set('height','650')
    plots.append(E.tostring(plot,encoding='unicode'))
j=json.loads((O/'reports/check.json').read_text());a=json.loads((O/'reports/courtyard-area.json').read_text())
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1240" viewBox="0 0 1600 1240">',
 '<rect width="1600" height="1240" fill="#f3f7fa"/><g font-family="DejaVu Sans,sans-serif" fill="#19384a">']
def text(x,y,s,size=20,color='#19384a'):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(s)}</text>')
text(35,49,'REHBER — kamera + ses + titreşim + LTE/GPS + eSIM',30)
text(35,88,'Hedef gövde: 47 × 41 × 9,85 mm  •  Tek geniş, asimetrik kordon ve toka dahil hedef: ≤60 g',23)
text(35,132,'Birleştirilmiş devre / 238 parça yuvası / 25 alt şema / henüz yerleştirilmemiş PCB',24)
for x,title in [(30,'Ön yüz (üstten görünüş)'),(655,'Arka yüz (yine üstten bakış)')]:
    out.append(f'<rect x="{x}" y="163" width="610" height="760" rx="12" fill="white" stroke="#d0dce5"/>')
    text(x+15,200,title,22)
out.extend(plots)
text(45,905,'Yeni radio grubu inceleme için kart dışında duruyor.',16)
text(670,905,'Sınır çizgisi: 43 × 37 mm; yerleşim sonucu değildir.',16)
text(1292,195,'Denetim',24)
for i,s in enumerate(['772 pin–ağ','787 bakır ped–ağ','Şema/ERC: 0 bulgu','Dış arayüz maketi: yok',f'DRC: {j["staged_pcb_drc_violations"]} bulgu',f'{j["unconnected_items"]} bağlantısız öğe','Çizilmiş yol: 0']):
    text(1292,242+i*42,s,19)
text(1292,590,'Alan karşılaştırması',22)
text(1292,633,f'Önce: {a["old_sum_mm2"]:.2f} mm²',19)
text(1292,673,f'Yeni: {a["new_sum_mm2"]:.2f} mm²',19)
text(1292,717,'Tekil avlu kutuları toplamı.',16)
text(1292,747,'Kasa sığma kanıtı değildir.',16)
text(1292,802,'162 eski parçanın ped',17)
text(1292,830,'geometrisi korundu.',17)
text(35,977,'Tam şemada gerçek işlemci ve güç devreleri bağlıdır. Programlama için altı SWD/besleme test teması eklendi.',20)
text(35,1020,'Eski firmware bu karta uygun değil. Yeni pin eşlemesi denetlendi; Nordic uygulaması ve ESP32 sürücüsü açık.',20,'#94432f')
text(35,1063,'Avlu toplamı: çizgi ve DNP yuvaları dahil; yollar, vialar, pil, kablo, anten ve mekanik rezervler dahil değil.',19)
text(35,1106,'Motor yuvaları yalnız kablo temaslarını temsil eder. Yeni tam devre için yerleşim hesabı henüz yapılmadı.',19)
text(35,1152,'Fiziksel numune yok: tam kasa uyumu, ≤60 g, pil süresi, antenler ve Türkiye eSIM/IMEI kabulü doğrulanmadı.',20,'#94432f')
text(35,1197,'KiCad: rehber-nrf9151-mainboard.kicad_pro   |   Denetim ayrıntısı: reports/check.json   |   Üretim dosyası değildir.',18)
out.append('</g></svg>');(O/'preview/overview.svg').write_text('\n'.join(out)+'\n')
if args.raster_python:
    selected=['', '-nrf_uart','-nrf_debug','-control_rehber-v10-control','-isolated-bias-arrays','-power_logic_and_sense','-power_charger']
    for name,width in [('overview',1600)]+[(NAME+s,2800) for s in selected]:
        f=O/'preview'/(name+'.svg')
        run(args.raster_python,'-c','import sys,cairosvg; cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2],output_width=int(sys.argv[3]))',str(f),str(f.with_suffix('.png')),str(width))
print('Native front/back views and 26 schematic SVGs exported; overview ready for raster review.')
