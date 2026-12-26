// v14 saatinin kasası: üst kabuk, arka kapak, silikon tuş zarı ve kalıbı. Ölçüler olcu.scad'dadır; onu scripts/hardware/v14_case.py yazar.
// Eksen: iç boşluğun köşesi sıfır; x parmağa, y başparmaktan uzağa, z deriden dışarı (mm). Hiçbir şey basılmadı.
include <olcu.scad>
part = "scene";    // shell | back | keymat | sleeve | mould_top | mould_bottom | window_cam | window_pulse | scene | probe_*
$fn = 48;
E0 = 0.01;

module rr(x0, y0, x1, y1, r) translate([x0 + r, y0 + r]) offset(r) square([x1 - x0 - 2 * r, y1 - y0 - 2 * r]);
module outline(in = 0) offset(delta = -in) rr(-WALL, -WALL, ROOM[0] + WALL, ROOM[1] + WALL, CORNER);
// Kameranın ekseni: d ileri (baktığı yön), s yukarı, b başparmak kenarına doğru; ölçü kameranın ortasından
module aim(d = 0, s = 0, b = 0)
  translate([ROOM[0] - CAM_A / sqrt(2), CAM_A / sqrt(2), CAM_Z]) rotate([0, 0, -45]) rotate([0, TILT, 0]) translate([-s, -b, d]) children();
module before(d) aim(d) translate([-60, -60, -120]) cube(120);      // düzlemin saat tarafı

module outer() hull() {
  translate([0, 0, -BACK]) linear_extrude(E0) outline(FOOT);
  translate([0, 0, -BACK + FOOT]) linear_extrude(ROOM[2] + LID + BACK - FOOT - EDGE) outline();
  for (a = [0 : 15 : 90]) translate([0, 0, ROOM[2] + LID - EDGE + EDGE * sin(a) - E0]) linear_extrude(E0) outline(EDGE * (1 - cos(a)));
}
module room(low = 0) translate([0, 0, low]) linear_extrude(ROOM[2] - low) rr(0, 0, ROOM[0], ROOM[1], 1);

