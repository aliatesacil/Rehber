// v74 build plate: all printed parts, print orientation, 220 x 220 bed
color([.85,.85,.85])translate([0,0,-1])cube([220,220,1]);
color([.25,.28,.32])translate([13,8,0])import("../stl/poc74-base.stl");
color([.35,.4,.45])translate([100,8,0])import("../stl/poc74-lid-dev.stl");
color([.35,.4,.45])translate([8,82,0])import("../stl/poc74-lid-closed.stl");
color([.95,.45,.1])translate([100,99.4,0])import("../stl/poc74-hood.stl");
color([.95,.45,.1])translate([100,125.4,0])import("../stl/poc74-hood.stl");
color([.18,.42,.7])translate([152,88,0])import("../stl/poc74-drum.stl");
color([.95,.45,.1])translate([138,82,0])import("../stl/poc74-caps.stl");
color([.55,.6,.65])translate([165,130,0])import("../stl/poc74-shelf.stl");
