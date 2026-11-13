include <../v05/components.scad>
// v0.7 lightweight landscape case, ONE 50 mm strap assembly. PCB unchanged from v0.5.
// Internal XY uses the verified v0.5 frame, then rigidly rotates 90 degrees.
// Global housing XY: 96 x 86. Component heights and masses remain estimates.
// No IP rating established. PC CNC/injection + molded silicone; FDM is fit-only.
// Surface finish, supplier tolerances and assembly tests are release gates.
$fn=64;
part="assembly"; // base,lid,gasket,camera_ring,camera_glass,camera_seal,button,button_clamp,carrier,liner,strap,assembly,exploded,section
W=86; L=96; H=42; lid_t=5;
pcb_origin=[13,13,15]; pcb_size=[60,70,1.2];
gps_origin=[18,40,28]; gps_size=[50,50,1];
cam=[56,26]; buttons=[[21,22],[21,73]];
screws=[[6,6],[W-6,6],[6,L-6],[W-6,L-6],[3,L/2],[W-3,L/2],[W/2,3],[W/2,L-3]];
short_length=55; long_length=145; strap_t=1.8;
case_w=96; case_l=86; strap_width=50; strap_center=43;
// PE30509 prototype candidate: 9.4 mm OD / 5 mm active ID / 0.27 mm nominal thickness.
// Final intended-use acceptance and adhesive qualification are still required.
vent_od=9.4; vent_id=5; vent_thickness=.27; vent_target_id=10.9;
cs=2; groove_depth=1.5; groove_width=2.8; seal_offset=7.5; seal_radius=8;
module rr2(w,l,r){hull()for(x=[r,w-r])for(y=[r,l-r])translate([x,y])circle(r=r);}
module rr(w,l,h,r){linear_extrude(h)rr2(w,l,r);}
module ring2(w,l,r,width){difference(){offset(delta=width/2)rr2(w,l,r);offset(delta=-width/2)rr2(w,l,r);}}
module seal_path(width){translate([seal_offset,seal_offset])ring2(W-2*seal_offset,L-2*seal_offset,seal_radius,width);}
module groove(){translate([0,0,H-groove_depth])linear_extrude(groove_depth+.1)seal_path(groove_width);}
module landscape(){translate([96,0,0])rotate([0,0,90])children();}
module strap_lugs(){for(side=[0,1])translate([side?case_w:0,strap_center,0]){
 difference(){union(){for(yy=[-30.2,25.2])translate([side?-1:-10,yy,0])rr(11,5,11,1.5);}
 // Single 50.4 mm gap; removable 3 mm metal screw-bar, retention hardware TBD.
 translate([side?6:-6,-31,6])rotate([-90,0,0])cylinder(d=3.2,h=62);}
}}
module base_local(){difference(){union(){rr(W,L,H,9);}
 // 1.2 mm shell/floor; 2.5 mm deep upper sealing flange. Structural tests pending.
 translate([1.2,1.2,1.2])rr(W-2.4,L-2.4,H-3.7,7.8);
 translate([11,11,1.2])rr(W-22,L-22,H+1,3);
 groove();
 // Blind M2 pilot holes, OUTSIDE the closed gasket loop.
 for(q=screws)translate([q[0],q[1],H-9])cylinder(d=1.6,h=9.2);
 for(x=[9,77])for(y=[14,82])translate([x,y,-.1])cylinder(d=3.2,h=.65);
 }
 for(q=screws)difference(){translate([q[0],q[1],H-11])cylinder(d=5.6,h=11);
 translate([q[0],q[1],H-9])cylinder(d=1.6,h=9.2);}
 // Low floor ribs and narrow wall ribs; outside existing electronic envelopes.
 for(x=[22,43,64])translate([x-.6,4,1.2])cube([1.2,L-8,1.2]);
 for(y=[22,48,74])translate([4,y-.6,1.2])cube([W-8,1.2,1.2]);
 for(x=[1.1,W-3.5])for(y=[14,32,58,78])translate([x,y,1.2])cube([2.4,1.2,H-3.7]);
 for(y=[1.1,L-3.5])for(x=[22,43,64])translate([x,y,1.2])cube([1.2,2.4,H-3.7]);
 // PCB supports touch only edge underside; adjust for solder lead clearance.
 for(x=[12,72.5]){translate([x,16,1.2])cube([2,3,13.8]);translate([x,77,1.2])cube([2,6,13.8]);}
 // Battery centered at [43,48] locally; shortened locators leave motor clearance.
 // Cell 60x38x7 mm, 2 mm swelling clearance above, 1 mm above Qi where overlapping.
 for(x=[12,74])translate([x,29,1.2])cube([1,31,11.8]);
 // GNSS shelf supports outside main PCB outline. Removable carrier underside z=25; header clearance 0.3 mm nominal.
 for(x=[9.5,77])for(y=[43.5,89])difference(){translate([x-2.5,y-2.5,1.2])cube([5,5,23.8]);translate([x,y,1.3])cylinder(d=3.2,h=14.7);translate([x,y,17])cylinder(d=1.25,h=8.1);}
}
// Relief leaves continuous outer skin and unbroken sealing surfaces.
module lid_retain(){
 translate([cam[0],cam[1],0])circle(d=46);
 for(q=buttons)translate(q)circle(d=27);
 for(q=screws)translate(q)circle(d=8);
 // Narrow ribs resist lid bending; strength/deflection remains untested.
 seal_path(4.8);
 difference(){rr2(W,L,9);translate([1.2,1.2])rr2(W-2.4,L-2.4,7.8);}
 translate([55,63])square([20,12]);
 translate([46,78])circle(d=13);
 for(y=[45,83])translate([5,y])square([W-10,1.5]);
}
module lid_relief(){translate([0,0,-.1])linear_extrude(3.9)difference(){rr2(W,L,9);lid_retain();}}
module camera_seat(){
 translate([cam[0],cam[1],-1])cylinder(d=28,h=lid_t+4);
 translate([cam[0],cam[1],lid_t-1.5])cylinder(d=36.3,h=2);
 translate([cam[0],cam[1],lid_t-1.5-1.125])linear_extrude(1.2)difference(){circle(d=34.1);circle(d=29.9);}
 for(a=[90,210,330])translate([cam[0]+20*cos(a),cam[1]+20*sin(a),1.2])cylinder(d=1.6,h=5);
}
module lid_local(){difference(){rr(W,L,lid_t,9);lid_relief();
 for(q=screws)translate([q[0],q[1],-.1])cylinder(d=2.3,h=lid_t+.2);
 camera_seat();
 for(q=buttons){translate([q[0],q[1],-5])cylinder(d=10.5,h=lid_t+12);
 // flange compression cavity on underside, 2 mm seal -> 1.5 mm assembled.
 translate([q[0],q[1],-.01])cylinder(d=16.5,h=1.51);
 // Clamp sits flush under lid. Blind pilots leave 2 mm of solid outer skin.
 for(a=[0,120,240])translate([q[0]+10*cos(a),q[1]+10*sin(a),-.1])cylinder(d=1.6,h=3.1);}
 // Speaker 12x4 mm acoustic aperture. Interior ePTFE membrane 20x12 mm.
 translate([W-27,L-29,-1])rr(12,4,lid_t+2,1.5);
 // Protected pressure-equalization port, separate from acoustic membrane.
 translate([W-40,L-18,-1])cylinder(d=3,h=lid_t+2);
 }
 // Outer ribs shelter membranes; they do not form the water barrier.
 for(x=[W-27:3:W-15])translate([x,L-30,lid_t-.2])cube([1,6,1.2]);
 // Raised interior alignment rim stays outside the vent adhesive perimeter.
 translate([W-40,L-18,-.6])difference(){cylinder(d=12.1,h=.65);translate([0,0,-.1])cylinder(d=vent_target_id,h=.9);}
 translate([34,66,lid_t])rotate([0,0,-90])linear_extrude(.4)text("REHBER",size=4,halign="center");
}
module gasket_local(){// compressed reference shape; use molded round 2 mm cross-section gasket, no butt joint.
 translate([0,0,H-groove_depth])linear_extrude(groove_depth)seal_path(cs);
}
module camera_ring(){difference(){cylinder(d=44,h=1.5);translate([0,0,-.1])cylinder(d=32,h=1.7);
 for(a=[90,210,330])translate([20*cos(a),20*sin(a),-.1])cylinder(d=2.3,h=1.7);}}
