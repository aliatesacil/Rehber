// REHBER Normal Kasa — v83 Ergonomik ve Görme Engelli Erişilebilir Mimari
// Normal hedef: 41,0 x 47,0 x 9,85 mm (PoC v82'den ayrı normal seri).
// Düzeltilen kritik tasarım kusurları:
//   - İki parçalı contalı gövde (base_plate + top_shell, 0,20 mm PSA kanalı, 4 kör M1.6 vida)
//   - Üst gövdeyle monolitik 22 mm kordon kulakları (kordon-kordon 45,8 mm; IP67 ek yerini çekmez)
//   - Saat 12 yönünde (X=0) dokunsal oryantasyon sırtı (kör yön tayini)
//   - Merkezlenmiş kubbeli PPG adası (X=20,5 mm, ulnar stiloid ofseti 0,0 mm)
//   - Sürekli >= 1,25 mm dış duvar ve 0,85 mm polimer üst kabuk (çelik yama yok)
//   - 0,80 mm 6 katmanlı standart ana kart + entegre mühürlü tambur yuvası (U-kesim, ıslak PCB yok)
//   - Termal olarak 16 mm ayrılmış U1 (ESP32-S3) ve U2 (nRF9151)
//   - Şişme paylı (+%10 Z + 0,5 mm PORON) 601827 pil yuvası
//   - Gerçek 12,0 x 5,5 x 3,0 mm AS01208MS-SC12-WP-R hoparlör + 0,30 cm^3 hava sızdırmaz arka hacim
//   - Düz optik pencereli tambur (0,00 D astigmat), 6x6x4,4 mm CCM + LED, -110° mahremiyet parkı
//   - ISO 24503 uyumlu 0,60 mm kabartmalı geniş STOP (çubuk) ve READ (içbükey çukur + nokta) tuşları
//   - Z-ekseni LRA dokunsal aktüatör + Gore-Tex basınç dengeleme portu

$fn = 64;
part = "assembly";
tilt = 0;       // -110 (mahremiyet parkı) .. +45 (ileri tarama)
probe = 0;

// ---- Ana dış zarf (X = bilek eni 41 mm, Y = önkol ekseni 47 mm) ----
W = 41.0;       // bilek eni (saat 12: X=0, saat 6: X=41)
L = 47.0;       // önkol ekseni (dirsek/proksimal: Y=0, parmaklar/distal: Y=47)
H = 9.85;       // nominal gövde yüksekliği
CR = 6.0;       // yumuşak XY köşe yarıçapı
WALL = 1.25;    // sürekli dış duvar kalınlığı (>= 1,25 mm kalıp/DFM uyumlu)
FLOOR = 1.00;   // alt taban kalınlığı
ROOF = 0.85;    // sürekli polimer üst kapak (ayrı çelik yama yok)
SPLIT_Z = 2.40; // iki parça bölünme düzlemi (PSA conta Z = 2,40..2,60 mm)

module rrect2d(w, l, r) {
    translate([r, r]) offset(r = r) square([w - 2*r, l - 2*r]);
}

module ergo_outer_solid(w=W, l=L, h=H, cr=CR, bot_b=1.8, top_b=1.0) {
    hull() {
        translate([bot_b, bot_b, 0]) linear_extrude(0.05) rrect2d(w - 2*bot_b, l - 2*bot_b, max(0.5, cr - bot_b));
        translate([0.4, 0.4, 0.7]) linear_extrude(0.05) rrect2d(w - 0.8, l - 0.8, max(0.5, cr - 0.4));
        translate([0, 0, bot_b]) linear_extrude(h - bot_b - top_b) rrect2d(w, l, cr);
        translate([top_b, top_b, h - 0.05]) linear_extrude(0.05) rrect2d(w - 2*top_b, l - 2*top_b, max(0.5, cr - top_b));
    }
}

// Üst kabukla yekpare aşağı eğimli 22 mm kordon kulakları:
// Kordon çekme kuvveti (>= 85 N) IP67 alt/üst conta ek yerini asla zorlamaz.
// Toplam kordon-kordon eni = 41,0 + 2 * 2,4 = 45,8 mm (5. persentil ince bilek uyumlu).
LUG_Y0 = (L - 22.4) / 2;   // 12,3 .. 34,7
LUG_Y1 = LUG_Y0 + 22.4;
LUG_T = 2.4;
LUG_EXT = 2.4;

