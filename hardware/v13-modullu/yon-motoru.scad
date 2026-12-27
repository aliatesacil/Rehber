// v13'ün sağ yan motoru: kayıştaki kapsül ve kasadaki iki tel deliği. İsteğe bağlı ek; hiçbir şey basılmadı.
// Ölçüler yon-motoru.json'dadır: scripts/hardware/v13_side_motor.py --cad verir (aşağıdakiler elle bakmak için aynısıdır).
// Kapsülün ekseni: x kayışın enine (0…Y_EN), y kayış boyunca (0 orta, + saate doğru), z deriden dışarı (0 deri).
include <kasa/kasa.scad>
part = "none";             // kasanın kendi parçaları çizilmez
yon = "scene";             // scene | body | lid | shell | probe_*
Y_EN = 26; Y_BOY = 15; Y_TAVAN = 1; Y_R = 3; Y_PAH = 0.6;
Y_MX = 7.5; Y_YUVA = [10.4, 3.4]; Y_MOTOR = [10, 3];
Y_KAPAK = [23, 12, 1]; Y_KAPAK_R = 2.5; Y_BOSLUK = 0.1;      // deri yüzündeki düz kapak
Y_GECIS = [1.5, 2.8];                         // motor tellerinin deliği: çap, yükseklik
Y_ODA = [13.8, 23.7, 4, 3.4];                 // epoksi odası: x0, x1, yarı en, derinlik
Y_KABLO = [2.2, 2.9, 22.6];                   // kablo girişi: çap, yükseklik, x
Y_KAYIS_YUVASI = [23, 2.4]; Y_KOPRU = [8, 1.2]; Y_KAYIS = [22, 2];
Y_DELIK_X = [27, 30]; Y_DELIK_Z = 9.2; Y_DELIK = 1.5; Y_YASTIK = [3, 1]; Y_DIS = [8, 4, 1.5];
Y_KART = [[33, 12.9, 8.9], [5, 4.4, 1.9]];
Y_YER = [27.7, -26];                          // yalnız resim: kapsülün ortası (kasa ekseni)

Y_UST = Y_KAPAK[2] + Y_YUVA[1] + Y_TAVAN;     // gövdenin üstü, kayışın altı

module y_plan(in = 0) translate([Y_EN / 2, 0]) offset(r = Y_R - in) square([Y_EN - 2 * Y_R, Y_BOY - 2 * Y_R], center = true);
module y_body() difference() {
  union() {
    hull() {                                  // deriye değen kenar pahlı
      linear_extrude(E0) y_plan(Y_PAH);
      translate([0, 0, Y_PAH]) linear_extrude(Y_UST - Y_PAH) y_plan();
    }
    y_bridge();
  }
  translate([Y_MX, 0, -1]) cylinder(d = Y_YUVA[0], h = 1 + Y_KAPAK[2] + Y_YUVA[1]);
  translate([0, 0, -1]) linear_extrude(1 + Y_KAPAK[2]) y_lid_plan(Y_BOSLUK);
  bar(Y_ODA[0], -Y_ODA[2], Y_ODA[1], Y_ODA[2], 0, Y_KAPAK[2] + Y_ODA[3]);
  translate([Y_MX + Y_YUVA[0] / 2 - 1, 0, Y_GECIS[1]]) rotate([0, 90, 0]) cylinder(d = Y_GECIS[0], h = Y_ODA[0] - Y_MX - Y_YUVA[0] / 2 + 1.5);
  y_inlet(0, 6);
}
module y_bridge() {                           // kayış, gövde ile bu köprünün arasından geçer: kapsül kayar, çıkmaz
  side = (Y_EN - Y_KAYIS_YUVASI[0]) / 2; top = Y_UST + Y_KAYIS_YUVASI[1];
  intersection() {
    difference() {
      pebble(0, -Y_KOPRU[0] / 2, Y_EN, Y_KOPRU[0] / 2, Y_UST - 1, top + Y_KOPRU[1], 0.4, 1);
      bar(side, -9, Y_EN - side, 9, 0, top);
    }
    linear_extrude(99) y_plan();
  }
}
module y_lid_plan(g = 0) translate([Y_EN / 2, 0]) offset(r = Y_KAPAK_R + g) square([Y_KAPAK[0] - 2 * Y_KAPAK_R, Y_KAPAK[1] - 2 * Y_KAPAK_R], center = true);
module y_lid(g = 0) linear_extrude(Y_KAPAK[2]) y_lid_plan(g);
module y_motor() translate([Y_MX, 0, Y_KAPAK[2] + 0.1]) cylinder(d = Y_MOTOR[0], h = Y_MOTOR[1]);      // 0,1 mm bantla kapağa yapışık: titreşim deriye oradan geçer
module y_strap() bar((Y_EN - Y_KAYIS[0]) / 2, -30, (Y_EN + Y_KAYIS[0]) / 2, 12, Y_UST + 0.1, Y_UST + 0.1 + Y_KAYIS[1]);
module y_inlet(g = 0, past = 0) translate([Y_KABLO[2], Y_ODA[2] - 0.5, Y_KABLO[1]]) rotate([-90, 0, 0]) cylinder(d = Y_KABLO[0] + 2 * g, h = Y_BOY / 2 - Y_ODA[2] + 0.5 + past);      // past: dış yüzün ötesine uzar
module y_epoxy() {                            // oda, kablo girişi ve motor tellerinin deliği dolu
  bar(Y_ODA[0] - 0.05, -Y_ODA[2] - 0.05, Y_ODA[1] + 0.05, Y_ODA[2] + 0.05, Y_KAPAK[2] - 0.05, Y_KAPAK[2] + Y_ODA[3] + 0.05);
  y_inlet(0.05, -1);
}

