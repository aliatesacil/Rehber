import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native hierarchy export and actual footprint pad/stencil preview."""
from pathlib import Path
import os,subprocess,tempfile,json,hashlib,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-slider-'+k.lower())
from kicad_sexpr import parse,child,children
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/slider-feedback-circuit';P=O/'preview';P.mkdir(exist_ok=True);name='rehber-v25-slider-feedback'
with tempfile.TemporaryDirectory(prefix='rehber-slider-native-')as tmp:
 r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','sch','export','svg','--exclude-drawing-sheet','-o',tmp+'/',str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(P/'native-export.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
 matches=[p for p in Path(tmp).glob('*.svg')if all(ref in p.read_text()for ref in ['U1601','U1602','C1601','C1602'])];assert len(matches)==1,([p.name for p in Path(tmp).glob('*.svg')],len(matches))
 raw=matches[0].read_text();(P/'slider-feedback-native.svg').write_text(raw)
 # Crop only whitespace in a separate derived preview; preserve native SVG.
 root=E.fromstring(raw);root.set('viewBox','10 50 285 235');root.set('width','1710');root.set('height','1410')
 cropped=E.tostring(root);(P/'slider-feedback-cropped.svg').write_bytes(cropped);cairosvg.svg2png(bytestring=cropped,write_to=str(P/'slider-feedback.png'))
fp=parse((O/'RehberSlider.pretty/TI_YBG0006_0p4mm_REVIEW.kicad_mod').read_text());s=['<svg xmlns="http://www.w3.org/2000/svg" width="1250" height="740" viewBox="0 0 1250 740"><rect width="1250" height="740" fill="#142536"/><g font-family="DejaVu Sans,sans-serif" fill="#ecf1f6"><text x="35" y="45" font-size="25">TMAG3001A1 / YBG6 — mevcut native ayak izi</text><text x="35" y="80" font-size="17">Üstten görünüş • A1 sol üstte • montaj ve üretim süreci doğrulanmadı</text>']
def xy(x,y):return 285+310*x,365+310*y
s.append('<rect x="157.28" y="161.02" width="255.44" height="407.96" fill="#3d4e5b"/>')
for q in children(fp,'pad'):
 num=q[1];x,y=map(float,child(q,'at')[1:3]);px,py=xy(x,y)
 s.append(f'<circle cx="{px}" cy="{py}" r="43.4" fill="#50687a"/><circle cx="{px}" cy="{py}" r="35.65" fill="#d4ac4b"/><text x="{px}" y="{py+5}" text-anchor="middle" fill="#162637" font-size="15">{num}</text>')
for poly in children(fp,'fp_poly'):
 if child(poly,'layer')[1]!='F.Paste':continue
 pts=' '.join(f'{px:.3f},{py:.3f}'for px,py in [xy(*map(float,q[1:]))for q in children(child(poly,'pts'),'xy')])
 s.append(f'<polygon points="{pts}" stroke="#e17c9e" stroke-width="2" fill="none"/>')
s+=['<text x="550" y="170" font-size="21">Bakır: Ø0,23 mm • adım: 0,40 mm</text>','<text x="550" y="215" font-size="19">Bakır açıklığı: 0,17 mm</text>','<text x="550" y="260" font-size="18">Mevcut 0,20 mm kuralla 13 yeni bulgu</text>','<text x="550" y="305" font-size="18">Kurallar değiştirilmedi</text>','<text x="550" y="370" font-size="18">Pembe: 0,25 × 0,25 / R0,05 mm pasta</text>','<text x="550" y="410" font-size="18">Katalog örneği; ortak şablon süreci seçilmedi</text>','<text x="550" y="470" font-size="18">U1601 ADDR → GND: 0x34</text>','<text x="550" y="510" font-size="18">U1602 ADDR → SCL: 0x37</text>','<text x="35" y="650" font-size="18">4 yeni parça PCB’de gövde dışında inceleme konumunda; çizim yerleşim veya sığma onayı değildir.</text>','<text x="35" y="700" font-size="18">358 şema / 358 ayak izi • ERC0 / DRC328 • 931 çekilmemiş kenar • gerçek hareket kapalı</text></g></svg>']
(P/'sensor-land.svg').write_text(''.join(s));cairosvg.svg2png(url=str(P/'sensor-land.svg'),write_to=str(P/'sensor-land.png'))
print('Selected real hierarchy sheet and native footprint geometry rendered.')
