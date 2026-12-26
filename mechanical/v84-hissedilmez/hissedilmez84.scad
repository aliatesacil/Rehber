// REHBER v84 — "Hissedilmez" normal bileklik gövdesi (v83'ün eğimli bant-gövde yeniden yerleşimi)
//
// Amaç: kullanıcı bilekliği kolunda hissetmesin. v83 ölçümleri (scripts/mechanical/wear_comfort_check.py):
//   düz 41 mm taban yuvarlak bilekte yalnız ortadan (PPG kubbesinden) basıyor, kenarlar 10-13 mm havada,
//   kenar yüksekliği ciltten 14-16 mm (yen takılır), 47 mm önkol boyu bilek çizgisini 3,5 mm aşıyor,
//   eş eksenli step motoru (Z 4,3..10,3) 9,85 mm üst kabuğun dışına taşıyor.
// v84 çözümleri:
//   - Alt yüz bilek ekseni etrafında silindir, beş bedende: XS R 33, S R 38, M R 44, L R 47, XL R 54. Beden bilek
//     çevresine değil, bilek sırtının eğriliğine göre seçilir (beden tarağı: beden_taragi84.scad).
//     Uçlarda 0,4 mm karesel "kayak" kalkışı. Üst kapak, elektronik ve tuşlar bütün bedenlerde aynıdır
//     (R_REF = 44 düzen ekseni); yalnız taban tepsisi ve yan pillerin açısı değişir.
//     Üst yüz R_O = 41,5 mm yastık: merkez 9,5 mm, kenar ~7,3 mm (M).
//   - Önkol boyu 35 mm (v83: 47); distal burun 40° eğik kamera yüzü (bilek bükümünde ele değmez).
//   - Pil iki ince hücreye bölündü (2 x 451230-sınıfı, yanlarda, alt yüze teğet): ağırlık merkezi alçak ve ortada.
//   - Motorlu tambur yerine sabit, 40° ileri bakan kamera + elle hissedilen sürgülü mahremiyet kapağı
//     (Hall ile konum bilgisi): motor sesi/titreşimi yok, gövde çıkıntısı yok, sızdırmazlık kolay.
//   - Yaylı (yüzer) PPG adası: 0,7 mm dışarıda, yayla sınırlı kuvvet; her bilekte temas, basınç noktası yok.
//   - Tuşlar pillerin üstünde, iki yanda (STOP çubuk, READ nokta + çukur, ISO 24503 0,6 mm).
//   - 22 mm standart yaylı pim (spring bar) yan yuvalarda, cilde 2,25 mm yükseklikte; kayış teğet çıkar.
//   - Alt yüzde 2 boyuna nefes kanalı (±21°; ter buharı uçlardan çıkar). L/XL: ek yeri ve kayış yuvası yükselen
//     yan alt yüz kadar yukarıda; XL: yastık tavana sığmak için 401230-sınıfı (4,0 mm) hücreler.
//   - Vida yok: PSA conta + kademeli dudak (giyilebilirlerde yaygın kapalı gövde); pil kullanıcıca değişmez.
//
// Koordinatlar: X çevresel (merkez 0), Y önkol (proksimal 0 -> distal L), Z yukarı; cilt tepe noktası z = 0,
// bilek (silindir) ekseni (x=0, z=-R_I) boyunca Y.

$fn = 48;
size = "M";          // 3XS | XXS | XS | S | M | L | XL  (alt tepsi bedeni; 3XS ve XXS çocuk bedenleri)
part = "assembly";   // base | top | caps | window | diffuser | shutter | island | island_flush | seals | pads | worn | maket | assembly | cutaway | wrist | none
probe = 0;
shutter_closed = 0;  // 0: açık, 1: kapalı (mahremiyet)
island_press = 0;    // 0: dinlenme (0,7 mm dışarıda), 1: tam basılı

// ---- Gövde zarfı ----
R_REF = 44.0;                // düzen ekseni: üst kapak, yan yüzler, tuşlar, kayış yuvası (bütün bedenlerde aynı)
R_I = size == "3XS" ? 27.0 : size == "XXS" ? 29.5 : size == "XS" ? 33.0 : size == "S" ? 38.0 : size == "L" ? 47.0 : size == "XL" ? 54.0 : 44.0;   // alt yüz (cilt) yarıçapı
XE = 23.0;                   // M bedeninde alt yüzde yarım kiriş
PHI_E = asin(XE / R_REF);    // 31,51°: yan yüzler R_REF ekseninden ışınsal
T_C = 9.5;                   // merkez radyal kalınlık
R_O = 41.5;                  // üst yüz yastık yarıçapı (kenara doğru incelme)
E_O = T_C - R_O + R_REF;     // üst yüz yay merkezinin düzen eksenine uzaklığı
L = 35.0;                    // önkol boyu
YM = L / 2;
RC = 2.4;                    // çevresel kenar yuvarlatması
RE = 3.0;                    // proksimal/distal üst kenar yuvarlatması
SKI = 0.4; SKI_L = 2.5;      // alt yüz uç kalkışı (karesel): 0,9 x 4 mm temas boyunu %23 kısaltıyordu
WALL = 1.0; FLOOR = 1.0;
SEAM = 0.2;                  // ek yeri boşluğu (SPLIT aşağıda: bedene göre)
FN_BIG = 144;

function rho_o(phi) = E_O * cos(phi) + sqrt(R_O * R_O - E_O * E_O * sin(phi) * sin(phi));
function pxz(phi, rho) = [rho * sin(phi), rho * cos(phi) - R_REF];
// Yan yüzün (R_REF ışını) bedene göre alt yüzle kesiştiği yarıçap (R_REF ekseninden)
D_SK = R_I - R_REF;
R_FACE = -D_SK * cos(PHI_E) + sqrt(D_SK * D_SK * cos(PHI_E) * cos(PHI_E) - D_SK * D_SK + R_I * R_I);
REC_SHIFT = max(0, R_FACE - R_REF);   // L/XL: basık alt yüz yanlarda yükselir; ek yeri o kadar yukarı (üst kapak 3XS..M aynı)
STRAP_SHIFT = R_FACE - R_REF;         // Tüm 7 bedende kayış yuvası ve yaylı pim cilde tam 2,25 mm kalır (3XS..S dahil)
SPLIT = 4.6 + REC_SHIFT;              // radyal ek yeri (taban tepsisi / üst kapak)