module camera_glass(){cylinder(d=36,h=1.5);}
module camera_seal(){difference(){cylinder(d=33.5,h=1.125);translate([0,0,-.1])cylinder(d=30.5,h=1.4);}}
module button(dots=1,compressed=false){
 shrink=compressed?.5:0; // molded silicone: unbroken diaphragm + integral flange
 difference(){union(){cylinder(d=16,h=2-shrink);translate([0,0,1.9-shrink])cylinder(d=10,h=5.1);}
 translate([0,0,-.1])cylinder(d=7.5,h=5.9-shrink);}
 for(i=[0:dots-1])translate([(i-(dots-1)/2)*3,0,7-shrink])sphere(r=.8);
}
module button_clamp(){difference(){union(){cylinder(d=19,h=2);for(a=[0,120,240])translate([10*cos(a),10*sin(a)])cylinder(d=4,h=2);}
 translate([0,0,-.1])cylinder(d=8,h=2.3);
 for(a=[0,120,240])translate([10*cos(a),10*sin(a),-.1])cylinder(d=2.3,h=2.3);}}
// 7 mm round, 0.4 mm switch PCB reservation on support top z=4.8.
// B3U-1000P actuator height is 1.6 mm (1.2 mm is body height).
module button_carrier(){union(){button_clamp();translate([-4,-1,0])cube([8,2,1]);translate([-1.5,-1.5,.5])cube([3,3,3.6]);translate([-2.7,-2.1,4])cube([5.4,4.2,.8]);}}
module carrier_local(){
 difference(){union(){
 for(x=[18,66])translate([x,40,25])cube([2,50,3]);
 for(y=[40,88])translate([18,y,25])cube([50,2,2]);
 for(y=[43.5,89])translate([9.5,y-1.5,25])cube([67.5,3,2]);
 for(x=[9.5,77])for(y=[43.5,89])translate([x,y,25])cylinder(d=5,h=2);
 }
 for(x=[9.5,77])for(y=[43.5,89])translate([x,y,24.9])cylinder(d=1.8,h=2.2);
 }
}
module liner_local(){
 // Flexible open lattice, two-millimeter bearing pads; all parts remain joined.
 difference(){rr(W+2,L+2,2,10);
 for(x=[7,32,57])for(y=[7,28,49,70])translate([x,y,-.1])linear_extrude(2.2)difference(){rr2(23,18,3);
 for(px=[10,78])for(py=[15,83])translate([px-x,py-y])circle(d=9);}
 }
 for(x=[10,78])for(y=[15,83])translate([x,y,1.9])cylinder(d=3,h=.6);
}
// One broad watch-style strap: two halves meet in ONE closure around the wrist.
// Molded dimensions only. Buckle and screw-bar retention require supplier detail.
module strap(length=100,adjustable=true){difference(){union(){rr(length,50,strap_t,5);
 translate([3,0,3])rotate([-90,0,0])cylinder(d=8,h=50);}
 translate([3,-.1,3])rotate([-90,0,0])cylinder(d=3.2,h=50.2);
 if(adjustable)for(x=[35:7:length-9])for(y=[15,35])translate([x,y,-.1])cylinder(d=3.5,h=strap_t+.2);
 for(x=[25:9:length-12])for(y=[7,25,43])translate([x,y,-.1])rr(4,2.5,strap_t+.3,1);
}}
module electronics_local(){
 color("SeaGreen")translate(pcb_origin)cube(pcb_size);
 component_envelopes();
 color("Black")translate([cam[0],cam[1],32.2])cylinder(d=8,h=3);
 // RF module is included in generated component envelopes.
 color("SeaGreen")translate(gps_origin)cube(gps_size);
 color("Wheat")translate([35.25,57.25,29])cube([15.5,15.5,6.8]);
 color("Silver")translate([13,29,6])cube([60,38,7]);
 // Qi panel/receiver reserved envelope; actual revision dimensions must be checked.
 color("SaddleBrown")translate([19,49,3])cube([48,32,2]);
 color("DimGray")translate([55,61.5,37.7])cube([20,15,4]); // speaker reserved envelope
 for(y=[9,87])color("Silver")translate([43,y,2.5])cylinder(d=10,h=3);
 color("Black")translate([70,42,31])cube([5,38,1]); // LTE antenna reserved along plastic wall
}
module base(){landscape()base_local();strap_lugs();}
module lid(){landscape()lid_local();}
module gasket(){landscape()gasket_local();}
module carrier(){landscape()carrier_local();}
module electronics(){landscape()electronics_local();}
module liner(){translate([98,0,0])rotate([0,0,90])liner_local();}
module straps(){y=strap_center;
 color([.15,.17,.19])translate([-3,y+25,3])rotate([0,0,180])strap(short_length,false);
 color([.15,.17,.19])translate([case_w+3,y-25,3])strap(long_length,true);
 for(x=[-6,case_w+6])color("Silver")translate([x,y-30,6])rotate([-90,0,0])cylinder(d=3,h=60);
 color("Silver")translate([-short_length-11,y-28,3])buckle();
 color([.1,.12,.14])translate([-short_length+12,y-27,1.5])keeper();
}
module buckle(){
 // Closure envelope only; attachment fold/pivot/retention detail still pending.
 difference(){rr(12,56,3,2);translate([3,3,-.1])cube([6,50,3.2]);}
 for(dy=[18,38])translate([1,dy,2])cube([10,1.5,1.5]);
}
module keeper(){difference(){rr(7,54,7,1.5);translate([-.1,2,1.5])cube([7.2,50,4]);}}
module assembly_local(explode=0){
 color([.17,.21,.24])base_local();
 color([.25,.28,.3])translate([-1,-1,-2])liner_local();
 electronics_local();color([.8,.82,.85])carrier_local();
 color([.1,.6,.7])translate([0,0,explode*.45])gasket_local();
 color([.22,.27,.3])translate([0,0,H+explode])lid_local();
 color([.08,.22,.3])translate([cam[0],cam[1],H+lid_t-1.52+explode*1.3])camera_glass();
 color([.1,.6,.7])translate([cam[0],cam[1],H+lid_t-1.5-1.125+explode*1.2])camera_seal();
 color([.05,.06,.07])translate([cam[0],cam[1],H+lid_t+explode*1.5])camera_ring();
 for(i=[0:1]){
  q=buttons[i];color(i==0?[1,.32,.055]:[.07,.08,.09])translate([q[0],q[1],H+explode*1.3])button(i+1,explode==0);
  color([.15,.16,.17])translate([q[0],q[1],H-2+explode*.6])button_carrier();
  // Switch PCB and actuator nominal envelopes, not fabricated hardware.
  color("SeaGreen")translate([q[0],q[1],H+2.8+explode*.8])cylinder(d=7,h=.4);
  color("DimGray")translate([q[0]-1.5,q[1]-1.25,H+3.25+explode*.8])cube([3,2.5,1.2]);
  color("Black")translate([q[0],q[1],H+4.45+explode*.8])cylinder(d=1.5,h=.4);
 }
 color([.85,.88,.9])translate([W-31,L-33,H-.25+explode])cube([20,12,.25]);
 color([.85,.88,.9])translate([W-40,L-18,H-vent_thickness+explode])cylinder(d=vent_od,h=vent_thickness);
}
module assembly(explode=0){landscape()assembly_local(explode);color([.17,.21,.24])strap_lugs();straps();}

if(part=="base")base();
if(part=="lid")lid();
if(part=="gasket")gasket();
if(part=="camera_ring")camera_ring();
if(part=="camera_glass")camera_glass();
if(part=="camera_seal")camera_seal();
if(part=="button")button();
if(part=="button_clamp")button_clamp();
if(part=="button_carrier")button_carrier();
if(part=="carrier")carrier();
if(part=="liner")liner();
if(part=="strap")strap();
if(part=="strap_short")strap(short_length,false);
if(part=="strap_long")strap(long_length,true);
if(part=="assembly")assembly();
if(part=="exploded")assembly(42);
if(part=="section")difference(){assembly();translate([-150,-150,-50])cube([450,150+case_l/2,250]);}

if(part=="buckle")buckle();
if(part=="keeper")keeper();
