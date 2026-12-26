import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v85 PoC microphone variant (7 Dec 2026): v82's slicer check on the v85 parts (same REHBER-PETG-0.4mm.ini, copied).
v82 PoC: slice every printed part with PrusaSlicer (the real slicer, not a geometry scan) and keep what it says.
Per part: PrusaSlicer's own mesh info (manifold, parts), slicing with mechanical/v85-poc-ses/REHBER-PETG-0.4mm.ini
(the drum's 3 mm brim is modelled in its STL), every warning it prints (its support-spot check reports 'print stability issues' such as
floating bridge anchors or loose extrusions), the printed height against the part, print time and filament.
The G-code goes to checks/gcode/ (not kept: it carries a generic start G-code; slice for your own printer).
Writes mechanical/v85-poc-ses/slice-check.json. Run print_check_poc85.py first (it writes the STLs).
PRUSA env var overrides the binary (default: the Debian package unpacked under /tmp/rehber-build-tools/kicad)."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,re,subprocess,sys
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v85-poc-ses';S=M/'stl';G=M/'checks/gcode';G.mkdir(parents=True,exist_ok=True)
INI=M/'REHBER-PETG-0.4mm.ini'
PRUSA=os.environ.get('PRUSA','/tmp/rehber-build-tools/kicad/usr/bin/prusa-slicer')
_K=Path(PRUSA).parents[1]
ENV={**os.environ,'LD_LIBRARY_PATH':f"{_K}/lib:{_K}/lib/x86_64-linux-gnu:"+os.environ.get('LD_LIBRARY_PATH','')}
PARTS={'base':1,'lid-dev':1,'lid-closed':1,'hood':2,'drum':1,'caps':1,'shelf':1,'deck':1,'adasup':1,'batret':1,'keyplate':1,'fit-test':1}
BRIM={}   # rev7: the drum's 3 mm brim is in its STL (so the one-plate file has it too)
def check_end_gcode(gcode_text):
    tail=gcode_text.rsplit(';LAYER_CHANGE',1)[-1]
    lines=[l.split(';',1)[0].strip() for l in tail.splitlines() if l.split(';',1)[0].strip()]
    return any(re.match(r'^M104\s+S0\b',l) for l in lines) and any(re.match(r'^M140\s+S0\b',l) for l in lines)
def hms(t):
    s=0
    for v,u in re.findall(r'(\d+)([dhms])',t):s+=int(v)*{'d':86400,'h':3600,'m':60,'s':1}[u]
    return s
def one(name):
    stl=S/f'poc85-{name}.stl';out=G/f'{name}.gcode';out.unlink(missing_ok=True)
    info=subprocess.run([PRUSA,'--info',str(stl)],capture_output=True,text=True,env=ENV,timeout=600).stdout
    num=lambda k:float(re.search(rf'^{k} = ([\d.]+)',info,re.M).group(1))
    man=re.search(r'^manifold = (\w+)',info,re.M).group(1)
    args=[PRUSA,'--load',str(INI)]+(['--brim-width',str(BRIM[name])]if name in BRIM else[])+['--export-gcode','-o',str(out),str(stl)]
    q=subprocess.run(args,capture_output=True,text=True,env=ENV,timeout=3600);log=q.stdout+q.stderr
    noise=re.compile(r'^\d+ => |^Slicing result exported|^\s*$|poc85-'+re.escape(name)+r'\.stl$')
    warn=[l.strip()for l in log.splitlines()if not noise.search(l.strip())]
    r={'part':name,'copies':PARTS[name],'manifold':man=='yes','size_z_mm':num('size_z'),'brim_mm':BRIM.get(name,0),'rc':q.returncode,'warnings':warn}
    if q.returncode==0 and out.exists():
        g=out.read_text(errors='replace')
        zs=[float(z)for z in re.findall(r'^;Z:([\d.]+)',g,re.M)]
        r['layers']=len(zs);r['top_z_mm']=max(zs)if zs else 0
        t=re.search(r'estimated printing time \(normal mode\) = (.*)',g);r['time']=t.group(1).strip()if t else None;r['time_s']=hms(r['time'])if t else 0
        w=re.search(r'filament used \[g\] = ([\d.]+)',g);r['filament_g']=float(w.group(1))if w else 0
        r['types']=sorted(set(re.findall(r'^;TYPE:(.*)$',g,re.M)))
        r['bed_off_ok']=check_end_gcode(g)
    r['ok']=(r['rc']==0 and r['manifold']and not warn and abs(r.get('top_z_mm',0)-r['size_z_mm'])<=0.2 and r.get('bed_off_ok',False))
    return r