module at_arc(phi, rho) translate([0, 0, -R_I]) rotate([0, phi, 0]) translate([0, 0, rho]) children();     // cilt ekseni
module at_ref(phi, rho) translate([0, 0, -R_REF]) rotate([0, phi, 0]) translate([0, 0, rho]) children(); // düzen ekseni
module axis_cyl(r, y0 = -10, y1 = L + 10, fn = FN_BIG)   // düzen ekseni (ek yeri, dudak)
    translate([0, 0, -R_REF]) rotate([-90, 0, 0]) translate([0, 0, y0]) cylinder(r = r, h = y1 - y0, $fn = fn);

module section2d(inset = 0) {
    pts = concat([[0, -R_REF]], [for (i = [0:72]) let(ph = -PHI_E + 2 * PHI_E * i / 72) pxz(ph, rho_o(ph))]);
    offset(r = RC) offset(delta = -RC - inset) polygon(pts);
}
module slice(y, inset) translate([0, y + 0.005, 0]) rotate([90, 0, 0]) linear_extrude(0.01) section2d(inset);
module outer_hull(inset = 0, y0 = 0, y1 = L, re = RE) {
    n = 6;
    hull() for (k = [0:n]) {
        th = 90 * k / n;
        slice(y0 + re * (1 - sin(th)), inset + re * (1 - cos(th)));
        slice(y1 - re * (1 - sin(th)), inset + re * (1 - cos(th)));
    }
}
// Cilt gövdesi: R_I silindiri + uçlarda karesel kalkış (dönel profil). ski = 0: kalkışsız (iç taban).
module skin_body(extra = 0, ski = SKI) {
    translate([0, 0, -R_I]) rotate([-90, 0, 0]) {
        translate([0, 0, -6]) cylinder(r = R_I + extra, h = L + 12, $fn = FN_BIG);
        if (ski > 0) {
            n = 10;
            rotate_extrude($fn = FN_BIG) polygon(concat([[0, -6], [R_I + extra + ski, -6]],
                [for (i = [0:n]) let(y = SKI_L * i / n) [R_I + extra + ski * pow(1 - y / SKI_L, 2), y]],
                [[0, SKI_L]]));
            rotate_extrude($fn = FN_BIG) polygon(concat([[0, L + 6], [R_I + extra + ski, L + 6]],
                [for (i = [0:n]) let(y = L - SKI_L * i / n) [R_I + extra + ski * pow(1 - (L - y) / SKI_L, 2), y]],
                [[0, L - SKI_L]]));
        }
    }
}

// ---- Kayış yuvası (22 mm yaylı pim) — her iki yan, tüm bedenlerde cilde 2,25 mm ----
REC_D = 3.0; REC_R0 = 0.5 + STRAP_SHIFT; REC_R1 = 4.0 + STRAP_SHIFT; REC_HW = 11.3;
BAR_T = -1.4; BAR_R = 2.25 + STRAP_SHIFT; TUBE_D = 3.0;
module side_frame(s) mirror([s < 0 ? 1 : 0, 0, 0]) translate([0, 0, -R_REF]) rotate([0, PHI_E, 0]) children();
module strap_recess() for (s = [-1, 1]) side_frame(s) {
    translate([-REC_D, YM - REC_HW, R_REF + REC_R0]) cube([REC_D + 6, 2 * REC_HW, REC_R1 - REC_R0]);
    // pim uçları için kör delikler (Ø1,1 x 1,6) — kulaklar içinde
    translate([BAR_T, YM - REC_HW - 1.6, R_REF + BAR_R]) rotate([-90, 0, 0]) cylinder(d = 1.1, h = 2 * REC_HW + 3.2, $fn = 24);
}
module strap_guard() for (s = [-1, 1]) side_frame(s)
    translate([-REC_D - 0.8, YM - REC_HW - 2.4, R_REF + STRAP_SHIFT - 1.0]) cube([REC_D + 7, 2 * REC_HW + 4.8, (REC_R1 - STRAP_SHIFT) + 1.8]);
module strap_ends() for (s = [-1, 1]) side_frame(s) {   // kayış ucu zarfı (probe)
    translate([BAR_T, YM - REC_HW + 0.15, R_REF + BAR_R]) rotate([-90, 0, 0]) cylinder(d = TUBE_D, h = 2 * REC_HW - 0.3, $fn = 32);
    translate([BAR_T, YM - REC_HW + 0.15, R_REF + BAR_R - 1.0]) cube([8, 2 * REC_HW - 0.3, 2.0]);
}
module spring_bars() for (s = [-1, 1]) side_frame(s) {
    translate([BAR_T, YM - REC_HW + 0.05, R_REF + BAR_R]) rotate([-90, 0, 0]) cylinder(d = 1.8, h = 2 * REC_HW - 0.1, $fn = 24);
    translate([BAR_T, YM - REC_HW - 1.4, R_REF + BAR_R]) rotate([-90, 0, 0]) cylinder(d = 1.0, h = 2 * REC_HW + 2.8, $fn = 20);
}

