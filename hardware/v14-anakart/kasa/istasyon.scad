// v14 saatinin şarj istasyonu: v13 istasyonunun aynısı, v14'ün ölçüleriyle; sırtta nabız penceresinin çıkıntısı için oluk.
// Eksen v13'teki gibi: X saatin kalınlığı (0 = deriye değen yüz), Y eni, Z yukarı (saatin parmak ucu aşağıda). Ölçüler olcu.scad'dan.
include <olcu.scad>                                // önce ölçüler: v13 dosyasındaki değişkenler bunlarla hesaplanır
include <../../v13-modullu/istasyon.scad>
use <kasa.scad>
part = "none";                                     // v13 dosyası kendi parçasını çizmesin
part14 = "all";    // base | nest | probe_docked | probe_path | probe_print
W = ROOM[1] + 2 * WALL; T = ROOM[2] + LID + BACK; L = ROOM[0] + 2 * WALL;
BUMP = [18, 19, 30, 31, T];                        // v14'te kamera çıkıntısı yok
KEYS = [for (k = [KEY_READ, KEY_STOP]) [k[1] + WALL, L - WALL - k[0]]];
CON = [(PLUG[4] + PLUG[5]) / 2 + BACK, (PLUG[1] + PLUG[3]) / 2 + WALL];
STRAP = [L - WALL - LUG_X - 13, L - WALL - LUG_X + 13];
TAB_CON = 4;                                       // tırnak OKU tuşuna değmesin
MZ = -99;                                          // v14'te mıknatısla sıfırlama yok (DUR 7,5 s basılı tutulur): çukur açılmaz

EYE_Y = [EYE[1] + WALL - EYE_GLASS[1] / 2 - 1.3, EYE[1] + WALL + EYE_GLASS[1] / 2 + 1.3];
EYE_Z = L - WALL - EYE[0] - EYE_GLASS[0] / 2 - 1.3;
module nest14() difference() { nest(); translate([-GAP - 0.8, EYE_Y[0] - 1, EYE_Z - 1]) cube([2, EYE_Y[1] - EYE_Y[0] + 2, 99]); }
module sweep() {                                   // saatin yukarıdan inerken süpürdüğü hacim: gövde, tuşlar, pencere, kulaklar, kayış
  watch(60); strap(60);
  translate([-RING, EYE_Y[0], EYE_Z]) cube([RING + 1, EYE_Y[1] - EYE_Y[0], 60]);
  z = L - WALL - LUG_X - LUG_GAP / 2 - LUG_T;
  for (y = [-BAR_OUT - LUG_R, W - 1]) translate([BAR_Z - LUG_R + BACK, y, z]) cube([LUG_TOP + LUG_R, BAR_OUT + LUG_R + 1, 60]);
}
module real() multmatrix([[0, 0, 1, BACK], [0, 1, 0, WALL], [-1, 0, 0, L - WALL], [0, 0, 0, 1]]) { shell(); back(); }
if (part14 == "base") base();
if (part14 == "nest") nest14();
if (part14 == "all") { base(); nest14(); }
if (part14 == "probe_docked") intersection() { union() { base(); nest14(); } translate([0, 0, 0.02]) { real(); strap(); } }
if (part14 == "probe_path") intersection() { union() { base(); nest14(); } translate([0, 0, 0.02]) sweep(); }
if (part14 == "probe_print") intersection() { base(); translate([0, 0, 0.01]) nest14(); }