// ---- üst kabuk
module boss(i) {
  x = HOLES[i][0]; y = HOLES[i][1]; top = i < 2 ? WALL_BOSS : ROOM[2] + E0;
  translate([0, 0, CARD_TOP]) linear_extrude(top - CARD_TOP) difference() {
    intersection() {
      union() {
        translate([x, y]) circle(BOSS_R);
        if (i < 2) translate([x - BOSS_R, y]) square([BOSS_R * 2, 5]); else translate([x - BOSS_R, y - 5]) square([BOSS_R * 2, 5]);
        if (i == 0) translate([x, y - BOSS_R]) square([5, BOSS_R + 5]);
      }
      outline(WALL - 1);      // köşede yuvarlağın içinde kalır; düz kesilince kasanın köşesinden 0,24 mm dışarı taşıyordu
    }
  }
}
module lug(side) {      // kayış mili: iki kulak; side 0: başparmak kenarı, 1: öbür kenar
  y = side ? ROOM[1] + WALL : -WALL; m = side ? 1 : -1;
  for (x = [LUG_X - LUG_GAP / 2 - LUG_T, LUG_X + LUG_GAP / 2]) hull() {
    translate([x, y + m * BAR_OUT, BAR_Z]) rotate([0, 90, 0]) cylinder(r = LUG_R, h = LUG_T);
    translate([x, side ? y - 1 : y, 0.2]) cube([LUG_T, 1, LUG_TOP]);
  }
}
module shell() difference() {
  union() {
    difference() {
      intersection() { outer(); before(FACET); }
      intersection() { room(-BACK - 1); before(FACE); }
    }
    intersection() {    // kameranın çevresindeki çerçeve: baş buraya oturur
      union() {
        aim() translate([-CAM / 2 - 0.8, -CAM / 2 - 0.8, 0.4]) cube([CAM + 1.6, CAM + 1.6, FACE]);
      }
      outer(); before(FACET); translate([-9, -9, 0.3]) cube(100);
    }
    intersection() { aim(LED_SEAT, LED[0], LED[1]) cylinder(d = LED_D + 1.8, h = FACE - LED_SEAT + 0.5); outer(); }
    for (i = [0 : 2]) boss(i);
    // hoparlörün yanlarındaki çıkıntı: hoparlör kaymasın
    for (x = [SPK[0] - 1.2, SPK[2] + 0.2]) translate([x, SPK[1] + 2, SPK_TOP - 0.5]) cube([1, SPK[3] - SPK[1] - 5, ROOM[2] - SPK_TOP + 0.6]);
    lug(0); lug(1);
  }
  // arka kapağın oturduğu basamak
  translate([0, 0, -BACK - 1]) linear_extrude(BACK + 1) outline(LIP);
  // kamera
  aim() translate([-CAM / 2, -CAM / 2, -9]) cube([CAM, CAM, 9 + FACE]);
  aim(FACE - 1) cylinder(d = CAM_CLEAR, h = 9);
  aim(FACET - CAM_GLASS[1] - 0.1) cylinder(d = CAM_GLASS[0] + 0.4, h = 9);
  // okuma ışığı: 3 mm LED, epoksiyle gömülü
  aim(-3, LED[0], LED[1]) cylinder(d = LED_D + 0.2, h = 12);
  aim(-9, LED[0], LED[1]) cylinder(d = LED_FLANGE + 0.4, h = 9 + LED_SEAT);
  // vida, mikrofon, hava deliği, hoparlör
  for (i = [0 : 2]) translate([HOLES[i][0], HOLES[i][1], CARD_TOP - 0.1]) cylinder(d = PILOT, h = (i < 2 ? WALL_BOSS - 0.5 : ROOM[2]) - CARD_TOP + 0.1);
  for (at = [MIC, VENT]) {
    translate([at[0], at[1], ROOM[2] - 0.1]) cylinder(d = PORT, h = LID + 1);
    translate([at[0], at[1], ROOM[2] - E0]) cylinder(d = FILM[0] + 0.2, h = FILM[1] + E0);
    translate([at[0], at[1], ROOM[2] + PORT_WALL]) cylinder(d1 = PORT + 0.8, d2 = DISH, h = LID - PORT_WALL + E0);
  }
  for (x = [-1.5 : 1.5], y = [-1 : 1]) translate([(SPK[0] + SPK[2]) / 2 + x * GRILLE[1], (SPK[1] + SPK[3]) / 2 + y * GRILLE[2], ROOM[2] - 0.1]) cylinder(d = GRILLE[0], h = LID + 1);
  // tuş zarı
  translate([0, 0, ROOM[2] - E0]) linear_extrude(MAT_T + E0) mat_area(0.2);
  translate([0, 0, ROOM[2]]) linear_extrude(WEB_T + WEB_UP) both(WEB);
  translate([0, 0, ROOM[2]]) linear_extrude(9) both(KEY_GAP);
  // şarj konnektörünün burnu; kulakları duvarın iç yüzüne dayanır. Çevresinde çerçeve yok: kart yanından geçerek yerine iner
  translate([ROOM[0] - 1, (PLUG[1] + PLUG[3]) / 2, (PLUG[4] + PLUG[5]) / 2]) rotate([0, 90, 0]) linear_extrude(9) hull() for (m = [-1, 1]) translate([0, m * (NOSE[0] - NOSE[1]) / 2]) circle(d = NOSE[1] + 0.4);
  // kayış mili
  for (y = [-WALL - BAR_OUT, ROOM[1] + WALL + BAR_OUT]) translate([LUG_X - 30, y, BAR_Z]) rotate([0, 90, 0]) cylinder(d = BAR_HOLE, h = 60);
}