// ---- Kamera: sabit, 40° ileri; burun yüzü, iç pencere, sürgülü mahremiyet kapağı ----
CAM_TILT = 40;
CAM_U = [0, sin(CAM_TILT), cos(CAM_TILT)];        // optik eksen
CAM_S = [0, cos(CAM_TILT), -sin(CAM_TILT)];       // yüz düzleminde aşağı-distal
CAM_O = [0, 32.11, 8.10];                         // burun yüzü düzlemi üzerindeki eksen noktası
FACET_HX = 8.6;                                   // burun yüzü yarı genişliği
module cam_frame(ax = 0) translate(CAM_O + ax * CAM_U) rotate([-CAM_TILT, 0, 0]) children();
// cam_frame içinde: yerel z = optik eksen (dışa), yerel y = yüz düzleminde aşağı-distal (CAM_S; −y tavana doğru), x = X
module facet_cut() cam_frame() translate([-FACET_HX, -30, 0]) cube([2 * FACET_HX, 60, 30]);
module facet_cavity_limit() cam_frame(-1.6) translate([-FACET_HX - 2, -30, 0]) cube([2 * FACET_HX + 4, 60, 30]);
module cam_opening() cam_frame() translate([-2.0, -2.0, -1.7]) cube([4.0, 4.0, 2.5]);
SH_X = 5.4; SH_Y = 6.4; SH_T = 0.7; SH_TRAVEL = 5.4;
module shutter_groove() cam_frame() translate([-SH_X / 2 - 0.15, -SH_Y / 2 - 0.15, -SH_T - 0.1]) cube([SH_X + SH_TRAVEL + 0.3, SH_Y + 0.3, 1]);
module shutter_part(closed = shutter_closed) cam_frame() translate([closed ? 0 : SH_TRAVEL, 0, 0]) {
    translate([-SH_X / 2, -SH_Y / 2, -SH_T - 0.05]) cube([SH_X, SH_Y, SH_T]);
    // Yen takılmasını önleyen eğimli/yuvarlatılmış dokunsal tutamak (0,45 mm çıkıntı; Y uçları 45° rampalı)
    hull() {
        translate([-0.7, -SH_Y / 2 + 0.7, -0.08]) cube([1.4, SH_Y - 1.4, 0.08]);
        translate([-0.32, -SH_Y / 2 + 1.45, 0.34]) cube([0.64, SH_Y - 2.9, 0.11]);
    }
}
// İç PC pencere, burun iç düzlemine (cam_frame(-1,6)) içten PSA ile yapışır. IP hesabı: 4 x 4 açıklığın her
// kenarında >= 0,8 mm bant (eski 5,0 x 4,6 pencerede 0,30 mm). Üst (tavan tarafı, yerel −y) kenar tavanın iç
// eğrisine girdiği için tavanda pencere kadar sığ bir cep açılır; cebin üstünde en az 0,74 mm PC kalır (düşey;
// kapak oluğunun altındaki burun duvarı 0,8 mm, gövde duvarı 1,0 mm).
WIN_W = 5.6; WIN_H = 5.6; WIN_R = 0.8; WIN_T = 0.7;
module rrect_c(w, h, r) offset(r = r) offset(delta = -r) square([w, h], center = true);
module window_part() cam_frame(-1.6) translate([0, 0, -WIN_T]) linear_extrude(WIN_T) rrect_c(WIN_W, WIN_H, WIN_R);
module window_pocket() cam_frame(-1.6) translate([0, 0, -WIN_T - 0.05]) linear_extrude(WIN_T + 0.05) rrect_c(WIN_W + 0.1, WIN_H + 0.1, WIN_R + 0.05);
module ccm() cam_frame(-2.35) translate([-3, -3, -4.4]) cube([6, 6, 4.4]);
module fov_cone(len = 18, half = 35) cam_frame(-2.35) cylinder(r1 = 0.01, r2 = len * tan(half), h = len, $fn = 48);

// ---- Az ışık / görünürlük LED'i: parlama önleyici gömülü optik siper + buzlu difüzör ----
// Kamera ekseninden 5,2 mm sola kayık (parlak ilaç kutularında doğrudan ayna parlamasını kırar),
// 1,6 mm derin mat-siyah gömülü yuva + kamera penceresi/kapak oluğuyla arada >= 1,05 mm tam derinlikli opak perde.
LED_X = -5.2;
LED_AP_W = 2.6; LED_AP_H = 2.8;       // dış parlama önleyici gömülü açıklık (7,3 mm², 41° yarı-açı perdeleme)
// Buzlu PC difüzör lensi, burun iç düzlemine içten PSA ile yapışır. IP hesabı her kenarda >= 0,8 mm bant ister
// (eski 3,1 x 3,2 difüzörde 0,20 mm): yanlarda ve altta (yerel +y) 0,8 mm. Üst kenar (yerel −y) dış köşede (x ≈ −6,7)
// tavanın iç eğrisine çarpar: penceredeki gibi tavanda en az 0,74 mm PC bırakınca üst bant ancak 0,6 mm olur (SIĞMADI;
// kural 0,8). 0,8 mm için ya LED merkeze kaymalı (parlama geometrisi değişir) ya da difüzör 2K kalıplanmalı.
LED_DIF_W = 4.2; LED_DIF_Y = [-2.0, 2.2]; LED_DIF_R = 0.8;
LED_DIF_H = LED_DIF_Y[1] - LED_DIF_Y[0];
module led_opening() cam_frame() translate([LED_X - LED_AP_W / 2, -LED_AP_H / 2, -1.7]) cube([LED_AP_W, LED_AP_H, 2.5]);
module led_dif2d(grow = 0) translate([LED_X, (LED_DIF_Y[0] + LED_DIF_Y[1]) / 2]) rrect_c(LED_DIF_W + 2 * grow, LED_DIF_H + 2 * grow, LED_DIF_R + grow);
module led_diffuser_part() cam_frame(-1.6) translate([0, 0, -WIN_T]) linear_extrude(WIN_T) led_dif2d();
module led_diffuser_pocket() cam_frame(-1.6) translate([0, 0, -WIN_T - 0.05]) linear_extrude(WIN_T + 0.05) led_dif2d(0.05);
module led_pkg() cam_frame(-2.35) translate([LED_X - 1.3, -1.4, -1.2]) cube([2.6, 2.8, 1.2]);  // yuva: 2016 kılıflı LED (Cree JB2016, 2,0 x 1,6 x 0,5 mm) + esnek devre; 2835/3014 sığmaz
// Optik perde denetim hacmi: LED açıklığı (x=-3,90) ile kapak oluğu (x=-2,85) arasında 1,0 mm tam derinlikli opak duvar
module optical_baffle_keepout() cam_frame() translate([-3.88, -1.35, -1.55]) cube([1.0, 2.7, 1.45]);

