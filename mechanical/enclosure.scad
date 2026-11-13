// REHBER v0.2 parametric concept enclosure, mm.
// F6 then export STL for individual parts. Verify against purchased headers,
// battery, switch and USB plug before printing. No waterproofing claim.
$fn=48;
part="base"; // [base,lid,button,motor_pod,assembly]
pcb=[42,51,1]; outer=[50,59,24];wall=2;pcb_z=10;clearance=.35;
module rounded_box(size,r=3){hull()for(x=[r,size[0]-r])for(y=[r,size[1]-r])translate([x,y,0])cylinder(r=r,h=size[2]);}
module base(){difference(){
 rounded_box(outer);
 translate([wall,wall,wall])rounded_box([outer[0]-2*wall,outer[1]-2*wall,outer[2]],2);
 // USB opening facing board top: final height depends on socket stack.
 translate([18,-1,16])cube([14,wall+2,7]);
 // Side slide switch slot. Board SW1=(5,19), rotated 90 degrees.
 translate([-1,17,9])cube([wall+2,13,7]);
 // GNSS five-wire cable exit, provide soft strain relief.
 translate([20,outer[1]-wall,12])cube([10,wall+2,4]);
 // Motor wire exits to strap pockets.
 for(x=[-1,outer[0]-wall])translate([x,25,9])cube([wall+2,4,3]);
 }
 // Side support rails only: no board mounting holes.
 for(x=[4,45])translate([x,5,pcb_z-1])cube([1,49,1]);
 // Battery locator: lower half only, away from antenna under module.
 translate([8,31,2])cube([1,24,5]);translate([41,31,2])cube([1,24,5]);
 // External 20 mm strap slots, 4 mm bars; print with suitable support.
 for(y=[-7,59])difference(){translate([11,y,0])rounded_box([28,7,4],2);translate([15,y+2,-1])cube([20,3,6]);}
}
module lid(){difference(){union(){rounded_box([50,59,2],3);translate([2+clearance,2+clearance,-2])difference(){rounded_box([46-2*clearance,55-2*clearance,2],2);translate([1.2,1.2,-.1])rounded_box([43.6-2*clearance,52.6-2*clearance,2.2],1);}}
 // Through holes for retained separate plungers, SW2/SW3 PCB + (4,4) offset.
 for(x=[15,35])translate([x,50,-3])cylinder(d=7,h=6);
 }
 // Raised labels: one dot READ, two dots STOP, plus text for assembly.
 translate([15,43,2])sphere(r=.8);for(x=[34,36])translate([x,43,2])sphere(r=.8);
 translate([25,18,2])linear_extrude(.5)text("REHBER",size=4,halign="center");
}
module button(){cylinder(d=9,h=1);translate([0,0,1])cylinder(d=6.5,h=12);}
module motor_pod(){difference(){rounded_box([15,16,6],3);translate([7.5,8,1])cylinder(d=8.5,h=6);translate([6,-1,1])cube([3,7,3]);}for(y=[-4,16])translate([0,y,0])cube([15,4,1]);}
if(part=="base")base();
if(part=="lid")lid();
if(part=="button")button();
if(part=="motor_pod")motor_pod();
if(part=="assembly"){
 color("Teal")base();color([.7,.8,.8,.4])translate([0,0,26])lid();
 color("green")translate([4,4,pcb_z])cube(pcb);
 color("silver")translate([9,32,2])cube([30,23,6]);
 color("black")translate([16.1,4.5,pcb_z+6])cube([17.8,21,2]);
}
