// Generated requirement envelopes; dimensions are not a complete PCB assembly.
module electronic_envelopes(){
color("DarkSlateGray")translate([6.5, 6.5, 5.05])cube([15.8, 17.7, 2.4]); // LTE: published_package
color("DarkSlateGray")translate([28, 16, 5.05])cube([7, 7, 1.0]); // MCU: XY published; height allowance; special EPAD required
color("DarkSlateGray")translate([6.5, 28, 5.05])cube([4.5, 4.5, 1.0]); // GNSS: published_package
color("DarkSlateGray")translate([12, 27, 5.05])cube([5, 6, 1.0]); // ESIM: XY published; height allowance; provisioned SKU pending
color("Orange")translate([29, 6.5, 5.05])cube([8, 8, 3.2]); // CAM: UNSOURCED maximum envelope, NOT existing OV3660 or M0031
color("DarkSlateGray")translate([25, 23.7, 5.05])cube([15.3, 11.3, 2.7]); // SPK: datasheet max envelope; power limiting and sealing pending
color("Orange")translate([23, 6.5, 5.05])cube([4.5, 8, 2.0]); // PWR1: AREA RESERVATION not complete components
color("Orange")translate([18, 26, 5.05])cube([5, 9, 1.8]); // PWR2: AREA RESERVATION not complete components
color("Orange")translate([36, 16, 5.05])cube([4, 6, 1.5]); // XTAL: AREA RESERVATION RF matching incomplete
color("Orange")translate([29, 14.8, 5.05])cube([8, 1, 1.0]); // FFC: UNSOURCED connector and bend path
color("Orange")translate([5, 5.5, 1.1])cube([37, 30, 2.95]); // BAT: UNSOURCED; capacity high-rate and NTC unverified
color("Orange")translate([2.9, 11, 1.1])cube([1.8, 8, 2.5]); // HAPTIC_L: UNSOURCED thin actuator; not old 10mm motor
color("Orange")translate([42.3, 11, 1.1])cube([1.8, 8, 2.5]); // HAPTIC_R: UNSOURCED thin actuator; not old 10mm motor
}
