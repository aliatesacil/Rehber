#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Routed three-net two-layer flex study; no selected battery pack or assembly approval."""
from pathlib import Path
import hashlib,json,math,shutil
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/battery-flex-2layer'
for name in ['reports','preview','RehberBatteryFlex.pretty']:(O/name).mkdir(parents=True,exist_ok=True)
# PCBWay published <=12mil double-layer thickness tolerance +/-1.2mil;
# this is a screening assumption, not a quoted/custom-qualified stack.
t=.2;maximum=t+1.2*.0254;inside=3.0;radius=inside+maximum/2
high=8.3+.05+maximum/2;low=3.2+.15+maximum/2;drop=high-low
angle=math.acos(1-drop/(2*radius));run=2*radius*math.sin(angle);arc=2*radius*angle
length=round(12+arc,6);width=4.6;L=length
b=p.BOARD();b.SetCopperLayerCount(2);b.GetDesignSettings().SetBoardThickness(p.FromMM(t))
nets={}
for name in ['BAT_PACK','GND','BAT_NTC']:
 net=p.NETINFO_ITEM(b,name);b.Add(net);nets[name]=net
vec=lambda x,y:p.VECTOR2I(p.FromMM(x+100),p.FromMM(y+100))
def shape(layer,a,c,width=.05):
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(vec(*a));s.SetEnd(vec(*c));s.SetLayer(layer);s.SetWidth(p.FromMM(width));b.Add(s)
for a,c in [((0,-width/2),(L,-width/2)),((L,-width/2),(L,width/2)),((L,width/2),(0,width/2)),((0,width/2),(0,-width/2))]:shape(p.Edge_Cuts,a,c)
bottom_layers=p.LSET();bottom_layers.AddLayer(p.B_Cu);bottom_layers.AddLayer(p.B_Mask)
# Contacts on B.Cu: mating a protected pack interface and the main PCB F.Cu.
ends={'J_PACK':{'1':(1.5,-.3),'2':(5,-.3),'3':(1.5,1.825)},'J_MAIN':{'1':(L-1.5,-.3),'2':(L-5,-.3),'3':(L-1.5,1.825)}}
for ref,positions in ends.items():
 f=p.FOOTPRINT(b);b.Add(f);f.SetReference(ref);f.SetValue('CUSTOM_PROTECTED_PACK_INTERFACE' if ref=='J_PACK' else 'CUSTOM_MAINBOARD_LAP');f.SetPosition(vec(0,0))
 f.SetAttributes(p.FP_SMD);f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for pin,(x,y) in positions.items():
  q=p.PAD(f);q.SetNumber(pin);q.SetAttribute(p.PAD_ATTRIB_SMD);q.SetShape(p.PAD_SHAPE_RECT);q.SetSize(p.VECTOR2I(p.FromMM(2),p.FromMM(.4 if pin=='3' else 3.3)));q.SetPosition(vec(x,y));q.SetLayerSet(bottom_layers);q.SetLocalSolderMaskMargin(p.FromMM(.025));q.SetNet(nets[{'1':'BAT_PACK','2':'GND','3':'BAT_NTC'}[pin]]);f.Add(q)
# Six vias per transfer, entirely in the flat end regions. No vias in the bend.
for x in [3.0,L-3.0]:
 for y in [-1.6,-1.07,-.54,-.01,.52,1.05]:
  v=p.PCB_VIA(b);v.SetPosition(vec(x,y));v.SetWidth(p.F_Cu,p.FromMM(.5));v.SetDrill(p.FromMM(.2));v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetFrontTentingMode(p.TENTING_MODE_TENTED);v.SetBackTentingMode(p.TENTING_MODE_TENTED);v.SetNet(nets['BAT_PACK']);b.Add(v)
def zone(net,layer,x1,x2):
 z=p.ZONE(b);z.SetLayer(layer);z.SetNet(nets[net]);z.SetLocalClearance(p.FromMM(.15));z.SetMinThickness(p.FromMM(.05));z.SetPadConnection(p.ZONE_CONNECTION_FULL)
 outline=z.Outline();outline.NewOutline()
 for x,y in [(x1,-1.95),(x2,-1.95),(x2,1.35),(x1,1.35)]:
  xy=vec(x,y);outline.Append(xy.x,xy.y)
 b.Add(z)
