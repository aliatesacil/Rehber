//Upper bound of sealed-volume growth: hull(guard + moving lid group) above the closed roof Z 9.85.
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
a=0;$fn=24;
intersection(){hull(){guard(a);pose20(a)moving20();}translate([0,0,9.85])cube([47,41,20]);}
