import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v85 (7 Dec 2026): the MICROPHONE VARIANT of the v82 PoC case (firmware REHBER_POC_VOICE=1), every v82 check kept:
- GPS module + patch antenna and the BC337 vibration driver out; DRV2605L flat on the GPS deck (probe 33: on the deck),
  the 470 uF cap on a 0.3 mm spacer on it (probes 43, 79; share of its footprint over the board >= 75 %).
- PDM mic in a rail pocket under both lids, foam gasket, d 1.5 mm acoustic hole: probe 15 is now the acoustic path (the
  hole over the mic within 0.5 mm, nothing else under it), 80 (lid with the mic lowered onto the case), 81 (mic vs the
  drum sweep, moving camera cable, cap, adasup, open 4524), 82 (mic slides out of its pocket), 83 (sound path vs the lid's
  first layer), 84/85 (mic on its rail lips); probe 12 is the development window minus the mic tongue.
- New wire channels WDRV, WDRV2, WMIC1, WMIC2 in the wire network (probe 18 and the connectivity check).
- Assembly 23 -> 22 steps (no vibration driver; DRV2605L, cap + spacer); tolerance / shrink scans: 9 = DRV2605L, 10 = mic.
v82 rev8: fixes for the 25 Nov 2026 review findings:
- Battery retainer (batret) hard-stopping cell lift (probes 47, 48, 49, 51, 77, 78) and split WU_L/WU_D/WU_T channels.
- Camera FFC redrawn for 70 mm A-type Connfly DS1057-03-5J24W4L8701A (8 mm stiffeners kept flat, loop over 4524, exact socket Z=25.50).
- Contradiction-free assembly order (N_STEPS=23: cell + batret + wired MB first, pre-soldered front strip next).
- Optional FASTEN="insert" verified with 8.5 mm stepped M2 clearance bore (probe 52).
v82 rev7: the ESP32-CAM camera socket opens to the FRONT...
straight into the socket (path, excess vs the two lanes, room to the mouth, lid room); the drum brim is in its STL.
v82 rev6: no 2x5 harness connector (MB wired in after the cell, ESP32-CAM plugs on last), flared shelf pillars and
pillar 5 (supports now need >= 0.25 mm3 of contact: a 0.05 mm ring passed before), outside size with lugs and hood.
v82 PoC case (v81 + drum cable slot clear of the far end wall; geometry checks unchanged). v81: (v80 + what printing does: printed-part clearances 0.3 mm, first-layer spread, 0.5 % shrink, hood glued 0.5 mm off; probes 62..74,
and a MARGIN table: the largest sideways error each fit still takes).
v80: printed part against printed part (probes 60..66).
v79: servo cable at the shaft end, servo stack height, room for the small circuits, key-cap flanges, switch lever slot.
fit and access probes (as v73), the v74 assembly checks, (v78) wire-channel CONNECTIVITY and (v79) the drum with a shorter / taller servo stack:
wire channels free, every part drops straight in on top of the parts before it (assembly order), the
service parts lift out past everything else, and the shelf and key board really sit on their supports.
OpenSCAD -> STL volume. Writes mechanical/v85-poc-ses/check.json. OPENSCAD env var overrides the binary."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,math,os,re,subprocess,sys
import trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v85-poc-ses';scad=M/'poc85.scad';D=M/'checks';D.mkdir(exist_ok=True)
OPENSCAD=os.environ.get('OPENSCAD','/tmp/rehber-build-tools/kicad/usr/bin/openscad')
_K=Path(OPENSCAD).parents[1]
ENV={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':f"{_K}/lib:{_K}/lib/x86_64-linux-gnu:"+os.environ.get('LD_LIBRARY_PATH','')}
CLEAR={1:'modules vs each other',2:'modules vs case, shelf, deck, adasup and both lids',3:'drum -45..+45 with moving camera cable vs modules, case and horn',4:'camera inside the drum',
 5:'camera view (+/-20 deg at -45/0/+45) vs case',6:'key caps pass through the lid',7:'Micro-USB plug + overmold to the MB (back wall)',
 8:'skin-to-PPG sensor path through the floor',9:'servo horn vs modules and case',10:'camera cable route vs modules, case and wire channels',
 11:'camera at -45/+45 vs modules and case',12:'dev lid open over the board and the bay (window minus the mic tongue)',13:'battery switch lever reachable through the wall',
 14:'speaker faces its wall grille',15:'acoustic path: 0.4 mm sound path 0.5 mm off the mic port through gasket and both lids; only air between mic and hole; hole and gasket inside the mic board outline',16:'battery cell clear of case, rail and ledge',17:'lid finger over the drum journal clear of drum, boss and keys',
 18:'wire channels free of modules, case, drum sweep and camera cable',
 35:'drum sweep with the servo + horn stack 0.9 mm shorter and 0.9 mm taller vs modules and case',
 36:'camera FPC wide end (+/-0.35 mm lateral shift) inside drum slot',
 37:'moving camera cable (-45..+45) vs rotating drum, case, modules and wires',
 39:'drum sweep + horn with vertical shaft/gluing offset +/-0.65 mm vs modules, boss, lid finger and case',
 40:'all four M2 screw-post pilot holes unobstructed in base (full diameter & depth)',
 41:'Adafruit 4524 FFC coupler with unlocked ears (18.3 x 13.0 x 2.0 mm) vs DRV2605L, cap, mic, drum, case and wires',
 80:'lid goes on last: mic pocket, mic and gasket lowered from above vs every assembled part and wire channel',
 81:'mic, gasket and pocket vs drum sweep (+/-0.9 mm stack, +/-0.65 mm vertical), moving camera cable, horn, 470uF cap + spacer, adasup, open 4524, DRV2605L',
 82:'service: mic board slides out of its pocket (lid off) past lips, both lids and their lips',
 51:'battery cell at max hard-stop lift (+0.7 mm) clear of MB solder joints and all wire channels',
 53:'battery retainer through full vertical play vs MB solder joints and wire channels'}
STEPS={1:'battery cell',2:'battery retainer (batret)',3:'ESP32-CAM-MB with its soldered board wires (no ESP32-CAM yet)',
 4:'vibration motor',5:'PPG sensor',6:'front regulator board',7:'5V servo boost (Robotistan mini, pins desoldered) on the front board',
 8:'battery switch (with lever: drop left, slide into wall slot)',
 9:'TP4056',10:'MPU6050',11:'perfboard',12:'shelf',13:'ADS1115',14:'PAM8403',15:'speaker',16:'GPS deck',17:'DRV2605L (on the deck)',
 18:'5V boost 470uF cap + 0.3 mm spacer (on the DRV2605L)',19:'Adafruit 4524 carrier pedestal (adasup)',20:'servo + horn + drum',21:'key plate + switches',22:'ESP32-CAM (plugs onto the MB)'}
SERVICE=[12,13,14,16,17,18,19,21,22]
SUPPORT={21:'shelf on the left-wall ledge',22:'shelf on pillar 1 (flared top)',23:'shelf on pillar 2 (flared top)',46:'shelf on pillar 5 (under GPS-deck leg 1)',24:'shelf on pillar 3',25:'shelf on pillar 4',
 29:'GPS deck on the left-wall ledge',30:'GPS deck leg 1 on the shelf',31:'GPS deck leg 2 on the shelf',32:'GPS deck leg 3 on the shelf',
 33:'DRV2605L on the deck',26:'key plate on the front-wall ledge',27:'key plate on the back-right post',28:'key plate on the left post',
 34:'front regulator board on the PPG module',38:'5V servo boost on the front regulator board',
 42:'Adafruit 4524 carrier pedestal (adasup) on GPS deck',43:'5V boost 470uF cap on its 0.3 mm spacer',79:'cap spacer on the DRV2605L',
 84:'PDM mic board on its rail lips (closed lid)',85:'PDM mic board on its rail lips (development lid tongue)',
 44:'Adafruit 4524 left overhang on carrier pedestal (adasup)',45:'Adafruit 4524 right half on ESP32-CAM',
 47:'battery cell (+0.5 mm lift) stopped by printed battery retainer (batret)',
 48:'battery retainer (+0.6 mm lift) trapped by front rail slot ceiling',
 49:'battery retainer (+0.6 mm lift) trapped by rear ledge pocket ceiling'}
def vol(tag,args):
    f=D/f'{tag}.stl';f.unlink(missing_ok=True)
    q=subprocess.run([OPENSCAD,'-o',str(f),*args,str(scad)],capture_output=True,text=True,env=ENV,timeout=2400)
    log=q.stdout+q.stderr;assert'ERROR:'not in log,tag+': '+log[-1500:]
    empty=q.returncode==1 and'Current top level object is empty'in log
    assert empty or(q.returncode==0 and f.exists()),f'{tag}: OpenSCAD failed (rc {q.returncode}): '+log[-800:]
    if empty:return 0.0,None
    m=trimesh.load(f)
    if m.is_empty or m.bounds is None:return 0.0,None   # OpenSCAD wrote a file with no solid in it
    v=abs(float(m.volume))
    if not math.isfinite(v):
        raise ValueError(f'{tag}: non-finite OpenSCAD probe volume')
    return v,[[round(float(x),2)for x in r]for r in m.bounds]
def clear(k):
    v,b=vol(f'p{k}',['-D',f'probe={k}']);return{'probe':k,'label':CLEAR[k],'volume_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
def step(i):
    v,b=vol(f'step{i}',['-D','probe=19','-D',f'step={i}']);return{'step':i,'part':STEPS[i],'blocked_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
def service(i):
    v,b=vol(f'service{i}',['-D','probe=20','-D',f'step={i}']);return{'part':STEPS[i],'blocked_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
TOL={1:'ESP32-CAM + MB',2:'battery cell',3:'TP4056',4:'ADS1115',5:'MPU6050',6:'PAM8403',7:'perfboard',9:'DRV2605L (on the deck)',
 10:'PDM mic (in its lid pocket, both lids)',11:'speaker (on its wall)',12:'PPG sensor',13:'vibration motor',14:'servo body',15:'key plate',16:'battery switch IC206 (lever side on its wall)',
 17:'front regulator board',19:'key-cap flanges (under the lid)',20:'5V servo boost (Robotistan mini, pins desoldered)',21:'5V boost 470uF cap (on the DRV2605L)'}
GTOL=0.3
def tol(i):
    v,b=vol(f'tol{i}',['-D',f'G={GTOL}','-D','probe=50','-D',f'step={i}']);return{'part':TOL[i],'grown_mm':GTOL,'overlap_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
PRINTED={60:'printed parts vs each other as assembled, closed lid (contact only)',61:'printed parts vs each other, development lid (contact only)',
 62:'shelf grown 0.3 mm vs base (walls, posts, pillar pins)',63:'GPS deck + legs grown 0.3 mm vs base and shelf',64:'lid lip grown 0.3 mm vs base (walls, screw posts)',
 65:'key-cap shafts grown 0.3 mm vs their lid holes',66:'drum journal grown 0.3 mm vs its U-slot',
 67:'servo hood glued 0.5 mm off (4 directions) vs servo, horn, drum sweep, wire channels, modules',
 69:'lid first layer (its top): key caps and M2 screws grown 0.35 mm',70:'shelf first layer grown 0.35 mm vs base',71:'GPS deck first layer grown 0.35 mm vs base and shelf',
 72:'key plate first layer grown 0.35 mm vs base',73:'key-cap flange first layer grown 0.35 mm vs base and lid',74:'drum first layer (servo end) grown 0.35 mm over its sweep vs modules and case',
 75:'Adafruit 4524 pedestal (adasup) grown 0.3 mm vs case, deck, lid, DRV2605L, cap, mic and board',
 76:'Adafruit 4524 pedestal (adasup) first layer (top) grown 0.35 mm vs case, deck, lid, mic, cap and board',
 77:'battery retainer (batret) grown 0.3 mm vs base (rail slot and ledge pocket)',
 78:'battery retainer (batret) first layer grown 0.35 mm vs base',
 83:'acoustic hole: lid first layer (its top) grown 0.35 mm vs a 0.4 mm sound path 0.5 mm off the mic port (both lids)'}
def insert_check():
    v,b=vol('p52_insert',['-D','FASTEN="insert"','-D','probe=52'])
    return{'probe':52,'label':'optional FASTEN="insert": M2x8 screw (with lid/countersink) + insert pocket + 8.5 mm clearance bore unobstructed in all 4 posts','volume_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
def printed(k):
    v,b=vol(f'pp{k}',['-D',f'probe={k}']);return{'probe':k,'label':PRINTED[k],'volume_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
SHRINK_G=0.15
def shrink(i):   # v81: printed case 0.5 % small; each module moved with what it sits on, grown 0.15 mm (half the module tolerance)
    v,b=vol(f'shr{i}',['-D',f'G={SHRINK_G}','-D','probe=68','-D',f'step={i}']);return{'part':TOL[i],'grown_mm':SHRINK_G,'overlap_mm3':round(v,4),'bounds':b,'ok':v<1e-3}
SUP_MIN=0.25   # rev6: >= ~0.8 mm2 of bearing (part lowered 0.3 mm); 0.05 passed a 0.05 mm ring
def support(k):
    v,_=vol(f's{k}',['-D',f'probe={k}']);return{'probe':k,'label':SUPPORT[k],'contact_mm3':round(v,3),'ok':v>=SUP_MIN}
# v81: margin of every fit: the largest sideways growth (mm) that still leaves it clear
MSTEPS=[0.35,0.4,0.5,0.6]
def margin_run(kind,i,g):
    a=['-D',f'G={g}','-D','probe=50','-D',f'step={i}']if kind=='tol'else['-D',f'GP={g}','-D',f'probe={i}']
    v,_=vol(f'm_{kind}{i}_{g}',a);return v<1e-3
with ThreadPoolExecutor(max_workers=8)as ex:
    fc=[ex.submit(clear,k)for k in sorted(CLEAR)];fi=ex.submit(insert_check);fs=[ex.submit(step,i)for i in sorted(STEPS)]
    fv=[ex.submit(service,i)for i in SERVICE];fp=[ex.submit(support,k)for k in sorted(SUPPORT)];ft=[ex.submit(tol,i)for i in sorted(TOL)];fq=[ex.submit(printed,k)for k in sorted(PRINTED)];fh=[ex.submit(shrink,i)for i in sorted(TOL)]
    fm={(kd,i,g):ex.submit(margin_run,kd,i,g)for kd,ii in(('tol',sorted(TOL)),('pp',[62,63,64,65,66,75,77]))for i in ii for g in MSTEPS}
    res=[f.result()for f in fc]+[fi.result()];steps=[f.result()for f in fs];serv=[f.result()for f in fv];sup=[f.result()for f in fp];tl=[f.result()for f in ft];pp=[f.result()for f in fq];shr=[f.result()for f in fh]
margins=[]
for kd,ii,base_ in(('tol',sorted(TOL),GTOL),('pp',[62,63,64,65,66,75,77],0.3)):
    for i in ii:
        mg=base_
        for g in MSTEPS:
            if fm[(kd,i,g)].result():mg=g
            else:break
        margins.append({'fit':TOL[i]if kd=='tol'else PRINTED[i].split(' grown')[0],'kind':'module in printed part'if kd=='tol'else'printed in printed','margin_mm':mg,'more_than':mg>=MSTEPS[-1]})
ef=D/'fpc.echo';ef.unlink(missing_ok=True)
fl=subprocess.run([OPENSCAD,'-o',str(ef),str(scad)],capture_output=True,text=True,env=ENV)
echo_txt=ef.read_text() if ef.exists() else ''
m=re.search(r'FPC_SHORT_MAX = ([\d.]+), FPC_SHORT_BEND = ([\d.]+), FPC_EXT_PATH = ([\d.]+), EXT_CABLE = ([\d.]+), FPC_LOOP_TAKES = ([\d.]+), FPC_LID_CLR = ([\d.]+), FPC_STIFF_4524_CLR = ([\d.]+), FPC_STIFF_SOCK_CLR = ([\d.]+), FPC_SOCK_Z_ERR = ([\d.-]+)',echo_txt);assert m,(fl.stdout+fl.stderr)[-500:]
short_max,short_bend,ext_path,ext_cable,fpc_loop_takes,fpc_lid_clr,stiff_4524_clr,stiff_sock_clr,sock_z_err=(float(x)for x in m.groups())
SHORT_TAIL_EST=21.0   # standard short TY-OV2640 ribbon (~21 mm est length, 12.5 mm width)
short_req=round(short_max+short_bend,1);short_spare=round(SHORT_TAIL_EST-short_req,1);short_ok=short_spare>=3.0
def ext_case(cable):   # rev8: cable must reach ZIF with >= 3 mm spare, and excess fits in sliding the over-4524 U-loop
    spare=cable-ext_path
    return {'cable_mm':cable,'spare_mm':round(spare,1),'loop_takes_mm':round(fpc_loop_takes,1),'ok':3.0<=spare<=fpc_loop_takes}
ext=[ext_case(ext_cable),ext_case(100.0),ext_case(40.0)]   # 70 mm (chosen), 100 mm (fits), 40 mm (rejected: stiffeners collide / too short)
length_limits=[ext_case(ext_cable-3),ext_case(ext_cable+3)]  # Connfly drawing: +/-3 mm for 15..100 mm
ext_ok=all(case['ok'] for case in length_limits) and ext[0]['ok']and (not ext[2]['ok'])and fpc_lid_clr>=1.0 and stiff_4524_clr>=0.5 and stiff_sock_clr>=3.0 and abs(sock_z_err)<1e-3
fpc={'short_ov2640_tail':{'taut_max_mm':round(short_max,1),'bend_allowance_mm':round(short_bend,1),'required_mm':short_req,'estimated_tail_mm':SHORT_TAIL_EST,'spare_mm':short_spare,'ok':short_ok,
  'note':'Standard short TY-OV2640 ribbon (~21 mm est, 12.5 mm width); measure on arrival'},
 'ext_ffc':{'path_mm':round(ext_path,1),'cases':ext,'purchased_cable_limits':length_limits,'loop_takes_mm':round(fpc_loop_takes,1),'lid_clearance_mm':round(fpc_lid_clr,2),'stiff_4524_clearance_mm':round(stiff_4524_clr,2),'stiff_sock_clearance_mm':round(stiff_sock_clr,2),'socket_z_err_mm':round(sock_z_err,3),'ok':ext_ok,
  'note':'24-pin 0.5 mm A-type Connfly DS1057-03-5J24W4L8701A (70 mm, 8 mm stiffeners, 4 mm strips): flat out of 4524 (+Y), 180 deg loop over 4524, two 45 deg folds (+13.25 mm right, 4 flips = even -> pin 1 stays pin 1), flexible ramp down to exact SOCK[2]=25.50 mm, flat 8 mm stiffener into front-facing ESP32-CAM socket'},
 'ok':short_ok and ext_ok}
# v78: wire channels must form one network, and every wired part must touch a channel
em=re.search(r'WIRES = (.*?), WIRE_NAMES = (.*?), TERMS = (.*)$',echo_txt,re.M);assert em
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
    pool=LOCAL if name=='speaker' else main
    g,ch=min((gap([lo,hi],box[n]),n)for n in pool);terms.append({'part':name,'channel':ch,'gap_mm':round(g,2),'ok':g<=REACH})
loc=lambda part:min(gap([t[1],t[2]],box[n])for t in TM if t[0]==part for n in LOCAL)
spk_ok=gap(box['WSP'],box['WSP2'])<=TOUCH and loc('speaker')<=REACH and loc('PAM8403')<=REACH
wires_net={'main_network_connected':len(seen)==len(main),'not_connected':sorted(set(main)-seen),'speaker_to_amp_link':spk_ok,
 'touch_mm':TOUCH,'reach_mm':REACH,'parts':terms}
wires_net['ok']=wires_net['main_network_connected']and spk_ok and all(t['ok']for t in terms)
src=scad.read_text();num=lambda n:float(re.search(r'\b'+n+r'=([\d.]+);',src).group(1))
om=re.search(r'OUTER = \[([\d.]+), ([\d.]+), ([\d.]+)\]',echo_txt);assert om
geo={'body_mm':[num('L'),num('W'),num('H')],'overall_mm':[float(x)for x in om.groups()],'wall_mm':num('WALL'),'floor_mm':num('FLOOR'),'lid_mm':num('LID'),'shelf_mm':num('SH_T'),
 'min_printable_wall_ok':min(num('WALL'),num('FLOOR'),num('LID'),num('SH_T'))>=1.2}
# v85: the microphone variant's numbers (echoed by poc85.scad) and their limits
vm=re.search(r'MIC = \[(.*?)\]',echo_txt);assert vm
(mic_top_lid,mic_align,mic_hole_d,mic_hole_wall,mic_holder_z,cap_on_drv,cap_on_drv_env,cap_axis_on_drv,cap_spacer,cap_lid)=(float(x)for x in vm.group(1).split(','))
dwm=re.search(r'DEVWIN = (.*)$',echo_txt,re.M);assert dwm
dev,tg=json.loads(dwm.group(1))   # v82 window, mic tongue
win_v82=(dev[2]-dev[0])*(dev[3]-dev[1])
win_cut=max(0,min(dev[2],tg[1][0])-max(dev[0],tg[0][0]))*max(0,min(dev[3],tg[1][1])-max(dev[1],tg[0][1]))
wmic=[box[n]for n in('WMIC1','WMIC2')];vol_ch=sum((b[1][0]-b[0][0])*(b[1][1]-b[0][1])*(b[1][2]-b[0][2])for b in wmic)
SLACK_MM=60.0;WIRE_OD=0.55;N_MIC_WIRES=5   # service loop per wire so the lid can be lifted off and set beside the case; AWG30 Kynar
fill=N_MIC_WIRES*SLACK_MM*math.pi*(WIRE_OD/2)**2/vol_ch
voice={'mic_top_to_lid_mm':round(mic_top_lid,2),'mic_align_worst_mm':round(mic_align,2),'mic_align_limit_mm':0.5,'acoustic_hole_d_mm':mic_hole_d,
 'acoustic_hole_min_wall_mm':round(mic_hole_wall,2),'mic_pocket_bottom_z_mm':round(mic_holder_z,2),
 'cap_footprint_on_drv2605l_board':round(cap_on_drv,3),'cap_footprint_on_drv2605l_envelope':round(cap_on_drv_env,3),'cap_bottom_line_on_board':round(cap_axis_on_drv,3),
 'cap_spacer_mm':round(cap_spacer,2),'cap_to_lid_mm':round(cap_lid,2),
 'dev_window_mm2_v82':round(win_v82),'dev_window_mm2_v85_approx':round(win_v82-win_cut),'dev_window_loss_pct':round(100*win_cut/win_v82,1),
 'mic_wire_slack':{'wires':N_MIC_WIRES,'loop_mm_each':SLACK_MM,'wire_od_mm':WIRE_OD,'channels':['WMIC1','WMIC2'],'channel_volume_mm3':round(vol_ch),'fill_pct':round(100*fill,1)}}
voice['ok']=(mic_align<=0.5+1e-9 and 1.0<=mic_hole_d<=1.5 and mic_hole_wall>=1.2 and cap_on_drv>=0.75 and cap_spacer>=0 and abs(mic_top_lid-1.2)<0.05 and fill<0.5)
ok=all(r['ok']for r in res+steps+serv+sup+tl+pp+shr)and geo['min_printable_wall_ok']and fpc['ok']and wires_net['ok']and voice['ok']
out={'status':'V85_POC_VOICE_CHECK','all_ok':ok,'voice':voice,'camera_cable':fpc,'wire_network':wires_net,'geometry':geo,'probes':res,'assembly_order':steps,'service_removal':serv,'supports':sup,'print_tolerance':tl,'printed_vs_printed':pp,'fit_margins':margins,'shrink_0p5pct':shr,
 'module_sizes':'ESTIMATES (poc85.scad header); measure and rerun','caliper_gates':['DRV2605L breakout (Adafruit 2305) <= 25.8 x 17.8 x 4.6 mm incl. joints (published); I2C header and ERM pad edges','PDM mic breakout (Adafruit 3492) 14.0 x 12.8 x 2.8 mm (published): mic part position, port side (top port assumed, at the board centre) and the pad edge (back 14.0 mm edge assumed)','5V servo boost PCB (pins desoldered) <= 10.5 x 11.8 x 6.2 mm (shop photo scaled by its 2.54 mm pins: ~10.2 mm on the pin edge; its 20 mm label is wrong)','ESP32-CAM camera socket mouth faces the FRONT (microSD end), ~23.5 mm from the front edge (RNT drawing, shop photos)','MB Micro-USB socket centre within +/-0.40 mm of the board centre line (shop photo: ~0.2 mm off)','MB stack (board + female headers) ~10.1 mm, whole stack ~16 mm'],'local_walls':'front wall 1.2 mm behind the PPG sensor','physical_test':False}
(M/'check.json').write_text(json.dumps(out,indent=1)+'\n')
print(json.dumps({'all_ok':ok,'voice':voice,'camera_cable':fpc,'geometry':geo},indent=1))
print('wires  ','OK ' if wires_net['ok'] else 'BAD','main network connected',wires_net['main_network_connected'],wires_net['not_connected'],'speaker link',spk_ok)
for t in terms:print('reach  ','OK ' if t['ok'] else 'BAD',t['gap_mm'],t['channel'],t['part'])
for r in res:print('clear  ',r['probe'],'OK ' if r['ok'] else 'BAD',r['volume_mm3'],r['bounds'] or '',r['label'])
for r in steps:print('step   ',r['step'],'OK ' if r['ok'] else 'BAD',r['blocked_mm3'],r['bounds'] or '',r['part'])
for r in serv:print('service','OK ' if r['ok'] else 'BAD',r['blocked_mm3'],r['bounds'] or '',r['part'])
for r in pp:print('printed',r['probe'],'OK ' if r['ok'] else 'BAD',r['volume_mm3'],r['bounds'] or '',r['label'])
for r in shr:print('shrink ','OK ' if r['ok'] else 'BAD',r['overlap_mm3'],r['bounds'] or '',r['part'])
for r in sorted(margins,key=lambda x:x['margin_mm']):print('margin ',r['margin_mm'],'+'if r['more_than']else' ',r['kind'],'|',r['fit'])
for r in sup:print('support',r['probe'],'OK ' if r['ok'] else 'BAD',r['contact_mm3'],r['label'])
for r in tl:print('tol    ','OK ' if r['ok'] else 'BAD',r['overlap_mm3'],r['bounds'] or '',r['part'],'grown',r['grown_mm'],'mm')
sys.exit(0 if ok else 1)
