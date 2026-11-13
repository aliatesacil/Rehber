use <../../../../../mechanical/v16-servo-spec/rehber_servo_spec.scad>
part="pcb";module study(){translate([4,33,0])cube([15,6,3.5]);}
if(part=="pcb")intersection(){study();pcb_plane();}
if(part=="floor")intersection(){study();base_assembly();}
if(part=="BAT")intersection(){study();battery();}
if(part=="camera")intersection(){study();moving();}
if(part=="servo")intersection(){study();servo_reservation();}