// ---- Pil hücreleri (2 x 451230-sınıfı; +%10 şişme payı) ----
CELL_RB = R_I + FLOOR + 0.2;
CELL_XC = size == "M" ? 14.565 : size == "S" ? 14.2 : size == "XS" ? 13.9 : size == "XXS" ? 13.9 : size == "3XS" ? 13.5 : size == "XL" ? 14.2 : 14.60;   // L: 14,60 mm (0,000 mm³ çakışma)
CELL_PHI = asin(CELL_XC / CELL_RB);
// XL'de basık taban hücreyi yanlarda yükseltir, yastık tavana sığmak için 401230-sınıfı (4,0 mm) hücre
CELL_SZ = [12.4, 30.4, size == "XL" ? 4.4 : 4.95];
CELL_Y0 = (L - CELL_SZ[1]) / 2;
module cells() for (s = [-1, 1]) at_arc(s * CELL_PHI, CELL_RB) translate([-CELL_SZ[0] / 2, CELL_Y0, 0]) cube(CELL_SZ);

// ---- Ana kart (merkez rijit, 0,8 mm 6 katman, iki yüz) ----
PCB_Z0 = 2.6; PCB_T = 0.8; PCB_Z1 = PCB_Z0 + PCB_T;
PCB_X = 8.3; PCB_Y0 = 1.4; PCB_Y1 = 25.8;
module pcb() translate([-PCB_X, PCB_Y0, PCB_Z0]) cube([2 * PCB_X, PCB_Y1 - PCB_Y0, PCB_T]);
SPK_O = [2.6, 1.6]; SPK_SZ = [5.5, 12.0, 3.0];      // LS1 PUI AS01208MS-SC12-WP-R
module speaker_body() translate([SPK_O[0], SPK_O[1], PCB_Z1]) cube(SPK_SZ);
module top_ics() {
    translate([-8.0, 1.7, PCB_Z1]) cube([7.5, 7.5, 0.9]);              // U1 ESP32-S3
    translate([-5.55, 13.7, PCB_Z1]) cube([11.1, 12.1, 1.04]);          // U2 nRF9151 SiP
    speaker_body();                                                     // LS1 hoparlör (yukarı ateşli)
    translate([-1.5, 19.5, PCB_Z1 + 1.04]) cylinder(d = 7.0, h = 2.0);  // Z-LRA (SiP kalkanına yapışık)
    translate([-8.3, 21.5, PCB_Z1]) cube([2.65, 3.5, 1.1]);             // MK1
    translate([5.65, 15.0, PCB_Z1]) cube([2.65, 3.5, 1.1]);             // MK2
    translate([5.65, 21.6, PCB_Z1]) cube([2.8, 2.9, 1.1]);              // U7 TMAG5273 (kapak mıknatısı)
}
module bottom_ics() {
    translate([-3.45, 18.5, PCB_Z0 - 0.9]) cube([6.9, 5.9, 0.9]);       // U3 eSIM MFF2
}
// ---- Sızdırmazlık (IP67 tasarım hedefi; hesap: docs/mechanical/IP_HESABI.md, scripts/mechanical/ip_estimate.py) ----
// Proje kuralı: her yapıştırma ve conta bandı kesintisiz >= 0,8 mm (docs/incidents/2026-11-28-normal-kasa-incelemesi.md).
// Elastomer ve yapışkan parçalar takılı (sıkışmış) hâlleriyle çizilir: komşularına değerler, girmezler.
SEAL_LAND = 0.8;

// Hoparlör LS1: ön yüz çift taraflı bantla tavanın altındaki düz bir oturma çerçevesine yapışır (üretici IPX8
// koşulu "doğru monte edilirse"). Eğri tavan ön yüzden 0,75-2,01 mm uzaktaydı; çerçeve bu boşluğu kapatır.
// Izgara izi daraltıldı: bant her kenarda >= 0,8 mm. Çerçevenin sağ kenarı READ tuşunun LSR eteğinden uzak durur.
SPK_FACE_Z = PCB_Z1 + SPK_SZ[2];
SPK_TAPE = 0.15;                                 // ön yüz bandı (sıkışmış kalınlık)
SPK_SEAT_Z = SPK_FACE_Z + SPK_TAPE;              // oturma çerçevesinin alt yüzü
GRILLE_X = [SPK_O[0] + SEAL_LAND, 6.84]; GRILLE_Y0 = 2.6; GRILLE_N = 6; GRILLE_P = 1.7; GRILLE_W = 0.75;
SPK_SEAT_X1 = GRILLE_X[1] + SEAL_LAND;           // 7,64 (ön yüz 8,1'e kadar; dış 0,46 mm bantsız)
module grille2d() translate([GRILLE_X[0], GRILLE_Y0]) square([GRILLE_X[1] - GRILLE_X[0], (GRILLE_N - 1) * GRILLE_P + GRILLE_W]);
module speaker_seat() intersection() {
    translate([0, 0, SPK_SEAT_Z]) linear_extrude(20) difference() {
        translate([SPK_O[0], WALL - 0.5]) square([SPK_SEAT_X1 - SPK_O[0], SPK_O[1] + SPK_SZ[1] - WALL + 0.5]);
        grille2d();
    }
    outer_hull();
}
module speaker_tape() translate([0, 0, SPK_FACE_Z]) linear_extrude(SPK_TAPE) difference() {
    translate(SPK_O) square([SPK_SEAT_X1 - SPK_O[0], SPK_SZ[1]]);
    grille2d();
}