module monolithic_strap_lugs() {
    for (side = [0, 1]) {
        sx = side == 0 ? 0 : W;
        dir = side == 0 ? -1 : 1;
        for (yy = [LUG_Y0 - LUG_T, LUG_Y1]) {
            difference() {
                hull() {
                    // Kök tamamen üst kabuk duvarında ankrajlı (Z = 3,0..7,2)
                    translate([sx + (dir < 0 ? 0.0 : -1.0), yy, 3.0]) cube([1.0, LUG_T, 4.2]);
                    // Aşağı eğimli uç alt taban dış duvarına 0,35 mm boşlukla iner
                    translate([sx + dir * (LUG_EXT - 1.0), yy + LUG_T/2, 2.2])
                        rotate([-90, 0, 0]) translate([0, 0, -LUG_T/2]) cylinder(r=1.35, h=LUG_T);
                }
                // Kör Ø1,15 mm yaylı pim yuvası (sızdırmaz hacmin tamamen dışında)
                translate([sx + dir * 1.40, yy - 0.1, 2.2])
                    rotate([-90, 0, 0]) cylinder(d=1.15, h=LUG_T + 0.2, $fn=24);
                // Z=2,75 altında base_plate dış duvarından 0,35 mm boşluk
                translate([sx + (dir < 0 ? -0.35 : -1.0), yy - 0.1, 0]) cube([1.35, LUG_T + 0.2, 2.75]);
            }
        }
    }
    // Saat 12 yönü (X=0 yan duvar) dokunsal oryantasyon sırtı (görme engelli ters takma önleyici)
    translate([-0.6, L/2 - 4.5, 5.2]) linear_extrude(1.0) rrect2d(0.9, 9.0, 0.35);
}

// Merkezlenmiş kubbeli PPG adası (X=20,5, Y=15,0 -> 0,0 mm ulnar stiloid ofseti)
PPG_C = [20.5, 15.0];
module ppg_island_outer() {
    hull() {
        translate([PPG_C[0], PPG_C[1], 0.0]) cylinder(d=17.5, h=0.05);
        translate([PPG_C[0], PPG_C[1], -0.45]) cylinder(d=13.0, h=0.05);
        translate([PPG_C[0], PPG_C[1], -0.60]) cylinder(d=9.5, h=0.05);
    }
}
module ppg_window_cut() {
    translate([PPG_C[0] - 3.0, PPG_C[1] - 1.9, -0.70]) cube([6.0, 3.8, 1.00]);
}
module ppg_window() {
    translate([PPG_C[0] - 2.95, PPG_C[1] - 1.85, -0.60]) cube([5.9, 3.7, 0.35]);
}

// 4 adet kör M1.6 köşe vida burcu (R6 köşelerine yerleşik)
SCREWS = [[3.4, 3.4], [W - 3.4, 3.4], [3.4, L - 3.4], [W - 3.4, L - 3.4]];

// ---- İç Bileşenler (Doğrulanmış Zarflar) ----
// 1. MAX30101 optik nabız modülü (X=20,5, Y=15,0 merkezde)
module max30101_module() {
    translate([PPG_C[0] - 2.8, PPG_C[1] - 1.65, -0.20]) cube([5.6, 3.3, 1.65]);
    translate([PPG_C[0] - 6.0, PPG_C[1] - 5.0, 1.45]) cube([12.0, 10.0, 0.35]);
}

// 2. 601827 pil (28x19x6,0 nominal; +%10 Z şişme ve +0,5 mm PORON payıyla 28,8 x 19,6 x 6,60 mm)
BAT_POS = [8.4, 5.4, 2.05];
BAT_SZ  = [28.8, 19.6, 6.60];
module battery_swelled() {
    translate(BAT_POS) cube(BAT_SZ);
}

