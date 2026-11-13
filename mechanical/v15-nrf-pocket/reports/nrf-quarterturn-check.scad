use <../rehber_nrf_pocket.scad>
angle=90;
intersection(){fixed();translate([32,11.5,0])rotate([0,0,angle])translate([-32,-11.5,0])nrf_rear();}