def gcode_xy_bounds(gcode_text):
    """Return min/max X,Y across every printed extrusion move (E increasing), including first-layer Skirt/Brim."""
    cur_x=cur_y=cur_e=0.0;abs_e=True;xs=[];ys=[];in_layer=False
    for raw in gcode_text.splitlines():
        line=raw.split(';',1)[0].strip()
        if raw.startswith(';LAYER_CHANGE'):in_layer=True
        if not line:continue
        if line.startswith('M83'):abs_e=False;continue
        if line.startswith('M82'):abs_e=True;continue
        if line.startswith('G92'):
            me=re.search(r'\bE([+-]?[\d.]+)',line)
            if me:cur_e=float(me.group(1))
            continue
        if not (line.startswith('G0 ')or line.startswith('G1 ')):continue
        mx=re.search(r'\bX([+-]?[\d.]+)',line);my=re.search(r'\bY([+-]?[\d.]+)',line);me=re.search(r'\bE([+-]?[\d.]+)',line)
        nx=float(mx.group(1))if mx else cur_x;ny=float(my.group(1))if my else cur_y
        de=(float(me.group(1))-cur_e)if(me and abs_e)else(float(me.group(1))if me else 0.0)
        if me and abs_e:cur_e=float(me.group(1))
        if in_layer and de>0.0 and (nx!=cur_x or ny!=cur_y):
            xs.extend((cur_x,nx));ys.extend((cur_y,ny))
        cur_x,cur_y=nx,ny
    return round(min(xs),2),round(max(xs),2),round(min(ys),2),round(max(ys),2)
def slice_build_plate_200():
    stl=S/'poc85-build-plate.stl';out_g=G/'build-plate-200x200.gcode';out_g.unlink(missing_ok=True)
    info=subprocess.run([PRUSA,'--info',str(stl)],capture_output=True,text=True,env=ENV,timeout=600).stdout
    man=re.search(r'^manifold = (\w+)',info,re.M).group(1)
    args=[PRUSA,'--load',str(INI),'--bed-shape','0x0,200x0,200x200,0x200','--center','100,100','--export-gcode','-o',str(out_g),str(stl)]
    q=subprocess.run(args,capture_output=True,text=True,env=ENV,timeout=3600);log=q.stdout+q.stderr
    noise=re.compile(r'^\d+ => |^Slicing result exported|^\s*$|poc85-build-plate\.stl$')
    warn=[l.strip()for l in log.splitlines()if not noise.search(l.strip())]
    r={'file':'poc85-build-plate.stl','bed_mm':[200,200],'manifold':man=='yes','rc':q.returncode,'warnings':warn}
    if q.returncode==0 and out_g.exists():
        g=out_g.read_text(errors='replace')
        x0,x1,y0,y1=gcode_xy_bounds(g)
        t=re.search(r'estimated printing time \(normal mode\) = (.*)',g);w=re.search(r'filament used \[g\] = ([\d.]+)',g)
        r.update({'gcode_bounds_x':[x0,x1],'gcode_bounds_y':[y0,y1],'fits_200x200_with_skirt':0.0<=x0 and x1<=200.0 and 0.0<=y0 and y1<=200.0,
                  'time':t.group(1).strip()if t else None,'filament_g':float(w.group(1))if w else 0,'bed_off_ok':check_end_gcode(g)})
    r['ok']=(r['rc']==0 and r['manifold']and not warn and r.get('fits_200x200_with_skirt',False)and r.get('bed_off_ok',False))
    return r
with ThreadPoolExecutor(max_workers=4)as ex:res=list(ex.map(one,PARTS))
bp200=slice_build_plate_200()
case=[r for r in res if r['part']!='fit-test']
tot_s=sum(r.get('time_s',0)*r['copies']for r in case);tot_g=round(sum(r.get('filament_g',0)*r['copies']for r in case),1)
ver=subprocess.run([PRUSA,'--help'],capture_output=True,text=True,env=ENV).stdout.splitlines()[0]
out={'status':'V85_POC_VOICE_SLICE_CHECK','slicer':ver,'config':INI.name,'all_ok':all(r['ok']for r in res)and bp200['ok'],'parts':res,'build_plate_200x200':bp200,
 'case_time_h':round(tot_s/3600,2),'case_filament_g':tot_g,
 'note':'one generic 220 x 220 Marlin printer; build plate also verified on 200 x 200 bed with 6 mm skirt; slice again with your own printer profile before printing','physical_test':False}
(M/'slice-check.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
for r in res:print('OK ' if r['ok']else 'BAD',f"{r['part']:11s} x{r['copies']} {r.get('time')} {r.get('filament_g')} g layers {r.get('layers')} top {r.get('top_z_mm')}/{r['size_z_mm']} manifold {r['manifold']} warnings {r['warnings']}")
print('OK ' if bp200['ok']else 'BAD','plate200x200',bp200)
print(ver,'| case:',round(tot_s/3600,2),'h',tot_g,'g | all_ok',out['all_ok'])
sys.exit(0 if out['all_ok'] else 1)
