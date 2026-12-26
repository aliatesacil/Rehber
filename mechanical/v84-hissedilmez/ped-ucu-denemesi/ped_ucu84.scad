// DENEME: şarj pedlerinin iç uçları düz (z = 1,05). Ana çizim değişmez; bu dosya onu içine alır ve iki modülü değiştirir.
// Neden: kart düz, taban eğri. Bugünkü uçlar tabanın iç yüzünü izler; kart altına orta temasta 1,60, yanlarda 1,84-2,08 mm kalır.
// Harwin S7271-45R 1,40-1,70 mm'de çalışır. Uçlar düz kesilince boşluk her bedende ve üç temasta 1,55 mm olur.
// Ölçüm: scripts/mechanical/v84_pad_tips.py -> sonuc.json. Ana çizime, gövdenin öbür düzeltmeleriyle birlikte tek seferde işlenir.
include <../hissedilmez84.scad>

PED_UCU_Z = 1.05;   // kart altı (2,60) - yayın çalışma boyu (1,55)
YAY_ALT_Z = 1.05;   // sıkışmış yayın pede değdiği yükseklik
// Yayın gövdesi, kart ekseninde [x0, y0, x1, y1]; v84_electronics_budget.py springs() ile aynı (test karşılaştırır)
YAY_KUTULARI = [[-7.78, 3.6, -4.28, 5.1], [-2.58, 3.6, 0.92, 5.1], [4.28, 3.6, 7.78, 5.1]];

PAH_R = ISL_SEAL_OUT + 0.2;   // tabanın üstüne çıkan uç, nabız körüğünün yapışma bandından 0,2 mm uzak biter (yalnız ortadaki ucu keser)

// Dış yüz (cilt tarafı), Ø2,4 baş ve Ø1,2 gövde aynıdır; yalnız gövde tabanın iç yüzünden yukarı, düz bir düzleme kadar uzar.
module flat_pads() for (x = POGO_XS) intersection() {
    at_arc(pad_phi(x), R_I - 1) translate([0, POGO_Y, 0]) {
        cylinder(d = PAD_D, h = 1 + PAD_T, $fn = 28);
        cylinder(d = PAD_STEM_D, h = 4 + FLOOR, $fn = 20);
    }
    difference() {
        translate([-20, -10, -10]) cube([40, 60, 10 + PED_UCU_Z]);
        skin_body();
        difference() {
            translate([ISL_C[0], ISL_C[1], -10]) cylinder(r = PAH_R / cos(180 / 96), h = 20, $fn = 96);
            skin_body(extra = FLOOR, ski = 0);
        }
    }
}
module pads() flat_pads();

// Yay: üreticinin 3,50 x 1,50 mm gövdesi, kart altından pede kadar dolu kutu (gerçek yay daha az yer tutar)
module charge_springs() for (k = YAY_KUTULARI)
    translate([k[0], k[1], YAY_ALT_Z]) cube([k[2] - k[0], k[3] - k[1], PCB_Z0 - 0.01 - YAY_ALT_Z]);
