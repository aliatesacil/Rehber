import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,subprocess,html
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-power-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-power-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-power-data')
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/optical-parts';D=O/'preview/pcb';D.mkdir(parents=True,exist_ok=True);board=O/'rehber-v20-health-optics.kicad_pcb'
r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers','F.Cu,F.Mask,F.Paste,F.Fab,F.CrtYd,Edge.Cuts,Dwgs.User','--mode-single','--exclude-drawing-sheet','--page-size-mode','2','-o',str(D/'partial-board.svg'),str(board)],capture_output=True,text=True);(O/'pcb-svg.log').write_text(r.stdout+r.stderr);assert r.returncode==0
b=p.LoadBoard(str(board));fs={f.GetReference():f for f in b.GetFootprints()};svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="580" viewBox="0 0 1200 580"><rect width="1200" height="580" fill="#faf9f5"/>']
def text(x,y,value,size=16,anchor='start'):svg.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" text-anchor="{anchor}" fill="#17242a">{html.escape(value)}</text>')
text(25,36,'Üç renk LED ve iki fotodiyot · PCB’den okunan gerçek pad geometrisi',24)
text(25,65,'Sarı: bakır · yeşil: maske açıklığı · mavi: pasta açıklığı',17)
for i,ref in enumerate(['D1551','D1552','D1553']):
 f=fs[ref];cx=200+i*400;cy=280;scale=65;origin=f.GetPosition();text(cx,110,ref+' · '+['SFH 7016','VEMD8080 / PD1','VEMD8080 / PD2'][i],19,'middle')
 for layer,color,fill in [(p.F_Cu,'#986c12','#d4a333'),(p.F_Mask,'#4a9567','none'),(p.F_Paste,'#4682b4','none')]:
  for pad in f.Pads():
   if not pad.GetLayerSet().Contains(layer):continue
   # Combined Cu+mask/paste pads use automatic expansion; explicit separate apertures do not.
   if layer!=p.F_Cu and pad.GetLayerSet().Contains(p.F_Cu):
    if layer==p.F_Mask:margin=pad.GetSolderMaskExpansion(p.F_Cu)
    else:
     mv=pad.GetSolderPasteMargin(p.F_Cu);assert mv.x==mv.y; margin=mv.x
    ps=p.SHAPE_POLY_SET();pad.TransformShapeToPolygon(ps,p.F_Cu,margin,100,p.ERROR_INSIDE)
   else:ps=pad.GetEffectivePolygon(layer)
   for k in range(ps.OutlineCount()):
    line=ps.COutline(k);pts=[]
    for j in range(line.PointCount()):
     q=line.CPoint(j);pts.append(f'{cx+p.ToMM(q.x-origin.x)*scale:.3f},{cy+p.ToMM(q.y-origin.y)*scale:.3f}')
    svg.append(f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{color}" stroke-width="1.2"/>')
 for pad in f.Pads():
  if pad.GetNumber():
   xy=pad.GetPosition()-origin;text(cx+p.ToMM(xy.x)*scale,cy+p.ToMM(xy.y)*scale+4,pad.GetNumber(),12,'middle')
 text(cx,430,['Yeşil / kırmızı / IR tek pakette','Pin5 anot; diğer7pad katot','Pin5 anot; diğer7pad katot'][i],16,'middle')
 text(cx,458,['İki ortak anot: pin2 ve5 · pin6 NC','8pad; 4,6mm² nominal algılayıcı','8pad; 4,6mm² nominal algılayıcı'][i],14,'middle')
text(25,510,'343 PCB ayak izi / 344 şema referansı; kristal ayak izi eksik, IMU bağlantısı açık.',18)
text(25,544,'Optik parçalar kart sınırı dışında; tam yerleşim, montaj ve fiziksel çalışma doğrulanmadı.',16)
svg.append('</svg>');(D/'optical-land-detail.svg').write_text('\n'.join(svg)+'\n')
code='from pathlib import Path\nimport sys,cairosvg\nfor arg in sys.argv[1:]:\n p=Path(arg);cairosvg.svg2png(url=str(p),write_to=str(p.with_suffix(".png")),output_width=1700)\n'
subprocess.run([str(R/'.tools/placement-python/bin/python'),'-c',code,str(D/'optical-land-detail.svg'),str(D/'partial-board.svg')],check=True)
print('Native PCB export and actual pad polygon detail rendered.')