// 3. Hoparlör LS1 (gerçek 12,0 x 5,5 x 3,0 mm AS01208MS-SC12-WP-R) + 0,30 cm^3 sızdırmaz arka hacim
SPK_POS = [1.8, 6.8, 5.4];
SPK_SZ  = [5.5, 12.0, 3.0];
module speaker_ls1() {
    translate(SPK_POS) cube(SPK_SZ);
}
module speaker_seal_duct() {
    translate([SPK_POS[0], SPK_POS[1], SPK_POS[2] + SPK_SZ[2]])
        difference() {
            cube([SPK_SZ[0], SPK_SZ[1], H - ROOF - (SPK_POS[2] + SPK_SZ[2])]);
            translate([0.7, 0.7, -0.1]) cube([SPK_SZ[0] - 1.4, SPK_SZ[1] - 1.4, 1.0]);
        }
}
module speaker_grille_cuts() {
    for (i = [0:5])
        translate([SPK_POS[0] + 0.95, SPK_POS[1] + 1.3 + i * 1.65, H - ROOF - 0.1])
            cube([3.6, 0.75, ROOF + 0.3]);
}

// 4. Kamera tamburu (distal kenar Y=40,6, Z=7,30, R=4,30 -> R_iç=3,80 > 3,72 mm CCM köşegeni)
//    Entegre sızdırmaz tambur yuvası PCB U-kesiminin içinden geçer (ıslak PCB riski 0).
DRUM_Y = 40.6;
DRUM_Z = 7.30;
DRUM_R = 4.30;
DRUM_WALL = 0.50;
DRUM_XB = [16.5, 26.5];   // 10,0 mm gövde boyu
DRUM_XJ = [10.0, 28.4];   // sol sürüş mili + sağ içi boş mikro-koaks mili
DRUM_RJ = 1.60;           // Z_max = 7,30 + 1,60 = 8,90 < 9,00 mm iç tavan
DRUM_CLR = 0.15;

module about_drum(a=tilt) {
    translate([0, DRUM_Y, DRUM_Z]) rotate([a, 0, 0]) translate([0, -DRUM_Y, -DRUM_Z]) children();
}

module drum_assembly(a=tilt) {
    about_drum(a) {
        difference() {
            union() {
                // Düz optik kirişli tambur gövdesi (Z = DRUM_Z + 3,85 -> 0,00 D astigmat)
                difference() {
                    translate([DRUM_XB[0], DRUM_Y, DRUM_Z]) rotate([0, 90, 0]) cylinder(r=DRUM_R, h=DRUM_XB[1] - DRUM_XB[0]);
                    translate([DRUM_XB[0] + 0.5, DRUM_Y - 2.3, DRUM_Z + 3.85]) cube([DRUM_XB[1] - DRUM_XB[0] - 1.0, 4.6, 1.0]);
                }
                // Sol ve sağ Ø3,2 mm yatak milleri
                translate([DRUM_XJ[0], DRUM_Y, DRUM_Z]) rotate([0, 90, 0]) cylinder(r=DRUM_RJ, h=DRUM_XJ[1] - DRUM_XJ[0]);
            }
            // İç kamera boşluğu (R_iç = 3,80 mm)
            translate([DRUM_XB[0] + 0.55, DRUM_Y, DRUM_Z]) rotate([0, 90, 0]) cylinder(r=DRUM_R - DRUM_WALL, h=DRUM_XB[1] - DRUM_XB[0] - 1.1);
            // Düz cam pencere oturma yuvası
            translate([DRUM_XB[0] + 1.1, DRUM_Y - 1.9, DRUM_Z + 3.0]) cube([7.8, 3.8, 1.2]);
            // Sağ içi boş Ø1,8 mm mikro-koaks geçiş deliği (14 telli 42 AWG demet)
            translate([DRUM_XB[1] - 0.7, DRUM_Y, DRUM_Z]) rotate([0, 90, 0]) cylinder(d=1.8, h=DRUM_XJ[1] - DRUM_XB[1] + 0.8, $fn=24);
        }
    }
}

module flat_optical_window(a=tilt) {
    about_drum(a)
        translate([DRUM_XB[0] + 1.15, DRUM_Y - 1.85, DRUM_Z + 3.45]) cube([7.7, 3.7, 0.35]);
}

module camera_ccm_and_led(a=tilt) {
    about_drum(a) {
        // 6,0 x 6,0 x 4,4 mm CCM (köşegen yarıçapı 3,72 mm < 3,80 mm)
        translate([20.5 - 3.0, DRUM_Y - 3.0, DRUM_Z - 2.2]) cube([6.0, 6.0, 4.4]);
        // Optik perdeli 1608 yüksek-CRI okuma aydınlatma LED'i
        translate([24.0, DRUM_Y - 0.75, DRUM_Z + 1.5]) cube([1.4, 1.5, 0.7]);
    }
}

