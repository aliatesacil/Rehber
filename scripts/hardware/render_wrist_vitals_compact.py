import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native PCB export plus readable vector detail generated from actual pad geometry."""
from pathlib import Path
import os,subprocess,html
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/compact-interfaces';D=O/'preview/pcb';D.mkdir(exist_ok=True)
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-compact-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-compact-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-compact-data')
import pcbnew as p
board=O/'rehber-v14-health-compact.kicad_pcb';cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
r=subprocess.run([cli,'pcb','export','svg','--layers','F.Cu,F.Fab,F.CrtYd,Edge.Cuts,Dwgs.User','--mode-single','--exclude-drawing-sheet','--page-size-mode','2','-o',str(D/'partial-board.svg'),str(board)],capture_output=True,text=True);(O/'pcb-svg.log').write_text(r.stdout+r.stderr);assert r.returncode==0
b=p.LoadBoard(str(board));fs={f.GetReference():f for f in b.GetFootprints()};svg=['<svg xmlns="http://www.w3.org/2000/svg" width="860" height="560" viewBox="0 0 860 560"><rect width="860" height="560" fill="#faf9f5"/>']
def text(x,y,value,size=16,anchor='start',color='#17242a'):svg.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" text-anchor="{anchor}" fill="{color}">{html.escape(value)}</text>')
text(30,35,'Sağlık arayüzleri · gerçek PCB pad geometrisi',22)
text(30,62,'İki çip kart sınırının dışında duruyor; yerleşim ve üretim doğrulanmadı.',14)
for i,ref in enumerate(['U1503','U1504']):
 f=fs[ref];cx=215+i*430;cy=260;scale=110
 text(cx,100,ref+' · '+f.GetValue(),20,'middle')
 svg.append(f'<rect x="{cx-.75*scale}" y="{cy-1.25*scale}" width="{1.5*scale}" height="{2.5*scale}" fill="none" stroke="#777" stroke-width="1" stroke-dasharray="5 4"/>')
 svg.append(f'<rect x="{cx-.459*scale}" y="{cy-.959*scale}" width="{.918*scale}" height="{1.918*scale}" fill="#e5e8e8" stroke="#4b626e"/>')
 for pad in f.Pads():
  pos=pad.GetPosition()-f.GetPosition();x=cx+p.ToMM(pos.x)*scale;y=cy+p.ToMM(pos.y)*scale;size=p.ToMM(pad.GetSize().x)*scale
  if pad.GetNumber():
   svg.append(f'<circle cx="{x}" cy="{y}" r="{size/2}" fill="#d49b26" stroke="#714d0a" stroke-width=".7"/>')
   text(cx+(-66 if pos.x<0 else 66),y+4,pad.GetNumber(),13,'middle')
  else:svg.append(f'<rect x="{x-size/2}" y="{y-size/2}" width="{size}" height="{size}" rx="{.05*scale}" fill="none" stroke="#5289ba" stroke-width="1"/>')
 text(cx,435,'Azami paket: 0,918 × 1,918 × 0,5 mm',13,'middle')
 text(cx,458,'Cu Ø0,23 · paste 0,25 · pitch 0,5 mm',13,'middle')
text(30,510,'341 şema referansı / 312 PCB ayak izi / 29 sağlık ayak izi eksik',16)
text(30,537,'Çizim şeffaf paket görünüşüdür; 3B montaj veya tam gövdeye sığma kanıtı değildir.',13)
svg.append('</svg>');(D/'compact-pair-detail.svg').write_text('\n'.join(svg)+'\n')
code="""from pathlib import Path
import sys,cairosvg
for arg in sys.argv[1:]:
 p=Path(arg);cairosvg.svg2png(url=str(p),write_to=str(p.with_suffix('.png')),output_width=1600)
"""
selected=[D/'compact-pair-detail.svg',D/'partial-board.svg',O/'preview/rehber-v14-health-compact.svg']
subprocess.run([str(R/'.tools/placement-python/bin/python'),'-c',code,*map(str,selected)],check=True)
print('Native whole-board SVG and geometry-derived pair detail rendered.')
