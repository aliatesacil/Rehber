// REHBER v0.2 GPS strap pod; concept only, verify with real parts before printing.
// 50x50x1 PCB, SAM-M10Q maximum height 6.8. Ground toward skin, patch toward sky.
// Lid inner surface z=17, PCB top z=4.2 -> >=6 mm air above highest patch.
$fn=40;
part="assembly"; // [base,lid,assembly]
module rounded(size,r=3){hull()for(x=[r,size[0]-r])for(y=[r,size[1]-r])translate([x,y,0])cylinder(r=r,h=size[2]);}
module base(){
 difference(){rounded([58,58,17]);translate([2,2,2])rounded([54,54,16],2);
  translate([23,55,4])cube([12,5,4]); // flexible five-wire cable, add strain relief
 }
 // Edge ledges; board has no mounting holes. Insulating supports, no metal near patch.
 for(x=[3,53])translate([x,4,2])cube([2,50,1.2]);
 for(y=[-7,58])difference(){translate([15,y,0])rounded([28,7,4],2);translate([19,y+2,-1])cube([20,3,6]);}
}
module lid(){rounded([58,58,2]);
 translate([29,29,2])linear_extrude(.5)text("GPS",size=5,halign="center",valign="center");
}
if(part=="base")base();
if(part=="lid")lid();
if(part=="assembly"){
 color([.1,.35,.45,.5])base();
 color("green")translate([4,4,3.2])cube([50,50,1]);
 color("wheat")translate([21.25,21.25,4.2])cube([15.5,15.5,6.8]);
 color([.1,.35,.45,.3])translate([0,0,17])lid();
}
// Retain lid externally with nonmetallic tape for bench prototypes; no sealed/snap fit claim.
