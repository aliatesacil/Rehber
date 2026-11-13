// Sliding spring clutch CANDIDATE, not a calibrated human force limit.
// Input and output have no rigid X link; only two normal friction contacts.
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
part="assembly";angle=0;drive_x=undef;$fn=32;
input_min=30.5;input_max=39.5;
leaf_E=185000;leaf_b=1.5;leaf_t=.10;leaf_L=2.0;
normal_target=.625;
leaf_k=leaf_E*leaf_b*pow(leaf_t,3)/(4*pow(leaf_L,3));
preload_delta=normal_target/leaf_k;
root_z=8.10-preload_delta;
function output_x21(a)=34+3*a*PI/180;
function live_input21(a)=is_undef(drive_x)?output_x21(a):drive_x;
function lift21(s)=preload_delta*s*s*(3*leaf_L-s)/(2*pow(leaf_L,3));
module xextrude21(x,width){translate([x,0,0])multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]])linear_extrude(height=width)children();}
module spring21(x,span=0,loaded=true){
 p=[for(i=[0:24])let(s=leaf_L*i/24)[19.2+s,root_z+(loaded?lift21(s):0)]];
 union(){
  xextrude21(x-leaf_b/2,leaf_b+span)polygon(concat(p,[for(i=[24:-1:0])[p[i][0],p[i][1]+leaf_t]]));
  translate([x-.95,18.8,root_z])cube([1.9+span,.35,leaf_t]);
  translate([x-.75,19.15,root_z])cube([1.5+span,.05,leaf_t]);
 }
}
module frame21(x,span=0){difference(){union(){
 translate([x-.75,8,9.45])cube([1.5+span,10.95,.10]);
 translate([x-.75,18.8,7.5])cube([1.5+span,.15,2.05]);
 translate([x-1.2,18.7,7.5])cube([2.4+span,3.4,.15]);
 translate([x-1.2,18.7,7.65])cube([2.4+span,.5,.65]);
 }
 // Root and matched upper/lower packing are inserted before a future
 // retainer is fitted. Retention/assembly process is NOT qualified here.
 translate([x-.975,18.8,7.90])cube([1.95+span,.35,.32]);
 translate([x-.775,19.15,7.90])cube([1.55+span,.06,.32]);
}}
module root_pack21(x,span=0){
 translate([x-.95,18.8,7.90])cube([1.9+span,.35,root_z-7.90]);
 translate([x-.95,18.8,root_z+leaf_t])cube([1.9+span,.35,8.22-root_z-leaf_t]);
}
module lower_shoe21(x,span=0){translate([x-.6,21.05,7.65])cube([1.2+span,.3,.15]);}
module upper_shoe21(x,span=0){difference(){
 translate([x-.6,21.05,7.90])cube([1.2+span,.3,.20]);
 spring21(x,span,true);
}}
module input21(x,span=0){frame21(x,span);root_pack21(x,span);spring21(x,span,true);lower_shoe21(x,span);upper_shoe21(x,span);}
module output21(a=angle,span=0){x=output_x21(a);union(){
 translate([x-7,21,7.8])cube([14+span,.9,.1]);
 translate([x-.75,21,7.8])cube([1.5+span,4.1,.1]);
 hull(){translate([x,25.1,7.18])cylinder(d=.25,h=.72);translate([x+span,25.1,7.18])cylinder(d=.25,h=.72);}
}}
// Extruded/sliding primitives retain their actual cross sections. The entire
// root block is additionally filled as a CONSERVATIVE superset: translating
// a pocketed block is not the same as extending its pocket. No contact gap at
// the output rail is filled or removed by this construction.
module input_sweep21(){union(){input21(input_min,input_max-input_min);
 translate([input_min-1.2,18.7,7.65])cube([2.4+input_max-input_min,.5,.65]);}}
module output_sweep21(){output21(0,output_x21(45)-output_x21(0));}
module moving21(){import("../v20-helical-drive/stl/carrier-final.stl");cam();camera();glass();}
module fixed21(){new_fixed();keeper_left();keeper_right();}
module assembly21(){
 color([.6,.65,.7,.12])fixed21();
 color([.3,.55,.8,.35])pose20(angle)moving21();
 color([.8,.45,.15])input21(live_input21(angle));
 color([.1,.65,.65])output21(angle);
 color([.6,.6,.6,.2])servo();color([.3,.7,.3,.2])battery();pin();
 color([.8,.4,.5,.2])guard(angle);
}
if(part=="assembly")assembly21();
if(part=="input")input21(live_input21(angle));
if(part=="frame")frame21(live_input21(angle));
if(part=="spring_loaded")spring21(live_input21(angle));
if(part=="spring_free")spring21(live_input21(angle),0,false);
if(part=="root_pack")root_pack21(live_input21(angle));
if(part=="lower_shoe")lower_shoe21(live_input21(angle));
if(part=="upper_shoe")upper_shoe21(live_input21(angle));
if(part=="output")output21(angle);
if(part=="input_sweep")input_sweep21();
if(part=="output_sweep")output_sweep21();
