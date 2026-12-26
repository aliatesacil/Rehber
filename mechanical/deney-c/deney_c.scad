// REHBER Deney C parçaları: düz tabanlı maket, bilek fantomu çekirdekleri, yük diskleri.
// Üretici ve denetim: scripts/mechanical/deney_c_parcalari.py. Protokol: docs/tubitak-2204a/DENEY_PROTOKOLLERI.md, C.
use <../v83-normal-ergo/normal_ergo83.scad>;

$fn = 96;
part = "duz_maket";   // duz_maket | fantom | yuk_diski
fantom_a = 28.6;      // bilek elipsinin yarı eni (deri yüzeyi, mm)
fantom_b = 20.0;      // yarı derinliği
katman = 5.0;         // çekirdeğe sarılacak yumuşak katmanın ölçülen kalınlığı
disk_d = 10;          // yük diskinin basan yüzü: 10 (FSR kalibrasyonu) ya da 20 (fantom sertliği)

KATMAN_BOY = 80;      // yumuşak katmanın sarıldığı boy
AYAK = 15;            // iki uçta desteğe oturan çıplak boy
DUZLUK = 3;           // altta yuvarlanmayı önleyen düzlük (bileğin iç yüzü; maket ve kayış buraya değmez)

// Eski düz tabanlı gövdenin (v83) cilde değen yüzü, PPG kubbesi ve kayış kulakları; içi dolu, tuşsuz ve tambursuz.
// Baskı yönü: üst yüz tablada, cilt yüzü yukarıda.
module duz_maket() translate([0, 47, 9.85]) rotate([180, 0, 0]) {
    ergo_outer_solid();
    ppg_island_outer();
    monolithic_strap_lugs();
}

// Çekirdek, bilek elipsinin katman kadar içeri ötelenmişidir: üstüne eşit kalınlıkta katman sarılınca dış yüz elips olur.
module fantom_kesit() difference() {
    offset(delta = -katman) scale([fantom_a, fantom_b]) circle(r = 1, $fn = 360);
    translate([-60, -fantom_b + katman - 60 + DUZLUK]) square([120, 60]);
}
module fantom() linear_extrude(KATMAN_BOY + 2 * AYAK) fantom_kesit();

// Geniş yüz tablada basılır; ağırlık geniş yüze konur, küçük yüz FSR'ye ya da fantoma basar.
module yuk_diski() {
    cylinder(d = 40, h = 3);
    translate([0, 0, 3]) cylinder(d1 = 40 - 6, d2 = disk_d, h = (34 - disk_d) / 2);
    translate([0, 0, 3 + (34 - disk_d) / 2]) cylinder(d = disk_d, h = 3);
}

if (part == "duz_maket") duz_maket();
if (part == "fantom") fantom();
if (part == "yuk_diski") yuk_diski();
