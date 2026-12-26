// Modüllü saatin şarj istasyonu. Ölçüleri elle değiştirmeyin: scripts/hardware/v13_station.py --cad verir.
// X: saatin kalınlığı (0 = bileğe değen yüz), Y: saatin eni, Z: yukarı. Z = 0: saatin uç yüzünün dayandığı zemin.
part = "all";      // all | base | nest | probe_docked | probe_path | probe_print
W = 40; T = 13.4; L = 59.4; BUMP = [4.3, 20.9, 1.6, 14.1, 18.1];   // saat; çıkıntı: y0, y1, z0, z1, x1
KEYS = [[29.1, 9], [29.1, 19.5]]; CON = [7.1, 29.2];                // tuş merkezleri (y, z); konnektör (x, y)
STRAP = [16.7, 42.7]; WRIST = [25, 19];
GAP = 0.5; RW = 1.6; RH = 14; FL = 3; FH = 5; TAB_CAM = 3; TAB_CON = 5;
GW = 24; GH = 42; GT = 2; GD = 8;
BX = 62; BY = 84; BZ = 22; BR = 12; SH = 1.2; REC = 0.4; MZ = -12; MD = 10;
NOSE = [15, 2]; BODY = [17, 4, 4];
FLOOR = NOSE[1] + REC - SH;                       // yuva zemini: burun kabuk + zemin içinden geçer
$fn = 48;

module rr(x, y, r) offset(r) square([x - 2 * r, y - 2 * r], center = true);
module at_base() translate([T / 2 - 4, W / 2, -FLOOR]) children();
module slot(len, wid, h) hull() for (s = [-1, 1]) translate([0, s * (len - wid) / 2, 0]) cylinder(d = wid, h = h);

module base() difference() {
  union() {
    at_base() translate([0, 0, -BZ]) difference() {
      linear_extrude(BZ) rr(BX, BY, BR);
      translate([0, 0, -SH]) linear_extrude(BZ) rr(BX - 2 * SH, BY - 2 * SH, BR - SH);
    }
    // konnektör odası: harç buraya girmez; kablo arkadan çıkar
    translate([CON[0], CON[1], -FLOOR - SH - 9]) linear_extrude(9.1) square([8 + 2 * SH, 20 + 2 * SH], center = true);
    translate([T / 2 - 4 - BX / 2 + 0.3, CON[1] - 3 - SH, -FLOOR - SH - 9]) cube([BX / 2 + CON[0] - T / 2 + 1, 6 + 2 * SH, 9.1]);
    // elle bulunan kılavuz çizgi: ön kenardan yuvaya
    translate([T + 4, W / 2 - 1, -FLOOR - 0.1]) cube([BX / 2 - 15, 2, 1.3]);
  }
  translate([CON[0], CON[1], -FLOOR - SH - 9.1]) linear_extrude(9.1) square([8, 20], center = true);
  translate([T / 2 - 4 - BX / 2 - 1, CON[1] - 3, -FLOOR - SH - 9.1]) cube([BX / 2 + CON[0] - T / 2 + 3, 6, 9.1]);
  translate([CON[0], CON[1], -FLOOR - SH - 1]) slot(NOSE[0] + 0.3, BODY[1] + 0.3, 9);
  // sıfırlama mıknatısı: yan yüzde parmakla bulunan yuvarlak çukur
  translate([T / 2 - 4, W / 2 + BY / 2 + 0.01, MZ]) rotate([90, 0, 0]) cylinder(d = MD + 0.4, h = 0.8);
}
module magnet_pad() translate([T / 2 - 4, W / 2 + BY / 2 - 0.8, MZ]) rotate([90, 0, 0]) cylinder(d = MD + 3, h = 1.0);

