// REHBER v83 — Tek Elle Görme Engelli Huni Şarj Beşiği (Drop-and-Forget Dock) & Yönsüz Seyahat Fişi
// Özellikler:
//  - Geniş 38° huni ağızlı kendiliğinden merkezleyen yuva (±3,8 mm kör yakalama alanı)
//  - Açık sol/sağ kordon geçiş kemerleri: kordonu çözmeden tek elle bırakılır ve alınır
//  - Ağırlaştırılabilir kaymaz taban boşluğu (~130 g balast): tek elle alırken beşik kalkmaz
//  - 3-pin simetrik yönsüz pogo (GND - +5V - GND) + 2x Ø4,5x3 mm N52 mıknatıs (bileklikte yalnız pasif 430 çelik)
//  - PPG kubbe yuvası + arka el durağı + ön başparmak kaldırma oyuğu (ters koymayı dokunsal olarak engeller)
//  - Arka evrensel USB-C kart yuvası + kablo gerilim azaltıcı çıkış kanalı
//  - Aynı 3-pin simetrik geometriyle çalışan cep boyu yönsüz mıknatıslı seyahat başlığı (part="puck")

use <normal_ergo83.scad>;

$fn = 64;
part = "dock_seated";
dock_probe = 0;

// normal_ergo83.scad ile eşleşen referans sabitler
DW = 41.0;
DL = 47.0;
DCR = 6.0;
DPPG = [20.5, 15.0];
DPOGO_Y = 5.2;
DPOGO_XS = [14.5, 20.5, 26.5];
DSTEEL_XS = [10.5, 30.5];

// Beşik dış boyutları (bileklik koordinat sisteminde oturma düzlemi Z = 0)
SEAT_Z = -0.15;       // 0,15 mm oturma boşluğu (pogo yaylı pimleri 1,5 mm strokla tam basar)
BASE_BOT = -13.0;     // ağırlıklı taban alt düzlemi
WALL_H = 7.60;        // huni yan duvar yüksekliği
BACK_H = 10.60;       // arka el durağı yüksekliği
PAD_X = 7.5;          // sağ/sol et genişliği -> 56 mm toplam en
PAD_YF = 7.5;         // ön dudak / başparmak oyuğu
PAD_YB = 8.5;         // arka durak / USB-C çıkışı -> 63 mm toplam boy
DOCK_CLR = 0.50;      // bileklik çevresinde rahat tek-el bırakma boşluğu

module drrect(w, l, r) {
    translate([r, r]) offset(r = r) square([w - 2*r, l - 2*r]);
}

module dock_outer_shell() {
    union() {
        // Geniş stabil taban + yumuşak yukarı daralan gövde
        hull() {
            translate([-PAD_X, -PAD_YF, BASE_BOT])
                linear_extrude(0.1) drrect(DW + 2*PAD_X, DL + PAD_YF + PAD_YB, 9.0);
            translate([-PAD_X, -PAD_YF, -2.0])
                linear_extrude(0.1) drrect(DW + 2*PAD_X, DL + PAD_YF + PAD_YB, 9.0);
            translate([-PAD_X + 1.4, -PAD_YF + 1.4, WALL_H])
                linear_extrude(0.1) drrect(DW + 2*(PAD_X - 1.4), DL + PAD_YF + PAD_YB - 2.8, 7.6);
        }
        // Arka el durağı yükseltisi (distal uçta Y = 48,5..55,5)
        hull() {
            translate([-2.0, DL + 1.5, WALL_H - 1.5])
                linear_extrude(0.1) drrect(DW + 4.0, PAD_YB - 2.0, 3.0);
            translate([2.0, DL + 4.3, BACK_H])
                linear_extrude(0.1) drrect(DW - 4.0, PAD_YB - 4.8, 1.6);
        }
        // Arka durak tepesinde dokunsal yön işareti (gövdeye 0,6 mm gömülü, tek parça)
        translate([DW/2 - 6.0, DL + 5.1, BACK_H - 0.5])
            linear_extrude(1.2) drrect(12.0, 1.8, 0.7);
    }
}

