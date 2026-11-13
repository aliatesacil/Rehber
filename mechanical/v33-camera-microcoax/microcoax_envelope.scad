// Dynamic section ONLY. Tails, terminations and strain relief are absent.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
angle=0;probe=0;
function tag33(a)=a==0?"0p0":a==11.25?"11p25":a==22.5?"22p5":a==33.75?"33p75":"45p0";
module coil33(a=angle){assert(a==0||a==11.25||a==22.5||a==33.75||a==45);import(str("stl/coil_",tag33(a),".stl"));}
if(probe==0){color([.1,.6,.7])coil33();color([.5,.5,.5,.2])fixed25();color([.8,.3,.2,.25])pose(angle)camera();}
if(probe==1)intersection(){coil33();pose(angle)camera();}
if(probe==2)intersection(){coil33();fixed25();}