// 5. Ana PCB (0,80 mm 6 katmanlı standart, Z = 2,25..3,05 mm; alt ICs ile taban arası +0,35 mm boşluk)
//    Sızdırmaz tambur yuvası etrafında U-kesim + distal köşe vida burcu boşaltmaları.
PCB_Z0 = 2.25;
PCB_Z1 = 3.05;
module main_pcb() {
    translate([0, 0, PCB_Z0]) linear_extrude(PCB_Z1 - PCB_Z0)
        difference() {
            polygon([
                [2.4, 19.9], [7.2, 19.9], [7.2, 25.5], [36.8, 25.5],
                [38.6, 27.3], [38.6, 40.8],
                [35.4, 44.5], [27.9, 44.5],
                [27.9, 34.8], [15.1, 34.8],
                [15.1, 44.5], [5.6, 44.5],
                [2.4, 40.8]
            ]);
            for (s = [[3.4, L - 3.4], [W - 3.4, L - 3.4]])
                translate(s) circle(r=2.1, $fn=24);
        }
}

// 6. Termal olarak ayrılmış ana yongalar (U1 ve U2 yatayda 16 mm ayrı; sırt sırta değil)
module host_ics() {
    // U2: nRF9151 (11,1 x 12,1 x 1,04 mm) üst yüzde sol-orta (tambur yuvası X>=15,6 solunda)
    translate([3.4, 26.0, PCB_Z1]) cube([11.1, 12.1, 1.04]);
    // U1: ESP32-S3FH4R2 (7,5 x 7,5 x 0,90 mm) alt yüzde sağ-orta (U2'den 16 mm ayrı)
    translate([23.5, 26.5, PCB_Z0 - 0.90]) cube([7.5, 7.5, 0.90]);
    // U3: eSIM MFF2 (6,9 x 5,9 x 0,90 mm) alt yüzde orta-sol
    translate([13.0, 27.0, PCB_Z0 - 0.90]) cube([6.9, 5.9, 0.90]);
    // U6: TMC2300 step sürücü (4,4 x 4,4 x 0,90 mm) alt yüzde step motor altında
    translate([7.5, 38.0, PCB_Z0 - 0.90]) cube([4.4, 4.4, 0.90]);
    // U7: TMAG5273 Hall konum sensörü (2,9 x 2,8 x 1,1 mm) üst yüzde sol mil altında
    translate([11.2, 39.2, PCB_Z1]) cube([2.9, 2.8, 1.1]);
    // J4: Kamera mikro-koaks konnektörü (4,9 x 9,0 x 1,2 mm) sağ mil çıkışında
    translate([28.5, 35.5, PCB_Z1]) cube([4.9, 9.0, 1.2]);
    // AE1: BLE çip anteni (2,4 x 4,7 x 0,5 mm) distal-sağ köşede (hoparlörden >= 28 mm uzakta)
    translate([35.6, 28.0, PCB_Z1]) cube([2.4, 4.7, 0.5]);
    // Z-ekseni LRA dokunsal aktüatör (Ø7,0 x 2,0 mm) PCB üst yüz sağ-ortada
    translate([31.5, 29.5, PCB_Z1]) cylinder(d=7.0, h=2.0, $fn=32);
}

// MK1 + MK2: Çift yüksek-SNR (69 dBA) IP67 üst-portlu dijital MEMS mikrofon dizisi
// Aynı I2S veriyolunu (L/R=GND ve L/R=VDD -> 0 ek GPIO) paylaşır, 37,3 mm diyagonal tabanla
// huzmeleme (beamforming) + rüzgâr gürültüsü bastırma sağlar.
// Sızdırmaz silikon akustik botlar mikrofonları gövde içi boşluktan tamamen izole ederek
// doğrudan üst kapaktaki rüzgâr-kırıcı pahlı ePTFE IP67 portlarına bağlar (şarj beşiğinde bile açık).
MIC_SZ    = [3.50, 2.65, 1.10];
MIC1_POS  = [34.8, 37.5, PCB_Z1];      // MK1 (birincil ağız yönlü konuşma mikrofonu, hoparlörden 33 mm uzakta)
MIC1_PORT = [36.55, 38.85];
MIC2_POS  = [2.6, 20.05, PCB_Z1];      // MK2 (ikincil huzmeleme ve rüzgâr/yankı referans mikrofonu)
MIC2_PORT = [3.65, 21.35];

