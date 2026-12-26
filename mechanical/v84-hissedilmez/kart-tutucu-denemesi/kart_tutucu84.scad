// DENEME: kartı gövdede tutan parçalar. Ana çizim (hissedilmez84.scad) değişmez; ped_ucu84.scad'ın düz ped uçları kullanılır.
// Neden: üç şarj yayı kartı yukarı iter ve çalışma boyu ±0,15 mm paylıdır. Yüksekliği belirleyen kancalar ped uçlarıyla aynı parçada
// (taban) durmalıdır: kapaktan basılırsa ek yeri bandının ve kapağın sapması da yayın payından düşer.
// Montaj: kart eğik tutulur, dirsek kenarı iki kancanın altına sürülür, sonra yatırılır. Vida ve yapıştırıcı yok.
// Ölçüm: scripts/mechanical/v84_board_holder.py -> sonuc.json
include <../ped-ucu-denemesi/ped_ucu84.scad>

// [x0, y0, x1, y1]; kart ekseninde mm
KANCALAR = [[-8.00, 1.40, -6.90, 2.40], [-2.80, 1.40, -1.55, 2.40]];              // tabandan; kartın üst yüzünü tutar (yükseklik buradan gelir)
KANCA_T = 1.0;                                                                    // kanca kalınlığı
DAYANAKLAR = [[-7.75, 22.50, -6.50, 23.80], [4.35, 19.25, 5.25, 20.25], [7.00, 12.55, 7.80, 13.25], [5.90, 1.70, 7.80, 3.00]];   // tabandan; kartın altında
DAYANAK_BOSLUK = 0.10;                                                            // kart altıyla ara: kart kalın gelirse kancayla arasına sıkışmasın
BASKILAR = [[-5.25, 23.90, -3.45, 25.20], [5.60, 14.05, 7.45, 14.65]];            // kapaktan; kartın üstünde
BASKI_BOSLUK = 0.10;
PAY = 0;                                                                          // ölçümde x ve y'de her yandan büyütme (en az boşluk sınaması)
KANCA_KAYMA = 0;                                                                  // ölçümde bilerek bozma

module kutu(k, z0, z1) translate([k[0] - PAY, k[1] - PAY, z0]) cube([k[2] - k[0] + 2 * PAY, k[3] - k[1] + 2 * PAY, z1 - z0]);

// Kanca: taban duvarından (y < 1) içeri uzanan raf. Duvarın içindeki bölüm ek yerinin altında biter.
module kancalar() for (k = KANCALAR) {
    kutu([k[0], WALL + 0.01 + PAY, k[2], k[3]], PCB_Z1 - KANCA_KAYMA, PCB_Z1 + KANCA_T);      // PAY duvara doğru büyütmez
    intersection() { kutu([k[0], WALL - 0.4 + PAY, k[2], WALL + 0.02 - PAY], PCB_Z1 - 1.0, PCB_Z1 + KANCA_T); axis_cyl(R_REF + SPLIT - 0.01); }
}
// Dayanak: tabanın iç yüzünden kartın altına yükselen kısa ayak.
module dayanaklar() difference() {
    for (k = DAYANAKLAR) kutu(k, -8, PCB_Z0 - DAYANAK_BOSLUK);
    skin_body(extra = FLOOR - 0.1, ski = 0);
}
// Baskı: kapağın tavanından kartın üstüne inen ayak.
module baskilar() intersection() {
    for (k = BASKILAR) kutu(k, PCB_Z1 + BASKI_BOSLUK, 12);
    outer_hull(inset = WALL - 0.1, y0 = WALL - 0.1, y1 = L - WALL + 0.1, re = RE - WALL);
}
module tutucular() { kancalar(); dayanaklar(); baskilar(); }

if (part == "tutucular") tutucular();
if (part == "taban_tutuculu") { base_part(); kancalar(); dayanaklar(); }
if (part == "kapak_tutuculu") { top_part(); baskilar(); }
