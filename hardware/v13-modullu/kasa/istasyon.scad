// Çizilen kasa şarj istasyonuna oturuyor mu? İstasyon ../istasyon.scad'dır; ölçülerini v13_case.py verir (v13_station.py ile aynı).
// Eksen istasyonunki: X saatin kalınlığı (0 = deriye değen yüz), Y eni, Z yukarı (kamera ucu aşağıda).
include <../istasyon.scad>
use <kasa.scad>
include <olcu.scad>
part = "none";       // istasyon dosyası kendi parçasını çizmesin
part13 = "all";      // istasyon_acik | istasyon_kapali | istasyon_yolu
module docked() multmatrix([[0, 0, 1, BACK], [0, 1, 0, WALL], [-1, 0, 0, L - WALL], [0, 0, 0, 1]]) children();
module body(f) { shell(); back(); stop(); mat(true); mat(false); cover(f); }
F1 = SURGU_KAPALI_ON; F0 = SURGU_KAPALI_ON - SURGU_YOL;
if (part13 == "istasyon_acik") intersection() { station(); translate([0, 0, 0.02]) union() { docked() body(F0); strap(); } }
if (part13 == "istasyon_kapali") intersection() { station(); translate([0, 0, 0.02]) docked() body(F1); }
// saat yukarıdan inerken, yedi ara yükseklikte; aradaki yolu v13_station.py kutularla sürekli denetler
if (part13 == "istasyon_yolu") intersection() { station(); translate([0, 0, 0.02]) union() for (p = [[0, 0, F1], [0, 6, F1], [0, 12, F0], [0, 18, F1], [0, 24, F0], [0, 32, F1], [0, 40, F1]]) translate([p[0], 0, p[1]]) docked() body(p[2]); }