module mems_mics_dual() {
    translate(MIC1_POS) cube(MIC_SZ);
    translate(MIC2_POS) cube(MIC_SZ);
}

module mic_acoustic_boots() {
    // Sızdırmaz elastomer silikon akustik bacalar (Z = 4,16..8,98 -> gövde içi LRA/step/hoparlör gürültüsünü keser)
    for (cfg = [[MIC1_PORT[0], MIC1_PORT[1], 2.80], [MIC2_PORT[0], MIC2_PORT[1], 2.70]]) {
        translate([cfg[0], cfg[1], PCB_Z1 + MIC_SZ[2] + 0.01])
            difference() {
                cylinder(d=cfg[2], h=H - ROOF - (PCB_Z1 + MIC_SZ[2]) - 0.03, $fn=32);
                translate([0, 0, -0.05]) cylinder(d=1.10, h=H - ROOF - (PCB_Z1 + MIC_SZ[2]) + 0.1, $fn=24);
            }
    }
}

module mic_acoustic_ports() {
    for (p = [MIC1_PORT, MIC2_PORT]) {
        // İç tavanda Ø2,60 x 0,30 mm hidrofobik ePTFE (Gore-Tex) IP67 akustik membran yuvası
        translate([p[0], p[1], H - ROOF - 0.05]) cylinder(d=2.60, h=0.35, $fn=28);
        // Ø1,10 mm düz akustik port kanalı
        translate([p[0], p[1], H - ROOF + 0.25]) cylinder(d=1.10, h=ROOF + 0.2, $fn=24);
        // Dış yüzeyde 120° gömülü rüzgâr-kırıcı akustik pah (Ø1,10 -> Ø1,80 mm)
        translate([p[0], p[1], H - 0.30]) cylinder(d1=1.10, d2=1.80, h=0.36, $fn=28);
    }
}

// Eş eksenli rijit Ø6x7,2 mm mikro step motor sürüşü (sol tambur milinin arkasında)
module stepper_drive() {
    translate([2.8, DRUM_Y, DRUM_Z]) rotate([0, 90, 0]) cylinder(d=6.0, h=7.2, $fn=36);
}

// 7. ISO 24503 Görme Engelli Erişilebilir Geniş Dokunsal Tuşlar (STOP + READ)
KEY_Y0 = 24.5; KEY_L = 10.2;
STOP_X0 = 6.2; READ_X0 = 22.8; KEY_W = 12.0;
KEY_CLR = 0.25;
MARK_H = 0.60;   // ISO 24503 (0,4 – 0,8 mm kabartma aralığı)

module key_openings() {
    for (x0 = [STOP_X0, READ_X0])
        translate([x0 - KEY_CLR, KEY_Y0 - KEY_CLR, H - ROOF - 0.2])
            linear_extrude(ROOF + 0.5) rrect2d(KEY_W + 2*KEY_CLR, KEY_L + 2*KEY_CLR, 2.2 + KEY_CLR);
}

module keypad_membrane() {
    // Üst kapak altına yapışan sürekli LSR su geçirmez membran (tüm kenarlarda >= 1,5 mm pay)
    translate([STOP_X0 - 1.6, KEY_Y0 - 1.6, H - ROOF - 0.25])
        linear_extrude(0.25) rrect2d((READ_X0 + KEY_W) - STOP_X0 + 3.2, KEY_L + 2.2, 2.5);
}

module tactile_keys() {
    // STOP tuşu (dışbükey taç + 0,60 mm ISO 24503 çubuk 1,2 x 7,0 mm)
    translate([STOP_X0, KEY_Y0, H - ROOF]) linear_extrude(ROOF + 0.35) rrect2d(KEY_W, KEY_L, 2.2);
    translate([STOP_X0 + KEY_W/2 - 0.6, KEY_Y0 + (KEY_L - 7.0)/2, H + 0.35])
        linear_extrude(MARK_H) rrect2d(1.2, 7.0, 0.5);
    // READ tuşu (parmak yastığı içbükey çukur + 0,60 mm ISO 24503 Ø2,0 mm merkez nokta)
    difference() {
        translate([READ_X0, KEY_Y0, H - ROOF]) linear_extrude(ROOF + 0.35) rrect2d(KEY_W, KEY_L, 2.2);
        translate([READ_X0 + KEY_W/2, KEY_Y0 + KEY_L/2, H + 4.35]) sphere(r=4.2, $fn=48);
    }
    translate([READ_X0 + KEY_W/2, KEY_Y0 + KEY_L/2, H + 0.15])
        cylinder(d1=2.2, d2=1.6, h=MARK_H + 0.15, $fn=32);
}

