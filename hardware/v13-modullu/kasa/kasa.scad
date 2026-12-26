// v13 (hazır modüllü) saatin kasası: üst kabuk, arka kapak, sürgülü kamera kapağı, dökme tuş zarları ve kalıbı.
// Ölçüler olcu.scad'dadır; onu scripts/hardware/v13_case.py, dizme.json'dan yazar. Hiçbir şey basılmadı.
// Eksen: iç boşluğun köşesi sıfır; x parmağa, y başparmaktan uzağa (sol bilek), z deriden dışarı (mm).
include <olcu.scad>
part = "scene";    // shell | back | cover | cover_1..4 | cover_set | stop | mould | mat_read | mat_stop | window | scene | probe_*
$fn = 48;
E0 = 0.01;
SWELL = -0.02;     // değen yüzeyler çakışma sayılmaz
PIMLER = IVME_DELIKLERI;   // hareket sensörünün pimleri kartın deliklerindedir
LEAK = 0;          // yalnız denetimi sınamak için: 1 = kamera penceresi takılmamış

LT = ROOM[2] + LID;                                       // kapağın dış yüzü
CX = KAMERA[0][0] + KAMERA[1][0] / 2; CY = KAMERA[0][1] + KAMERA[1][1] / 2; CT = KAMERA[0][2] + KAMERA[1][2];     // merceğin ekseni, başın üstü
RT = CT + MERCEK_HALKASI + PENCERE_YUVASI[1];             // sırtın üstü (pencereyle aynı düzlem)
LX = LED[0][0] + LED[1][0] / 2; LY = LED[0][1] + LED[1][1] / 2; LTOP = LED[0][2] + LED[1][2];
KR = [TUS_OKU[0][0] + TUS_OKU[1][0] / 2, TUS_OKU[0][1] + TUS_OKU[1][1] / 2]; KS = [TUS_DUR[0][0] + TUS_DUR[1][0] / 2, TUS_DUR[0][1] + TUS_DUR[1][1] / 2];
T0 = SURGU_TIRNAK[1];                                     // çizimdeki ölçüler tutarsa seçilecek kapağın tırnağı
function play(t) = SIRT_BOYUN_H + SURGU_TIRNAK[0] - SIRT_BOYUN - t;       // kapağın bütün yukarı aşağı oyunu; çizimde yarısı altta, yarısı üstte
PLUG = [SARJ[0][1] + SARJ[1][1] / 2, SARJ[0][2] + SARJ[1][2] / 2];
OPEN = SURGU_KAPALI_ON - SURGU_YOL;                       // kapak açıkken ön kenarı

module box(p, g = 0) translate([p[0][0] - g, p[0][1] - g, p[0][2] - g]) cube([p[1][0] + 2 * g, p[1][1] + 2 * g, p[1][2] + 2 * g]);
module bar(x0, y0, x1, y1, z0, z1) translate([x0, y0, z0]) cube([x1 - x0, y1 - y0, z1 - z0]);
module rr(x0, y0, x1, y1, r) translate([x0 + r, y0 + r]) offset(r) square([x1 - x0 - 2 * r, y1 - y0 - 2 * r]);
module outline(in = 0) offset(delta = -in) rr(-WALL, -WALL, ROOM[0] + WALL, ROOM[1] + WALL, KOSE_R);
module outer() hull() {
  translate([0, 0, -BACK]) linear_extrude(E0) outline(AYAK);
  translate([0, 0, -BACK + AYAK]) linear_extrude(LT + BACK - AYAK - KENAR_R) outline();
  for (a = [0 : 15 : 90]) translate([0, 0, LT - KENAR_R + KENAR_R * sin(a) - E0]) linear_extrude(E0) outline(KENAR_R * (1 - cos(a)));
}
module room() translate([0, 0, -BACK - 1]) linear_extrude(ROOM[2] + BACK + 1) rr(0, 0, ROOM[0], ROOM[1], 1);
module pebble(x0, y0, x1, y1, z0, z1, c, r) hull() {      // üst kenarları pahlı, dik köşeleri yuvarlak blok: parmağa keskin gelmesin
  translate([0, 0, z0]) linear_extrude(z1 - c - z0) rr(x0, y0, x1, y1, r);
  translate([0, 0, z1 - E0]) linear_extrude(E0) offset(delta = -c) rr(x0, y0, x1, y1, r);
}
module along(x0, x1) translate([x0, CY, 0]) rotate([90, 0, 90]) linear_extrude(x1 - x0) children();     // kesit: (y, z), kameranın ekseninden

