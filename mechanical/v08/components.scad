// Generated package/requirement envelopes, NOT validated full components.
module electronic_envelopes(){
color("DarkSlateGray")translate([3.5, 3.5, 5.9])cube([15.8, 17.7, 2.4]); // LTE: published_package
color("DarkSlateGray")translate([25, 13, 5.9])cube([7, 7, 1.0]); // MCU: XY published; height allowance; special EPAD required
color("DarkSlateGray")translate([3.5, 25, 5.9])cube([4.5, 4.5, 1.0]); // GNSS: published_package
color("DarkSlateGray")translate([9, 24, 5.9])cube([5, 6, 1.0]); // ESIM: XY published; height allowance; provisioned SKU pending
color("Orange")translate([26, 3.5, 5.9])cube([8, 8, 3.2]); // CAM: UNSOURCED maximum envelope, NOT existing OV3660 or M0031
color("DarkSlateGray")translate([22, 20.7, 5.9])cube([15.3, 11.3, 2.7]); // SPK: datasheet max envelope; power limiting and sealing pending
color("Orange")translate([20, 3.5, 5.9])cube([4.5, 8, 2.0]); // PWR1: AREA RESERVATION not complete components
color("Orange")translate([15, 23, 5.9])cube([5, 9, 1.8]); // PWR2: AREA RESERVATION not complete components
color("Orange")translate([33, 13, 5.9])cube([4, 6, 1.5]); // XTAL: AREA RESERVATION RF matching incomplete
color("Orange")translate([26, 11.8, 5.9])cube([8, 1, 1.0]); // FFC: UNSOURCED connector and bend path
color("Orange")translate([5, 5.5, 1.1])cube([31, 24, 3.8]); // BAT: UNSOURCED; capacity high-rate and NTC unverified
color("Orange")translate([2.9, 8, 1.1])cube([1.8, 8, 2.5]); // HAPTIC_L: UNSOURCED thin actuator; not old 10mm motor
color("Orange")translate([36.3, 8, 1.1])cube([1.8, 8, 2.5]); // HAPTIC_R: UNSOURCED thin actuator; not old 10mm motor
}