module key_divider_ridge() {
    translate([19.2, KEY_Y0 + 0.8, H - 0.05])
        linear_extrude(0.95) rrect2d(2.6, KEY_L - 1.6, 1.0);
}

module gore_vent_port() {
    translate([W - 1.5, 11.0, 5.8]) rotate([0, 90, 0]) cylinder(d=1.2, h=2.0, $fn=24);
}

// 3-pin simetrik yönsüz şarj temasları (GND - +5V - GND): ters/düz fark etmez!
POGO_Y = 5.2;
POGO_XS = [14.5, 20.5, 26.5];
STEEL_XS = [10.5, 30.5];

module pogo_charge_contacts() {
    for (x = POGO_XS)
        translate([x, POGO_Y, -0.02]) cylinder(d=2.2, h=FLOOR + 0.2, $fn=32);
}

// İçten montajlı pasif 430 paslanmaz çelik çekim diskleri (U7 Hall sensörüne 0 mT kalıcı sapma!)
// Tabanda 0,40 mm sürekli sızdırmaz PC et kalınlığı kalır; üstten iç hacme açıktır (tek gövde STL).
module charge_steel_pockets() {
    for (x = STEEL_XS)
        translate([x, POGO_Y, 0.40]) cylinder(d=3.95, h=FLOOR - 0.30, $fn=32);
}

module charge_steel_discs() {
    for (x = STEEL_XS)
        translate([x, POGO_Y, 0.42]) cylinder(d=3.80, h=0.50, $fn=32);
}

// ---- Entegre Sızdırmaz Tambur Yuvası + Koruyucu Kaş Tamponu ----
module drum_cup_solid() {
    translate([DRUM_XB[0] - 0.9, DRUM_Y - DRUM_R - 0.9, 2.60])
        cube([DRUM_XB[1] - DRUM_XB[0] + 1.8, 45.10 - (DRUM_Y - DRUM_R - 0.9), H - 2.60]);
    translate([DRUM_XB[0] - 0.9, DRUM_Y - DRUM_R - 0.9, 3.20])
        cube([DRUM_XB[1] - DRUM_XB[0] + 1.8, 2*DRUM_R + 1.8, H - 3.20]);
}

module drum_protective_brow() {
    for (x = [DRUM_XB[0] - 1.3, DRUM_XB[1] + 0.1])
        translate([x, DRUM_Y - 4.5, H - 0.4])
            hull() {
                cube([1.2, 9.0, 0.4]);
                translate([0.2, 1.0, 2.3]) cube([0.8, 7.0, 0.2]);
            }
}

module drum_bore_and_fov_cut() {
    translate([DRUM_XB[0] - DRUM_CLR, DRUM_Y, DRUM_Z]) rotate([0, 90, 0])
        cylinder(r=DRUM_R + DRUM_CLR, h=DRUM_XB[1] - DRUM_XB[0] + 2*DRUM_CLR);
    translate([DRUM_XB[0] - 1.2, DRUM_Y, DRUM_Z]) rotate([0, 90, 0])
        cylinder(r=DRUM_RJ + 0.15, h=DRUM_XB[1] - DRUM_XB[0] + 2.4);
    translate([DRUM_XB[0] - DRUM_CLR, DRUM_Y - 4.1, DRUM_Z + 1.2])
        cube([DRUM_XB[1] - DRUM_XB[0] + 2*DRUM_CLR, 8.2, 6.0]);
    // Distal mikro yağmur/ter drenaj yarığı
    translate([21.5 - 0.5, DRUM_Y + DRUM_R, DRUM_Z - 3.3])
        cube([1.0, 4.0, 0.8]);
}

// ---- İKİ PARÇALI SU GEÇİRMEZ GÖVDE ----
module base_blank() {
    union() {
        ergo_outer_solid();
        ppg_island_outer();
    }
}

module top_blank() {
    union() {
        ergo_outer_solid();
        monolithic_strap_lugs();
        drum_protective_brow();
        key_divider_ridge();
    }
}

