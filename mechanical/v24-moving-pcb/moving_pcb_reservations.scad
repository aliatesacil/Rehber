// Nominal reservation study ONLY. Full old camera/servo/battery retained.
use <../v23-dynamic-flex/carrier-port.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
angle=0;probe=0;legacy_connector_height=false;
module pcb24(){translate([23.25,25.8,2.85])linear_extrude(.4)polygon([[0,0],[21.7,0],[21.7,12.3],[20.4,13.6],[0,13.6]]);}
module bodies24(legacy=false){
// C1801: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([32.796,36.496,(2.85-1.35)])cube([2.6500000000000004,1.5500000000000007,1.35]);
// C1802: TDK max0.33+project solder0.15
translate([35.15,36.821,3.25])cube([1.3499999999999996,0.8999999999999986,0.48]);
// C1803: PROJECT candidate0.55+solder0.15;not physical confirmation
translate([23.55,33.535000000000004,3.25])cube([1.7499999999999998,1.1000000000000005,0.7]);
// C701: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([38.24,26.1,(2.85-1.35)])cube([1.5099999999999998,3.0100000000000002,1.35]);
// C702: PROJECT candidate0.55+solder0.15;not physical confirmation
translate([34.433,29.073,3.25])cube([1.75,1.1,0.7]);
// C703: TDK max0.33+project solder0.15
translate([36.507999999999996,35.172,3.25])cube([1.3500000000000014,0.9000000000000004,0.48]);
// C704: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([28.070999999999998,33.952,(2.85-1.35)])cube([3.0100000000000007,1.5100000000000016,1.35]);
// C705: PROJECT candidate0.55+solder0.15;not physical confirmation
translate([34.433,30.560000000000002,3.25])cube([1.75,1.1000000000000005,0.7]);
// C706: TDK max0.33+project solder0.15
translate([28.598,26.1,3.25])cube([0.9000000000000004,1.3499999999999999,0.48]);
// C707: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([31.462,34.715,(2.85-1.35)])cube([3.01,1.5100000000000016,1.35]);
// C708: PROJECT candidate0.55+solder0.15;not physical confirmation
translate([30.804000000000002,33.506,3.25])cube([1.75,1.0999999999999988,0.7]);
// C709: TDK max0.33+project solder0.15
translate([33.647999999999996,33.378,3.25])cube([0.9000000000000004,1.3500000000000005,0.48]);
// C710: TDK max0.33+project solder0.15
translate([33.647999999999996,27.554000000000002,3.25])cube([0.9000000000000004,1.35,0.48]);
// C711: TDK max0.33+project solder0.15
translate([41.222,26.1,3.25])cube([0.8999999999999986,1.3499999999999999,0.48]);
// C712: TDK max0.33+project solder0.15
translate([35.891999999999996,32.148,3.25])cube([1.3500000000000014,0.9000000000000004,0.48]);
// C713: TDK max0.33+project solder0.15
translate([41.222,31.923000000000002,3.25])cube([0.8999999999999986,1.3499999999999996,0.48]);
// C714: TDK max0.33+project solder0.15
translate([30.954,32.148,3.25])cube([1.3500000000000005,0.9000000000000004,0.48]);
// C715: TDK max0.33+project solder0.15
translate([28.598,30.466,3.25])cube([0.9000000000000004,1.3499999999999996,0.48]);
// C716: TDK max0.33+project solder0.15
translate([40.519,35.172,3.25])cube([1.3500000000000014,0.9000000000000004,0.48]);
// C717: TDK max0.33+project solder0.15
translate([25.399,27.61,3.25])cube([1.35,0.8999999999999999,0.48]);
// C718: TDK max0.33+project solder0.15
translate([34.658,35.172,3.25])cube([1.3499999999999996,0.9000000000000004,0.48]);
// C719: TDK max0.33+project solder0.15
translate([38.36,29.123,3.25])cube([1.3500000000000014,0.8999999999999999,0.48]);
// J1801: BARE_COPPER_ONLY;actual contact/flex/fixture height UNKNOWN
translate([23.55,37.046,3.25])cube([6.55,2.049999999999999,0.07]);
// J1802: BARE_COPPER_ONLY;actual contact/flex/fixture height UNKNOWN
translate([23.55,34.992000000000004,3.25])cube([9.049999999999999,2.0500000000000007,0.07]);
// J701: Molex nominal1.0+project solder0.15;MAX_UNKNOWN
translate([23.55,26.1,(2.85-(legacy?2.15:1.15))])cube([14.549999999999999,4.9,(legacy?2.15:1.15)]);
// R1801: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([42.47,26.150000000000002,3.25])cube([0.9700000000000024,1.33,0.55]);
// R1802: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([38.35,36.958,3.25])cube([1.33,0.9700000000000006,0.55]);
// R1803: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([36.504,36.304,3.25])cube([1.33,0.9700000000000006,0.55]);
// R1804: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([38.62,26.150000000000002,3.25])cube([0.9700000000000006,1.33,0.55]);
// R1805: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([27.04,26.150000000000002,3.25])cube([0.9699999999999998,1.33,0.55]);
// R1806: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([39.579,31.181,3.25])cube([1.3299999999999983,0.9699999999999998,0.55]);
// R1807: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([39.809,32.859,3.25])cube([1.3299999999999983,0.9699999999999998,0.55]);
// R1808: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([31.109,31.933,(2.85-0.55)])cube([0.9700000000000006,1.33,0.55]);
// R1809: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([37.12,27.406000000000002,3.25])cube([1.33,0.97,0.55]);
// R1810: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([33.613,34.825,3.25])cube([0.9700000000000006,1.33,0.55]);
// R1811: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([38.35,32.859,3.25])cube([1.33,0.9699999999999998,0.55]);
// R1812: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([34.558,32.859,3.25])cube([1.33,0.9699999999999998,0.55]);
// R1813: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([32.818,32.113,3.25])cube([1.33,0.9700000000000006,0.55]);
// R701: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([28.623,31.898,3.25])cube([0.8999999999999995,1.4000000000000004,0.55]);
// R702: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([33.603,36.6,3.25])cube([0.9900000000000002,1.9100000000000001,0.55]);
// R703: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([28.371000000000002,28.381,3.25])cube([1.9099999999999993,0.9900000000000002,0.55]);
// R704: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([30.756999999999998,30.614,3.25])cube([1.9100000000000001,0.9900000000000002,0.55]);
// R705: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([32.422,26.150000000000002,3.25])cube([1.9100000000000001,0.9900000000000001,0.55]);
// R706: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([23.6,29.125,3.25])cube([1.9099999999999997,0.9900000000000002,0.55]);
// R707: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([23.6,26.150000000000002,3.25])cube([1.9099999999999997,0.9900000000000001,0.55]);
// R708: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([23.6,31.608,3.25])cube([1.9099999999999997,0.9900000000000002,0.55]);
// R709: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([28.371000000000002,33.591,3.25])cube([1.9099999999999993,0.9900000000000002,0.55]);
// R710: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([37.467,31.664,3.25])cube([1.9099999999999984,0.9900000000000002,0.55]);
// R711: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([23.6,27.178,3.25])cube([0.9900000000000001,1.91,0.55]);
// R712: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([34.336,26.150000000000002,3.25])cube([1.9100000000000001,0.9900000000000001,0.55]);
// R713: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([32.977000000000004,29.827,3.25])cube([0.9900000000000002,1.9100000000000001,0.55]);
// R714: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([23.6,32.602000000000004,3.25])cube([1.4,0.9000000000000004,0.55]);
// R715: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([30.506,26.150000000000002,3.25])cube([0.9000000000000004,1.4,0.55]);
// R716: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([39.675,26.150000000000002,3.25])cube([1.3999999999999986,0.9,0.55]);
// R717: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([37.072,26.150000000000002,3.25])cube([1.4000000000000004,0.9,0.55]);
// R718: PROJECT conservative proxy;manufacturer lot/height not qualified
translate([29.543,32.148,3.25])cube([1.3999999999999995,0.9000000000000004,0.55]);
// U1801: SiP max1.06+project solder0.15
translate([35.45,31.046,(2.85-1.21)])cube([8.05,8.049999999999999,1.21]);
// U701: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([23.55,31.107,(2.85-1.35)])cube([1.8699999999999999,1.5499999999999998,1.35]);
// U702: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([28.435,37.226,(2.85-1.35)])cube([1.5500000000000007,1.8699999999999992,1.35]);
// U703: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([23.55,34.275,(2.85-1.35)])cube([1.8699999999999999,1.5500000000000007,1.35]);
// U704: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([33.446,31.004,(2.85-1.35)])cube([2.0,2.7,1.35]);
// U705: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([23.55,36.409,(2.85-1.35)])cube([2.7,2.0,1.35]);
// U706: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([28.148,31.598,(2.85-1.35)])cube([2.7,2.0,1.35]);
// U707: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([26.121,31.248,(2.85-1.35)])cube([2.0000000000000004,2.6999999999999993,1.35]);
// U708: PROJECT conservative proxy1.2+solder0.15;not supplier max
translate([23.55,32.683,(2.85-1.35)])cube([2.5500000000000003,1.5499999999999998,1.35]);
}
module moving24(legacy=false){pcb24();bodies24(legacy);}
module main24(){translate([0,0,2.15])linear_extrude(.6)polygon([[45.0, 4.0], [45.0, 37.0], [43.0, 39.0], [4.0, 39.0], [2.0, 37.0], [2.0, 31.0], [23.0, 31.0], [23.0, 2.0], [43.0, 2.0]]);}
if(probe==0){color([.2,.6,.3])pose20(angle)moving24(legacy_connector_height);color([.8,.2,.2,.3])pose20(angle)camera();}
if(probe==1)intersection(){moving24();camera();}
if(probe==2)intersection(){moving24();ported23();}
if(probe==3)intersection(){pose20(angle)moving24();main24();}
if(probe==4)intersection(){moving24(legacy_connector_height);fixed21();}
if(probe==5)intersection(){moving24();union(){servo();battery();}}
