#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Retain entire full248 problem, add all four obligatory detector parts."""
from pathlib import Path
import copy,json,hashlib
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-usb-vbus';F=O/'full-candidate';mf=B/'stm32u575-placement/full248-problem.json';base=json.loads(mf.read_text());m=copy.deepcopy(base)
b=p.LoadBoard(str(F/'rehber-v11-u575-usb-vbus.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};temps=[]
for ref in ['Q1201','R1201','R1202','R1203']:
 options=[];points={a.GetNumber():[] for a in fps[ref].Pads()}
 for side in ['F','B']:
  for rot in range(4):
   temp=p.BOARD();f=fps[ref].Duplicate();temp.Add(f);f.SetPosition(p.VECTOR2I(0,0));f.SetOrientationDegrees(0)
   if f.GetLayer()==p.B_Cu:f.Flip(p.VECTOR2I(0,0),False)
   if side=='B':f.Flip(p.VECTOR2I(0,0),False)
   f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(rot*90,p.DEGREES_T));temps.append(temp)
   boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==(p.F_CrtYd if side=='F' else p.B_CrtYd)];assert boxes
   l=min(q.GetLeft() for q in boxes)//1000-2;t=min(q.GetTop() for q in boxes)//1000-2;r=-(-max(q.GetRight() for q in boxes)//1000)+2;h=-(-max(q.GetBottom() for q in boxes)//1000)+2
   copper=[]
   for j,a in enumerate(f.Pads()):
    q=a.GetBoundingBox();copper.append(dict(ref=ref,pad_item=j,number=a.GetNumber(),net=a.GetNetname(),rect=[q.GetLeft()//1000-l,q.GetTop()//1000-t,-(-q.GetRight()//1000)-l,-(-q.GetBottom()//1000)-t]));points[a.GetNumber()].append(dict(offset_um=[round(a.GetPosition().x/1000)-l,round(a.GetPosition().y/1000)-t],side=int(side=='B')))
   options.append(dict(side=side,rotation=rot,w=r-l,h=h-t,members=[dict(ref=ref,side=side,rect=[0,0,r-l,h-t],center_um=[-l,-t],absolute_angle=f.GetOrientationDegrees(),rotate_relative=False,kind='Native courtyard/stroke+2um guard;datasheet example land pattern,assembly unqualified')],shadows=[],edge_copper_rects=copper))
 m['entries'].append(dict(ref=ref,mandatory=True,region=None,options=options))
 for pin,vals in points.items():m['functional_points'][ref+':'+pin]=dict(ref=ref,pin=pin,net=next(a.GetNetname() for a in fps[ref].Pads() if a.GetNumber()==pin),entry=ref,options=vals)
# New sensing points in existing entries. No geometry/proximity rule is weakened.
for ref,pin,net in [('J201','2','USB_DOCK_VBUS'),('U201','E11','USB_VBUS_N')]:
 e=next(e for e in m['entries'] if any(q['ref']==ref for q in e['options'][0]['members']));vals=[]
 for opt in e['options']:
  hits=[q for q in opt['edge_copper_rects'] if q['ref']==ref and q['number']==pin];assert len(hits)==1;pad=hits[0];pad['net']=net;l,t,r,h=pad['rect'];vals.append(dict(offset_um=[round((l+r)/2),round((t+h)/2)],side=int(opt['side']=='B')))
 m['functional_points'][ref+':'+pin]=dict(ref=ref,pin=pin,net=net,entry=e['ref'],options=vals,point_scope='Native pad bounding-box midpoint;<=1um quantization,2um pair guard retained')
for a,z,net,limit in [('J201:2','R1201:1','USB_DOCK_VBUS',4000),('R1201:2','Q1201:1','USB_VBUS_GATE',3000),('R1202:1','Q1201:1','USB_VBUS_GATE',2000),('R1203:2','Q1201:3','USB_VBUS_N',3000),('Q1201:3','U201:E11','USB_VBUS_N',6000)]:
 m['functional_pairs'].append(dict(**{'from':a,'to':z},net=net,max_L1_um=limit,same_face=False,numeric_limit_is_project_assumption=True,scope='Projected pad-center limit;actual routed length,ground return,HDI and assembly not qualified.'))
m['scope']='Complete252 native VBUS candidate;197mandatory entries+2fixed physicalparts. All193prior entries and all previous constraints/reservations retained. 4detectorparts/5proximity rules added. No full-fit or routed-USB claim.'
m['native_candidate_folder']=str(F.relative_to(R));m['new_physical_ref_count']=252;m['parent_problem_sha256']=hashlib.sha256(mf.read_bytes()).hexdigest();m['USB_vbus_revision']=dict(added_refs=['Q1201','R1201','R1202','R1203'],J201_pin2_repurposed=True,USB_hardware_ESD_qualified=False,USB_firmware_integrated=False,full_height_audit=False,measured_mass=None,new_Q_height_max_mm=.55)
m['source_sha256'].update({str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),O/'candidate-check.json',F/'rehber-v11-u575-usb-vbus.kicad_pcb']})
assert len(m['entries'])==197 and sum(len(e['options'][0]['members']) for e in m['entries'])+2==252
assert m['fixed']==base['fixed'] and m['exclusions']==base['exclusions'] and m['functional_gaps']==base['functional_gaps'] and m['hard_nonoverlap_pairs']==base['hard_nonoverlap_pairs']
(O/'full252-problem.json').write_text(json.dumps(m,indent=2).replace('MCU_CORE_1V1','MCU_VDD11')+'\n');print('Full252 problem:197entries,all193 prior entries/66pairs/7gaps/3hardpairs retained;5new electrical proximity rules.')
