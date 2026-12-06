// REHBER v84 — Beden tarağı (görmeden beden seçimi)
//
// Bileklik bedeni bilek çevresine değil, bilek sırtının eğriliğine göre seçilir. Kullanıcı bu kavisli
// plakayı sırayla bileğin sırtına, bilek kemiğinin bir parmak eni yukarısına, enine bastırır:
//   - Plaka ortadan basıp sağa sola sallanıyorsa bilek daha kavisli: bir küçük bedene geç.
//   - İki kenarı batıyor, ortası boşta kalıyorsa bilek daha basık: bir büyük bedene geç.
//   - Plaka bütün genişliğiyle oturup sallanmıyorsa beden budur.
// Plakalar dik tutma kanadındaki kabartma nokta sayısıyla tanınır: 1 nokta XS, 2 S, 3 M, 4 L, 5 XL.
// Çocuk bedenleri nokta yerine yatay kabartma çizgiyle ayrılır: 1 çizgi XXS, 2 çizgi 3XS (çizgi arttıkça küçülür).
// Yedi plaka ayrı basılır ve kanatlarındaki delikten bir anahtarlık halkasına takılır; böylece bileğe
// bastırılan plakanın komşuları önkola değmez. Yan yatırılarak (düz yüzü tablada) desteksiz basılır.

$fn = 180;
// [beden, alt yüz yarıçapı, işaret, yarım kiriş]: pozitif = nokta sayısı (yetişkin), negatif = çizgi sayısı (çocuk)
// Her plaka kendi bedeninin gerçek alt yüz kirişiyle (3XS 20,9 .. XL 23,6 mm) eşleşir.
SIZES = [
    ["3XS", 27.0, -2, 20.9],
    ["XXS", 29.5, -1, 21.4],
    ["XS",  33.0,  1, 21.9],
    ["S",   38.0,  2, 22.5],
    ["M",   44.0,  3, 23.0],
    ["L",   47.0,  4, 23.2],
    ["XL",  54.0,  5, 23.6],
];
W = 12.0;        // plaka genişliği (önkol ekseni boyunca)
T = 2.4;         // plaka kalınlığı

module gauge(R, dots, half) {
    // Kavisli plaka: R yarıçaplı iç yüz (bilekliğin alt yüzü), dışa T kalınlık; kiriş ±half
    rotate([90, 0, 0]) translate([0, 0, -W / 2]) linear_extrude(W)
        intersection() {
            translate([0, -R]) difference() { circle(r = R + T); circle(r = R); }
            translate([-half, -R]) square([2 * half, R + T + 1]);
        }
    // Dik tutma kanadı + anahtarlık deliği
    difference() {
        translate([-7, -1.5, T - 0.4]) cube([14, 3, 13]);
        translate([0, -3, T + 9.0]) rotate([-90, 0, 0]) cylinder(d = 4.2, h = 6, $fn = 32);
    }
    // Kabartma işaretler kanadın iki yüzünde (hangi yönden tutulursa tutulsun)
    if (dots > 0) for (sd = [-1, 1]) for (i = [0:dots - 1])
        translate([-(dots - 1) * 1.6 + i * 3.2, sd * 1.4, T + 4.0]) rotate([sd < 0 ? 90 : -90, 0, 0])
            cylinder(d1 = 1.6, d2 = 1.1, h = 0.8, $fn = 24);
    // Çocuk bedenleri: 9 mm boyunda yatay çizgi(ler); parmak ucunda noktadan kolay ayrılır
    if (dots < 0) for (sd = [-1, 1]) for (i = [0:-dots - 1])
        translate([-4.5, sd > 0 ? 1.4 : -2.2, T + 3.0 + i * 2.4]) cube([9, 0.8, 1.1]);
}

for (i = [0:len(SIZES) - 1]) translate([(i % 2) * 54, floor(i / 2) * 26, 0]) gauge(SIZES[i][1], SIZES[i][2], SIZES[i][3]);
