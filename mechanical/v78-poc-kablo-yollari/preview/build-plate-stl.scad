// same layout without the bed, for poc78-build-plate.stl
translate([13,8,0])import("../stl/poc78-base.stl");
translate([100,8,0])import("../stl/poc78-lid-dev.stl");
translate([8,82,0])import("../stl/poc78-lid-closed.stl");
translate([100,99.4,0])import("../stl/poc78-hood.stl");
translate([100,125.4,0])import("../stl/poc78-hood.stl");
translate([152,88,0])import("../stl/poc78-drum.stl");
translate([138,82,0])import("../stl/poc78-caps.stl");
translate([165,130,0])import("../stl/poc78-shelf.stl");
translate([60,140,0])import("../stl/poc78-deck.stl");
translate([87.8,101.8,0])import("../stl/poc78-keyplate.stl");
