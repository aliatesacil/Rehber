// Prospective CUSTOM tail camera; exact SKU, contact Z and copper stack unqualified.
use <../v20-helical-drive/rehber_helical_drive.scad>
part="assembly";angle=0;
function tag24(a)=a==0?"0p0":a==11.25?"11p25":a==22.5?"22p5":a==33.75?"33p75":"45p0";
module dynamic24(a=angle){assert(a==0||a==11.25||a==22.5||a==33.75||a==45);import(str("stl/dynamic_",tag24(a),".stl"));}
module moving_lead24(a=angle){pose20(a)import("stl/moving_lead.stl");}
module fixed_lead24(){import("stl/fixed_lead.stl");}
module head24(a=angle){pose20(a)import("stl/head_nominal.stl");}
module connector24(){import("stl/connector_reserve.stl");}
module floor_relief24(){translate([23.05,26.2,3.5])cube([14.9,5.9,.55]);}
module carrier24(){difference(){import("../v23-dynamic-flex/stl/carrier-ported.stl");floor_relief24();}}
if(part=="carrier")carrier24();
if(part=="assembly"){color([.2,.5,.8,.3])pose20(angle)carrier24();color([.2,.2,.2,.3])head24(angle);color([.1,.8,.5]){dynamic24(angle);moving_lead24(angle);fixed_lead24();}color([.9,.7,.1,.35])connector24();}