// ---- üst kabuk
module ridge() {                                          // kameranın sırtı; iki yanındaki oluk, su yolunun dışında
  n = SIRT_BOYUN; b = SIRT_BAS; z = LT + SIRT_BOYUN_H; c = b - n;
  along(SIRT_X[0], SIRT_X[1]) polygon([[-n, ROOM[2]], [n, ROOM[2]], [n, z], [b, z + c], [b, RT - SIRT_PAH], [b - SIRT_PAH, RT], [SIRT_PAH - b, RT], [-b, RT - SIRT_PAH], [-b, z + c], [-n, z]]);
  along(ON_DURDURUCU_X, SIRT_X[1]) translate([-b - 0.6, ROOM[2] + 1]) square([2 * b + 1.2, z + c - ROOM[2] - 1]);   // öndeki durdurucu
}
module groove(x, y0, y1, top, w, h) hull() {                  // V biçimli çizgi, uçları da eğik: kenarı keskin değil
  bar(x - w / 2 - E0, y0 - E0, x + w / 2 + E0, y1 + E0, top, top + E0);
  bar(x - E0 / 2, y0 + h, x + E0 / 2, y1 - h, top - h, top);
}
module lug(side) {
  y = side ? ROOM[1] + WALL : -WALL; m = side ? 1 : -1;
  for (x = [KULAK_X - KULAK_ARA / 2 - KULAK_ET, KULAK_X + KULAK_ARA / 2]) hull() {
    translate([x, y + m * MIL_DISARI, MIL_Z]) rotate([0, 90, 0]) cylinder(r = KULAK_R, h = KULAK_ET);
    translate([x, side ? y - 1 : y, 0.2]) cube([KULAK_ET, 1, KULAK_UST]);
  }
}
module shell() difference() {
  union() {
    difference() { outer(); room(); }
    ridge();
    if (LED_KULE[1] > 0) translate([LX, LY, ROOM[2]]) cylinder(d = LED_KULE[0], h = LID + LED_KULE[1]);
    lug(0); lug(1);
    for (w = TUS_DUVARLARI) bar(w[0], w[1], w[2], w[3], TUS_OKU[0][2], ROOM[2] + E0);       // tuş kartlarının yapıştığı duvarlar
    bar(MOTOR_YASTIGI[0], MOTOR_YASTIGI[1], MOTOR_YASTIGI[2], MOTOR_YASTIGI[3], MOTOR[0][2] + MOTOR[1][2], ROOM[2] + E0);
    bar(KART_YASTIGI[0], KART_YASTIGI[1], KART_YASTIGI[2], KART_YASTIGI[3], ARA_KART_1[0][2] + ARA_KART_1[1][2], ROOM[2] + E0);
    for (w = YUKSELTEC_YASTIKLARI) bar(w[0], w[1], w[2], w[3], YUKSELTEC[0][2] + YUKSELTEC[1][2], ROOM[2] + E0);
  }
  translate([0, 0, -BACK - 1]) linear_extrude(BACK + 1) outline(DIS_DUDAK);                 // arka kapağın oturduğu basamak
  // kamera: baş içeriden girer, halkaya dayanır; pencere dıştan
  translate([CX - KAMERA_YUVA / 2, CY - KAMERA_YUVA / 2, 0]) cube([KAMERA_YUVA, KAMERA_YUVA, CT]);
  translate([CX, CY, CT - 1]) cylinder(r = MERCEK_DELIGI_R, h = 9);
  translate([CX, CY, RT - PENCERE_YUVASI[1]]) cylinder(d = PENCERE_YUVASI[0], h = 9);
  bar(SIRT_IC[0], CY - SIRT_IC[2], SIRT_IC[1], CY + SIRT_IC[2], ROOM[2] - 1, RT - SIRT_TAVAN);     // sırtın içi boş
  bar(SIRT_IC[1] - 1, CY - SERIT_YARI_ENI, CX, CY + SERIT_YARI_ENI, ROOM[2] - 1, ROOM[2] + 1.3);     // kamera şeridi
  for (f = [SURGU_KAPALI_ON, OPEN]) detent(f, RT - DIL_CUKURU, 0.15);
  // tırtık: yalnız kapak kapalıyken açıkta kalan yerde, iki yanda; ortadan dilin burnu geçer
  for (i = [0 : TIRTIK[2] - 1], m = [0, 1]) mirror([0, m, 0]) translate([0, m ? -2 * CY : 0, 0])
    groove(TIRTIK[0] + i * (TIRTIK[1] - TIRTIK[0]) / (TIRTIK[2] - 1), CY + TIRTIK[5], CY + 20, RT, TIRTIK[3], TIRTIK[4]);
  bar(DURDURUCU_X[0] - 0.1, CY - DURDURUCU_YARI - 0.1, DURDURUCU_X[1] + 0.1, CY + DURDURUCU_YARI + 0.1, LT - DURDURUCU_Z[0], LT + 9);
  translate([LX, LY, 0]) cylinder(d = LED_CAP + 0.2, h = 99);
  // tuşlar
  translate([0, 0, ROOM[2] - E0]) linear_extrude(99) { read_shape(TUS_PAYI); stop_shape(TUS_PAYI); }
  translate([KR[0], KR[1], LT - OKU_HUNI[1]]) cylinder(d1 = OKU_CAP + 2 * TUS_PAYI, d2 = OKU_HUNI[0], h = OKU_HUNI[1] + E0);
  // ses
  for (x = [-1.5 : 1.5], y = [-0.5, 0.5]) translate([SPK[0] + x * IZGARA[1], SPK[1] + y * IZGARA[1], ROOM[2] - 1]) cylinder(d = IZGARA[0], h = LID + 9);
  translate([SPK[0], SPK[1], ROOM[2] - 1]) linear_extrude(1 + IZGARA_CEBI) square([GRILLE[0] + 0.4, GRILLE[1] + 0.4], center = true);
  translate([MIKROFON[0], MIKROFON[1], ROOM[2] - 1]) { cylinder(d = MIKROFON_DELIK, h = LID + 9); cylinder(d = MIKROFON_FILMI[0] + 0.2, h = 1 + MIKROFON_FILMI[1]); }
  // şarj konnektörü: burun duvarın içinden, gövde içeriden dayanır
  box(SARJ, 0.1);
  nose(BURUN_PAYI);
  for (y = [-WALL - MIL_DISARI, ROOM[1] + WALL + MIL_DISARI]) translate([KULAK_X - 30, y, MIL_Z]) rotate([0, 90, 0]) cylinder(d = MIL_DELIK, h = 60);
}
SPK = [HOPARLOR[0][0] + HOPARLOR[1][0] / 2, HOPARLOR[0][1] + HOPARLOR[1][1] / 2];
GRILLE = [3 * IZGARA[1] + IZGARA[0] + 2 * IZGARA_FILMI, IZGARA[1] + IZGARA[0] + 2 * IZGARA_FILMI];
module nose(g = 0) translate([ROOM[0] - 0.5, PLUG[0], PLUG[1]]) rotate([0, 90, 0]) linear_extrude(WALL + 0.5 + (g > 0 ? 9 : 0)) hull() for (m = [-1, 1]) translate([0, m * (BURUN[0] - BURUN[1]) / 2]) circle(d = BURUN[1] + g);