module dock_funnel_cavity() {
    // 1. Alt oturma cebi (0,50 mm her yönden rahat boşluk) + 38° huni genişlemesi
    hull() {
        translate([-DOCK_CLR, -DOCK_CLR, SEAT_Z])
            linear_extrude(2.2) drrect(DW + 2*DOCK_CLR, DL + 2*DOCK_CLR, DCR + DOCK_CLR);
        translate([-DOCK_CLR - 3.6, -DOCK_CLR - 3.6, WALL_H + 0.6])
            linear_extrude(0.2) drrect(DW + 2*(DOCK_CLR + 3.6), DL + 2*(DOCK_CLR + 3.6), DCR + DOCK_CLR + 2.5);
    }
    // Arka durak önündeki kamera kaşı açıklığı (Y_max = 50,8 < arka durak tepe Y = 51,3)
    translate([-DOCK_CLR - 3.6, -DOCK_CLR - 3.6, WALL_H + 0.5])
        linear_extrude(6.0) drrect(DW + 2*(DOCK_CLR + 3.6), DL + DOCK_CLR + 3.3, DCR + 2.0);
    // 2. Açık sol ve sağ kordon geçiş kemerleri (kordonu açmadan bırak-al, kulakları >2 mm temizler!)
    translate([-PAD_X - 2.0, 7.0, -1.6])
        cube([DW + 2*PAD_X + 4.0, 33.0, WALL_H + 5.0]);
    // 3. Ön başparmak kaldırma oyuğu (tek elle kolayca eğip çıkarma!)
    hull() {
        translate([11.0, -PAD_YF - 2.0, 0.2]) cube([19.0, 11.0, 1.0]);
        translate([9.0, -PAD_YF - 2.0, WALL_H + 2.0]) cube([23.0, 12.5, 1.0]);
    }
    // 4. Merkez PPG kubbe yuvası (Ø18,2 üst ağız -> pogo hattından tamamen temiz, 0,35 mm radyal pay)
    hull() {
        translate([DPPG[0], DPPG[1], SEAT_Z + 0.1]) cylinder(d=18.2, h=0.2);
        translate([DPPG[0], DPPG[1], -1.10]) cylinder(d=13.5, h=0.2);
    }
}

module dock_pogo_bores() {
    for (x = DPOGO_XS)
        translate([x, DPOGO_Y, -7.2]) cylinder(d=2.10, h=7.5, $fn=28);
}

module dock_magnet_pockets() {
    // 2x Ø4,5x3,0 mm N52 mıknatıs cebi (üstte 0,25 mm koruyucu kabuk, alttan takılır)
    for (x = DSTEEL_XS)
        translate([x, DPOGO_Y, -3.55]) cylinder(d=4.70, h=3.15, $fn=32);
}

module dock_usbc_and_wire_channels() {
    // Alt ağırlık (balast) + silikon kaymaz ped boşluğu (alttan açık, tek gövde STL)
    translate([2.5, 12.5, BASE_BOT - 0.1])
        linear_extrude(6.4) drrect(36.0, 21.0, 3.0);
    // Arka USB-C kırılım kartı yuvası (11 x 16 x 5,5 mm)
    translate([DW/2 - 5.5, 36.0, BASE_BOT - 0.1])
        cube([11.0, 15.5, 6.2]);
    // Arka USB-C kablo çıkış yarığı (gerilim azaltmalı)
    translate([DW/2 - 4.8, 50.0, BASE_BOT + 1.0])
        cube([9.6, 8.0, 4.2]);
    // Pogo pimlerden balast/USB-C yuvasına iç kablo kanalı (alttan erişimli, tek gövde)
    translate([13.2, DPOGO_Y - 1.4, BASE_BOT - 0.1])
        cube([14.6, 10.5, 6.2]);
    translate([DW/2 - 2.2, 14.0, BASE_BOT - 0.1])
        cube([4.4, 24.0, 5.2]);
    // Mıknatıs ceplerine alttan yerleştirme kanalı (kapalı iç boşluk oluşmasını önler!)
    for (x = DSTEEL_XS)
        translate([x, DPOGO_Y, BASE_BOT - 0.1]) cylinder(d=4.70, h=BASE_BOT < -3.55 ? (-3.50 - BASE_BOT + 0.1) : 1.0, $fn=32);
}