// Mikrofonlar: tavanın altında düz yatak + ePTFE akustik zar (yapışkanlı, IP67 sınıfı varsayım) + silikon bot.
// Bot takılı hâliyle zara değer; serbest boyu MIC_BOOT_SQUEEZE kadar uzundur (sıkıştırma payı). MK2'nin tavan
// portu READ tuşunun LSR eteğine yer bırakmak için 0,775 mm içeride; bot içindeki eğik kanal portları birleştirir.
MIC_XY = [[-6.975, 23.25], [6.975, 16.75]];      // MK1, MK2 akustik portu (kartta)
MIC_PORT_XY = [[-6.975, 23.25], [6.2, 16.75]];   // tavandaki port
MIC_PORT_D = 0.9;
MIC_SEAT_Z = 7.3; MIC_SEAT_D = 2.7;              // düz yatak (tavan en alçak yerde 7,56)
MIC_MEM_D = MIC_PORT_D + 2 * SEAL_LAND; MIC_MEM_T = 0.12;
MIC_BOOT_D = 2.4; MIC_BOOT_Z0 = PCB_Z1 + 1.12; MIC_BOOT_SQUEEZE = 0.3;
module mic_seats() for (p = MIC_PORT_XY) intersection() { translate([p[0], p[1], MIC_SEAT_Z]) cylinder(d = MIC_SEAT_D, h = 20, $fn = 32); outer_hull(); }
module mic_membranes() for (p = MIC_PORT_XY) translate([p[0], p[1], MIC_SEAT_Z - MIC_MEM_T]) cylinder(d = MIC_MEM_D, h = MIC_MEM_T, $fn = 32);
module mic_boots() for (i = [0:1]) let(a = MIC_XY[i], b = MIC_PORT_XY[i], z1 = MIC_SEAT_Z - MIC_MEM_T) difference() {
    hull() {
        translate([a[0], a[1], MIC_BOOT_Z0]) cylinder(d = MIC_BOOT_D, h = 0.01, $fn = 32);
        translate([b[0], b[1], z1 - 0.01]) cylinder(d = MIC_BOOT_D, h = 0.01, $fn = 32);
    }
    hull() {
        translate([a[0], a[1], MIC_BOOT_Z0 - 0.1]) cylinder(d = MIC_PORT_D, h = 0.01, $fn = 20);
        translate([b[0], b[1], z1 + 0.09]) cylinder(d = MIC_PORT_D, h = 0.01, $fn = 20);
    }
}

// Basınç dengeleme: GORE VE80205 (Ø2,0 etkin / Ø5,0 dış, 0,31 mm, yalnız içten). İlk v84 çiziminde delik proksimal
// duvarda ek yerinin üstündeydi ve taban dudağı kesitin %99,7'sini kapatıyordu; duvarlarda Ø5 düz yer yok.
// Delik U1'in üstünde tavandan geçer; zar tavanın altındaki Ø6,5 düz yatağa yapışır (Gore hedef alanı: dış çap + 1,5).
VENT_XY = [-4.25, 5.6]; VENT_D = 1.2;
VENT_SEAT_Z = 7.4; VENT_SEAT_D = 6.5;            // tavan yatak içinde en alçak 7,80
VENT_MEM_D = 5.0; VENT_MEM_T = 0.31;
module vent_seat() intersection() { translate([VENT_XY[0], VENT_XY[1], VENT_SEAT_Z]) cylinder(d = VENT_SEAT_D, h = 20, $fn = 48); outer_hull(); }
module vent_membrane() translate([VENT_XY[0], VENT_XY[1], VENT_SEAT_Z - VENT_MEM_T]) cylinder(d = VENT_MEM_D, h = VENT_MEM_T, $fn = 48);

// ---- Şarj: 3 temaslı simetrik (GND / +5V / GND) + 2 pasif çelik disk; alt yüzde, proksimalde ----
// v57 kararı: deliksiz düz ped. Altın kaplı ek parça (Ø2,4 ped + Ø1,2 gövde) tabana gömülü kalıplanır: tabanda
// açık delik yok. Kartın alt yüzündeki yay temas pedin iç ucuna basar.
POGO_Y = 4.5; POGO_XS = [-5, 0, 5]; DISC_XS = [-8.0, 8.0]; DISC_Y = 5.6;
PAD_D = 2.4; PAD_T = 0.35; PAD_STEM_D = 1.2; SPRING_D = 1.0;
function disc_phi(x) = asin(x / (R_I + 0.7));
function pad_phi(x) = asin(x / R_I);
module pads() for (x = POGO_XS) intersection() {
    at_arc(pad_phi(x), R_I - 1) translate([0, POGO_Y, 0]) { cylinder(d = PAD_D, h = 1 + PAD_T, $fn = 28); cylinder(d = PAD_STEM_D, h = 2 + FLOOR, $fn = 20); }
    difference() { skin_body(extra = FLOOR, ski = 0); skin_body(); }
}
module charge_springs() for (x = POGO_XS) intersection() {
    at_arc(pad_phi(x), R_I + FLOOR) translate([0, POGO_Y, 0]) cylinder(d = SPRING_D, h = 5, $fn = 20);
    translate([-20, -10, -10]) cube([40, 60, 10 + PCB_Z0 - 0.01]);
}
// Çelik disk cebi alt yüze teğet düz tabanlı: disk eğri tabana binmez, altında >= 0,38 mm PC kalır.
module disc_pockets() for (x = DISC_XS) at_arc(disc_phi(x), R_I + 0.45) translate([0, DISC_Y, 0]) cylinder(d = 3.95, h = FLOOR - 0.44, $fn = 28);
module discs() for (x = DISC_XS) at_arc(disc_phi(x), R_I + 0.47) translate([0, DISC_Y, 0]) cylinder(d = 3.8, h = 0.5, $fn = 28);

