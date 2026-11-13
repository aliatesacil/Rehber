use <rehber_sealed.scad>
intersection(){electronics_local();union(){base_local();carrier_local();translate([0,0,42])lid_local();for(q=[[21,22],[21,73]])translate([q[0],q[1],40])button_carrier();}}
