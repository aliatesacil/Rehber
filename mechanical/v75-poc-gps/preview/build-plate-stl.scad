// same layout without the bed, for poc75-build-plate.stl
translate([13,8,0])import("../stl/poc75-base.stl");
translate([100,8,0])import("../stl/poc75-lid-dev.stl");
translate([8,82,0])import("../stl/poc75-lid-closed.stl");
translate([100,99.4,0])import("../stl/poc75-hood.stl");
translate([100,125.4,0])import("../stl/poc75-hood.stl");
translate([152,88,0])import("../stl/poc75-drum.stl");
translate([138,82,0])import("../stl/poc75-caps.stl");
translate([165,130,0])import("../stl/poc75-shelf.stl");
translate([60,140,0])import("../stl/poc75-deck.stl");
