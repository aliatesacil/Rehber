import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,subprocess
import cairosvg
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/front-socket-moving-camera';P=O/'preview';P.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage'
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-compact-render-'+k.lower())
os.environ.setdefault('KICAD_STOCK_DATA_HOME','/tmp/rehber-build-tools/kicad/usr/share/kicad');env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
for side in ['F','B']:
 cmd=['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--mode-single','--black-and-white','--exclude-drawing-sheet','--page-size-mode','2','--layers',side+'.Cu,'+side+'.CrtYd,Edge.Cuts','--output',str(P/(side+'.svg')),str(O/'rehber-front-socket-moving-camera.kicad_pcb')]
 p=subprocess.run(cmd,capture_output=True,text=True,env=env);assert not p.returncode,p.stderr;cairosvg.svg2png(url=str(P/(side+'.svg')),write_to=str(P/(side+'.png')),output_width=1200,background_color='white')
n=json.loads((O/'native-check.json').read_text());scale=50;W,H=21.7,15.2;canvas=Image.new('RGB',(2400,950),'white');draw=ImageDraw.Draw(canvas)
for j,face in enumerate(['F','B']):
 ox=50+j*1200;oy=70;draw.text((ox,20),face+' / native footprint courtyard map / NOT ROUTED OR BODY FIT',fill='black');poly=[(0,0),(W,0),(W,H-1.3),(W-1.3,H),(0,H)];draw.polygon([(ox+x*scale,oy+y*scale)for x,y in poly],outline='black',width=2)
 for q in n['native_rectangles']:
  if q['face']!=face:continue
  l,t,r,b=[v/1000 for v in q['rect_um']];coords=(ox+l*scale,oy+t*scale,ox+r*scale,oy+b*scale);draw.rectangle(coords,fill='#e6eff8'if face=='F'else'#f8e9dc',outline='#556677');draw.text(((coords[0]+coords[2])/2-14,(coords[1]+coords[3])/2-5),q['ref'],fill='black')
canvas.save(P/'two-face-map.png');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();(O/'render-check.json').write_text(json.dumps({'status':'NATIVE_FRONT_SOCKET_TWO_FACE_RENDERED_NOT_MATING_OR_BODY_FIT','back_render_is_top_XY_not_mirrored_assembly_instruction':True,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),O/'native-check.json',O/'rehber-front-socket-moving-camera.kicad_pcb']},'artifacts':{str(p.relative_to(R)):sha(p)for p in P.iterdir()if p.is_file()},'physical_test':False,'goal_complete':False},indent=2)+'\n')
