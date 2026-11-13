// V16: conservative6.5mm servo envelope and LOCAL thin front steel roof study.
// Full310 PCB, supplier tolerances, bond, guard/linkage and physical tests pending.
// Electronics/battery rerouting, rated dynamic flex and protective bellows are pending.
use <../v11/rehber_mini.scad>
$fn=48;
part="assembly"; angle=0; show_strap=true;
W=47; L=41; D=9.85;
hinge=[23,25.1,6.35];
module rounded(w,l,h,r){linear_extrude(h) hull() for(x=[r,w-r]) for(y=[r,l-r]) translate([x,y]) circle(r=r);}
module sweep_well(){translate([22.65,21.8,3.3])cube([23.55,18.4,25]);}
module base(){difference(){
 rounded(W,L,9.25,5);
 translate([1,1,1])rounded(45,39,9,4);
 sweep_well();
 // Only a local rear recess; the remaining polymer floor stays1mm.
 translate([23,3,-.1])cube([18,17,.532]);
 translate([25,5,-.1])cube([14,13,1.11]);
 for(x=[-.1,45.9])translate([x,19.5,1.5])cube([1.2,2,1]);
}}
module front_patch_outline(h){intersection(){rounded(W,L,h,5);translate([22.3,2.1,0])cube([24.2,18,h]);}}
module front_bay(z,h){translate([23.3,3.1,z])cube([22.2,16,h]);}
module roof(){difference(){
 translate([0,0,9.25])rounded(W,L,.6,5);sweep_well();
 // Hole above servo; bond flange recessed to9.568mm.
 front_bay(9.2,1);
 translate([0,0,9.568])front_patch_outline(.4);
}}
module front_plate(){translate([0,0,9.70])front_patch_outline(.15);}
module front_bond(){difference(){translate([0,0,9.568])front_patch_outline(.132);front_bay(9.56,.15);}}
module front_insulation(){front_bay(9.63,.07);}
// Documentary parent check only:6.5mm at oldZ3 clashes with old roof.
module legacy_height_collision(){intersection(){translate([23.8,3.6,3])cube([21.2,15,6.5]);difference(){translate([0,0,9.25])rounded(W,L,.6,5);sweep_well();}}}
module servo(){translate([23.8,3.6,2.95])cube([21.2,15,6.5]);}
module battery(){translate([1.9,3.1,1.2])cube([19,28,7.1]);}
// All servo mounting tabs, output geometry and lead paths require supplier drawings.
module servo_reservation(){translate([23.3,3.1,2.85])cube([22.2,16,6.75]);}
module pcb_plane(){translate([1.5,1.5,2.15])rounded(44,38,.6,3.5);}
module pose(a=angle){translate(hinge)rotate([a,0,0])translate([-hinge[0],-hinge[1],-hinge[2]])children();}
module carrier(){difference(){union(){
 translate([23,25.1,3.65])rounded(22.2,14.3,6.2,.5);
 translate([23,25.1,6.35])rotate([0,90,0])cylinder(r=1.05,h=22.2);
 }
 // Camera box clearance and optical opening. Lens/FFC centers not yet sourced.
 translate([23.45,26.35,4.15])cube([21.3,12.6,5.41]);
 translate([23.45,26.35,9.5])rounded(21.3,12.6,.5,.2);
 translate([22.9,25.1,6.35])rotate([0,90,0])cylinder(d=1.4,h=22.4);
}}
module camera(){translate([23.5,26.4,4.15])cube([21.2,12.5,5.3]);}
module glass(){translate([23.45,26.35,9.55])rounded(21.3,12.6,.3,.2);}
module moving(){carrier();camera();glass();}
module pin(){translate([21.55,25.1,6.35])rotate([0,90,0])cylinder(d=1.2,h=24.9);}
// Both support feet overlap the retained case floor by0.1mm. The old left
// bearing floated inside the hollow case; these are genuinely connected solids.
module bearing_block(x,w){difference(){
 translate([x,23.95,5.2])cube([w,2.3,2.3]);
 translate([x-.01,25.1,6.35])rotate([0,90,0])cylinder(d=1.4,h=w+.02);
 translate([x-.01,24.4,6.35])cube([w+.02,1.4,3.1]);
}}
module support_feet(){
 hull(){translate([21.3,23.5,.9])cube([1.4,3.2,1.1]);
        translate([21.3,23.95,5.18])cube([.9,2.3,.12]);}
 translate([45.5,23.95,.9])cube([1,2.3,4.4]);
}
// Separate left keeper drops into an open-top keyway after pin insertion.
// The static roof captures it vertically once securely assembled. Roof fastening,
// tolerances, thin walls and retention forces are NOT physically qualified.
module keeper_left(){difference(){
 translate([21.35,24.45,6.35])cube([.8,1.3,2.75]);
 translate([21.34,25.1,6.35])rotate([0,90,0])cylinder(d=1.4,h=.82);
}}
// Nominal guide with open top; static roof must retain keeper. Force/fastening unknown.
module keeper_keyway(){difference(){
 union(){
  translate([21.05,23.7,.9])cube([.25,2.8,8.2]);
  for(y=[23.7,26.25])translate([21.05,y,.9])cube([1.15,.25,8.2]);
 }
 translate([21,24.3,5.55])cube([.31,1.6,3.8]);
}}
module keeper_right(){difference(){
 translate([45.5,24.45,6.35])cube([1.17,1.3,2.75]);
 translate([45.49,25.1,6.35])rotate([0,90,0])cylinder(d=1.4,h=1.24);
}}
module bearings(){bearing_block(21.3,.9);bearing_block(45.5,1);support_feet();keeper_keyway();}
module base_assembly(){difference(){
 union(){base();bearings();}
 // A single coaxial blind passage also clears the existing right case wall.
 // Pin endpoints21.55/46.45. Left housing gap0.25mm;right body gap0.27mm nominal.
 translate([21.30,25.1,6.35])rotate([0,90,0])cylinder(d=1.4,h=25.42);
 // Open the right case-wall saddle too, so the pre-threaded carrier+pin can
 // be lowered from above before either keeper and the static roof are fitted.
 translate([45.49,24.4,6.35])cube([1.23,1.4,3.1]);
 // Separate keeper:0.05mm nominal guide clearance, floor seat at5.2mm.
 // Keeper fits the open saddle with0.05mm nominal clearance per side.
}}
module polymer_fixed(){base_assembly();roof();}
module rear_plate(){translate([23,3,0])rounded(18,17,.3,.6);}
module rear_bond(){difference(){translate([23,3,.3])rounded(18,17,.132,.6);translate([25,5,.29])cube([14,13,.16]);}}
module rear_insulation(){translate([25,5,.3])cube([14,13,.07]);}
// Native module pocket assembly allocation: package maximum+solder assumption.
module nrf_rear(){translate([25.9,5.9,.7])cube([12.2,11.2,1.45]);}
module main_pcb_patch(){translate([25,5,2.15])cube([14,13,.6]);}
module ground_shadow(){translate([25.648,5.648,2.75])cube([12.704,11.704,.01]);}
module fixed(){polymer_fixed();rear_plate();rear_bond();rear_insulation();front_plate();front_bond();front_insulation();}
// Nominal pulley swept envelope; actual cable/clutch and bellows are not modeled as solids.
module sector_reservation(){translate([22.7,25.1,6.35])rotate([0,90,0])cylinder(r=3,h=.25);}
module assembly(){
 color([.23,.28,.32,.5])base();color([.28,.32,.36,.8])roof();color([.72,.76,.82])front_plate();
 color([.05,.55,.35,.25])pcb_plane();
 color([1,.48,.08])servo();color([.3,.7,.4])battery();color([.7,.75,.8])rear_plate();color([.8,.3,.6])nrf_rear();color([.75,.78,.8])pin();color("Silver")bearings();
 color([.8,.2,.5]){keeper_left();keeper_right();}
 pose(){color([.1,.55,.8])carrier();color([.1,.12,.14])camera();color([.15,.8,.95,.6])glass();}
 if(show_strap)straps();
}
if(part=="assembly")assembly();
if(part=="fixed")fixed();
if(part=="base")base();
if(part=="roof")roof();
if(part=="servo")servo();
if(part=="servo_reservation")servo_reservation();
if(part=="carrier")pose()carrier();
if(part=="camera")pose()camera();
if(part=="moving")pose()moving();
if(part=="closed_body") {fixed();keeper_left();keeper_right();servo();battery();nrf_rear();pose(0)moving();pin();}
if(part=="open_body") {fixed();keeper_left();keeper_right();servo();battery();nrf_rear();pose(45)moving();pin();}
if(part=="moving_fixed_collision")intersection(){pose()moving();fixed();}
if(part=="moving_servo_collision")intersection(){pose()moving();servo_reservation();}
if(part=="sector_fixed_collision")intersection(){sector_reservation();fixed();}
if(part=="section")difference(){assembly();translate([-80,-80,-1])cube([300,100.5,50]);}

