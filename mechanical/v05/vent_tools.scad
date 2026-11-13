// Assembly aids for PE30509 candidate. Use the specified compliant material for tip.
// A printed rigid tip must NEVER be pressed onto the membrane.
// Coupon is a surface/adhesion sample, not a certified pressure or IP test fixture.
$fn=96;
part="coupon";
module vent_coupon(){
 difference(){cube([30,30,5]);translate([15,15,-.1])cylinder(d=3,h=5.2);}
 translate([15,15,5])difference(){cylinder(d=12.1,h=.6);translate([0,0,-.1])cylinder(d=10.9,h=.8);}
}
module compression_tip(){
 // Annular Shore A 70 elastomer tool. 5.8 mm relief avoids 5 mm active area.
 // Press force and dwell must be qualified for this 9.4 mm part, not copied from a smaller vent.
 difference(){cylinder(d=8.8,h=6);translate([0,0,-.1])cylinder(d=5.8,h=6.2);}
}
module alignment_plug(){
 // Center the part before adhesive contact using an optical jig; this plug is only a gauge.
 cylinder(d=10.7,h=3);
 translate([0,0,3])cylinder(d=15,h=2);
}
if(part=="coupon")vent_coupon();
if(part=="compression_tip")compression_tip();
if(part=="alignment_plug")alignment_plug();
