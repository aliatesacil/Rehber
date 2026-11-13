// Split blind endshrouds with typed annular membrane bond. NOMINALSTUDYONLY.
// Shaft ends closed; servo drive/cableport,fixing/seal/tolerances/force stillpending.
use <../v16-servo-spec/rehber_servo_spec.scad>
part="assembly";angle=0;$fn=48;
A=[[22.85, 22.0, 9.3], [46.0, 22.0, 9.3], [46.0, 22.7, 9.325], [46.0, 22.7, 9.325], [46.0, 40.0, 9.75], [22.85, 40.0, 9.75], [22.85, 22.7, 9.325], [22.85, 22.7, 9.325]];B=[[22.95, 25.05, 9.8], [45.25, 25.05, 9.8], [45.25, 25.8, 9.8], [45.25, 25.8, 3.6], [45.25, 39.45, 3.6], [22.95, 39.45, 3.6], [22.95, 25.8, 3.6], [22.95, 25.8, 9.8]];

function rot(v,a)=[v[0],25.1+(v[1]-25.1)*cos(a)-(v[2]-6.35)*sin(a),6.35+(v[1]-25.1)*sin(a)+(v[2]-6.35)*cos(a)];
module film_triangle(a,b,c){hull(){for(v=[a,b,c])translate(v)sphere(r=.05,$fn=16);}}
module raw_pane(i,a){j=(i+1)%len(A);film_triangle(A[i],A[j],rot(B[j],a));film_triangle(A[i],rot(B[j],a),rot(B[i],a));}
module raw_guard(a=angle){union(){for(i=[0:len(A)-1])raw_pane(i,a);}}
module axial(x0,x1,r){translate([x0,25.1,6.35])rotate([0,90,0])cylinder(r=r,h=x1-x0);}
module cup_left(){difference(){axial(21.05,23.00,3.45);axial(21.25,23.01,3.15);}}
module cup_right(){difference(){axial(45.20,46.9,3.45);axial(45.19,46.7,3.15);}}
module cups(){cup_left();cup_right();}
module lower_cups(){intersection(){cups();translate([0,0,0])cube([47,41,6.35]);}}
module upper_cups(){difference(){cups();translate([0,0,0])cube([47,41,6.35]);}}
// Covers removed with staticroof;pre-threadedcarrier/pin lowered fromabove.
// Existing guides/keepers remainseparate,not removed or suppressed forfit.
module lower_polymer(){union(){base_assembly();lower_cups();}}
module upper_polymer(){union(){roof();difference(){upper_cups();base_assembly();keeper_left();keeper_right();}}}
module new_polymer(){lower_polymer();upper_polymer();}
module new_fixed(){new_polymer();rear_plate();rear_bond();rear_insulation();front_plate();front_bond();front_insulation();}
module cut_holes(r=3.35){axial(21,23.3,r);axial(45,47.1,r);}
// Co-moving composite flange allocation; adhesive chemistry/retention unresolved.
BI=[[23.35,25.20,9.8],[44.85,25.20,9.8],[45.05,25.8,9.8],[45.05,25.8,3.6],[44.85,39.25,3.6],[23.35,39.25,3.6],[23.15,25.8,3.6],[23.15,25.8,9.8]];
module flanges(){for(i=[0:len(B)-1])let(j=(i+1)%len(B)){film_triangle(B[i],B[j],BI[j]);film_triangle(B[i],BI[j],BI[i]);}}
module trimmed_flanges(){difference(){flanges();cut_holes();}}
module new_carrier(){difference(){intersection(){carrier();translate([23.15,-1,-1])cube([21.90,43,30]);}trimmed_flanges();}}
module new_moving(){new_carrier();camera();glass();}
module guard(a=angle){difference(){union(){raw_guard(a);pose(a)flanges();}cut_holes();}}
// ONLYthis0.10mm radial annulus is the planned interface. ElsewherecontactsFAIL.
module collar_bond_zone(){difference(){union(){axial(21.05,23.00,3.45);axial(45.20,46.9,3.45);}cut_holes(3.35);}}
// Fullwitness extendsbeyondaxialcovers;doesnotpre-clip unsupportedseamregions.
module witness(w=.01){difference(){cut_holes(3.35+w);cut_holes(3.35);}}
module unbacked_edge(a=angle){difference(){intersection(){raw_guard(a);witness();}union(){new_fixed();keeper_left();keeper_right();}}}
module unintended_fixed_contact(a=angle){intersection(){guard(a);difference(){union(){new_fixed();keeper_left();keeper_right();}collar_bond_zone();}}}
module bond_contact(a=angle){intersection(){guard(a);new_fixed();collar_bond_zone();}}
if(part=="cup_left")cup_left();
if(part=="cup_right")cup_right();
if(part=="cups")cups();
if(part=="lower_cups")lower_cups();
if(part=="upper_cups")upper_cups();
if(part=="lower_polymer")lower_polymer();
if(part=="upper_polymer")upper_polymer();
if(part=="polymer_fixed")new_polymer();
if(part=="fixed")new_fixed();
if(part=="raw_guard")raw_guard();
if(part=="guard")guard();
if(part=="collar_bond_zone")collar_bond_zone();
if(part=="bond_contact")bond_contact();
if(part=="unbacked_edge")unbacked_edge();
if(part=="unintended_fixed_contact")unintended_fixed_contact();
if(part=="guard_moving")intersection(){guard();pose(angle)new_moving();}
if(part=="guard_pin")intersection(){guard();pin();}
if(part=="guard_sector")intersection(){guard();sector_reservation();}
if(part=="guard_BAT")intersection(){guard();battery();}
if(part=="guard_servo")intersection(){guard();servo_reservation();}
if(part=="cup_moving")intersection(){cups();pose(angle)new_moving();}
if(part=="cup_pin")intersection(){cups();pin();}
if(part=="cup_sector")intersection(){cups();sector_reservation();}
if(part=="cup_BAT")intersection(){cups();battery();}
if(part=="cup_servo")intersection(){cups();servo_reservation();}
if(part=="keeper_base")intersection(){lower_polymer();union(){keeper_left();keeper_right();}}
if(part=="roof_base")intersection(){upper_polymer();lower_polymer();}
if(part=="roof_keepers")intersection(){upper_polymer();union(){keeper_left();keeper_right();}}
if(part=="insertion")intersection(){lower_polymer();translate([0,0,angle])union(){pose(0)new_moving();pin();}}
if(part=="closed_body"){new_fixed();keeper_left();keeper_right();servo();battery();nrf_rear();pose(0)new_moving();pin();guard(0);}
if(part=="assembly"){color([.4,.5,.6,.2])new_fixed();color([.2,.5,.8])pose(angle)new_moving();color([1,.4,.2,.5])guard();color([.7,.3,.5])cups();}

if(part=="flanges")trimmed_flanges();
if(part=="carrier")new_carrier();
if(part=="moving")pose(angle)new_moving();
