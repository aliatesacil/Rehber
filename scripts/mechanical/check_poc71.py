import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v71 PoC 3,000 TL case: interference and access probes (OpenSCAD -> STL volume), wall/floor thickness and
case size. Writes mechanical/v71-poc-3000/check.json. OPENSCAD env var overrides the binary."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,re,subprocess
import trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v71-poc-3000';scad=M/'poc71.scad';D=M/'checks';D.mkdir(exist_ok=True)
OPENSCAD=os.environ.get('OPENSCAD','/tmp/rehber-build-tools/kicad/usr/bin/openscad')
_K=Path(OPENSCAD).parents[1]   # .../kicad/usr: the extracted debs need their own libs on the path
ENV={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':f"{_K}/lib:{_K}/lib/x86_64-linux-gnu:"+os.environ.get('LD_LIBRARY_PATH','')}
P={1:'modules vs each other',2:'modules vs case (dev and closed lids)',3:'drum -45..+45 vs modules, case and camera cable',4:'camera inside the drum',
   5:'camera view (+/-20 deg at -45/0/+45) vs case',6:'key caps pass through the lid',7:'USB-C plug + overmold to the board',
   8:'skin-to-PPG sensor path through the floor',9:'servo horn vs modules and case',10:'camera FPC route vs modules and case',
   11:'camera at -45/+45 vs modules and case',12:'dev lid leaves the board top open',13:'battery switch lever reachable through the wall',
   14:'speaker faces its wall grille',15:'vibration motor mass spins free',16:'battery cell clear of case, rail and ledge'}
def run(k):
    f=D/f'p{k}.stl';f.unlink(missing_ok=True)
    q=subprocess.run([OPENSCAD,'-o',str(f),'-D',f'probe={k}',str(scad)],capture_output=True,text=True,env=ENV,timeout=1800)
    log=q.stdout+q.stderr;assert'ERROR:'not in log,log[-1500:]
    empty=q.returncode==1 and'Current top level object is empty'in log
    # a probe is only "clear" when OpenSCAD ran and reported an empty result; anything else must have written an STL
    assert empty or(q.returncode==0 and f.exists()),f'probe {k}: OpenSCAD failed (rc {q.returncode}): '+log[-800:]
    v=0.0 if empty else abs(float(getattr(trimesh.load(f),'volume',0)or 0))
    b=None
    if v>0:m=trimesh.load(f);b=[[round(float(x),2)for x in r]for r in m.bounds]
    return{'probe':k,'label':P[k],'volume_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
with ThreadPoolExecutor(max_workers=6)as ex:res=list(ex.map(run,sorted(P)))
src=scad.read_text();num=lambda n:float(re.search(r'\b'+n+r'=([\d.]+);',src).group(1))
geo={'outer_mm':[num('L'),num('W'),num('H')],'wall_mm':num('WALL'),'floor_mm':num('FLOOR'),'lid_mm':num('LID'),
 'drum_top_above_lid_mm':round(22.0+num('DR')-num('H'),2),'servo_hood_above_lid_mm':round(22.0+max(num('SG_SHAFT'),num('HORN_R'))+.4+num('HOOD_ROOF')-num('H'),2),'min_printable_wall_ok':min(num('WALL'),num('FLOOR'),num('LID'))>=1.6}
out={'status':'V71_POC_3000_CASE_CHECK','all_ok':all(r['ok']for r in res)and geo['min_printable_wall_ok'],'geometry':geo,'probes':res,
 'module_sizes':'ESTIMATES (poc71.scad header); measure and rerun','physical_test':False}
(M/'check.json').write_text(json.dumps(out,indent=1)+'\n')
print(json.dumps({'all_ok':out['all_ok'],'geometry':geo},indent=1))
for r in res:print(r['probe'],'OK ' if r['ok'] else 'BAD',r['volume_mm3'],r['bounds'] or '',r['label'])