module internal_cavity() {
    translate([WALL, WALL, FLOOR])
        linear_extrude(H - FLOOR - ROOF) rrect2d(W - 2*WALL, L - 2*WALL, CR - WALL);
    translate([PPG_C[0] - 6.3, PPG_C[1] - 5.3, -0.25]) cube([12.6, 10.6, FLOOR + 0.5]);
}

module base_plate() {
    difference() {
        union() {
            intersection() {
                difference() { base_blank(); internal_cavity(); }
                translate([-10, -10, -2]) cube([W + 20, L + 20, SPLIT_Z + 2]);
            }
            // Kademeli iç geçme dudağı (Z = 2,30..3,05; 0,50 mm geniş)
            translate([0, 0, SPLIT_Z - 0.1]) linear_extrude(0.75)
                difference() {
                    translate([WALL, WALL]) rrect2d(W - 2*WALL, L - 2*WALL, CR - WALL);
                    translate([WALL + 0.50, WALL + 0.50]) rrect2d(W - 2*(WALL + 0.50), L - 2*(WALL + 0.50), CR - WALL - 0.50);
                }
            for (s = SCREWS)
                translate([s[0], s[1], FLOOR - 0.05]) cylinder(d=3.2, h=SPLIT_Z - FLOOR + 0.05, $fn=28);
            // Pozitif PCB destek rafları
            for (x = [2.6, W - 4.0])
                translate([x, 28.0, FLOOR - 0.05]) cube([1.4, 10.0, PCB_Z0 - FLOOR - 0.02]);
            // Hoparlör sızdırmaz arka hacim alt bölmesi
            translate([7.3, 6.2, FLOOR - 0.05]) cube([0.6, 13.2, SPLIT_Z - FLOOR + 0.05]);
            translate([WALL - 0.1, 6.2, FLOOR - 0.05]) cube([6.2, 0.6, SPLIT_Z - FLOOR + 0.05]);
            translate([WALL - 0.1, 18.8, FLOOR - 0.05]) cube([6.2, 0.6, SPLIT_Z - FLOOR + 0.05]);
        }
        for (s = SCREWS) {
            translate([s[0], s[1], -0.1]) cylinder(d=1.75, h=SPLIT_Z + 1.0, $fn=24);
            translate([s[0], s[1], -0.1]) cylinder(d=3.0, h=0.85, $fn=24);
        }
        ppg_window_cut();
        pogo_charge_contacts();
        charge_steel_pockets();
    }
}

module top_shell() {
    difference() {
        union() {
            intersection() {
                difference() { top_blank(); internal_cavity(); }
                translate([-10, -10, SPLIT_Z + 0.20]) cube([W + 20, L + 20, H + 5]);
            }
            monolithic_strap_lugs();
            for (s = SCREWS)
                translate([s[0], s[1], SPLIT_Z + 0.20]) cylinder(d=3.2, h=H - ROOF - SPLIT_Z - 0.15, $fn=28);
            drum_cup_solid();
            // Hoparlör sızdırmaz arka hacim üst bölmesi
            translate([7.3, 6.2, SPLIT_Z + 0.20]) cube([0.6, 13.2, H - ROOF - SPLIT_Z - 0.15]);
            translate([WALL - 0.1, 6.2, SPLIT_Z + 0.20]) cube([6.2, 0.6, H - ROOF - SPLIT_Z - 0.15]);
            translate([WALL - 0.1, 18.8, SPLIT_Z + 0.20]) cube([6.2, 0.6, H - ROOF - SPLIT_Z - 0.15]);
        }
        // Alt dudak karşılık kanalı
        translate([0, 0, SPLIT_Z + 0.15]) linear_extrude(0.65)
            difference() {
                translate([WALL - 0.05, WALL - 0.05]) rrect2d(W - 2*(WALL - 0.05), L - 2*(WALL - 0.05), CR - WALL + 0.05);
                translate([WALL + 0.60, WALL + 0.60]) rrect2d(W - 2*(WALL + 0.60), L - 2*(WALL + 0.60), CR - WALL - 0.60);
            }
        for (s = SCREWS)
            translate([s[0], s[1], SPLIT_Z + 0.15]) cylinder(d=1.25, h=H - ROOF - SPLIT_Z - 1.0, $fn=24);
        drum_bore_and_fov_cut();
        key_openings();
        speaker_grille_cuts();
        gore_vent_port();
        mic_acoustic_ports();
    }
}

