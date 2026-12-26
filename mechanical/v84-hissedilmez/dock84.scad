// REHBER v84 — "Bilek kolu" şarj beşiği
//
// Bileklik kayışı kapalıyken, bileğe takar gibi beşiğin kısa koluna geçirilir. Kolun üstü bileklik alt yüzünün
// eğrisiyle aynıdır (R 44 mm, 0,2 mm boşluk): gövde X'te kendiliğinden ortalanır. Kol ucundan omuza kadar
// itilince proksimal uç omuza dayanır (Y hizası); iki N52 mıknatıs gövdedeki pasif çelik diskleri çeker ve
// simetrik 3 pin (GND / +5V / GND) gömülü düz pedlere basar — ters takma yoktur. Kayış halkası kolun altından geçer.
// Kol, bedene göre ölçeklenir: 3XS/XXS çocuk kayış halkaları (115 mm) bile tek elle rahatça geçer
// (kesit çevresi 3XS ≈103 mm, XXS ≈107 mm, yetişkin ≈120-128 mm). Kolun serbest ucunda görmeden
// tek elle geçirmeyi kolaylaştıran yuvarlatılmış kılavuz konisi vardır.
// Sensör adası için kol üstünde boşluk cebi var: şarjda PPG adası ezilmez.

include <hissedilmez84.scad>
part = "none";        // gövde dosyasının kendi çıktısını kapat
dpart = "dock";       // dock | seated | cutaway | none
dock_probe = 0;

ARM_CLR = 0.2;
ARM_R = R_I - ARM_CLR;                                           // kol üst yayı
ARM_HX = min(23.5, R_FACE * sin(PHI_E) - 0.30);                  // bedene uyumlu üst yay yarı genişliği
ARM_TIP_Z = size == "3XS" ? -16.5 : size == "XXS" ? -18.5 : -25.0;  // çocuk bedenlerinde daha dar kol çevresi
ARM_TIP_R = (size == "3XS" || size == "XXS") ? 5.0 : 6.5;        // kolun alt "çene" yuvarlağı
ARM_Y0 = -4.0; ARM_Y1 = L + 8.0;                                 // omuzdan uca
ARM_LEAD = 6.5;                                                  // serbest uçtaki görme engelli kılavuz pahı
SHOULDER_Y = -1.0;                                               // bilekliğin proksimal ucunun dayandığı yüz
BASE_Z = -46.0;                                                  // taban üst yüzü (kayış halkası için kol altında >= 14 mm)
MAG_D = 4.6; MAG_H = 3.1; MAG_SKIN = 0.6;
PIN_D = 1.6; PIN_PROUD_C = 0.2;                                  // sıkışmış pin çıkıntısı: ucu düz pede değer (dinlenmede 0,6 mm)

function arm_top_z(x) = sqrt(ARM_R * ARM_R - x * x) - R_I;

module arm_section(inset = 0) {
    hx = max(4.0, ARM_HX - inset);
    tip_r = max(2.5, ARM_TIP_R - inset * 0.55);
    hull() {
        intersection() {
            translate([0, -R_I]) circle(r = max(4.0, ARM_R - inset), $fn = 120);
            translate([-hx, -40]) square([2 * hx, 60]);
        }
        translate([0, ARM_TIP_Z + inset * 0.45]) circle(r = tip_r, $fn = 32);
    }
}
module arm() {
    // Ana kol gövdesi + serbest uçta tek elle görmeden geçirmek için konik kılavuz ucu
    translate([0, ARM_Y1 - ARM_LEAD, 0]) rotate([90, 0, 0]) linear_extrude(ARM_Y1 - ARM_LEAD - ARM_Y0) arm_section(0);
    hull() {
        translate([0, ARM_Y1 - ARM_LEAD, 0]) rotate([90, 0, 0]) linear_extrude(0.1) arm_section(0);
        translate([0, ARM_Y1, 0]) rotate([90, 0, 0]) linear_extrude(0.1) arm_section(4.5);
    }
}
// arm_section'ın 2B y'si 3B z'dir; extrude -Y yönünde: kol ARM_Y0..ARM_Y1 arasında

