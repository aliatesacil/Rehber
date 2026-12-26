// Deney A masa düzeneği: ESP32-CAM kartını dik tutan ayak (protokol A.4, A.5).
// Kart ön yüze (-Y) paket lastiğiyle bağlanır; dik ya da yatay durabilir, çünkü karenin yönü kartta denenmeden bilinmiyor.
// Hiçbir kart ölçüsüne sıkı geçme yok: kart (≈27 x 40,5 mm) pencerenin üstüne oturur, uzaklık merceğin önünden ölçülür.
// Baskı: bu yönde (taban tablada), desteksiz; pencere ve çentikler bu yüzden sivri tepeli.
EN = 50;             // levha eni; yatay duran 40,5 mm kart çentiklerin arasına sığar
BOY = 72;            // levha boyu (tabandan)
KAL = 3;             // levha, taban ve payanda kalınlığı
TABAN = [-16, 44];   // tabanın levhanın önüne ve arkasına uzanması (Y)
PENCERE = [16, 34];  // lehim uçları kartı sallamasın, kart soğusun
CENTIK = 2.5;        // lastik çentiğinin derinliği
ADIM = 8;            // çentik aralığı

module on_yuz() difference() {
    translate([-EN/2, 0]) square([EN, BOY]);
    translate([0, 20]) polygon([[-PENCERE[0]/2, 0], [PENCERE[0]/2, 0], [PENCERE[0]/2, PENCERE[1]],
                                [0, PENCERE[1] + PENCERE[0]/2], [-PENCERE[0]/2, PENCERE[1]]]);
    for (s = [-1, 1], z = [12 : ADIM : BOY - 6])
        translate([s*EN/2, z]) polygon([[s*.01, -CENTIK], [-s*CENTIK, 0], [s*.01, CENTIK]]);
}
module payanda(x) translate([x - KAL/2, 0, 0]) rotate([90, 0, 90]) linear_extrude(KAL)
    polygon([[KAL - .01, KAL - .01], [32, KAL - .01], [KAL - .01, 32 + KAL]]);

union() {
    translate([-EN/2, TABAN[0], 0]) cube([EN, TABAN[1] - TABAN[0], KAL]);
    translate([0, KAL, 0]) rotate([90, 0, 0]) linear_extrude(KAL) on_yuz();
    for (x = [-14, 14]) payanda(x);
}