// ---- kasadaki iki delik: her tel ayrı delikten geçer
module y_drill(g = 0, long = 9) for (x = Y_DELIK_X) translate([x, -WALL - long, Y_DELIK_Z]) rotate([-90, 0, 0]) cylinder(d = Y_DELIK + 2 * g, h = WALL + 2 * long - 0.5);
module y_shell() difference() { shell(); y_drill(0, 1); }
module y_beads() for (x = Y_DELIK_X) translate([x, 0, Y_DELIK_Z]) rotate([-90, 0, 0]) cylinder(d = Y_YASTIK[0], h = Y_YASTIK[1]);
module y_outside() translate([(Y_DELIK_X[0] + Y_DELIK_X[1]) / 2 - Y_DIS[0] / 2, -WALL - Y_DIS[2], Y_DELIK_Z - Y_DIS[1] / 2]) cube([Y_DIS[0], Y_DIS[2] - 0.02, Y_DIS[1]]);      // duvara yaslanır; 0,02 mm değme sayılmaz

if (yon == "body") y_body();
if (yon == "lid") y_lid();
if (yon == "shell") y_shell();
if (yon == "scene") {
  color([0.34, 0.40, 0.49]) y_shell(); color([0.97, 0.75, 0.23]) cover(SURGU_KAPALI_ON);
  translate([Y_YER[0] - Y_EN / 2, Y_YER[1], -6]) rotate([12, 0, 0]) { color([0.81, 0.36, 0.34]) y_body(); color([0.95, 0.95, 0.9]) y_lid(); color([0.7, 0.7, 0.75]) y_motor(); }
}
if (yon == "probe_kapsul") intersection() { y_body(); union() { y_motor(); translate([0, 0, -0.01]) y_lid(); y_strap(); } }      // motor, kapak ve kayış gövdeye batmıyor
if (yon == "probe_kapak") intersection() { y_lid(); union() { y_motor(); y_strap(); } }
// su yolu: kapak yapışık, oda epoksiyle dolu iken motorun boşluğu dıştan ayrı bir yüzey olmalı; dolu değilse açık çıkmalı
if (yon == "probe_su") union() { y_body(); y_lid(Y_BOSLUK + 0.01); y_epoxy(); }
if (yon == "probe_su_acik") union() { y_body(); y_lid(Y_BOSLUK + 0.01); }
// delikler yalnız düz duvarı deliyor mu: çevresinde 0,8 mm ile kulağa, kayış miline, kayışa, kapağın içine değmemeli
if (yon == "probe_delik_kulak") intersection() { y_drill(0.8, 9); union() { lug(0); translate([0, -WALL - MIL_DISARI, MIL_Z]) rotate([0, 90, 0]) translate([0, 0, KULAK_X - KAYIS_EN / 2]) cylinder(r = 3, h = KAYIS_EN); } }
if (yon == "probe_delik_ic") intersection() { union() { y_beads(); y_drill(0, 0.6); } union() { all_parts(); cables(); } }
if (yon == "probe_delik_duvar") intersection() { shell(); y_drill(0, 1); }                       // hacmi iki silindir kadar olmalı: başka bir şeyi kesmiyor
if (yon == "probe_dis") intersection() { y_outside(); union() { shell(); cover(OPEN); cover(SURGU_KAPALI_ON); } }
if (yon == "probe_kart") intersection() { box(Y_KART, -0.02); union() { y_shell(); all_parts(); cables(); } }