// ---- arka kapak
module back() difference() {
  union() {
    translate([0, 0, -BACK]) linear_extrude(BACK) outline(LIP + SEAM);
    for (p = POSTS) translate([p[0], p[1], -E0]) { cylinder(r = POST_R, h = CARD_LOW - 0.05); cylinder(r1 = POST_R + 0.3, r2 = POST_R, h = 0.8); }
    // pil çevresi: kaymayı önleyen iki çıta
    translate([PACK[0] - 1.2, PACK[1] + 3, -E0]) cube([1, PACK[3] - PACK[1] - 6, 2]);
    translate([PACK[0] + 3, PACK[1] - 1.2, -E0]) cube([PACK[2] - PACK[0] - 6, 1, 2]);
    // nabız kartının oturduğu çerçeve
    for (y = [PULSE[1] - 1.2, PULSE[3] + 0.2]) translate([PULSE[0] + 1.6, y, -E0]) cube([6.6, 1, 1]);
    for (y = [PULSE[1], PULSE[3] - 0.35]) translate([PULSE[0] + 1.6, y - (y > PULSE[1] ? 0 : 0.3), -PULSE_PIT]) cube([6.6, 0.65, PULSE_PIT + PULSE_Z]);
    // kameranın arkasını tutan takoz
    wedge();
    // nabız penceresinin bileziği
    difference() {      // deriye değen kenarı pahlı
      hull() { translate([0, 0, -BACK - RING + 0.3]) linear_extrude(RING - 0.3 + E0) eye(1.3); translate([0, 0, -BACK - RING]) linear_extrude(E0) eye(1.0); }
      translate([0, 0, -BACK - RING - 1]) linear_extrude(RING + 1) eye(0.2);
    }
  }
  translate([0, 0, -BACK - 5]) linear_extrude(5 + EYE_IN) eye(0.2);
  translate([EYE[0], EYE[1], 0]) translate([0, 0, -BACK - 1]) linear_extrude(9) square([CHIP[0] + 0.4, CHIP[1] + 0.4], center = true);
  difference() {       // yonganın yanındaki parçaların çukuru
    translate([PULSE[0] - 0.2, PULSE[1] - 0.2, -PULSE_PIT]) cube([PULSE[2] - PULSE[0] + 0.4, PULSE[3] - PULSE[1] + 0.4, 5]);
    for (y = [PULSE[1] - 0.3, PULSE[3] - 0.35]) translate([PULSE[0] + 1.6, y, -5]) cube([6.6, 0.65, 5 + PULSE_Z]);
  }
  translate([PULSE[0] + 5.9, PULSE[1] + 0.5, -PULSE_REG]) cube([PULSE[2] - PULSE[0] - 5.75, 3.2, 5]);
  translate([MOTOR[0], MOTOR[1], -MOTOR_PIT]) cylinder(d = MOTOR[2] + 0.4, h = 5);
}
module eye(grow) translate([EYE[0], EYE[1]]) offset(r = 0.5 + grow) square([EYE_GLASS[0] - 1, EYE_GLASS[1] - 1], center = true);
module wedge() translate([ROOM[0], 0, 0]) rotate([0, 0, 135]) translate([0, 3, 0]) rotate([90, 0, 0]) linear_extrude(6) polygon(WEDGE);

// ---- silikon tuş zarı: iki tuş, su kapatan tek parça. Tuşun çevresindeki WEB_T kalınlığındaki halka esner; dışı kapağın altına yapışır.
module read_shape(grow = 0) translate(KEY_READ) circle(d = KEY_D + 2 * grow);
module stop_shape(grow = 0) translate(KEY_STOP) offset(r = 1 + grow) square([KEY_S[0] - 2, KEY_S[1] - 2], center = true);
module both(grow = 0) { read_shape(grow); stop_shape(grow); }
module mat_area(grow = 0) offset(r = grow) hull() { read_shape(WEB + BAND); intersection() { stop_shape(WEB + BAND); translate([0, 0]) square([MAT_END, 99]); } }
module groove(low = 0, high = 0) translate([0, 0, ROOM[2] + WEB_T - low]) linear_extrude(MAT_T - WEB_T + low + high) difference() { both(WEB); both(); }
module keymat() {
  difference() {
    translate([0, 0, ROOM[2]]) linear_extrude(MAT_T) mat_area();
    groove(0, 1);
  }
  translate([0, 0, ROOM[2]]) linear_extrude(LID + KEY_UP) both();
  for (k = NUBS) translate([k[0], k[1], NUB_LOW]) cylinder(d1 = 3, d2 = 3.6, h = ROOM[2] - NUB_LOW + E0);
  // OKU: kabarık nokta. DUR: kabarık çizgi. İkisi de anahtarın tam üstünde: parmak doğru yere bassın
  translate([NUBS[0][0], NUBS[0][1], ROOM[2] + LID + KEY_UP]) scale([1, 1, 0.8]) sphere(d = 1.8);
  translate([NUBS[1][0] - 1.5, NUBS[1][1] - 0.5, ROOM[2] + LID + KEY_UP - E0]) cube([3, 1, 0.7]);
}
module sleeve_solid() cylinder(r = SLEEVE_R, h = SLEEVE_H);
module sleeve() difference() { sleeve_solid(); translate([0, 0, -1]) cylinder(d = PORT, h = 9); }