module charge_dock() {
    difference() {
        dock_outer_shell();
        dock_funnel_cavity();
        dock_pogo_bores();
        dock_magnet_pockets();
        dock_usbc_and_wire_channels();
    }
}

// ---- Cep Boyu Yönsüz Mıknatıslı Seyahat Başlığı (GND - +5V - GND) ----
module travel_puck() {
    difference() {
        translate([6.5, 1.5, -6.65])
            linear_extrude(6.50) drrect(28.0, 7.4, 3.2);
        // PPG kubbesi kenarına 0,40 mm uyumlu yaylı oturma boşaltması
        hull() {
            translate([DPPG[0], DPPG[1], 0.05]) cylinder(d=18.2, h=0.2);
            translate([DPPG[0], DPPG[1], -1.00]) cylinder(d=13.5, h=0.2);
        }
        // 3 simetrik pogo yuvası
        for (x = DPOGO_XS)
            translate([x, DPOGO_Y, -6.8]) cylinder(d=2.10, h=6.9, $fn=28);
        // 2x N52 mıknatıs cebi (alttan yerleştirilir, üstte 0,25 mm koruyucu duvar)
        for (x = DSTEEL_XS)
            translate([x, DPOGO_Y, -6.8]) cylinder(d=4.70, h=6.40, $fn=32);
        // Yan taraftan ince örgülü USB kablo çıkışı
        translate([30.5, DPOGO_Y - 1.6, -5.0]) cube([6.0, 3.2, 3.2]);
    }
}

// Görsel donanım temsilleri (pogo pimleri + mıknatıslar)
module dock_hardware_visual() {
    color([0.88, 0.75, 0.24])
        for (x = DPOGO_XS) translate([x, DPOGO_Y, -6.5]) cylinder(d=1.6, h=6.55, $fn=24);
    color([0.75, 0.78, 0.82])
        for (x = DSTEEL_XS) translate([x, DPOGO_Y, -3.45]) cylinder(d=4.5, h=3.0, $fn=28);
}

module seated_watch_solid() {
    union() {
        base_plate();
        top_shell();
        tactile_keys();
        drum_assembly(-110);
        ppg_window();
    }
}

// ---- Beşik ve Seyahat Fişi Çakışma Probları ----
// Prob 1: Oturmuş v83 bileklik (mahremiyet parkında -110°) ile şarj beşiği sıfır çakışma
if (dock_probe == 1) intersection() {
    seated_watch_solid();
    charge_dock();
}
// Prob 2: 3 pogo deliği ile 2 mıknatıs cebi arasında sıfır birleşme/çakışma
if (dock_probe == 2) intersection() {
    dock_pogo_bores();
    dock_magnet_pockets();
}
// Prob 3: Oturmuş v83 bileklik ile yönsüz mıknatıslı seyahat başlığı sıfır çakışma
if (dock_probe == 3) intersection() {
    seated_watch_solid();
    travel_puck();
}

// ---- Dışa Aktarım ve Görselleştirme ----
if (part == "dock") charge_dock();
if (part == "puck") travel_puck();
if (part == "dock_iso") {
    color([0.92, 0.93, 0.95]) charge_dock();
    dock_hardware_visual();
}
if (part == "dock_seated") {
    color([0.90, 0.92, 0.95]) charge_dock();
    dock_hardware_visual();
    color([0.18, 0.22, 0.27]) base_plate();
    color([0.23, 0.28, 0.34]) top_shell();
    color([0.96, 0.46, 0.10]) tactile_keys();
    color([0.16, 0.42, 0.72]) drum_assembly(-110);
}
if (part == "dock_cutaway") {
    difference() {
        union() {
            color([0.90, 0.92, 0.95]) charge_dock();
            color([0.18, 0.22, 0.27]) base_plate();
            color([0.23, 0.28, 0.34]) top_shell();
        }
        translate([-20, -20, -20]) cube([40.5, 90, 40]);
    }
    dock_hardware_visual();
}