// ---- arka kapak
module back() difference() {
  union() {
    translate([0, 0, -BACK]) linear_extrude(BACK) outline(DIS_DUDAK + EK_BOSLUGU);
    for (w = [PIL_CITASI, PIL_TAKOZU, REED_CITASI, XIAO_TAKOZU]) bar(w[0], w[1], w[2], w[3], -E0, w[4]);
    for (p = PIMLER) translate([p[0], p[1], -E0]) cylinder(r = IVME_PIMI[0], h = IVME_PIMI[1]);
  }
  for (w = KABLO_KANALI) bar(w[0], w[1], w[2], w[3], -KANAL_DERINLIGI, 9);                    // kartın altındaki pil telleri
  // hareket sensörünün altındaki ok: +Y, kartın VCC ucu, parmak yönü
  translate([IVME_OKU[0], IVME_OKU[1], -IVME_OKU[3]]) linear_extrude(9) { translate([-IVME_OKU[2], -0.5]) square([2 * IVME_OKU[2] - 2, 1]); polygon([[IVME_OKU[2] - 3, -2], [IVME_OKU[2], 0], [IVME_OKU[2] - 3, 2]]); }
}

// ---- kamera kapağı: sırtın üstüne arkadan geçer, iki yandaki tırnak onu oluktan çıkarmaz; f = ön kenarının x'i
module detent(f, z, g = 0) {                              // dilin burnu: tepesi yuvarlatılmış çıkıntı, z = alt ucu
  h = RT + SURGU_BOSLUK + SURGU_ET - DIL[2] + E0 - z; w = h / tan(DIL_BURNU[2]);
  translate([f - SURGU_BOY + DIL_BURNU[0] + 0.3, CY, z]) rotate([90, 0, 0])
    linear_extrude(DIL_BURNU[3] + 2 * g, center = true) polygon([[-0.3 - g, 0], [0.3 + g, 0], [0.3 + g + w, h], [-0.3 - g - w, h]]);
}
module cover_profile(h = T0) {                            // h: tırnağın üstünün yüksekliği; dört deneme kapağı yalnız bununla ayrılır
  t = RT + SURGU_BOSLUK; o = SIRT_BAS + SURGU_BOSLUK + SURGU_ETEK; i = SIRT_BAS + SURGU_BOSLUK; l = SURGU_TIRNAK[0]; b = LT + SURGU_ALT; z = LT + SURGU_BOSLUK + h;
  difference() {
    translate([-o, b]) square([2 * o, t + SURGU_ET - b]);
    polygon([[-l, b - 1], [l, b - 1], [l, z], [i, z + i - l], [i, t], [-i, t], [-i, z + i - l], [-l, z]]);
  }
}
module seated(h = T0) translate([0, 0, play(h) / 2 - SURGU_BOSLUK]) children();       // kapak, oyununun ortasında durur
module cover(f, h = T0) seated(h) {
  r = f - SURGU_BOY; t = RT + SURGU_BOSLUK; o = SIRT_BAS + SURGU_BOSLUK + SURGU_ETEK; top = t + SURGU_ET;
  difference() {
    intersection() { along(r, f) cover_profile(h); pebble(r, CY - o, f, CY + o, LT, top, SURGU_PAH, SURGU_KOSE); }
    for (m = [-1, 1]) translate([0, CY + m * (DIL[1] + DIL_YARIGI) / 2, 0]) {                   // dilin iki yanındaki yarık, ağzı pahlı
      bar(r - 1, -DIL_YARIGI / 2, r + DIL[0], DIL_YARIGI / 2, t - 1, 99);
      hull() { bar(r - 1, -DIL_YARIGI / 2 - 0.3, r + DIL[0] + 0.3, DIL_YARIGI / 2 + 0.3, top, top + 1); bar(r - 1, -DIL_YARIGI / 2, r + DIL[0], DIL_YARIGI / 2, top - 0.3, top + 1); }
      translate([r, 0, t - 1]) linear_extrude(9) polygon([[-1, -DIL_YARIGI / 2 - 1.3], [0.3, -DIL_YARIGI / 2], [0.3, DIL_YARIGI / 2], [-1, DIL_YARIGI / 2 + 1.3]]);
    }
    translate([r + DIL_UCU, CY - DIL[1] / 2, t - 1]) cube([DIL[0] - DIL_UCU, DIL[1], 1 + SURGU_ET - DIL[2]]);      // dil incedir; pahlı ucu tam kalınlıkta kalır
    for (i = [0 : 2]) groove(f - 3 - 2 * i, CY - 5, CY + 5, top, 0.8, 0.4);                      // parmağın tutunduğu üç çizgi
    n = search(h, TIRNAK_SERISI);                                                                // kapağın numarası: başparmak kenarında 1–4 çukur nokta
    if (len(n) > 0) for (i = [0 : n[0]]) translate([r + KAPAK_NOKTASI[3] + i * KAPAK_NOKTASI[4], CY - KAPAK_NOKTASI[5], top - KAPAK_NOKTASI[2]]) cylinder(d1 = KAPAK_NOKTASI[1], d2 = KAPAK_NOKTASI[0] + 0.02, h = KAPAK_NOKTASI[2] + E0);
  }
  intersection() { detent(f, RT - DIL_BURNU[1]); translate([r, CY - 50, RT - 5]) cube([20, 100, 5 + SURGU_BOSLUK + SURGU_ET - DIL[2] + E0]); }
}
module cover_flat(h) translate([-SURGU_KAPALI_ON, CY, RT + play(h) / 2 + SURGU_ET]) rotate([180, 0, 0]) cover(SURGU_KAPALI_ON, h);      // düz üstü tablada
module sweep() seated() along(OPEN - SURGU_BOY, SURGU_KAPALI_ON) cover_profile();      // kapağın yolda süpürdüğü hacim; burun ayrı denetlenir
module stop() pebble(DURDURUCU_X[0], CY - DURDURUCU_YARI, DURDURUCU_X[1], CY + DURDURUCU_YARI, LT - DURDURUCU_Z[0], LT + DURDURUCU_Z[1], SURGU_PAH, 0.4);