if(part=="pin")pin();
if(part=="supports")bearings();
if(part=="pin_fixed_collision")intersection(){pin();fixed();}
if(part=="keeper_left")keeper_left();
if(part=="keeper_right")keeper_right();
if(part=="base_assembly")base_assembly();
if(part=="pin_keeper_collision")intersection(){pin();union(){keeper_left();keeper_right();}}
if(part=="keeper_base_collision")intersection(){base_assembly();union(){keeper_left();keeper_right();}}
if(part=="insertion_collision")intersection(){base_assembly();translate([0,0,angle])union(){pose(0)moving();pin();}}

if(part=="battery")battery();
if(part=="battery_fixed_collision")intersection(){battery();fixed();}
if(part=="battery_servo_collision")intersection(){battery();servo_reservation();}
if(part=="battery_pin_collision")intersection(){battery();pin();}
if(part=="battery_keeper_collision")intersection(){battery();union(){keeper_left();keeper_right();}}
if(part=="battery_moving_collision")intersection(){battery();pose()moving();}
if(part=="servo_fixed_collision")intersection(){servo_reservation();fixed();}
if(part=="servo_pin_collision")intersection(){servo_reservation();pin();}

if(part=="rear_plate")rear_plate();
if(part=="rear_bond")rear_bond();
if(part=="rear_insulation")rear_insulation();
if(part=="nrf_rear")nrf_rear();
if(part=="main_pcb_patch")main_pcb_patch();
if(part=="ground_shadow")ground_shadow();
if(part=="polymer_fixed")polymer_fixed();
if(part=="nrf_fixed_collision")intersection(){nrf_rear();fixed();}
if(part=="nrf_pcb_collision")intersection(){nrf_rear();main_pcb_patch();}
if(part=="nrf_battery_collision")intersection(){nrf_rear();battery();}
if(part=="nrf_servo_collision")intersection(){nrf_rear();servo_reservation();}
if(part=="nrf_moving_collision")intersection(){nrf_rear();pose()moving();}
if(part=="plate_polymer_collision")intersection(){rear_plate();polymer_fixed();}
if(part=="bond_polymer_collision")intersection(){rear_bond();polymer_fixed();}
if(part=="insulation_polymer_collision")intersection(){rear_insulation();polymer_fixed();}
if(part=="rear_stack"){rear_plate();rear_bond();rear_insulation();nrf_rear();main_pcb_patch();}

if(part=="front_plate")front_plate();
if(part=="front_bond")front_bond();
if(part=="front_insulation")front_insulation();
if(part=="legacy_height_collision")legacy_height_collision();
if(part=="front_plate_polymer_collision")intersection(){front_plate();polymer_fixed();}
if(part=="front_bond_polymer_collision")intersection(){front_bond();polymer_fixed();}
if(part=="front_insulation_polymer_collision")intersection(){front_insulation();polymer_fixed();}
if(part=="servo_PCB_collision")intersection(){servo_reservation();main_pcb_patch();}