// ---- döküm kalıbı: ayırma düzlemi zarın üst yüzü
MX = [KEY_READ[0] - KEY_D / 2 - WEB - BAND - 6, KEY_READ[1] - KEY_D / 2 - WEB - BAND - 6];
MS = [MAT_END - MX[0] + 13, KEY_D + 2 * (WEB + BAND) + 12];
SPLIT = ROOM[2] + MAT_T;
PINS = [[3, 3], [MS[0] - 3, 3], [3, MS[1] - 3], [MS[0] - 3, MS[1] - 3]];
module mould_bottom() difference() {
  union() {
    translate([MX[0], MX[1], NUB_LOW - 2]) cube([MS[0], MS[1], SPLIT - NUB_LOW + 2]);
    for (p = PINS) translate([MX[0] + p[0], MX[1] + p[1], SPLIT - E0]) cylinder(d1 = 3, d2 = 2.4, h = 2.5);
  }
  translate([0, 0, ROOM[2]]) linear_extrude(9) mat_area();
  keymat();
  // mikrofon kılıfı: yedekli üç çukur; ortadaki mil deliği açar
  for (i = [-1 : 1]) translate([MAT_END + 4.5, MX[1] + MS[1] / 2 + i * 5, SPLIT - SLEEVE_H]) difference() { sleeve_solid(); translate([0, 0, -1]) cylinder(d = PORT, h = 9); }
}
module mould_top() difference() {
  union() {
    translate([MX[0], MX[1], SPLIT]) cube([MS[0], MS[1], LID - MAT_T + KEY_UP + 3]);
    groove(0, E0);
  }
  translate([0, 0, SPLIT - 1]) linear_extrude(LID - MAT_T + KEY_UP + 1) both();
  intersection() { keymat(); translate([0, 0, ROOM[2] + LID + KEY_UP - E0]) cube(99); }
  for (p = PINS) translate([MX[0] + p[0], MX[1] + p[1], SPLIT - 0.1]) cylinder(d1 = 3.3, d2 = 2.7, h = 3);
  // hava kaçış delikleri
  for (v = [[NUBS[0], [1.7, 1.7]], [KEY_STOP, [KEY_S[0] / 2 - 1, KEY_S[1] / 2 - 1.1]]], m = [-1, 1]) translate([v[0][0] + m * v[1][0], v[0][1] + m * v[1][1], SPLIT]) cylinder(d = MOULD_VENT, h = 9);
}

// ---- pencereler
module window_cam() cylinder(d = CAM_GLASS[0], h = CAM_GLASS[1]);
module window_pulse() linear_extrude(EYE_GLASS[2]) offset(r = 0.5) square([EYE_GLASS[0] - 1, EYE_GLASS[1] - 1], center = true);

// ---- içindekiler: dizme.json'daki kutular + eğik duranlar (g: payı ölçmek için şişirme)
module box_part(p, g = 0) translate([0, 0, p[1] - g]) linear_extrude(p[2] - p[1] + 2 * g) offset(delta = g) polygon(p[0]);
module camera(g = max(SWELL, 0)) aim() translate([-CAM_HEAD[0] / 2 - g, -CAM_HEAD[0] / 2 - g, -CAM_HEAD[1] / 2 - g]) cube([CAM_HEAD[0] + 2 * g, CAM_HEAD[0] + 2 * g, CAM_HEAD[1] + g]);
module led() aim(0, LED[0], LED[1]) {
  translate([0, 0, FACET - LED_D / 2 - 0.1]) sphere(d = LED_D);
  translate([0, 0, LED_SEAT - 1]) cylinder(d = LED_D, h = FACET - LED_D / 2 - 0.1 - LED_SEAT + 1);
  translate([0, 0, LED_SEAT - 1]) cylinder(d = LED_FLANGE, h = 1);
}
SWELL = -0.02;     // eksi: yüzeyi değen parçalar sayılmaz; artı: o kadar pay kalıyor mu
module content(g = SWELL) for (p = PARTS) box_part(p, g);
module plug_nose() translate([ROOM[0] - 0.5, (PLUG[1] + PLUG[3]) / 2, (PLUG[4] + PLUG[5]) / 2]) rotate([0, 90, 0]) linear_extrude(WALL + 0.5) hull() for (m = [-1, 1]) translate([0, m * (NOSE[0] - NOSE[1]) / 2]) circle(d = NOSE[1]);

