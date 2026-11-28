import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,subprocess
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/under-battery-health';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'};f=O/'preview/skin-side-native.svg';board=O/'rehber-under-battery-health.kicad_pcb'
p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers','B.Cu,B.CrtYd,Edge.Cuts','--black-and-white','--exclude-drawing-sheet','--page-size-mode','2','-o',str(f),str(board)],capture_output=True,text=True,env=env);assert p.returncode==0,p.stdout+p.stderr
png=f.with_suffix('.png');cairosvg.svg2png(url=str(f),write_to=str(png),output_width=900,background_color='white')
report={'status':'NATIVE_SKIN_SIDE_COPPER_COURTYARD_RENDERED','view_is_top_XY_not_mirrored_assembly_instruction':True,'source_sha256':{str(v.relative_to(R)):sha(v) for v in [Path(__file__),board,O/'native-check.json']},'artifacts':{str(v.relative_to(R)):sha(v) for v in [f,png]},'physical_test':False,'goal_complete':False};(O/'render-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