zone('BAT_PACK',p.F_Cu,2.75,L-2.75)
zone('BAT_PACK',p.B_Cu,.5,3.25);zone('BAT_PACK',p.B_Cu,L-3.25,L-.5)
zone('GND',p.B_Cu,3.75,L-3.75)
track=p.PCB_TRACK(b);track.SetStart(vec(1.5,1.825));track.SetEnd(vec(L-1.5,1.825));track.SetWidth(p.FromMM(.3));track.SetLayer(p.B_Cu);track.SetNet(nets['BAT_NTC']);b.Add(track)
for x in [6,L-6]:shape(p.Dwgs_User,(x,-3.5),(x,3.5))
text=p.PCB_TEXT(b);text.SetText('2-LAYER BATTERY FLEX STUDY / NOT FOR MANUFACTURE\nBEND BETWEEN DASH LINES; NO VIAS OR PADS IN BEND\nPROTECTED PACK + NTC, LAP JOINT AND THERMAL QUALIFICATION REQUIRED');text.SetPosition(vec(L/2,-6));text.SetTextSize(p.VECTOR2I(p.FromMM(.55),p.FromMM(.55)));text.SetLayer(p.Dwgs_User);b.Add(text)
p.SaveBoard(str(O/'battery-flex-study.kicad_pcb'),b)
project=json.loads((R/'hardware/v10/research/supervisor-drv-candidate/rehber-pico1.kicad_pro').read_text());project['board']['design_settings']['rules'].update(min_clearance=.15,min_track_width=.15,min_via_diameter=.5,min_through_hole_diameter=.2,min_hole_clearance=.25,min_copper_edge_clearance=.2)
project['board']['design_settings']['rule_severities'].update(courtyards_overlap='warning',missing_courtyard='ignore',lib_footprint_mismatch='ignore',lib_footprint_issues='ignore')
(O/'battery-flex-study.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
b=p.LoadBoard(str(O/'battery-flex-study.kicad_pcb'));b.BuildConnectivity();filler=p.ZONE_FILLER(b);assert filler.Fill(b.Zones());p.SaveBoard(str(O/'battery-flex-study.kicad_pcb'),b)
(O/'battery-flex-study.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
# Native main-board mating land pattern. Six mm flat tail, same pin-net contract.
fp=['(footprint "BatteryFlex_Lap_3Net_REVIEW" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(descr "Custom FPC lap joint, no fitted connector. Three original battery nets. Factory protected pack and strain relief mandatory; solder process unqualified.")',
 '(fp_rect (start -.75 -2.2) (end 5.25 2.275) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_text reference "REF**" (at 2.5 -3.2) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))',
 '(fp_text value "BATTERY FLEX LAP REVIEW" (at 2.5 3) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))']
for pin,(x,y) in {'1':(4,-.3),'2':(.5,-.3),'3':(4,1.825)}.items():
 fp.append(f'(pad "{pin}" smd rect (at {x} {y}) (size 2 {".4" if pin=="3" else "3.3"}) (layers "F.Cu" "F.Mask") (solder_mask_margin .025))')
fp.append(')');(O/'RehberBatteryFlex.pretty/BatteryFlex_Lap_3Net_REVIEW.kicad_mod').write_text('\n'.join(fp)+'\n')
# Formed centerline, corresponding to the flat PCB's s=6..L-6 bend region.
points=[(16.2,high,0),(22.2,high,0)]
for i in range(1,101):
 a=angle*i/100;points.append((22.2+radius*math.sin(a),high-radius*(1-math.cos(a)),a))
x,z,_=points[-1]
for i in range(1,101):
 a=angle*(1-i/100);points.append((x+radius*(math.sin(angle)-math.sin(a)),z+radius*(math.cos(angle)-math.cos(a)),a))
points.append((22.2+run+6,low,0))
upper=[(x+maximum/2*math.sin(a),z+maximum/2*math.cos(a)) for x,z,a in points]
lower=[(x-maximum/2*math.sin(a),z-maximum/2*math.cos(a)) for x,z,a in points]
polygon=upper+list(reversed(lower))
coords=','.join('[%.8f,%.8f]'%v for v in polygon)
(O/'formed-flex-review.scad').write_text('// Static installation envelope only; no qualified pack/root/strain-relief.\nmodule flex_review(){translate([0,25.85,0])rotate([90,0,0])linear_extrude(height=4.6)polygon(points=['+coords+']);}\ncolor("orange")flex_review();\n')
source=dict(date='2026-10-04',manufacturer_sources=[dict(url='https://www.alphawire.com/products/wire/hook-up-wire/premium/5854',values={'AWG':24,'strands':'19/36','OD_in':[.0445,.0045],'bend_ratio':10,'DCR_ohm_per_1000ft':22.3},scope='wire comparison only; not selected'),dict(url='https://www.minco.com/wp-content/uploads/Minco-Flex-Circuits-Design-Guide-2019.pdf',pages=[8,13],values={'double_layer_minimum_bend_ratio':12},scope='general manufacturer guidance, not this custom stack approval'),dict(url='https://www.pcbway.com/FPC-Rigid-Flex-PCB/Flex-PCB.html',values={'double_layer_thickness_tolerance_mil':1.2,'minimum_coverlay_bridge_mil':8},scope='capability screen; no quotation or accepted fabrication stack')],
 project_assumptions={'nominal_finished_thickness_mm':t,'screened_maximum_thickness_mm':maximum,'copper_each_um':35,'RA_copper_requested':True,'no_plating_in_bend_requested':True,'dielectric_and_coverlay_stack_not_selected':True,'each_power_bus_width_mm':3.3,'NTC_width_mm':.3,'flex_width_mm':width,'current_scenario_A':3.244,'power_rating_qualified':False,'lap_joint_process_qualified':False,'battery_pack_selected':False,'pack_top_z_mm':8.3,'pack_bond_allowance_mm':.05,'solder_lap_allowance_mm':.15,'placement_tolerance_each_axis_mm':.1,'outline_width_tolerance_each_edge_mm':.1},
 circuit={'nets':['BAT_PACK','GND','BAT_NTC'],'pinout':{'1':'BAT_PACK','2':'GND','3':'BAT_NTC'},'contacts':ends,'via_count':12,'via_drill_mm':.2,'via_diameter_mm':.5,'bend_s_range_mm':[6,L-6],'native_flat_length_mm':L,'native_width_mm':width},
 formed={'maximum_thickness_mm':maximum,'inside_radius_mm':inside,'centerline_radius_mm':radius,'angle_each_rad':angle,'horizontal_bend_run_mm':run,'developed_bend_length_mm':arc,'high_center_z_mm':high,'low_center_z_mm':low,'root_x_mm':22.2,'bend_end_x_mm':22.2+run,'tail_end_x_mm':22.2+run+6,'nominal_y_range_mm':[21.25,25.85],'polygon_xz_mm':polygon,'lid_underside_z_mm':8.85,'minimum_nominal_lid_gap_mm':8.85-(high+maximum/2)},
 full_fit_proven=False,physical_test=False)
(O/'design.json').write_text(json.dumps(source,indent=2)+'\n');print('Three-net FPC study generated:',round(L,4),'x',width,'mm; unqualified stack and lap assembly')