SHOULDER_TOP = 7.0;   // bilekliğin proksimal ucunu elle hissedilir şekilde durdurur
module shoulder() {   // yuvarlatılmış köşeli bileklik dayanma omzu + kolu taşıyan sırt
    translate([0, ARM_Y0 - 14, BASE_Z]) linear_extrude(SHOULDER_TOP - BASE_Z)
        translate([-30, 0]) offset(r = 3.0, $fn = 24) offset(delta = -3.0)
            square([60, 14 + (SHOULDER_Y - ARM_Y0)]);
}
module base_block() difference() {
    hull() {
        translate([-34, ARM_Y0 - 16, BASE_Z - 12]) cube([68, ARM_Y1 - ARM_Y0 + 22, 12]);
        translate([-32, ARM_Y0 - 14, BASE_Z - 0.01]) cube([64, ARM_Y1 - ARM_Y0 + 18, 0.01]);
    }
    // balast boşluğu (~150 g çelik bilye): alttan açık, bilye döküldükten sonra kaymaz silikon altlıkla kapanır
    translate([-26, ARM_Y0 - 8, BASE_Z - 12.01]) cube([52, ARM_Y1 - ARM_Y0 + 6, 10.5]);
}
module pin_bores() for (x = POGO_XS) translate([x, POGO_Y, arm_top_z(x) - 9]) cylinder(d = PIN_D + 0.1, h = 12, $fn = 24);
module pins_compressed() for (x = POGO_XS) translate([x, POGO_Y, arm_top_z(x) - 9]) cylinder(d = PIN_D, h = 9 + PIN_PROUD_C, $fn = 24);
module magnet_pockets() for (x = DISC_XS) translate([x, DISC_Y, arm_top_z(x) - MAG_SKIN - MAG_H]) cylinder(d = MAG_D, h = MAG_H, $fn = 32);
module island_relief() translate([ISL_C[0], ISL_C[1], -1.6]) cylinder(d = 12.4, h = 3, $fn = 48);
// Pin kabloları kolun içinden omza, omuzdan tabandaki USB-C kartına iner. Mıknatıslar baskı duraklatılarak
// ceplerine konur (cepler kapalı: 0,6 mm deri altında).
module wire_tunnel() {
    translate([-6.5, ARM_Y0 - 15, arm_top_z(0) - 10.5]) cube([13, POGO_Y + 1.5 - (ARM_Y0 - 15), 3]);
    translate([-6.5, ARM_Y0 - 15, BASE_Z - 6]) cube([13, 4, arm_top_z(0) - 10.5 - BASE_Z + 9]);
}
module cable_slot() translate([-6, ARM_Y0 - 17, BASE_Z - 6]) cube([12, 6, 4]);   // arka USB-C kartı kanalı
module dock() difference() {
    union() {
        arm();
        shoulder();
        base_block();
    }
    pin_bores();
    magnet_pockets();
    island_relief();
    wire_tunnel();
    cable_slot();
}

module seated_band() union() { base_part(); top_part(); key_caps(); shutter_part(0); led_diffuser_part(); island_part(0); }

// ---- Probelar ----
if (dock_probe == 1) intersection() { dock(); seated_band(); }                 // oturmuş bileklik vs beşik
if (dock_probe == 2) intersection() { pins_compressed(); seated_band(); }      // sıkışmış pinler gövdeye girmez
if (dock_probe == 3) intersection() { pin_bores(); magnet_pockets(); }         // pin delikleri mıknatıs ceplerini kesmez
if (dock_probe == 4) intersection() { strap_ends(); dock(); }                  // kayış uçları kolun yanından serbest iner

// ---- Çıktılar ----
if (dpart == "dock") dock();
if (dpart == "seated") {
    color([0.80, 0.80, 0.78]) dock();
    color([0.20, 0.24, 0.30]) base_part();
    color([0.27, 0.32, 0.40]) top_part();
    color([0.96, 0.46, 0.10]) key_caps();
}