// ---- Yaylı PPG adası (MAX30101, 0,7 mm dışarıda dinlenir, yayla sınırlı kuvvet) ----
ISL_C = [0, 11.5]; ISL_D = 10.0; ISL_OPEN = 11.2; ISL_PROUD = 0.7;
module island_open() translate([ISL_C[0], ISL_C[1], -3]) cylinder(d = ISL_OPEN, h = 3 + FLOOR + 0.6, $fn = 48);
module island_part(press = island_press) translate([0, 0, press * ISL_PROUD]) {
    translate([ISL_C[0], ISL_C[1], -ISL_PROUD]) cylinder(d = ISL_D, h = 0.8, $fn = 48);              // PC pencere diski
    translate([ISL_C[0] - 2.8, ISL_C[1] - 1.65, 0.8 - ISL_PROUD]) cube([5.6, 3.3, 1.55]);             // MAX30101 (5,6 x 3,3 x 1,55)
}
// LSR (30A) dönel körük: iç bandı PC disk üstüne, dış bandı taban iç yüzüne (açıklık çevresi) yapışık; aradaki
// yay biçimli kıvrım adanın 0,7 mm yolunu yuvarlanarak alır. Bantlar >= 0,8 mm. Dinlenme hâlinde çizilir.
ISL_TOP = 0.8 - ISL_PROUD;                       // PC pencere diskinin üst yüzü (dinlenme)
ISL_SEAL_T = 0.2;
ISL_SEAL_IN = ISL_D / 2 - SEAL_LAND - 0.1;       // diskteki bandın iç yarıçapı (4,1; MAX30101 köşesi 3,25)
ISL_SEAL_OUT = ISL_OPEN / 2 + SEAL_LAND;         // tabandaki bandın dış yarıçapı (6,4; şarj yay teması 6,5'te)
ISL_ARCH_Z = FLOOR + ISL_SEAL_T + 0.1;           // kıvrımın iç yayının merkezi (en yüksek taban iç yüzü 1,0)
module ppg_seal() {
    r_a = ISL_D / 2; r_e = ISL_OPEN / 2 + 0.3; r_c = (r_a + r_e) / 2; R1 = (r_e - r_a) / 2; R0 = R1 - ISL_SEAL_T;
    translate([ISL_C[0], ISL_C[1], 0]) rotate_extrude($fn = 48) polygon(concat(
        [[ISL_SEAL_IN, ISL_TOP], [r_a + ISL_SEAL_T, ISL_TOP]],
        [for (i = [0:12]) let(t = 180 - 15 * i) [r_c + R0 * cos(t), ISL_ARCH_Z + R0 * sin(t)]],
        [for (i = [0:12]) let(t = 15 * i) [r_c + R1 * cos(t), ISL_ARCH_Z + R1 * sin(t)]],
        [[r_a, ISL_TOP + ISL_SEAL_T], [ISL_SEAL_IN, ISL_TOP + ISL_SEAL_T]]));
    difference() {   // dış bacak: taban iç yüzünde biter
        translate([ISL_C[0], ISL_C[1], 0]) rotate_extrude($fn = 48)
            polygon([[r_e - ISL_SEAL_T, -1], [r_e, -1], [r_e, ISL_ARCH_Z], [r_e - ISL_SEAL_T, ISL_ARCH_Z]]);
        skin_body(extra = FLOOR, ski = 0);
    }
    intersection() {   // dış bant: eğri tabanı izler
        translate([ISL_C[0], ISL_C[1], -3]) difference() { cylinder(r = ISL_SEAL_OUT, h = 6, $fn = 48); cylinder(d = ISL_OPEN, h = 6, $fn = 48); }
        difference() { skin_body(extra = FLOOR + ISL_SEAL_T, ski = 0); skin_body(extra = FLOOR, ski = 0); }
    }
}
module island_flush() difference() {   // konfor değerlendirmesi için alt yüzle aynı hizada temsil
    translate([ISL_C[0], ISL_C[1], -2]) cylinder(d = ISL_D, h = 2.9, $fn = 48);
    skin_body();
}

// ---- Tuşlar (pillerin üstünde, iki yanda) ----
KEY_PHI = 14.5; KEY_W = 8.6; KEY_L = 10.0; KEY_Y0 = 10.0; KEY_CLR = 0.25;
STACK_T = 0.6;      // paslanmaz destek 0,15 + metal kubbe esnek 0,45 (pil kesesine basmaz)
CAP_DEPTH = 0.35;   // kapak tavan iç yüzünün bu kadar altına iner
STACK_GAP = 0.05;   // kapak ile kubbe arası
MARK_H = 0.6;
module key_frame(s) at_ref(s * KEY_PHI, 0) children();
module key_rrect(w, l, r) translate([r - w / 2, r, 0]) offset(r = r) square([w - 2 * r, l - 2 * r]);
// Tuş yığını tavanın eğrisini izler: kapak tavan iç yüzünün 0,35 mm altına iner, tutma flanşı
// tavanın altında (Y uçlarında), kubbe/destek yığını kapağın 0,05 mm altında, pil kesesine değmez.
module band(a, b) difference() { outer_hull(inset = a); outer_hull(inset = b); }
module key_prism(s, grow_x = 0, grow_y = 0) key_frame(s)
    translate([0, KEY_Y0 - grow_y, R_REF]) linear_extrude(20) key_rrect(KEY_W + 2 * grow_x, KEY_L + 2 * grow_y, 2.2 + min(grow_x, grow_y));
module key_openings() for (s = [-1, 1]) intersection() { key_prism(s, KEY_CLR, KEY_CLR); band(-2, WALL + 0.02); }
module key_stacks() for (s = [-1, 1]) intersection() { key_prism(s, 0.15, 0.15); band(WALL + STACK_GAP + CAP_DEPTH, WALL + STACK_GAP + CAP_DEPTH + STACK_T); }
// LSR tuş eteği (30A): başlığa iki bileşenli kalıplanır, tavanın iç yüzüne açıklık çevresinde >= 0,8 mm bantla
// yapışır; başlık ile gövde arasındaki 0,25 mm yarığı içeriden kapatır ve başlığı tutar (eski PC tutma flanşının
// yerine). Kubbe basınca 0,25 mm'lik yarığın altındaki etek esner.
KEY_SKIN_T = 0.3;
module key_skins() for (s = [-1, 1]) difference() {
    intersection() { key_prism(s, KEY_CLR + SEAL_LAND, KEY_CLR + SEAL_LAND); band(WALL, WALL + KEY_SKIN_T); }
    key_prism(s);
}
module key_caps() for (s = [-1, 1]) {
    intersection() { key_prism(s); band(-0.35, WALL + CAP_DEPTH); }
    key_frame(s) {
        top = rho_o(KEY_PHI) + 0.30;
        if (s < 0)   // STOP: 1,2 x 6,0 mm çubuk
            translate([0, KEY_Y0 + KEY_L / 2, top]) linear_extrude(MARK_H) translate([-0.6, -3.0]) offset(r = 0.4) offset(delta = -0.4) square([1.2, 6.0]);
        else         // READ: Ø2,0 nokta
            translate([0, KEY_Y0 + KEY_L / 2, top - 0.1]) cylinder(d1 = 2.2, d2 = 1.6, h = MARK_H + 0.1, $fn = 32);
    }
}