// ---- düz kesilecekler (kesim.dxf): soldan sağa kamera penceresi, nabız penceresi (1 mm saydam levha),
// hoparlör zarı, iki küçük zar (yapışkanlı ePTFE), anten şeridi (bakır bant)
module cut_sheet() {
  translate([6, 6]) circle(d = CAM_GLASS[0]);
  translate([18, 6]) offset(r = 0.5) square([EYE_GLASS[0] - 1, EYE_GLASS[1] - 1], center = true);
  w = 3 * GRILLE[1] + GRILLE[0] + 2 * SPK_FILM; h = 2 * GRILLE[2] + GRILLE[0] + 2 * SPK_FILM;
  translate([36, 8]) offset(r = 1) square([w - 2, h - 2], center = true);
  for (i = [0, 1]) translate([52 + 7 * i, 6]) circle(d = FILM[0]);
  translate([4, 34 - STRIP[1][1]]) offset(delta = STRIP_W / 2) for (i = [0, 1]) hull() for (q = [STRIP[i], STRIP[i + 1]]) translate([q[0] - STRIP[2][0], q[1]]) square(0.001, center = true);
}

if (part == "cut_sheet") cut_sheet();
if (part == "shell") shell();
if (part == "back") back();
if (part == "keymat") keymat();
if (part == "sleeve") sleeve();
if (part == "mould_top") mould_top();
if (part == "mould_bottom") mould_bottom();
if (part == "window_cam") window_cam();
if (part == "window_pulse") window_pulse();
if (part == "probe_shell_back") intersection() { shell(); back(); }
if (part == "probe_shell_parts") intersection() { shell(); union() { content(); camera(); led(); plug_nose(); keymat(); } }
if (part == "probe_back_parts") intersection() { back(); union() { content(); camera(); led(); } }
// kart ile işlemci modülü arka ağızdan düz iner: kabuğa, yerine konmuş kameraya, ışığa ve 2 mm'ye kesilmiş bacaklarına takılmaz (PARTS: 0 kart, 1 modül)
if (part == "probe_card_path") intersection() { union() { shell(); camera(0); led(); aim(LED_SEAT - 3, LED[0], LED[1]) cylinder(d = LED_FLANGE, h = 2.5); } for (i = [0, 1]) translate([0, 0, -9]) linear_extrude(PARTS[i][2] + 9 - 0.02) offset(delta = -0.02) polygon(PARTS[i][0]); }
// kamera en son kendi ekseninde 5 mm itilerek yuvasına girer
if (part == "probe_camera_path") intersection() { shell(); hull() { camera(0); translate([0, 0, 0]) aim(-5) translate([-CAM_HEAD[0] / 2, -CAM_HEAD[0] / 2, -CAM_HEAD[1] / 2]) cube([CAM_HEAD[0], CAM_HEAD[0], 1]); } }
// eğik yüzde kama biçimli yer: ışık deliğinin ve pencere yuvasının çevresinde en az FACE_WALL kadar et kalmalı
if (part == "probe_face") difference() {
  union() { aim(FACE, LED[0], LED[1]) cylinder(r = LED_D / 2 + 0.1 + FACE_WALL, h = FACET - FACE - E0); aim(FACET - CAM_GLASS[1] - 0.1) cylinder(r = CAM_GLASS[0] / 2 + 0.2 + FACE_WALL, h = CAM_GLASS[1] + 0.1 - E0); }
  outer();
}
// tuşların esneyen halkası anten şeridinin altında kalmaz
if (part == "probe_ring") linear_extrude(1) intersection() { both(WEB); offset(delta = STRIP_W / 2) for (i = [0, 1]) hull() for (q = [STRIP[i], STRIP[i + 1]]) translate(q) square(0.001, center = true); }
if (part == "probe_view") intersection() { union() { shell(); back(); } aim(LENS_D) cylinder(r1 = LENS_R, r2 = LENS_R + 60 * tan(VIEW / 2), h = 60); }
if (part == "scene") { color([0.20, 0.24, 0.31]) shell(); color([0.86, 0.18, 0.24]) back(); color([0.98, 0.80, 0.15]) keymat(); }
