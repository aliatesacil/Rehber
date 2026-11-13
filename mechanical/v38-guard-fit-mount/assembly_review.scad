// Main-body REVIEW scene only. Red is the unresolved native main-PCB slab.
// Height proxies, actuator attachment, membrane folding and physical safety are unqualified.
use <../v36-clearance-moving/clearance_moving.scad>
use <guard_fit_mount.scad>
use <guard_seam.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v25-health-under-battery/health_aux.scad>
$fn=48;angle=22.5;show_fixed=true;show_guard=true;show_main=true;
if(show_fixed)color([.55,.60,.65,.12])fixed25();
color([.30,.65,.35,.35])battery25();
color([.45,.45,.48,.30])servo();
color([.65,.40,.20,.40])aux25();
if(show_main)color([.85,.12,.12,.35])main35();
color([.25,.55,.80,.65])pose(angle)polymer38();
color([.75,.75,.78])pose(angle)steel38();
color([.65,.65,.25])pose(angle)spacers38();
color([.25,.65,.35,.45])pose(angle)moving38();
color([.90,.55,.20,.65])pose(angle)camera38();
color([.55,.75,.90,.15])pose(angle)glass();
color([.65,.65,.68])pose(angle)cam();
color([.85,.55,.25,.45])input21(output_x21(angle));
color([.15,.65,.65,.55])output21(angle);
color([.65,.65,.65])pin();
color([.10,.65,.70])coil38();
if(show_guard)color([.85,.35,.55,.25])guard38(angle);
