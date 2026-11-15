"""v82 PoC: slice every printed part with PrusaSlicer (the real slicer, not a geometry scan) and keep what it says.
Per part: PrusaSlicer's own mesh info (manifold, parts), slicing with mechanical/v82-poc-dilimlenmis/REHBER-PETG-0.4mm.ini
(drum with a 3 mm brim), every warning it prints (its support-spot check reports 'print stability issues' such as
floating bridge anchors or loose extrusions), the printed height against the part, print time and filament.
The G-code goes to checks/gcode/ (not kept: it carries a generic start G-code; slice for your own printer).
Writes mechanical/v82-poc-dilimlenmis/slice-check.json. Run print_check_poc82.py first (it writes the STLs).
PRUSA env var overrides the binary (default: the Debian package unpacked under /tmp/rehber-build-tools/kicad)."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,re,subprocess
R=Path(__file__).resolve().parents[1];M=R/'mechanical/v82-poc-dilimlenmis';S=M/'stl';G=M/'checks/gcode';G.mkdir(parents=True,exist_ok=True)
INI=M/'REHBER-PETG-0.4mm.ini'
PRUSA=os.environ.get('PRUSA','/tmp/rehber-build-tools/kicad/usr/bin/prusa-slicer')
_K=Path(PRUSA).parents[1]
ENV={**os.environ,'LD_LIBRARY_PATH':f"{_K}/lib:{_K}/lib/x86_64-linux-gnu:"+os.environ.get('LD_LIBRARY_PATH','')}
PARTS={'base':1,'lid-dev':1,'lid-closed':1,'hood':2,'drum':1,'caps':1,'shelf':1,'deck':1,'keyplate':1,'fit-test':1}
BRIM={'drum':3}
def hms(t):
    s=0
    for v,u in re.findall(r'(\d+)([dhms])',t):s+=int(v)*{'d':86400,'h':3600,'m':60,'s':1}[u]
    return s
def one(name):
    stl=S/f'poc82-{name}.stl';out=G/f'{name}.gcode';out.unlink(missing_ok=True)
    info=subprocess.run([PRUSA,'--info',str(stl)],capture_output=True,text=True,env=ENV,timeout=600).stdout
    num=lambda k:float(re.search(rf'^{k} = ([\d.]+)',info,re.M).group(1))
    man=re.search(r'^manifold = (\w+)',info,re.M).group(1)
    args=[PRUSA,'--load',str(INI)]+(['--brim-width',str(BRIM[name])]if name in BRIM else[])+['--export-gcode','-o',str(out),str(stl)]
    q=subprocess.run(args,capture_output=True,text=True,env=ENV,timeout=3600);log=q.stdout+q.stderr
    noise=re.compile(r'^\d+ => |^Slicing result exported|^\s*$|poc82-'+re.escape(name)+r'\.stl$')
    warn=[l.strip()for l in log.splitlines()if not noise.search(l.strip())]
    r={'part':name,'copies':PARTS[name],'manifold':man=='yes','size_z_mm':num('size_z'),'brim_mm':BRIM.get(name,0),'rc':q.returncode,'warnings':warn}
    if q.returncode==0 and out.exists():
        g=out.read_text(errors='replace')
        zs=[float(z)for z in re.findall(r'^;Z:([\d.]+)',g,re.M)]
        r['layers']=len(zs);r['top_z_mm']=max(zs)if zs else 0
        t=re.search(r'estimated printing time \(normal mode\) = (.*)',g);r['time']=t.group(1).strip()if t else None;r['time_s']=hms(r['time'])if t else 0
        w=re.search(r'filament used \[g\] = ([\d.]+)',g);r['filament_g']=float(w.group(1))if w else 0
        r['types']=sorted(set(re.findall(r'^;TYPE:(.*)$',g,re.M)))
    r['ok']=(r['rc']==0 and r['manifold']and not warn and abs(r.get('top_z_mm',0)-r['size_z_mm'])<=0.2)
    return r
with ThreadPoolExecutor(max_workers=4)as ex:res=list(ex.map(one,PARTS))
case=[r for r in res if r['part']!='fit-test']
tot_s=sum(r.get('time_s',0)*r['copies']for r in case);tot_g=round(sum(r.get('filament_g',0)*r['copies']for r in case),1)
ver=subprocess.run([PRUSA,'--help'],capture_output=True,text=True,env=ENV).stdout.splitlines()[0]
out={'status':'V82_POC_SLICE_CHECK','slicer':ver,'config':INI.name,'all_ok':all(r['ok']for r in res),'parts':res,
 'case_time_h':round(tot_s/3600,2),'case_filament_g':tot_g,
 'note':'one generic 220 x 220 Marlin printer; slice again with your own printer profile before printing','physical_test':False}
(M/'slice-check.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
for r in res:print('OK ' if r['ok']else 'BAD',f"{r['part']:11s} x{r['copies']} {r.get('time')} {r.get('filament_g')} g layers {r.get('layers')} top {r.get('top_z_mm')}/{r['size_z_mm']} manifold {r['manifold']} warnings {r['warnings']}")
print(ver,'| case:',round(tot_s/3600,2),'h',tot_g,'g | all_ok',out['all_ok'])
