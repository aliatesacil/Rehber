// Added material only: co-moving seam bead. No physical seal/force claim.
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
$fn=48;
seam_B38=[[22.95, 25.05, 9.8], [45.25, 25.05, 9.8], [45.25, 25.8, 9.8], [45.25, 25.8, 3.6], [45.25, 39.45, 3.6], [22.95, 39.45, 3.6], [22.95, 25.8, 3.6], [22.95, 25.8, 9.8]];
module seam_bead38(){union(){for(i=[0:len(seam_B38)-1])hull(){for(j=[i,(i+1)%len(seam_B38)])translate(seam_B38[j]+[0,0,-.01])sphere(r=.055,$fn=16);}for(i=[4,5])translate(seam_B38[i]+[0,0,-.03])sphere(r=.08,$fn=24);}}
module guard38(a=0){difference(){union(){guard(a);pose(a)seam_bead38();}cut_holes();}}