// ---- dökme silikon tuş zarları: kapağın iç yüzüne yapışır, çevresindeki ince halka esner
module read_shape(g = 0) translate(KR) circle(d = OKU_CAP + 2 * g);
module stop_shape(g = 0) translate(KS) offset(r = 1 + g) square([DUR_EN[0] - 2, DUR_EN[1] - 2], center = true);
module any(r, g = 0) { if (r) read_shape(g); else stop_shape(g); }
module mat(r) {
  low = ROOM[2] - ZAR_ET; top = r ? LT - OKU_CUKUR : LT + DUR_KABARIK; e = 0;
  translate([0, 0, low]) linear_extrude(ZAR_ET) difference() { any(r, ZAR_HALKA[0] + ZAR_BANT); any(r, ZAR_HALKA[0]); }
  translate([0, 0, low]) linear_extrude(ZAR_HALKA[1]) any(r, ZAR_HALKA[0] + E0);
  translate([0, 0, low]) linear_extrude(top - low) any(r);
  // ISO 24503: işlevi başlatan tuşta nokta, durduranda çubuk
  if (r) translate([KR[0], KR[1], top - E0]) cylinder(d1 = OKU_NOKTA[0], d2 = OKU_NOKTA[0] - 0.4, h = OKU_NOKTA[1]);
  else translate([KS[0], KS[1], top - E0]) hull() for (m = [-1, 1]) translate([0, m * (DUR_CUBUK[1] - DUR_CUBUK[0]) / 2, 0]) cylinder(d1 = DUR_CUBUK[0], d2 = DUR_CUBUK[0] - 0.1, h = DUR_CUBUK[2]);
}
// tek parça açık kalıp: zar ters dökülür, arkası spatulayla sıyrılır; havaya açık olduğu için tek bileşenli nötr silikon da kurur
module mould() {
  h = LT + DUR_KABARIK + DUR_CUBUK[2] - ROOM[2] + ZAR_ET;
  difference() {
    cube([22.4, 14.2, h + 1.2]);
    translate([6.4, 7.1, h + 1.2]) rotate([180, 0, 0]) translate([-KR[0], -KR[1], -(ROOM[2] - ZAR_ET)]) mat_hole(true);
    translate([16.8, 7.1, h + 1.2]) rotate([180, 0, 0]) translate([-KS[0], -KS[1], -(ROOM[2] - ZAR_ET)]) mat_hole(false);
  }
}
module mat_hole(r) { mat(r); translate([0, 0, ROOM[2] - ZAR_ET - 1]) linear_extrude(1 + E0) any(r, ZAR_HALKA[0] + ZAR_BANT); }

