// REHBER sealed housing engineering model, mm. Fits current v0.3 integration PCB.
// No IP rating established. PC CNC/injection + molded silicone; FDM is fit-only.
// Surface finish, supplier tolerances and assembly tests are release gates.
$fn=64;
part="assembly"; // base,lid,gasket,camera_ring,camera_glass,camera_seal,button,button_clamp,carrier,liner,strap,assembly,exploded,section
W=96; L=106; H=44; lid_t=5;
pcb_origin=[13,13,15]; pcb_size=[70,80,1.2];
gps_origin=[23,41,30]; gps_size=[50,50,1];
cam=[65,26]; buttons=[[19,19],[19,87]];
screws=[[6,6],[W-6,6],[6,L-6],[W-6,L-6],[3,L/2],[W-3,L/2],[W/2,3],[W/2,L-3]];
strap_centers=[27,79];
cs=2; groove_depth=1.5; groove_width=2.8; seal_offset=7.5; seal_radius=8;
module rr2(w,l,r){hull()for(x=[r,w-r])for(y=[r,l-r])translate([x,y])circle(r=r);}
module rr(w,l,h,r){linear_extrude(h)rr2(w,l,r);}
module ring2(w,l,r,width){difference(){offset(delta=width/2)rr2(w,l,r);offset(delta=-width/2)rr2(w,l,r);}}
module seal_path(width){translate([seal_offset,seal_offset])ring2(W-2*seal_offset,L-2*seal_offset,seal_radius,width);}
module groove(){translate([0,0,H-groove_depth])linear_extrude(groove_depth+.1)seal_path(groove_width);}
module strap_lugs(){for(y=strap_centers)for(side=[0,1])translate([side?W:0,y,0]){
 difference(){union(){for(yy=[-16,12.1])translate([side?-1:-10,yy,0])rr(11,3.9,9,1.5);}
 // 24.2 mm internal gap; 1.8 mm spring bar body, end tips ~0.8 mm.
 translate([side?6:-6,-17,5])rotate([-90,0,0])cylinder(d=1.1,h=34);}
}}
module base(){difference(){union(){rr(W,L,H,9);strap_lugs();}
 // Thin structural walls; thick sealing flange only in the upper 5 mm.
 translate([2.5,2.5,2.5])rr(W-5,L-5,H-7.5,6.5);
 translate([11,11,2.5])rr(W-22,L-22,H+1,3);
 groove();
 // Blind M2 pilot holes, OUTSIDE the closed gasket loop.
 for(q=screws)translate([q[0],q[1],H-9])cylinder(d=1.6,h=9.2);
 for(x=[9,87])for(y=[14,92])translate([x,y,-.1])cylinder(d=3.2,h=1.15);
 }
 for(q=screws)difference(){translate([q[0],q[1],H-11])cylinder(d=5.6,h=11);
 translate([q[0],q[1],H-9])cylinder(d=1.6,h=9.2);}
 // PCB supports touch only edge underside; adjust for solder lead clearance.
 for(x=[12,82.5])for(y=[16,50,84])translate([x,y,2.5])cube([2,6,12.5]);
 // Battery locators: reserved 62x38x8 mm including swelling allowance.
 for(x=[17,80])translate([x,18,2.5])cube([1,42,10]);
 // GNSS shelf supports outside main PCB outline. Removable carrier sits at z=29.
 for(x=[9.5,87])for(y=[44.5,90])difference(){translate([x-2.5,y-2.5,2.5])cube([5,5,24.5]);translate([x,y,19])cylinder(d=1.25,h=8.1);}
}
module camera_seat(){
 translate([cam[0],cam[1],-1])cylinder(d=28,h=lid_t+4);
 translate([cam[0],cam[1],lid_t-1.5])cylinder(d=36.3,h=2);
 translate([cam[0],cam[1],lid_t-1.5-1.125])linear_extrude(1.2)difference(){circle(d=34.1);circle(d=29.9);}
 for(a=[90,210,330])translate([cam[0]+20*cos(a),cam[1]+20*sin(a),1.2])cylinder(d=1.6,h=5);
}
module lid(){difference(){union(){rr(W,L,lid_t,9);
 // Diaphragm clamp bosses, interior only.
 for(q=buttons)for(a=[0,120,240])translate([q[0]+10*cos(a),q[1]+10*sin(a),-4])cylinder(d=4,h=4.1);
 }
 for(q=screws)translate([q[0],q[1],-.1])cylinder(d=2.3,h=lid_t+.2);
 camera_seat();
 for(q=buttons){translate([q[0],q[1],-5])cylinder(d=10.5,h=lid_t+12);
 // flange compression cavity on underside, 2 mm seal -> 1.5 mm assembled.
 translate([q[0],q[1],-.01])cylinder(d=16.5,h=1.51);
 for(a=[0,120,240])translate([q[0]+10*cos(a),q[1]+10*sin(a),-4.1])cylinder(d=1.6,h=7);}
 // Speaker 12x4 mm acoustic aperture. Interior ePTFE membrane 20x12 mm.
 translate([W-23,L-29,-1])rr(12,4,lid_t+2,1.5);
 // Protected pressure-equalization port, separate from acoustic membrane.
 translate([W-19,L-13,-1])cylinder(d=3,h=lid_t+2);
 }
 // Outer ribs shelter membranes; they do not form the water barrier.
 for(x=[W-23:3:W-11])translate([x,L-30,lid_t-.2])cube([1,6,1.2]);
 translate([42,55,lid_t])linear_extrude(.4)text("REHBER",size=5,halign="center");
}
module gasket(){// compressed reference shape; use molded round 2 mm cross-section gasket, no butt joint.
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
module button_carrier(){union(){button_clamp();translate([-4,-1,0])cube([8,2,1]);translate([-1.5,-1.5,.5])cube([3,3,4.2]);translate([-3,-3,4.6])cube([6,6,.8]);}}
module carrier(){// removable GPS bridge; main board stays untouched
 difference(){translate([7,40,27])cube([83,54,2]);translate([28,46,26.9])cube([40,40,2.2]);for(x=[9.5,87])for(y=[44.5,90])translate([x,y,26.9])cylinder(d=1.8,h=2.2);}
 for(x=[23,71])translate([x,41,29])cube([2,50,1]);
}
module liner(){// detachable soft contact pad; open channels are outside sealed enclosure
 difference(){rr(W+2,L+2,2,10);for(y=[8:12:L-10])translate([-1,y,-.1])cube([W+4,3,1.3]);}
 for(x=[10,88])for(y=[15,93])translate([x,y,1.9])cylinder(d=3,h=1.1);
}
module strap(length=100){difference(){rr(length,24,2.5,4);for(x=[35:6:length-9])translate([x,12,-.1])cylinder(d=3.2,h=2.7);
 // Ventilation holes avoid load-bearing edge ligaments.
 for(x=[28:8:length-10])for(y=[5,19])translate([x,y,-.1])rr(3,2,2.8,1);}
}
module electronics(){
 color("SeaGreen")translate(pcb_origin)cube(pcb_size);
 color("DarkSlateGray")translate([20.1,15.5,16.2])cube([17.8,21,12]);
 color("DarkSlateGray")translate([56.1,15.5,16.2])cube([17.8,21,16]);
 color("Black")translate([cam[0],cam[1],32.2])cylinder(d=8,h=3);
 color("Silver")translate([52.05,47.2,16.2])cube([19.9,23.6,2.4]);
 color("SeaGreen")translate(gps_origin)cube(gps_size);
 color("Wheat")translate([40.25,58.25,31])cube([15.5,15.5,6.8]);
 color("Silver")translate([18,20,5])cube([60,38,7]);
 // Qi panel/receiver reserved envelope; actual revision dimensions must be checked.
 color("SaddleBrown")translate([22,62,3])cube([48,32,2]);
 color("DimGray")translate([69,71.5,39.7])cube([20,15,4]); // speaker reserved envelope
 for(x=[17,78])color("Silver")translate([x,70,2.5])cylinder(d=10,h=3);
 color("Black")translate([77,42,31])cube([5,38,1]); // LTE antenna reserved along plastic wall
}
module straps(){for(y=strap_centers){
 color([.15,.17,.19])translate([-98,y-12,1])strap(92);
 color([.15,.17,.19])translate([W+6,y-12,1])strap(112);
 color("Silver")translate([-100,y-14,0])difference(){rr(9,28,3,2);translate([2,3,-.1])cube([5,22,3.2]);}
}}
module assembly(explode=0){
 color([.17,.21,.24])base();
 color([.25,.28,.3])translate([-1,-1,-2])liner();
 electronics();color([.8,.82,.85])carrier();
 color([.1,.6,.7])translate([0,0,explode*.45])gasket();
 color([.22,.27,.3])translate([0,0,H+explode])lid();
 color([.08,.22,.3])translate([cam[0],cam[1],H+lid_t-1.52+explode*1.3])camera_glass();
 color([.1,.6,.7])translate([cam[0],cam[1],H+lid_t-1.5-1.125+explode*1.2])camera_seal();
 color([.05,.06,.07])translate([cam[0],cam[1],H+lid_t+explode*1.5])camera_ring();
 for(i=[0:1]){
  q=buttons[i];color(i==0?[1,.32,.055]:[.07,.08,.09])translate([q[0],q[1],H+explode*1.3])button(i+1,explode==0);
  color([.15,.16,.17])translate([q[0],q[1],H-2+explode*.6])button_carrier();
 }
 color([.85,.88,.9])translate([W-27,L-33,H-.25+explode])cube([20,12,.25]);
 color([.85,.88,.9])translate([W-19,L-13,H-.25+explode])cylinder(d=10,h=.25);
 straps();
}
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
if(part=="assembly")assembly();
if(part=="exploded")assembly(42);
if(part=="section")difference(){assembly();translate([W/2,-150,-50])cube([300,400,250]);}
