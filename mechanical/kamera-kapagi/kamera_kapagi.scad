// REHBER 1. prototip (v82) için takılıp çıkarılan kamera kapağı.
// Kasanın önündeki tambur çentiğine iki yaylı dille oturur; tambura, kabloya ve tuşlara değmez.
// Üretici ve denetim: scripts/mechanical/kamera_kapagi.py. Ölçüler doğrudan v82 çiziminden gelir.
include <../v82-poc-dilimlenmis/poc82.scad>
part = "none";        // v82'nin kendi parçaları çizilmez
parca = "takili";     // takili | baski | denetim adları (altta)
$fn = 64;

SOL = DX[0] - AXCLR;  SAG = BOSS_X;      // çentiğin karşılıklı iki yüzü (x)
ON_ALT = AX[2] + 1;                      // çentikte ön duvarın üstü (z)
SIKMA = 0.2;                             // her dilin yüze bindiği pay; dil bu kadar yaylanır
TAVAN = AX[2] + DR + JVCLR + 0.35;       // tambur boşluğuyla en çok yükselince bile 0,35 mm açık
KAL = 1.2;                               // plaka ve dil kalınlığı
ON = -1.35;  IC = 1.5;                   // ön yüz ve çentik içindeki arka yüz (y); tambur y = 2,15'ten geride
X0 = SOL + 0.3;  X1 = SAG + 0.2;         // plakanın iki yanı
ARKA = 24;                               // plakanın arka ucu; son 3 mm'si tırnakla kaldırma çıkıntısı
ACIKLIK = AX[1] + DR + 3;                 // kasa kapağındaki açıklığın arka kenarı (y)
PERDE = [ACIKLIK - 1.6, ACIKLIK - 0.4];   // açıklığın içine inen perde: tambur arkaya dönükken alttan görmesin (y)
YARIK = 1.1;                             // dil ile orta blok arası

module kutu(a, b) { translate(a) cube(b - a); }
module dil(sag = false) translate([sag ? SOL + SAG : 0, 0, 0]) mirror([sag ? 1 : 0, 0, 0]) {
    kutu([SOL + 0.25, ON, ON_ALT + 0.8], [SOL + 0.25 + KAL, IC, TAVAN + 0.01]);
    // Yanaklı tümsek: takarken ve çıkarırken eğik yüzünden kayar.
    translate([0, IC, 0]) rotate([90, 0, 0]) linear_extrude(IC - ON)
        polygon([[SOL + 0.6, ON_ALT + 0.8], [SOL + 0.25, ON_ALT + 0.8], [SOL - SIKMA, ON_ALT + 1.5],
                 [SOL - SIKMA, ON_ALT + 2.4], [SOL + 0.25, ON_ALT + 3.1], [SOL + 0.6, ON_ALT + 3.1]]);
}
// Kesit y-z düzleminde: baskıda yukarı bakan 45° eğim (destek istemez), içe inen perde, kasa kapağının üstüne gelen ayak.
module arka_perde() translate([X0 + 0.2, 0, 0]) rotate([90, 0, 90]) linear_extrude(SAG - 0.2 - X0 - 0.2)
    polygon([[PERDE[0] - (TAVAN - ZTOP), TAVAN + 0.01], [PERDE[0], ZTOP], [PERDE[1], ZTOP], [PERDE[1], H + 0.25],
             [ACIKLIK + 1.2, H + 0.25], [ACIKLIK + 1.2, TAVAN + 0.01]]);
module kapak() difference() {
    union() {
        kutu([X0, ON, TAVAN], [X1, ARKA, TAVAN + KAL]);                                            // üst plaka
        kutu([SOL + 0.25 + KAL + YARIK, ON, ON_ALT + 0.2], [SAG - 0.25 - KAL - YARIK, IC, TAVAN + 0.01]);  // orta blok
        kutu([X0 + 1.5, ON, ON_ALT - 4], [X1 - 1.5, -0.15, ON_ALT + 0.21]);                         // ön etek
        arka_perde();
        dil(); dil(true);
        kutu([X0 + 2, 7, TAVAN + KAL - 0.01], [X1 - 2, 10, TAVAN + KAL + 0.8]);                      // tek kalın çubuk: STOP'un iki çizgisiyle karışmaz
    }
    translate([(X0 + X1) / 2, ARKA - 1.3 - 0.4, TAVAN - 1]) cylinder(d = 1.6, h = KAL + 2);         // ip deliği
}

module yay_yuzleri() { kutu([SOL - 1, ON - 1, ON_ALT], [SOL, IC + 1, ZTOP + LID]); kutu([SAG, ON - 1, ON_ALT], [SAG + 1, IC + 1, ZTOP + LID]); }
module engel(ad) {
    if (ad == "kasa-kapali") { base(); lid("closed"); }
    if (ad == "kasa-acik") { base(); lid("dev"); }
    if (ad == "tambur") for (a = [-45:15:45], dz = [-JVCLR, 0, JVCLR], dy = [-JCLR, JCLR]) translate([0, dy, dz]) drum(a);
    if (ad == "serit-kablo") for (a = [-45:15:45]) fpc(a);
    if (ad == "tuslar") keycaps();
    if (ad == "servo") { servo(); horn(); }
    if (ad == "kart") { mb(); esp(); }
    if (ad == "vidalar") posts();
}

if (parca == "takili") kapak();
if (parca == "baski") translate([-X0, TAVAN + KAL + 0.8, 0]) rotate([90, 0, 0]) translate([0, -ON, 0]) kapak();   // ön yüz tablada
if (parca == "yay") intersection() { kapak(); engel("kasa-kapali"); yay_yuzleri(); }
if (parca == "gorunum") { color([.35, .4, .45]) { base(); lid("closed"); } color([.95, .75, .1]) kapak(); color([.85, .85, .85]) keycaps(); }
if (parca == "gorunum-acik") { color([.35, .4, .45]) { base(); lid("closed"); } color([.55, .6, .65]) drum(0); color([.1, .1, .1]) camera(0);
    color([.95, .75, .1]) translate([0, 0, 16]) kapak(); color([.85, .85, .85]) keycaps(); }
hedef = "";  kaydir = 0;                  // kaydir: denetimin çarpışmayı yakaladığını sınamak için kapağı indirir (mm)
if (parca == "carp") difference() { intersection() { translate([0, 0, -kaydir]) kapak(); engel(hedef); } yay_yuzleri(); }
