// Ucuz sürümün arka kapağı: kasa.scad'daki kapağın aynısı, nabız penceresi ve deriye değen bileziği yok. Üst kabuk, kalıp ve istasyon değişmez.
include <../kasa/kasa.scad>
part = "none";                                     // kasa.scad kendi parçasını çizmesin
part_e = "back";    // back | probe_shell | probe_parts
module plain() union() {
  difference() { back(); translate([0, 0, -BACK - 9]) linear_extrude(9) square(999, center = true); }                                      // bilezik
  translate([PULSE[0] - 1, PULSE[1] - 1, -BACK]) cube([PULSE[2] - PULSE[0] + 2, PULSE[3] - PULSE[1] + 2, BACK]);    // pencere, yonga ve regülatör çukurları dolar
}
if (part_e == "back") plain();
if (part_e == "probe_shell") intersection() { shell(); plain(); }
if (part_e == "probe_parts") intersection() { plain(); union() { for (i = [0 : len(PARTS) - 4]) box_part(PARTS[i], SWELL); camera(); led(); } }    // son üçü nabız kartınındır
