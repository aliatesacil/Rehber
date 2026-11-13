// Candidate with annular carrier access. Camera remains the old FULL reservation.
// Dynamic section only; leads/sockets/strain relief and real module not fitted.
use <rehber_dynamic_flex.scad>
use <carrier-port.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
angle=0;drive_x=undef;
color([.5,.5,.6,.15])fixed21();
color([.2,.5,.8,.4])pose20(angle)ported23();
color([.8,.2,.3,.18])pose20(angle)camera();
color([.3,.8,.9,.15])pose20(angle)glass();
color([.65,.65,.7])pose20(angle)cam();
x=is_undef(drive_x)?output_x21(angle):drive_x;
color([.8,.5,.2])input21(x);color([.1,.7,.7])output21(angle);
color([.7,.7,.7,.3])servo();color([.4,.7,.4,.3])battery();pin();
color([.9,.4,.7,.2])guard(angle);
color([.8,.5,.2])holder22(x);color([.15,.8,.6])electronics22();
color([.1,.8,.6])flex23(angle);