// ---- içindekiler
module window(g = 0) translate([CX, CY, RT - PENCERE[1] - g]) cylinder(d = PENCERE[0] + 2 * g, h = PENCERE[1] + g);
module led(g = 0) translate([LX, LY, 0]) {
  translate([0, 0, LED[0][2]]) cylinder(d = LED_CAP + 0.2 + (g > 0 ? 2 * g : -0.24), h = LTOP - LED[0][2] - 1.5);
  translate([0, 0, LTOP - 1.5]) sphere(d = LED_CAP);
  translate([0, 0, LED[0][2]]) cylinder(d = LED_FLANS, h = 1);
}
module gyro(g = SWELL) difference() { box(IVME, g); for (p = IVME_DELIKLERI) translate([p[0], p[1], -1]) cylinder(d = IVME_DELIK_CAP - 0.2, h = 99); }
module antenna() boards(ANTEN, 0);                        // yan duvardaki yüz ile tavana kıvrılan yüz
module boards(list, g = SWELL) for (p = list) box(p, g);
module keys() { mat_shrunk(true); mat_shrunk(false); }
module mat_shrunk(r) translate([0, 0, -0.01]) mat(r);
module cone(z0, z1) translate([CX, CY, z0]) cylinder(r1 = MERCEK_R + (z0 - CT) * tan(GORUS_DERECE / 2), r2 = MERCEK_R + (z1 - CT) * tan(GORUS_DERECE / 2), h = z1 - z0);
module cables(list = KABLOLAR) for (c = list) for (i = [0 : len(c[1]) - 2]) hull() for (p = [c[1][i], c[1][i + 1]]) translate(p - c[0] / 2) cube(c[0]);
module sunk(list) for (c = list) for (i = [0 : len(c[1]) - 2]) hull() for (p = [c[1][i], c[1][i + 1]]) translate([p[0] - c[0][0] / 2, p[1] - c[0][1] / 2, -9]) cube([c[0][0], c[0][1], p[2] + c[0][2] / 2 + 9]);
module all_parts() { boards(ON_SHELL); boards(ON_BACK); gyro(); led(); antenna(); keys(); }
module swept(p) translate([p[0][0] + 0.02, p[0][1] + 0.02, -9]) cube([p[1][0] - 0.04, p[1][1] - 0.04, p[0][2] + p[1][2] + 9 - 0.02]);     // arkadan düz iner