// ---- Gövde ----
module pod_outer() difference() { outer_hull(); skin_body(); facet_cut(); }
module cavity() difference() {
    outer_hull(inset = WALL, y0 = WALL, y1 = L - WALL, re = RE - WALL);
    skin_body(extra = FLOOR, ski = 0);    // iç taban düz: uçta taban >= 0,6 mm (dış kalkış 0,4 mm)
    strap_guard();
    facet_cavity_limit();
}
module shell() difference() { pod_outer(); cavity(); strap_recess(); }
module lip_band(w) intersection() {
    difference() {
        outer_hull(inset = WALL - 0.01, y0 = WALL - 0.01, y1 = L - WALL + 0.01, re = RE - WALL);
        outer_hull(inset = WALL + w, y0 = WALL + w, y1 = L - WALL - w, re = RE - WALL);
        strap_guard();
        facet_cavity_limit();
    }
    difference() { axis_cyl(R_REF + SPLIT + 0.7); axis_cyl(R_REF + SPLIT - 0.1); }
}
// Ter ve mikroiklim nefes kanalları: keskin 90° yerine cilde yumuşak geçişli yarı-eliptik kanal (1,52 x 0,35 mm)
module vent_grooves() for (ph = [-21, 21]) translate([0, 0, -R_I]) rotate([0, ph, 0])
    translate([0, -5, R_I - 0.10]) rotate([-90, 0, 0]) scale([0.78, 0.45, 1]) cylinder(r = 1.0, h = L + 10, $fn = 12);
// Görme engelli ters-takma önleyici proksimal yön işareti (dirsek/beşik omzu tarafı):
// Proksimal üst pahın üzerinde (y=0,5..1,6) 0,55 mm dışa kabartmalı, yene takılmayan pahlı dokunsal çubuk;
// tepe noktası z = 9,25 mm (< 9,50 mm merkez kubbe), iç boşluğa ve şarj beşiği omzuna değmez.
module proximal_orientation_cue() hull() {
    translate([-2.5, 0.85, 8.30]) cube([5.0, 0.85, 0.55]);
    translate([-1.9, 0.48, 8.85]) cube([3.8, 0.65, 0.40]);
}
// Optik/akustik/havalandırma pencereleri için tavanın altındaki düz yataklar ve pencere cepleri (üst kapakta)
module inner_seats() { speaker_seat(); mic_seats(); vent_seat(); }
module optic_pockets() { window_pocket(); led_diffuser_pocket(); }
module base_part() difference() {
    union() {
        intersection() { shell(); axis_cyl(R_REF + SPLIT); }
        // Dudakta pil ve hoparlör köşesi için çentik (L/XL'de ek yeri yükselince dudak hoparlöre yaklaşır)
        difference() { lip_band(0.5); cells(); translate([2.45, 1.45, PCB_Z1 - 0.1]) cube([5.8, 12.3, 3.3]); }
    }
    island_open();
    pads();              // gömülü kalıplanan şarj pedlerinin yeri (açık delik değil; ped boşluğu tam doldurur)
    disc_pockets_floor();
    vent_grooves();
    cam_opening();       // L/XL'de ek yeri yükselince burun yüzünün alt kısmı tabana düşer
    led_opening();
    shutter_groove();
    optic_pockets();
}
module disc_pockets_floor() disc_pockets();
module speaker_grille() for (i = [0:GRILLE_N - 1]) translate([GRILLE_X[0], GRILLE_Y0 + i * GRILLE_P, 4]) cube([GRILLE_X[1] - GRILLE_X[0], GRILLE_W, 10]);
module mic_ports() for (p = MIC_PORT_XY) translate([p[0], p[1], 4]) cylinder(d = MIC_PORT_D, h = 10, $fn = 20);
module vent_port() translate([VENT_XY[0], VENT_XY[1], VENT_SEAT_Z - 1]) cylinder(d = VENT_D, h = 10, $fn = 20);  // Gore basınç dengeleme
module top_part() difference() {
    union() {
        intersection() {
            union() { shell(); inner_seats(); }
            difference() { axis_cyl(R_REF + 40); axis_cyl(R_REF + SPLIT + SEAM); }
        }
        proximal_orientation_cue();
    }
    lip_band(0.6);
    key_openings();
    speaker_grille();
    mic_ports();
    vent_port();
    cam_opening();
    led_opening();
    shutter_groove();
    optic_pockets();
}
// Ek yeri PSA contası (0,2 mm): taban üst yüzü ile kapak alt yüzü arasındaki duvar halkası; dudak oluğu dışarıda.
module seam_psa() difference() {
    intersection() { shell(); difference() { axis_cyl(R_REF + SPLIT + SEAM); axis_cyl(R_REF + SPLIT); } }
    lip_band(0.6);
    cam_opening(); led_opening(); shutter_groove(); optic_pockets();
}
// Bütün elastomer, yapışkan ve zar parçaları (takılı hâl)
module seal_parts() { key_skins(); ppg_seal(); vent_membrane(); mic_membranes(); mic_boots(); speaker_tape(); seam_psa(); }