module fov_cone(a=tilt, half=20.5) {
    about_drum(a)
        translate([DRUM_XB[0] + 1.5, 0, 0]) rotate([90, 0, 90]) linear_extrude(7.0)
            polygon([[DRUM_Y, DRUM_Z + 2.2],
                     [DRUM_Y - 15*tan(half), DRUM_Z + 2.2 + 15],
                     [DRUM_Y + 15*tan(half), DRUM_Z + 2.2 + 15]]);
}

// ---- Otomatik Çakışma ve İşlev Probları (1..11) ----
if (probe == 1) intersection() { battery_swelled(); union() { base_plate(); top_shell(); main_pcb(); max30101_module(); speaker_ls1(); } }
if (probe == 2) intersection() { main_pcb(); union() { base_plate(); top_shell(); battery_swelled(); max30101_module(); speaker_ls1(); } }
if (probe == 3) intersection() { host_ics(); union() { base_plate(); top_shell(); battery_swelled(); speaker_ls1(); stepper_drive(); } }
if (probe == 4) intersection() { max30101_module(); union() { base_plate(); top_shell(); battery_swelled(); main_pcb(); ppg_window(); } }
if (probe == 5) intersection() { speaker_ls1(); union() { base_plate(); top_shell(); battery_swelled(); main_pcb(); } }
if (probe == 6) for (a = [-110, -45, 0, 45]) intersection() { drum_assembly(a); union() { base_plate(); top_shell(); main_pcb(); host_ics(); } }
if (probe == 7) intersection() { camera_ccm_and_led(0); drum_assembly(0); }
if (probe == 8) intersection() { keypad_membrane(); union() { base_plate(); top_shell(); battery_swelled(); } }
if (probe == 9) intersection() { base_plate(); top_shell(); }
if (probe == 10) difference() {
    intersection() { fov_cone(-110, 20.5); translate([0, 0, H + 0.5]) cube([W, L, 15]); }
    top_shell();
}
if (probe == 11) difference() {
    speaker_seal_duct();
    translate([SPK_POS[0], SPK_POS[1], 0]) cube([SPK_SZ[0], SPK_SZ[1], 20]);
}
if (probe == 12) intersection() {
    charge_steel_discs();
    union() { base_plate(); top_shell(); battery_swelled(); main_pcb(); max30101_module(); speaker_ls1(); ppg_window(); }
}
if (probe == 13) intersection() {
    union() { mems_mics_dual(); mic_acoustic_boots(); }
    union() { base_plate(); top_shell(); main_pcb(); host_ics(); battery_swelled(); speaker_ls1(); stepper_drive(); drum_assembly(0); keypad_membrane(); }
}

// ---- Dışa Aktarım ve Görselleştirme ----
if (part == "base") base_plate();
if (part == "top") top_shell();
if (part == "drum") drum_assembly(0);
if (part == "assembly") {
    color([0.18, 0.22, 0.27]) base_plate();
    color([0.23, 0.28, 0.34]) top_shell();
    color([0.96, 0.46, 0.10]) tactile_keys();
    color([0.16, 0.42, 0.72]) drum_assembly(tilt);
    color([0.65, 0.88, 0.96, 0.85]) flat_optical_window(tilt);
    color([0.08, 0.10, 0.12]) ppg_window();
    color([0.85, 0.72, 0.25]) for (x = POGO_XS) translate([x, POGO_Y, -0.01]) cylinder(d=2.15, h=0.2, $fn=32);
    color([0.70, 0.74, 0.78]) charge_steel_discs();
}
if (part == "cutaway") {
    color([0.20, 0.24, 0.28, 0.35]) base_plate();
    color([0.85, 0.72, 0.18, 0.80]) battery_swelled();
    color([0.10, 0.50, 0.28]) main_pcb();
    color([0.88, 0.88, 0.82]) host_ics();
    color([0.25, 0.65, 0.85]) max30101_module();
    color([0.75, 0.30, 0.25]) speaker_ls1();
    color([0.12, 0.72, 0.62]) mems_mics_dual();
    color([0.15, 0.88, 0.78, 0.65]) mic_acoustic_boots();
    color([0.35, 0.35, 0.40]) stepper_drive();
    color([0.16, 0.42, 0.72]) drum_assembly(tilt);
    color([0.65, 0.88, 0.96, 0.85]) flat_optical_window(tilt);
}
