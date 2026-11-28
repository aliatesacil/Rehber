import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v80 PoC case (v79 + printed part against printed part: lid lip clear of the screw posts, shelf pin holes; probes 60..66).
v79: servo cable at the shaft end, servo stack height, room for the small circuits, key-cap flanges, switch lever slot.
fit and access probes (as v73), the v74 assembly checks, (v78) wire-channel CONNECTIVITY and (v79) the drum with a shorter / taller servo stack:
wire channels free, every part drops straight in on top of the parts before it (assembly order), the
service parts lift out past everything else, and the shelf and key board really sit on their supports.
OpenSCAD -> STL volume. Writes mechanical/v80-poc-baski-oncesi/check.json. OPENSCAD env var overrides the binary."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,re,subprocess
import trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v80-poc-baski-oncesi';scad=M/'poc80.scad';D=M/'checks';D.mkdir(exist_ok=True)
OPENSCAD=os.environ.get('OPENSCAD','/tmp/rehber-build-tools/kicad/usr/bin/openscad')
_K=Path(OPENSCAD).parents[1]
ENV={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':f"{_K}/lib:{_K}/lib/x86_64-linux-gnu:"+os.environ.get('LD_LIBRARY_PATH','')}
CLEAR={1:'modules vs each other',2:'modules vs case, shelf and both lids',3:'drum -45..+45 vs modules, case and camera cable',4:'camera inside the drum',
 5:'camera view (+/-20 deg at -45/0/+45) vs case',6:'key caps pass through the lid',7:'USB-C plug + overmold to the MB (back wall)',
 8:'skin-to-PPG sensor path through the floor',9:'servo horn vs modules and case',10:'camera cable route vs modules, case and wire channels',
 11:'camera at -45/+45 vs modules and case',12:'dev lid open over the board and the whole bay',13:'battery switch lever reachable through the wall',
 14:'speaker faces its wall grille',15:'only the lid above the GPS patch antenna',16:'battery cell clear of case, rail and ledge',17:'lid finger over the drum journal clear of drum, boss and keys',
 18:'wire channels free of modules, case, drum sweep and camera cable',
 35:'drum sweep with the servo + horn stack 0.9 mm shorter and 0.9 mm taller vs modules and case'}
STEPS={1:'vibration motor',2:'PPG sensor',3:'front regulator board',4:'battery switch',5:'vibration driver',6:'battery cell',7:'TP4056',8:'MPU6050',9:'perfboard',10:'shelf',11:'ADS1115',
 12:'PAM8403',13:'2x6 connector',14:'speaker',15:'GPS deck',16:'GPS module + antenna',17:'servo + horn + drum',18:'key plate + switches',19:'ESP32-CAM + MB'}
SERVICE=[10,11,12,13,15,16,18,19]
SUPPORT={21:'shelf on the left-wall ledge',22:'shelf on pillar 1',23:'shelf on pillar 2',24:'shelf on pillar 3',25:'shelf on pillar 4',
 29:'GPS deck on the left-wall ledge',30:'GPS deck leg 1 on the shelf',31:'GPS deck leg 2 on the shelf',32:'GPS deck leg 3 on the shelf',
 33:'GPS module on the deck',26:'key plate on the front-wall ledge',27:'key plate on the back-right post',28:'key plate on the left post',
 34:'front regulator board on the PPG module'}
def vol(tag,args):
    f=D/f'{tag}.stl';f.unlink(missing_ok=True)
    q=subprocess.run([OPENSCAD,'-o',str(f),*args,str(scad)],capture_output=True,text=True,env=ENV,timeout=2400)
    log=q.stdout+q.stderr;assert'ERROR:'not in log,tag+': '+log[-1500:]
    empty=q.returncode==1 and'Current top level object is empty'in log
    assert empty or(q.returncode==0 and f.exists()),f'{tag}: OpenSCAD failed (rc {q.returncode}): '+log[-800:]
    if empty:return 0.0,None
    m=trimesh.load(f)
    if m.is_empty or m.bounds is None:return 0.0,None   # OpenSCAD wrote a file with no solid in it
    v=abs(float(getattr(m,'volume',0)or 0));v=0.0 if v!=v else v
    return v,[[round(float(x),2)for x in r]for r in m.bounds]
def clear(k):
    v,b=vol(f'p{k}',['-D',f'probe={k}']);return{'probe':k,'label':CLEAR[k],'volume_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
def step(i):
    v,b=vol(f'step{i}',['-D','probe=19','-D',f'step={i}']);return{'step':i,'part':STEPS[i],'blocked_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
def service(i):
    v,b=vol(f'service{i}',['-D','probe=20','-D',f'step={i}']);return{'part':STEPS[i],'blocked_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
TOL={1:'ESP32-CAM + MB',2:'battery cell',3:'TP4056',4:'ADS1115',5:'MPU6050',6:'PAM8403',7:'perfboard',8:'2x6 connector',9:'GPS module',
 10:'GPS antenna',11:'speaker (on its wall)',12:'PPG sensor',13:'vibration motor',14:'servo body',15:'key plate',16:'battery switch IC206 (lever side on its wall)',
 17:'front regulator board',18:'vibration driver',19:'key-cap flanges (under the lid)'}
GTOL=0.3
def tol(i):
    v,b=vol(f'tol{i}',['-D',f'G={GTOL}','-D','probe=50','-D',f'step={i}']);return{'part':TOL[i],'grown_mm':GTOL,'overlap_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
PRINTED={60:'printed parts vs each other as assembled, closed lid (contact only)',61:'printed parts vs each other, development lid (contact only)',
 62:'shelf grown 0.2 mm vs base (walls, posts, pillar pins)',63:'GPS deck + legs grown 0.2 mm vs base and shelf',64:'lid lip grown 0.2 mm vs base (walls, screw posts)',
 65:'key-cap shafts grown 0.2 mm vs their lid holes',66:'drum journal grown 0.2 mm vs its U-slot'}
def printed(k):
    v,b=vol(f'pp{k}',['-D',f'probe={k}']);return{'probe':k,'label':PRINTED[k],'volume_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
def support(k):
    v,_=vol(f's{k}',['-D',f'probe={k}']);return{'probe':k,'label':SUPPORT[k],'contact_mm3':round(v,3),'ok':v>0.05}
with ThreadPoolExecutor(max_workers=8)as ex:
    fc=[ex.submit(clear,k)for k in sorted(CLEAR)];fs=[ex.submit(step,i)for i in sorted(STEPS)]
    fv=[ex.submit(service,i)for i in SERVICE];fp=[ex.submit(support,k)for k in sorted(SUPPORT)];ft=[ex.submit(tol,i)for i in sorted(TOL)];fq=[ex.submit(printed,k)for k in sorted(PRINTED)]
    res=[f.result()for f in fc];steps=[f.result()for f in fs];serv=[f.result()for f in fv];sup=[f.result()for f in fp];tl=[f.result()for f in ft];pp=[f.result()for f in fq]
ef=D/'fpc.echo';ef.unlink(missing_ok=True)
fl=subprocess.run([OPENSCAD,'-o',str(ef),str(scad)],capture_output=True,text=True,env=ENV)
m=re.search(r'FPC_LEN = ([\d.]+), FPC_LOOP = ([\d.]+)',ef.read_text() if ef.exists() else '');assert m,(fl.stdout+fl.stderr)[-500:]
CABLE=64.0   # the set's '75 mm' includes the ~11 mm camera module (set photo): ~64 mm of flexible cable
fpc={'path_mm':round(float(m.group(1)),1),'rolling_slack_mm':round(float(m.group(2)),1),'cable_mm':CABLE,'note':'75 mm set length minus ~11 mm camera module (photo estimate); measure'}
fpc['spare_mm']=round(CABLE-fpc['path_mm']-fpc['rolling_slack_mm'],1);fpc['ok']=fpc['spare_mm']>=5.0
# v78: wire channels must form one network, and every wired part must touch a channel
em=re.search(r'WIRES = (.*?), WIRE_NAMES = (.*?), TERMS = (.*)$',ef.read_text(),re.M);assert em
WB=json.loads(em.group(1));WN=json.loads(em.group(2));TM=json.loads(em.group(3));assert len(WB)==len(WN)
def gap(a,b):return max(max(a[0][i]-b[1][i],b[0][i]-a[1][i],0)for i in range(3))
TOUCH=0.15;REACH=0.6
LOCAL={'WSP','WSP2'}   # speaker <-> PAM8403 only: a local link, checked on its own below
main=[n for n in WN if n not in LOCAL];box=dict(zip(WN,WB))
seen={main[0]};todo=[main[0]]
while todo:
    c=todo.pop()
    for n in main:
        if n not in seen and gap(box[c],box[n])<=TOUCH:seen.add(n);todo.append(n)
terms=[]
for name,lo,hi in TM:
    g,ch=min((gap([lo,hi],box[n]),n)for n in WN);terms.append({'part':name,'channel':ch,'gap_mm':round(g,2),'ok':g<=REACH})
loc=lambda part:min(gap([t[1],t[2]],box[n])for t in TM if t[0]==part for n in LOCAL)
spk_ok=gap(box['WSP'],box['WSP2'])<=TOUCH and loc('speaker')<=REACH and loc('PAM8403')<=REACH
wires_net={'main_network_connected':len(seen)==len(main),'not_connected':sorted(set(main)-seen),'speaker_to_amp_link':spk_ok,
 'touch_mm':TOUCH,'reach_mm':REACH,'parts':terms}
wires_net['ok']=wires_net['main_network_connected']and spk_ok and all(t['ok']for t in terms)
src=scad.read_text();num=lambda n:float(re.search(r'\b'+n+r'=([\d.]+);',src).group(1))
geo={'outer_mm':[num('L'),num('W'),num('H')],'wall_mm':num('WALL'),'floor_mm':num('FLOOR'),'lid_mm':num('LID'),'shelf_mm':num('SH_T'),
 'min_printable_wall_ok':min(num('WALL'),num('FLOOR'),num('LID'),num('SH_T'))>=1.2}
ok=all(r['ok']for r in res+steps+serv+sup+tl+pp)and geo['min_printable_wall_ok']and fpc['ok']and wires_net['ok']
out={'status':'V80_POC_PRE_PRINT_CHECK','all_ok':ok,'camera_cable':fpc,'wire_network':wires_net,'geometry':geo,'probes':res,'assembly_order':steps,'service_removal':serv,'supports':sup,'print_tolerance':tl,'printed_vs_printed':pp,
 'module_sizes':'ESTIMATES (poc80.scad header); measure and rerun','local_walls':'front wall 1.2 mm behind the PPG sensor','physical_test':False}
(M/'check.json').write_text(json.dumps(out,indent=1)+'\n')
print(json.dumps({'all_ok':ok,'camera_cable':fpc,'geometry':geo},indent=1))
print('wires  ','OK ' if wires_net['ok'] else 'BAD','main network connected',wires_net['main_network_connected'],wires_net['not_connected'],'speaker link',spk_ok)
for t in terms:print('reach  ','OK ' if t['ok'] else 'BAD',t['gap_mm'],t['channel'],t['part'])
for r in res:print('clear  ',r['probe'],'OK ' if r['ok'] else 'BAD',r['volume_mm3'],r['bounds'] or '',r['label'])
for r in steps:print('step   ',r['step'],'OK ' if r['ok'] else 'BAD',r['blocked_mm3'],r['bounds'] or '',r['part'])
for r in serv:print('service','OK ' if r['ok'] else 'BAD',r['blocked_mm3'],r['bounds'] or '',r['part'])
for r in pp:print('printed',r['probe'],'OK ' if r['ok'] else 'BAD',r['volume_mm3'],r['bounds'] or '',r['label'])
for r in sup:print('support',r['probe'],'OK ' if r['ok'] else 'BAD',r['contact_mm3'],r['label'])
for r in tl:print('tol    ','OK ' if r['ok'] else 'BAD',r['overlap_mm3'],r['bounds'] or '',r['part'],'grown',r['grown_mm'],'mm')