// ---- Montaj çakışma/işlev probları (hedef 0,000 mm³) ----
module rigid_shell() union() { base_part(); top_part(); }
module bodies_A() union() { pcb(); top_ics(); bottom_ics(); charge_springs(); }
if (probe == 1) intersection() { cells(); union() { rigid_shell(); bodies_A(); ccm(); key_stacks(); } }
if (probe == 2) intersection() { pcb(); union() { rigid_shell(); cells(); ccm(); island_part(0); island_part(1); } }
if (probe == 3) intersection() { top_ics(); union() { rigid_shell(); cells(); ccm(); key_stacks(); mic_boots(); } }
if (probe == 4) intersection() { union() { bottom_ics(); charge_springs(); } union() { rigid_shell(); island_part(0); island_part(1); cells(); ppg_seal(); pads(); } }
if (probe == 5) for (pr = [0, 1]) intersection() { island_part(pr); union() { rigid_shell(); pcb(); bottom_ics(); charge_springs(); cells(); } }
if (probe == 6) intersection() { ccm(); union() { rigid_shell(); pcb(); top_ics(); cells(); window_part(); } }
if (probe == 7) intersection() { fov_cone(); union() { rigid_shell(); shutter_part(0); key_caps(); } }
if (probe == 8) difference() {   // kapalı kapak açıklığı tamamen örtmeli
    intersection() { cam_frame() translate([-2.0, -2.0, -0.74]) cube([4.0, 4.0, 0.6]); cam_opening(); }
    shutter_part(1);
}
if (probe == 9) intersection() { key_caps(); union() { top_part(); base_part(); } }
if (probe == 10) intersection() { key_stacks(); union() { rigid_shell(); cells(); pcb(); top_ics(); } }
if (probe == 11) intersection() { base_part(); top_part(); }
if (probe == 12) intersection() { union() { strap_ends(); spring_bars(); } rigid_shell(); }
if (probe == 13) intersection() { strap_recess(); cavity(); }
if (probe == 14) intersection() { discs(); union() { rigid_shell(); cells(); pcb(); bottom_ics(); } }
if (probe == 15) intersection() { mic_boots(); union() { rigid_shell(); pcb(); top_ics(); cells(); key_stacks(); key_skins(); mic_membranes(); } }
if (probe == 16) intersection() { window_part(); union() { rigid_shell(); ccm(); led_diffuser_part(); } }
if (probe == 17) for (c = [0, 1]) intersection() { shutter_part(c); union() { rigid_shell(); key_caps(); led_diffuser_part(); } }
if (probe == 18) union() {
    intersection() { led_pkg(); union() { rigid_shell(); pcb(); top_ics(); cells(); ccm(); window_part(); led_diffuser_part(); mic_boots(); } }
    intersection() { led_diffuser_part(); union() { rigid_shell(); pcb(); top_ics(); cells(); ccm(); window_part(); shutter_part(0); shutter_part(1); } }
}
if (probe == 19) difference() {   // LED ile kamera arasında >= 1,0 mm katı opak optik perde boşluksuz olmalı
    optical_baffle_keepout();
    rigid_shell();
}
// Sızdırmazlık parçaları (takılı hâl) ve gömülü şarj pedleri komşularına değer ama girmez
if (probe == 20) intersection() {
    union() { key_skins(); ppg_seal(); vent_membrane(); mic_membranes(); speaker_tape(); seam_psa(); pads(); }
    union() { rigid_shell(); pcb(); top_ics(); bottom_ics(); cells(); key_stacks(); key_caps(); ccm(); window_part();
              led_diffuser_part(); island_part(0); charge_springs(); discs(); }
}

// ---- Dışa aktarım ----
if (part == "base") base_part();
if (part == "top") top_part();
if (part == "caps") key_caps();
if (part == "window") window_part();
if (part == "diffuser") led_diffuser_part();
if (part == "shutter") shutter_part();
if (part == "island") island_part();
if (part == "island_flush") island_flush();
if (part == "seals") seal_parts();
if (part == "pads") pads();
if (part == "worn") union() { base_part(); top_part(); key_caps(); shutter_part(0); island_flush(); pads(); }
// Konfor maketi: elektroniksiz, gerçek dış biçimde dolu tek parça (tuşlar ve proksimal yön işareti gövdeye kaynak,
// PPG adası alt yüzle aynı hizada). Kayış yuvası ve yaylı pim delikleri gerçek; standart 22 mm kayış takılır.
module maket_body() difference() {
    union() { pod_outer(); key_caps(); proximal_orientation_cue(); }
    strap_recess();
    vent_grooves();
}
if (part == "maket") maket_body();
if (part == "assembly") {
    color([0.20, 0.24, 0.30]) base_part();
    color([0.26, 0.31, 0.38]) top_part();
    color([0.96, 0.46, 0.10]) key_caps();
    color([0.85, 0.85, 0.80]) shutter_part();
    color([0.65, 0.88, 0.96, 0.8]) window_part();
    color([0.98, 0.94, 0.82, 0.9]) led_diffuser_part();
    color([0.10, 0.12, 0.14]) island_part();
    color([0.85, 0.72, 0.25]) pads();
    color([0.55, 0.55, 0.58]) spring_bars();
}
if (part == "cutaway") {
    color([0.20, 0.24, 0.30, 0.35]) base_part();
    color([0.85, 0.72, 0.18]) cells();
    color([0.10, 0.50, 0.28]) pcb();
    color([0.88, 0.88, 0.82]) top_ics();
    color([0.70, 0.70, 0.66]) bottom_ics();
    color([0.25, 0.65, 0.85]) island_part();
    color([0.35, 0.35, 0.40]) ccm();
    color([0.65, 0.88, 0.96, 0.8]) window_part();
    color([0.98, 0.94, 0.82, 0.9]) led_diffuser_part();
    color([0.98, 0.84, 0.30]) led_pkg();
    color([0.96, 0.46, 0.10]) key_stacks();
    color([0.15, 0.88, 0.78, 0.7]) mic_boots();
    color([0.85, 0.72, 0.25]) { pads(); charge_springs(); }
    color([0.92, 0.30, 0.30, 0.8]) { key_skins(); ppg_seal(); speaker_tape(); }
    color([0.95, 0.95, 0.95, 0.9]) { vent_membrane(); mic_membranes(); }
}
// Bilek üzerinde görünüm: 154 mm çevre (P50 kadın), derinlik/genişlik 0,70 elips önkol
WR_A = 28.61; WR_B = 20.03;
if (part == "wrist") {
    color([0.94, 0.82, 0.72]) translate([0, -25, -WR_B]) rotate([-90, 0, 0]) scale([1, WR_B / WR_A, 1]) cylinder(r = WR_A, h = L + 50, $fn = 120);
    color([0.26, 0.31, 0.38]) top_part();
    color([0.20, 0.24, 0.30]) base_part();
    color([0.96, 0.46, 0.10]) key_caps();
    color([0.85, 0.85, 0.80]) shutter_part();
}
