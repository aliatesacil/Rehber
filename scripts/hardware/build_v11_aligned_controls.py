#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Couple READ/STOP cap axes, native review PCB and guide/support placement reserves.
Controls-only mechanical candidate; return mechanism and complete placement open.
"""
from pathlib import Path
import copy,hashlib,json,math
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/camera3660-coherent-candidate'
O=R/'hardware/v10/research/aligned-controls';M=R/'mechanical/v11/aligned-controls'
for d in [O,O/'whole-board-cp',M]:d.mkdir(parents=True,exist_ok=True)
controls=[{'ref':'SW201','name':'READ','xy_mm':[20,36.25],'rotation':1}, {'ref':'SW202','name':'STOP','xy_mm':[43,22.9],'rotation':0}]
case_src=R/'mechanical/v11/rehber_mini.scad';d=json.loads((S/'whole-board-cp/problem.json').read_text());original=copy.deepcopy(d)
b=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));assert len(b.GetTracks())==0,'Routed board requires trace rework, not a footprint-only move'
fps={f.GetReference():f for f in b.GetFootprints()}
for q in controls:
 x,y=q['xy_mm'];f=fps[q['ref']];assert f.GetLayer()==p.F_Cu
 f.SetOrientationDegrees(q['rotation']*90);f.SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)))
 for radius,layer in [(2.6,p.Eco2_User),(1.602,p.Dwgs_User),(1.602,p.Eco1_User)]:
  c=p.PCB_SHAPE();c.SetShape(p.SHAPE_T_CIRCLE);c.SetCenter(f.GetPosition());c.SetEnd(p.VECTOR2I(p.FromMM(100+x+radius),p.FromMM(100+y)));c.SetWidth(p.FromMM(.1));c.SetLayer(layer);b.Add(c)
 text=p.PCB_TEXT(b);text.SetText(q['name']+' aligned cap / guide + B support reserve');text.SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y-4)));text.SetTextSize(p.VECTOR2I(p.FromMM(.45),p.FromMM(.45)));text.SetTextThickness(p.FromMM(.08));text.SetLayer(p.Eco2_User);b.Add(text)
 e=next(e for e in d['entries'] if e['ref']==q['ref']);q['original_options']=copy.deepcopy(e['options'])
 for i,o in enumerate(e['options']):
  oldw,oldh=o['w'],o['h'];w,h=max(oldw,3204),max(oldh,3204);dx,dy=(w-oldw)//2,(h-oldh)//2
  # Bounding reservation deliberately covers the courtyard plus circular guide
  # with .1mm radial assembly allowance +2um numerical guard. No self-overlap.
  o['w'],o['h']=w,h
  o['members'][0]['rect']=[0,0,w,h]
  o['members'][0]['kind']='original switch courtyard plus D3 guide,0.1mm radial allowance,2um guard; conservative bounding rectangle'
  o['shadows']=[{'ref':q['ref']+'_SUPPORT','side':'B','kind':'D3 base-to-PCB support,0.1mm radial allowance,2um guard; no B-side components','rect':[(w-3204)//2,(h-3204)//2,(w+3204)//2,(h+3204)//2]}]
 o=e['options'][q['rotation']];xum,yum=round(x*1000),round(y*1000)
 e['region']=[xum-o['w']//2,yum-o['h']//2,xum+o['w']//2,yum+o['h']//2]
 q['anchor']={'ref':q['ref'],'option':q['rotation'],'x':e['region'][0],'y':e['region'][1]}
 q['F_reserve_mm']=[v/1000 for v in e['region']]
 q['B_support_mm']=[x-1.602,y-1.602,x+1.602,y+1.602]
 # Native position, cap hole and retained window share this one source.
 q['cap_hole_window_min_ligament_mm']=round(min(23.1-x-2.6,26.1-y-2.6) if x<23.1 and y<26.1 else (23.1-x-2.6 if x<23.1 else 26.1-y-2.6),6)
 assert q['cap_hole_window_min_ligament_mm']>=.5
p.SaveBoard(str(O/'rehber-controls-review.kicad_pcb'),b)
# No modified schematic: identical circuit, read with source project's schematic.
interface={'body_mm':[47,41,9.85],'controls':controls,'cap_diameter_mm':5,'hole_diameter_mm':5.2,'guide_outer_diameter_mm':3,'guide_bore_diameter_mm':1.4,'guide_z_mm':[4.1,8.85],'web_z_mm':[8.55,9.05],'web_length_mm':6.4,'web_width_mm':.6,'cap_nominal_motion_to_web_mm':.2,'support_diameter_mm':3,'support_z_mm':[1,2.6],'assembly_allowance_radial_mm':.1,'return_and_retention_designed':False,'plunger_height_compensation_designed':False,'force_limit_or_overtravel_qualified':False,'mechanical_full_fit_proven':False,'native_review_board':str((O/'rehber-controls-review.kicad_pcb').relative_to(R))}
(M/'interface.json').write_text(json.dumps(interface,indent=2)+'\n')
d['scope']='Whole241part circuit with fixed aligned READ/STOP cap centres, guide and opposite-face PCB support reservations; all128passives required for fullfit. Controls-only case candidate, not qualified actuator.'
d['native_candidate_folder']='aligned-controls';d['complete_height_audit']=False;d['actuator_qualified']=False;d['controls_mechanically_coupled']=True;d['full_fit_proven']=False
sources=[S/'rehber-pico1.kicad_pcb',S/'whole-board-cp/problem.json',O/'rehber-controls-review.kicad_pcb',M/'interface.json',case_src,Path(__file__)]
d['source_sha256'].update({str(x.relative_to(R)):hashlib.sha256(x.read_bytes()).hexdigest() for x in sources})
(O/'whole-board-cp/problem.json').write_text(json.dumps(d,indent=2)+'\n')
h=json.loads((S/'whole-board-cp/initial-hint.json').read_text());h['placements']=[q for q in h['placements'] if q['ref'] not in ['SW201','SW202']]+[q['anchor'] for q in controls]
h.update(problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest(),status='UNVALIDATED_HINT',scope='Old partial hint transferred only as search seed, aligned switches anchored; guide/support reservations new. No fullfit or overlap-free claim.',full_fit_proven=False,applied=False)
(O/'whole-board-cp/initial-hint.json').write_text(json.dumps(h,indent=2)+'\n')
# Derive a separate case candidate; preserve original v11 and every exterior size.
sc=case_src.read_text().replace('include <components.scad>','include <../components.scad>')
sc=sc.replace('part="assembly";','part="assembly";\ncontrol_xy='+str([q['xy_mm'] for q in controls])+';')
sc=sc.replace('for(y=[8,17])translate([12,y,-.1])cylinder(d=5.2,h=1.2);','for(xy=control_xy)translate([xy[0],xy[1],-.1])cylinder(d=5.2,h=1.2);')
sc=sc.replace('for(y=[8,17])color(y==8?[1,.32,.05]:[.1,.1,.12])translate([12,y,9.25+explode])button();','for(i=[0:1])color(i==0?[1,.32,.05]:[.1,.1,.12])translate([control_xy[i][0],control_xy[i][1],9.25+explode])button();')
# Rename plain parts, then wrap with integrated nominal guide/support solids.
sc=sc.replace('module base(){','module plain_base(){').replace('module lid(){','module plain_lid(){')
sc=sc.replace('electronic_envelopes();','control_switches(); // controls-only assembly; full electronics intentionally not represented')
sc+='''
// Nominal printed/cast structures only. No retention, spring or force claim.
module supports(){for(xy=control_xy)translate([xy[0],xy[1],1])cylinder(d=3,h=1.6);}
module guides(){for(i=[0:1])translate([control_xy[i][0],control_xy[i][1],0])difference(){union(){translate([0,0,4.1])cylinder(d=3,h=4.75);translate([0,0,8.55])rotate([0,0,i==0?90:0])translate([-3.2,-.3,0])cube([6.4,.6,.5]);}translate([0,0,4.09])cylinder(d=1.4,h=4.98);}}
module base(){union(){plain_base();supports();}}
// Local lid coordinates: guides reach the underside at global z8.85.
module lid(){union(){plain_lid();translate([0,0,-split])guides();}}
module control_caps(){for(xy=control_xy)translate([xy[0],xy[1],9.25])button();}
module control_switches(){color("Gold")for(i=[0:1])translate([control_xy[i][0],control_xy[i][1],3.2])rotate([0,0,i==0?-90:0])translate([-1.6,-.95,0])cube([3.2,1.9,.6]);}
if(part=="caps")control_caps();
if(part=="guides")guides();
if(part=="supports")supports();
'''
# Guide bores must remain open through the lid to allow a future stem; current
# cap hole is much larger, so no extra drilling is required.
(M/'rehber_controls.scad').write_text(sc)
print('Aligned centres READ20,36.25 / STOP43,22.9; separate case/PCB/model candidate built; no actuator qualification')
