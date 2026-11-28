#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Extend the complete native252 model with every servo-support part; preserve constraints."""
from pathlib import Path
import copy,hashlib,json
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-full310';O.mkdir(exist_ok=True)
basefile=B/'stm32u575-usb-vbus/full252-problem.json';base=json.loads(basefile.read_text());m=copy.deepcopy(base)
specfile=B/'servo-camera-circuit/circuit-spec.json';spec=json.loads(specfile.read_text());pcb=B/'servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pcb'
board=p.LoadBoard(str(pcb));fps={f.GetReference():f for f in board.GetFootprints()};assert len(fps)==310
temps=[]
for item in spec['new_parts']:
 ref=item['ref'];options=[];points={pad.GetNumber():[]for pad in fps[ref].Pads()if pad.GetNumber()}
 # Use historical face freedom in this 2D model. Heights/lead paths are separately
 # screened; a 2D result is never accepted as an assembled device.
 for side in ['F','B']:
  for rot in range(4):
   temp=p.BOARD();f=fps[ref].Duplicate();temp.Add(f);f.SetPosition(p.VECTOR2I(0,0));f.SetOrientationDegrees(0)
   if f.GetLayer()==p.B_Cu:f.Flip(p.VECTOR2I(0,0),False)
   if side=='B':f.Flip(p.VECTOR2I(0,0),False)
   f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(rot*90,p.DEGREES_T));temps.append(temp)
   boxes=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==(p.F_CrtYd if side=='F'else p.B_CrtYd)];assert boxes,ref
   l=min(q.GetLeft()for q in boxes)//1000-2;t=min(q.GetTop()for q in boxes)//1000-2;r=-(-max(q.GetRight()for q in boxes)//1000)+2;b=-(-max(q.GetBottom()for q in boxes)//1000)+2
   copper=[]
   for j,pad in enumerate(f.Pads()):
    if not pad.GetNumber():continue
    box=pad.GetBoundingBox();copper.append(dict(ref=ref,pad_item=j,number=pad.GetNumber(),net=pad.GetNetname(),rect=[box.GetLeft()//1000-l,box.GetTop()//1000-t,-(-box.GetRight()//1000)-l,-(-box.GetBottom()//1000)-t]))
    points[pad.GetNumber()].append(dict(offset_um=[round(pad.GetPosition().x/1000)-l,round(pad.GetPosition().y/1000)-t],side=int(side=='B')))
   options.append(dict(side=side,rotation=rot,w=r-l,h=b-t,members=[dict(ref=ref,side=side,rect=[0,0,r-l,b-t],center_um=[-l,-t],absolute_angle=f.GetOrientationDegrees(),rotate_relative=False,kind='Native310 courtyard/stroke+2um;part/assembly qualification pending')],shadows=[],edge_copper_rects=copper))
  
 m['entries'].append(dict(ref=ref,mandatory=True,region=None,options=options,height_max_mm=item['height_max_mm'],height_qualified=False))
 for pin,values in points.items():m['functional_points'][ref+':'+pin]=dict(ref=ref,pin=pin,net=item['pins'][pin],entry=ref,options=values)
for entry in m['entries'][:len(base['entries'])]:
 for opt in entry['options']:
  for rect in opt['edge_copper_rects']:
   ref,pin=rect['ref'],rect['number']
   if ref=='U201'and pin in spec['MCU_allocation']:rect['net']=spec['MCU_allocation'][pin]['net']
for ball,item in spec['MCU_allocation'].items():
 e=next(e for e in m['entries']if e['ref']=='U201');values=[]
 for opt in e['options']:
  pad=next(v for v in opt['edge_copper_rects']if v['ref']=='U201'and v['number']==ball);l,t,r,b=pad['rect'];values.append(dict(offset_um=[round((l+r)/2),round((t+b)/2)],side=int(opt['side']=='B')))
 m['functional_points']['U201:'+ball]=dict(ref='U201',pin=ball,net=item['net'],entry='U201',options=values)
def pair(a,b,limit,same=True):
 pa=m['functional_points'][a];pb=m['functional_points'][b];assert pa['net']==pb['net'],(a,b)
 m['functional_pairs'].append(dict(**{'from':a,'to':b},net=pa['net'],max_L1_um=limit,same_face=same,numeric_limit_is_project_assumption=True,scope='Necessary projected pad-center bound, not routed length/return path/qualification'))
for ref,pin,cap in [('U1401','10','C1401'),('U1401','10','C1404'),('U1401','6','C1402'),('U1401','6','C1403'),('U1403','1','C1409'),('U1404','5','C1410'),('U1405','5','C1411'),('U1406','8','C1412'),('U1407','5','C1413'),('U1408','1','C1414'),('U1409','4','C1415'),('U1410','16','C1419')]:pair(ref+':'+pin,cap+':1',2000)
for a,b,lim in [('U1401:9','L1401:1',2000),('U1401:7','L1401:2',2000),('U1401:4','R1402:2',2000),('U1401:4','R1403:1',2000),('R1401:2','R1402:1',2000),('R1403:2','U1401:3',2000),('U1402:4','C1405:1',1500),('U1402:5','R1405:2',2000),('U1402:6','C1407:1',2000),('U1402:6','R1405:1',2500),('R1406:1','U1408:8',2000),('R1406:2','U1408:7',2000),('R1406:2','U1402:1',2500),('U1403:2','C1408:1',1500),('U1408:3','R1416:1',1500),('U1406:6','U1405:4',4000),('U1405:1','U1404:4',4000),('U1406:5','U1402:3',5000),('U1406:3','U1407:1',4000),('U1407:4','R1413:1',2500),('R1413:2','R1414:1',2500)]:pair(a,b,lim)
m['fixed'].append(dict(ref='SERVO_BAY_F',rect=[2300,1900,24500,17900],side='F',fixed=True,kind='Current inside-servo mechanical reservation;incompatible with battery volume,not assembled proof'))
m['scope']='All310 physical PCB parts mandatory:255 entries/308movable physicalmembers+2fixedphysicalmembers. Every parent reservation/71pair/7gap/3hard rule retained;58native support entries and33local circuit proximity rules added. 2D model only; current battery/servo3D conflict and heights unresolved.'
m['native_candidate_folder']='hardware/v10/research/servo-camera-circuit/full-candidate';m['new_physical_ref_count']=310;m['full_fit_proven']=False;m['servo_assembly_revision']=dict(added_parts=58,base_entries=197,new_entries=255,height_qualified=False,unknown_lead_height_refs=['J1401','J1402'],existing_height_options_retained_for_2D_only=True,lowered_PCB_z_proposal_mm=[2.15,2.75],lowered_back_height_allowance_mm=1,old_parent_back_height_allowance_mm=1.4,old_nrf_F_only_rule_retained=True,physical_test=False)
assert len(m['entries'])==255 and sum(len(e['options'][0]['members'])for e in m['entries'])+2==310
for k in ['exclusions','functional_gaps','hard_nonoverlap_pairs']:assert m[k]==base[k],k
assert m['fixed'][:-1]==base['fixed'] and m['functional_pairs'][:len(base['functional_pairs'])]==base['functional_pairs']
files=[Path(__file__),basefile,specfile,pcb];m['source_sha256'].update({str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files})
(O/'full310-problem.json').write_text(json.dumps(m,indent=2)+'\n');print('All310 modeled:255entries,308movable+2fixed physicalparts,',len(m['functional_pairs']),'proximity pairs;full3D/fit not proved.',flush=True)
