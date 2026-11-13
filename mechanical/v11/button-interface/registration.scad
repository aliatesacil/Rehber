// Diagnostic from native PCB. NOT printable actuators or qualified assembly.
$fn=64;part="switches";
module switches(){
translate([20.477,35.881,3.2])rotate([0,0,-0.0])translate([-1.6,-.95,0])cube([3.2,1.9,.6]);
translate([43.327,25.623,3.2])rotate([0,0,-90.0])translate([-1.6,-.95,0])cube([3.2,1.9,.6]);
}
module direct_paths(){
translate([20.477,35.881,3.8])cylinder(d=1,h=5.45); translate([20.477,35.881,9.25])cylinder(d=5,h=.6);
translate([43.327,25.623,3.8])cylinder(d=1,h=5.45); translate([43.327,25.623,9.25])cylinder(d=5,h=.6);
}
if(part=="switches")switches();
if(part=="direct_paths")direct_paths();