module wall_profile() { // iki yanda C biçimli ray; önü açık
  difference() {
    translate([-GAP - RW, -GAP - RW]) square([T + 2 * GAP + 2 * RW, W + 2 * GAP + 2 * RW]);
    translate([-GAP, -GAP]) square([T + 2 * GAP, W + 2 * GAP]);
    translate([T / 2, TAB_CAM]) square([T, W - TAB_CAM - TAB_CON]);
  }
}
module nest() difference() {
  union() {
    translate([0, 0, -FLOOR]) linear_extrude(FLOOR) translate([-GAP - RW, -GAP - RW]) square([T + 2 * GAP + 2 * RW, W + 2 * GAP + 2 * RW]);
    translate([0, 0, -0.01]) linear_extrude(RH - FH) wall_profile();
    // ağız: saat 3 mm kaçık gelse de içeri kayar
    difference() {
      hull() {
        translate([-GAP - RW, -GAP - RW, RH - FH - 0.02]) cube([T + 2 * GAP + 2 * RW, W + 2 * GAP + 2 * RW, 0.01]);
        translate([-GAP - RW, -GAP - RW - FL, RH]) cube([T + 2 * GAP + 2 * RW + FL, W + 2 * GAP + 2 * RW + 2 * FL, 0.01]);
      }
      hull() {
        translate([-GAP, -GAP, RH - FH - 0.03]) cube([T + 2 * GAP, W + 2 * GAP, 0.01]);
        translate([-GAP, -GAP - FL, RH + 0.02]) cube([T + 2 * GAP + FL, W + 2 * GAP + 2 * FL, 0.01]);
      }
      translate([T / 2, TAB_CAM, 0]) cube([T * 2, W - TAB_CAM - TAB_CON, L]);
    }
    // sırt kılavuzu: kayış halkasının içinden geçer
    translate([-GAP - GT, W / 2 - GW / 2, -FLOOR]) cube([GT, GW, GH + FLOOR - 4]);
    translate([-GAP - GT, W / 2, GH - 4.02]) rotate([0, 90, 0]) scale([4 / (GW / 2), 1, 1]) cylinder(d = GW, h = GT);
    for (y = [W / 2 - GW / 2, W / 2 + GW / 2 - 1.6]) hull() {
      translate([-GAP - GD, y, -FLOOR]) cube([GD, 1.6, 0.1]);
      translate([-GAP - GT, y, GH - 10]) cube([GT, 1.6, 0.1]);
    }
  }
  translate([CON[0], CON[1], -FLOOR - 1]) slot(NOSE[0] + 0.3, BODY[1] + 0.3, 9);
  // damla ve kırıntı kamera tarafındaki açık önden akar
  translate([3, 5, -FLOOR - 1]) cube([T + 5, CON[1] - 10 - 8, 9]);
}
// up: saatin yukarıdan inerken süpürdüğü hacim (parçalar Z yönünde kesintisiz uzatılır, adım atlanmaz)
module watch(up = 0) {
  cube([T, W, L + up]);
  translate([T - 0.01, BUMP[0], BUMP[2]]) cube([BUMP[4] - T, BUMP[1] - BUMP[0], BUMP[3] - BUMP[2] + up]);
  for (k = KEYS) hull() for (z = [0, up]) translate([T - 0.01, k[0], k[1] + z]) rotate([0, 90, 0]) cylinder(d = 8, h = 1.2);
}
module strap(up = 0) translate([0, W / 2, STRAP[0]]) {   // en küçük bilekte kapalı kayış
  h = STRAP[1] - STRAP[0] + up;
  difference() {
    translate([-WRIST[1], 0, 0]) scale([WRIST[1] + 3, WRIST[0] + 3, 1]) cylinder(r = 1, h = h);
    translate([-WRIST[1], 0, -1]) scale([WRIST[1], WRIST[0], 1]) cylinder(r = 1, h = h + 2);
    translate([-12, -50, -1]) cube([70, 100, h + 2]);
  }
  // saatin yan kenarındaki kulaktan kola inen parça (kayış sırtın önünden geçmez)
  e = WRIST[0] * sqrt(1 - pow((WRIST[1] - 12) / WRIST[1], 2));
  for (m = [0, 1]) mirror([0, m, 0]) hull() {
    translate([1, W / 2, 0]) cube([4, 3, h]);
    translate([-12.1, e, 0]) cube([0.2, 3, h]);
  }
}
module station() { base(); magnet_pad(); nest(); }

if (part == "all") station();
if (part == "base") { base(); magnet_pad(); }
if (part == "nest") nest();
if (part == "scene") { station(); color([0.2, 0.25, 0.32]) watch(); color([0.95, 0.5, 0.1]) strap(); }
if (part == "watch") { watch(); }
if (part == "strap") strap();
if (part == "probe_watch") intersection() { station(); translate([0, 0, 0.02]) watch(60); }
if (part == "probe_docked") intersection() { station(); union() { translate([0, 0, 0.02]) watch(); strap(); } }
if (part == "probe_path") intersection() { station(); translate([0, 0, 0.02]) { watch(60); strap(60); } }
if (part == "probe_print") intersection() { base(); translate([0, 0, 0.01]) nest(); }
