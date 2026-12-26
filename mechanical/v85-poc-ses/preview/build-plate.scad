// v85 build plate (microphone variant; layout as v82 rev8): aligned with print_check_poc82.py PLATE layout, centered on a 200 x 200 bed
color([.85,.85,.85])translate([0,0,-1])cube([200,200,1]);
color([.25,.28,.32])translate([26.75,20.50,0])import("../stl/poc85-base.stl");
color([.35,.4,.45])translate([108.95,20.50,0])import("../stl/poc85-lid-dev.stl");
color([.35,.4,.45])translate([20.95,90.50,0])import("../stl/poc85-lid-closed.stl");
color([.55,.6,.65])translate([95.65,71.30,0])import("../stl/poc85-shelf.stl");
color([.55,.6,.65])translate([139.65,70.80,0])import("../stl/poc85-deck.stl");
color([.95,.45,.1])translate([97.95,153.10,0])import("../stl/poc85-hood.stl");
color([.95,.45,.1])translate([137.95,153.10,0])import("../stl/poc85-hood.stl");
color([.95,.45,.1])translate([-30.30,156.30,0])import("../stl/poc85-caps.stl");
color([.55,.6,.65])translate([-7.25,157.30,0])import("../stl/poc85-keyplate.stl");
color([.55,.6,.65])translate([34.35,140.70,0])import("../stl/poc85-adasup.stl");
color([.18,.42,.7])translate([90.45,170.00,0])import("../stl/poc85-drum.stl");
color([.55,.6,.65])translate([87.25,221.00,0])import("../stl/poc85-batret.stl");
