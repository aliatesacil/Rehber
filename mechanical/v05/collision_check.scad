// Only zero-volume PCB support and battery locator contact faces are expected.
// Does not include wiring, adhesives, fasteners or measured component tolerances.
use <rehber_sealed.scad>
intersection(){
 electronics();
 union(){base();carrier();translate([0,0,44])lid();for(q=[[21,22],[21,73]])translate([q[0],q[1],42])button_carrier();}
}
