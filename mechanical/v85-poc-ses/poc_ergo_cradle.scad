// REHBER PoC (v82 / v85) Ergonomik Kavisli Önkol Beşiği — 10 Aralık 2026
//
// Amaç: Düz tabanlı (70 × 63 mm) PoC kasasını bilek yerine önkola (bilek çizgisinin 6–8 cm yukarısı)
// kavisli, sallanmayan ve cilde eşit basan bir tabanla oturtmak. v82 ve v85 kasalarına birebir uyar.
//
// Özellikler:
//   - Önkol sırtına oturan kavisli alt yüz (varsayılan r_arm = 46 mm; parametreyle 36–56 mm, assert ile sınırlı)
//   - Yanlarda pah (CHAMFER_DEG: r_arm = 46'da yatayla ≈49°, 36'da ≈57°, 56'da ≈43°): önkol yanından taşmaz.
//     PrusaSlicer 2.9.2 + REHBER-PETG-0.4mm.ini (%25 gyroid) ile 24,2 g PETG (cradle-check.json)
//   - 22,5 mm örgü cırtlı (sport loop) kayış için iki yanda alçak teğet yuvalar (sallanmayı kırar)
//   - 3 adet boyuna yarı-eliptik ter/hava kanalı (≈0,40 mm derin, cilt yüzünde ≈2,7 mm geniş)
//     + ortada nefes/hafifletme penceresi
//   - v82/v85 kasa tabanına (70 × 63 mm, R = 4 mm) 0,35 mm baskı paylı geçme yuvası + yan kayış kulağı açığı
//   - Tek gövdeli kapalı manifold; part="print" ile ters çevrilmiş baskı yönünde verilir. Bu yönde kasa
//     oturma tabanı 4,8 mm yükseklikte köprü/tavan kalır; dilimleyici destek önerir (cradle-check.json).
//   - Denetim: scripts/mechanical/check_poc_ergo_cradle.py (STL, r_arm 36/56 çeşitleri, dilim, konfor modeli).

$fn = 48;
part = "cradle";     // cradle (önkol ekseninde, cilt z=0) | print (baskı yönünde)
r_arm = 46.0;        // önkol sırtı eğrilik yarıçapı (mm): 36 ince, 46 orta, 56 geniş (izinli aralık 36–56)
assert(r_arm >= 36 && r_arm <= 56, "r_arm 36–56 mm aralığında olmalı (denetlenen aralık)");
clr = 0.35;          // 3B baskı kasa geçme payı (mm)

// v82 / v85 kasa taban ölçüleri (poc85.scad ile aynı)
CASE_X = 70.0;
CASE_Y = 63.0;
CASE_R = 4.0;
LUG_Y_W = 28.0;      // kasa kayış kulaklarının Y genişliği (26,5 mm + 1,5 mm pay)

WALL = 2.4;
LIP_H = 4.8;         // kasayı tutan kenar dudağı yüksekliği
BASE_MIN_T = 2.4;    // merkezdeki (x=0) en ince taban kalınlığı

OUT_X = CASE_X + 2 * (clr + WALL);
OUT_Y = CASE_Y + 2 * (clr + WALL);
OUT_R = CASE_R + clr + WALL;

// Alt temas kemeri ±28 mm genişlikte tutulur (önkol sırtına oturur, yan kenarlara kavisli pahla çıkar)
ARC_HX = 28.0;
SAG_ARC = r_arm - sqrt(max(1.0, r_arm * r_arm - ARC_HX * ARC_HX));   // R=46'da 9,5 mm
SEAT_Z = BASE_MIN_T;  // kasa düz tabanının oturduğu Z düzlemi (cilt tepesinden +2,4 mm)
// Yan pahın yatayla açısı: üst blok kenarı (OUT_X/2, SEAT_Z-1.2) ile alt kemer kenarı (ARC_HX, -SAG_ARC-0.5) arası
CHAMFER_DEG = atan2(SEAT_Z - 1.2 + SAG_ARC + 0.5, OUT_X / 2 - ARC_HX);   // R=46'da 48,97°
echo(CHAMFER_DEG = CHAMFER_DEG);

module rr2d(w, h, r) {
    offset(r = r) square([w - 2 * r, h - 2 * r], center = true);
}

module forearm_cyl(r) {
    translate([0, 0, -r])
        rotate([-90, 0, 0])
            cylinder(r = r, h = OUT_Y + 24, center = true, $fn = 144);
}

// Kavisli etek + kasa oturuş tablası (yanlarda CHAMFER_DEG pahlı hafif gövde; R=46'da yatayla ≈49°)
module outer_hull_block() {
    hull() {
        // Üst kısım: tam kasa tabanı + kenar dudağı
        translate([0, 0, SEAT_Z - 1.2])
            linear_extrude(LIP_H + 1.2)
                rr2d(OUT_X, OUT_Y, OUT_R);
        // Alt kemer: önkol sırtına oturan 56 mm genişliğinde hafif kavisli taban
        translate([0, 0, -SAG_ARC - 0.5])
            linear_extrude(2.0)
                rr2d(2 * ARC_HX, OUT_Y - 4.0, OUT_R);
    }
}

// Boyuna nefes/ter kanalları (alt yüzde 3 adet yarı-eliptik kanal). Elips 1,4 × 0,55 mm, ekseni cildin 0,15 mm
// içinde: oyuk ≈0,40 mm derin, cilt yüzünde ≈2,69 mm geniş (wear_comfort_check.py CRADLE_SCAD ile aynı)
module vent_channels() {
    for (ang = [-20, 0, 20]) {
        translate([0, 0, -r_arm])
            rotate([0, ang, 0])
                translate([0, 0, r_arm - 0.15])
                    rotate([-90, 0, 0])
                        scale([1.4, 0.55, 1])
                            cylinder(r = 1.0, h = OUT_Y + 24, center = true, $fn = 16);
    }
}

// Alçak, cilde teğet 23 mm örgü kayış yuvaları (iki yanda, önkol eğrisini izler)
module strap_slots() {
    slot_w = 23.0;
    slot_t = 2.6;
    for (s = [-1, 1]) {
        translate([s * (ARC_HX - 3.0), 0, -SAG_ARC * 0.55])
            rotate([0, s * 28, 0])
                cube([slot_t, slot_w, 12.0], center = true);
    }
}

module cradle_body() {
    difference() {
        difference() {
            outer_hull_block();
            forearm_cyl(r_arm);
        }
        // v82/v85 kasa taban yuvası (SEAT_Z üstü)
        translate([0, 0, SEAT_Z])
            linear_extrude(LIP_H + 5.0)
                rr2d(CASE_X + 2 * clr, CASE_Y + 2 * clr, CASE_R + clr);
        // Kasa yan kayış kulakları için üst kenar açığı
        translate([0, 0, SEAT_Z + LIP_H / 2 + 1.0])
            cube([OUT_X + 10.0, LUG_Y_W, LIP_H + 2.0], center = true);
        // Alçak kayış yuvaları ve ter kanalları
        strap_slots();
        vent_channels();
        // Orta nefes ve hafifletme penceresi
        translate([0, 0, -SAG_ARC - 2.0])
            linear_extrude(SEAT_Z + SAG_ARC + 3.0)
                rr2d(24.0, 28.0, 4.0);
    }
}

if (part == "cradle") cradle_body();
if (part == "print") rotate([180, 0, 0]) translate([0, 0, -(SEAT_Z + LIP_H)]) cradle_body();
