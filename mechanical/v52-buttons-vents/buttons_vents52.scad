// v52 case additions (v57 decisions): READ/STOP pushers + dual-key LSR skin,
// two inside-mounted Gore VE80510 vents over the battery, 0.15 mm camera-window recess.
// Candidate CAD with interference probes only; no moulding, bond or IP qualification.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
use <../v48-static-main-flex-reservation/static_main_flex.scad>
use <../v50-elevated-power-card/elevated_card54.scad>
probe=0;part="none";angle=0;$fn=40;
// Host v57: STOP SW202 and READ SW201 plunger centres; EVPBB 0.5+0.1 max on F face Z 2.54.
STOP=[25.2,19.0];READ=[28.5,19.5];SW_TOP=3.14;PIN_D=1.2;PIN_GAP=.05;
// STOP pin offset +0.25 Y inside the 2x1.6 mm EVPBB actuator to clear the servo (Y<=18.6).
PINS=[[STOP[0],STOP[1]+.25,1.0],[READ[0],READ[1],1.2]];
// Skin confined to the strip between servo top (Y 18.6) and camera well (Y 21.8).
SKIN_C=[(STOP[0]+READ[0])/2,20.42];SKIN=[8.8,2.7];SKIN_Z=9.40;
VENTS=[[7,10],[7,22]];VENT_OD=10.2;VENT_ID=5.5;VENT_T=.31;ROOF_IN=9.25;
module rr(w,l,h,r){linear_extrude(h)offset(r)square([w-2*r,l-2*r],center=true);}
module pins52(){for(q=PINS)translate([q[0],q[1],SW_TOP+PIN_GAP])cylinder(d=q[2],h=SKIN_Z-SW_TOP-PIN_GAP);}
module pin_holes52(){for(q=PINS)translate([q[0],q[1],SW_TOP])cylinder(d=q[2]+.3,h=7);}
// Skin: 0.45 mm base in a flush pocket; keys dished 0.15 mm, ridge and dots reach Z 9.85.
module skin52(){translate([SKIN_C[0],SKIN_C[1],SKIN_Z])difference(){
 rr(SKIN[0],SKIN[1],.45,.8);
 for(dx=[-2.2,2.2])translate([dx,0,.30])rr(3.6,2.2,.2,.6);}
 translate([SKIN_C[0]-.2,SKIN_C[1]-1.1,SKIN_Z])cube([.4,2.2,.45]);
 translate([SKIN_C[0]+2.2,SKIN_C[1],SKIN_Z+.30])cylinder(d=.9,h=.15);
 for(d=[-.7,.7])translate([SKIN_C[0]-2.2+d,SKIN_C[1],SKIN_Z+.30])cylinder(d=.9,h=.15);}
module skin_pocket52(){translate([SKIN_C[0],SKIN_C[1],SKIN_Z])rr(SKIN[0]+.1,SKIN[1]+.1,1,.85);}
module vents52(){for(q=VENTS)translate([q[0],q[1],ROOF_IN-VENT_T])difference(){cylinder(d=VENT_OD,h=VENT_T);translate([0,0,-.1])cylinder(d=VENT_ID,h=VENT_T+.2);}}
module vent_membranes52(){for(q=VENTS)translate([q[0],q[1],ROOF_IN-.03])cylinder(d=VENT_ID,h=.03);}
// Four 1.0 mm holes per vent inside the 5.5 mm active area (Gore: >=1 mm holes).
module vent_holes52(){for(q=VENTS)for(a=[45:90:315])translate([q[0]+1.4*cos(a),q[1]+1.4*sin(a),ROOF_IN-.01])cylinder(d=1.0,h=1);}
module fixed52(){difference(){fixed25();pin_holes52();skin_pocket52();vent_holes52();}}
// Camera and window lowered 0.15 mm; carrier pocket floor deepened to keep 0.35 mm.
module camera52(){translate([0,0,-.15])camera();}
module glass52(){translate([0,0,-.15])glass();}
module carrier52(){difference(){driven_carrier();translate([23.45,26.35,4.0])cube([21.3,12.6,.2]);}}
module moving52(){carrier52();cam();camera52();glass52();}
module fixed_bodies52(){union(){cell52();tray52();aux25();servo();input_sweep21();output_sweep21();holder_sweep22();electronics22();holder40();caps40();module43();flex52();card54();speaker53();}}
module lid_sweep52(){for(a=[0:5:45]){pose20(a)moving52();guard(a);}}
if(probe==1)intersection(){pins52();fixed_bodies52();}
if(probe==2)intersection(){pins52();lid_sweep52();}
if(probe==3)intersection(){union(){skin52();skin_pocket52();}lid_sweep52();}
if(probe==4)intersection(){union(){skin52();skin_pocket52();}union(){servo();input_sweep21();output_sweep21();holder_sweep22();}}
if(probe==5)intersection(){vents52();fixed_bodies52();}
if(probe==6)intersection(){pins52();fixed52();}
if(probe==7)intersection(){skin52();fixed52();}
if(probe==8)for(a=[0:5:45])intersection(){pose20(a){camera52();glass52();}pose20(a)carrier52();}
if(probe==9)for(a=[0:5:45])intersection(){pose20(a){camera52();glass52();}union(){fixed52();fixed_bodies52();pcb_plane();}}
if(probe==10)intersection(){vents52();fixed52();}
if(part=="fixed")fixed52();
if(part=="additions")union(){pins52();skin52();vents52();}
if(part=="glass_top")glass52();
