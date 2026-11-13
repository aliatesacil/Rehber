// DYNAMIC SECTION ONLY. Leads, exact camera and strain relief are absent.
// Current camera/carrier intersections are reported, not removed for fit.
use <../v22-input-feedback/rehber_input_feedback.scad>
part="assembly";angle=0;
function tag23(a)=a==0?"0p0":a==11.25?"11p25":a==22.5?"22p5":a==33.75?"33p75":"45p0";
module flex23(a=angle){assert(a==0||a==11.25||a==22.5||a==33.75||a==45,"Only five generated poses");import(str("stl/flex_",tag23(a),".stl"));}
if(part=="flex")flex23(angle);
if(part=="assembly"){assembly22();color([.1,.7,.6])flex23(angle);}
