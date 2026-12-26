// v84 önizleme sahnesi: check_hissedilmez84.py'nin ürettiği STL'leri renkli içe aktarır
// (CSG önizlemesindeki kesik yüz titreşimi olmadan temiz görüntü için).
view = "iso";            // iso | wrist | dock | docked
wrist_c = 154;           // bilek çevresi (mm), derinlik/genişlik 0,70 elips
WR_A = wrist_c / 5.3825; // Ramanujan çevresinden yarı genişlik (oran 0,70)
WR_B = 0.70 * WR_A;

module pod() {
    color([0.20, 0.24, 0.30]) import("stl/base.stl");
    color([0.27, 0.32, 0.40]) import("stl/top.stl");
    color([0.96, 0.46, 0.10]) import("stl/caps.stl");
    color([0.88, 0.88, 0.84]) import("stl/shutter.stl");
    color([0.65, 0.88, 0.96]) import("stl/window.stl");
    color([0.98, 0.94, 0.82]) import("stl/diffuser.stl");
    color([0.10, 0.12, 0.14]) import("stl/island.stl");
    color([0.85, 0.72, 0.25]) import("stl/pads.stl");
}
if (view != "dock") pod();
if (view == "dock" || view == "docked") color([0.82, 0.82, 0.80]) import("stl/dock.stl");
if (view == "wrist")
    color([0.93, 0.80, 0.70]) translate([0, -40, -WR_B - 0.02]) rotate([-90, 0, 0])
        scale([1, WR_B / WR_A, 1]) cylinder(r = WR_A, h = 115, $fn = 160);
