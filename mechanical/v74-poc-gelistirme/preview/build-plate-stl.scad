// same layout without the bed, for poc74-build-plate.stl
translate([13,8,0])import("../stl/poc74-base.stl");
translate([100,8,0])import("../stl/poc74-lid-dev.stl");
translate([8,82,0])import("../stl/poc74-lid-closed.stl");
translate([100,99.4,0])import("../stl/poc74-hood.stl");
translate([100,125.4,0])import("../stl/poc74-hood.stl");
translate([152,88,0])import("../stl/poc74-drum.stl");
translate([138,82,0])import("../stl/poc74-caps.stl");
translate([165,130,0])import("../stl/poc74-shelf.stl");