if (part == "shell") shell();
if (part == "back") back();
if (part == "cover") cover(SURGU_KAPALI_ON);
for (i = [0 : 3]) if (part == str("cover_", i + 1)) cover(SURGU_KAPALI_ON, TIRNAK_SERISI[i]);
if (part == "cover_set") for (i = [0 : 3]) translate([(i % 2) * (SURGU_BOY + 4), floor(i / 2) * 18, 0]) cover_flat(TIRNAK_SERISI[i]);
if (part == "stop") stop();
if (part == "mould") mould();
if (part == "mat_read") mat(true);
if (part == "mat_stop") mat(false);
if (part == "window") window();
if (part == "scene") { color([0.20, 0.24, 0.31]) shell(); color([0.86, 0.18, 0.24]) back(); color([0.98, 0.80, 0.15]) cover(OPEN); color([0.9, 0.9, 0.9]) { stop(); mat(true); mat(false); } }

if (part == "probe_kabuk_arka") intersection() { shell(); back(); }
if (part == "probe_kabuk_parca") intersection() { shell(); union() { all_parts(); translate([0, 0, 0.02]) window(); translate([-0.02, 0, 0]) nose(-0.04); } }
if (part == "probe_arka_parca") intersection() { back(); all_parts(); }
if (part == "probe_kablo") intersection() { cables(); union() { shell(); back(); all_parts(); } }
// anten kablosu, çevresindeki en az aralıkla birlikte, hiçbir tele değmemeli
if (part == "probe_kablo_anten") intersection() { cables([[ANTEN_KABLOSU[0] + 2 * (ANTEN_ARALIK - 0.01) * [1, 1, 1], ANTEN_KABLOSU[1]]]); cables(OBUR_KABLOLAR); }
if (part == "probe_kayis") intersection() { shell(); for (y = [-WALL - 6, ROOM[1] + WALL + 0.8]) translate([KULAK_X - KAYIS_EN / 2, y, -1]) cube([KAYIS_EN, 5.2, 5]); }     // 22 mm kayış iki kulağın arasına girer
if (part == "probe_parca_anten") intersection() { union() { boards(ON_SHELL); boards(ON_BACK); gyro(); led(); keys(); } antenna(); }
if (part == "probe_zar_parca") intersection() { keys(); union() { boards(ON_SHELL); boards(ON_BACK); led(); } }
if (part == "probe_kapak_kapali") intersection() { cover(SURGU_KAPALI_ON); all_outside(); }
if (part == "probe_kapak_acik") intersection() { cover(OPEN); all_outside(); }
if (part == "probe_kapak_yolu") intersection() { sweep(); all_outside(); }
module all_outside() { shell(); stop(); mat(true); mat(false); led(); translate([0, 0, 0.02]) window(-0.01); }
// kapak yandan, yukarı ya da ileri-geri çıkabilir mi: 0,6 mm itilince mutlaka bir yere dayanmalı (boş değilse tutuluyor)
if (part == "probe_tutar_yukari") intersection() { translate([0, 0, 0.6]) sweep(); shell(); }
if (part == "probe_tutar_yan") intersection() { translate([0, 0.6, 0]) sweep(); shell(); }
if (part == "probe_tutar_on") intersection() { translate([0.6, 0, 0]) cover(SURGU_KAPALI_ON); shell(); }
if (part == "probe_tutar_arka") intersection() { translate([-0.6, 0, 0]) cover(OPEN); stop(); }
// kapak oyunu kadar kalkmışken 0,8 mm geri itilince dilin burnu çukurun yamacına dayanmalı: boşsa kapağı tutan bir şey kalmaz
if (part == "probe_tutar_dil") intersection() { translate([-0.8, 0, play(T0) / 2 - 0.02]) cover(SURGU_KAPALI_ON); shell(); }
if (part == "probe_gorus_acik") intersection() { union() { shell(); stop(); cover(OPEN); mat(true); mat(false); led(); } cone(CT + E0, CT + 40); }
// kapalıyken her ışın önce kapağın alt yüzüne çarpar: o düzlemde koninin kapaksız kalan yeri olmamalı
if (part == "probe_gorus_kapali") difference() { cone(RT + SURGU_BOSLUK + E0, RT + SURGU_BOSLUK + 0.06); cover(SURGU_KAPALI_ON); }
if (part == "probe_yol_kabuk") intersection() { shell(); union() { for (p = ON_SHELL) if (p != SARJ) swept(p); for (p = ON_BACK) swept(p); swept(IVME); } }
// konnektör: burnu duvara girmeden iner, sonra ileri itilir
if (part == "probe_yol_konnektor") intersection() { shell(); translate([-GERIDE[1], 0, 0]) { swept(SARJ); nose(-0.04); } }
// montaj sırası (dizme.json): her parça inerken ve ileri itilirken, önce takılmış parçalara değmemeli
if (part == "probe_yol_parca") for (i = [1 : len(SIRA) - 1]) intersection() {
  for (p = SIRA[i]) hull() for (dx = [0, i == GERIDE[0] ? -GERIDE[1] : 0]) translate([dx, 0, 0]) swept(p);
  for (j = [0 : i - 1]) boards(SIRA[j]);
}
// karta dışarıda lehimlenen teller onunla birlikte arkadan düz iner
if (part == "probe_yol_kablo") intersection() { sunk(INEN_KABLOLAR); union() { shell(); led(); antenna(); for (i = [0 : len(SIRA) - 2]) boards(SIRA[i]); } }
if (part == "probe_yol_arka") intersection() { union() { boards(ON_SHELL); led(); antenna(); cables(KABUK_KABLOLARI); } union() { for (p = ON_BACK) swept(p); swept(IVME); back(); } }
// su yolu: bütün kapatıcılar takılıyken iç boşluğun yüzeyi dıştan ayrı bir yüzey olmalı (v13_case.py sayar)
if (part == "probe_su") union() {
  shell(); translate([0, 0, 0.01]) back();
  translate([0, 0, -BACK]) linear_extrude(BACK) difference() { outline(DIS_DUDAK - E0); outline(DIS_DUDAK + EK_BOSLUGU + E0); }      // silikon
  if (!LEAK) window(0.1);
  led(0.1);
  translate([0, 0, 0.01]) { mat(true); mat(false); }
  translate([SPK[0], SPK[1], ROOM[2] + IZGARA_CEBI - 0.1]) linear_extrude(0.11) square(GRILLE, center = true);
  translate([MIKROFON[0], MIKROFON[1], ROOM[2] + MIKROFON_FILMI[1] - 0.1]) cylinder(d = MIKROFON_FILMI[0], h = 0.11);
  box(SARJ, 0.11); nose(BURUN_PAYI + 0.02);
}
