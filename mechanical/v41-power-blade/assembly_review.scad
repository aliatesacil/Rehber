// Prototype only. Main source PCB remains uncut/unmigrated; old camera collisions persist.
use <power_blade.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v36-clearance-moving/clearance_moving.scad>
use <../v38-guard-fit-mount/guard_fit_mount.scad>
use <../v38-guard-fit-mount/guard_seam.scad>
angle=0;$fn=48;
color([.6,.65,.7,.15])fixed25();color([.25,.6,.3,.5])battery25();color([.8,.6,.2,.4])servo();
color([.8,.3,.1])blade41();color([.3,.5,.7,.4])mod40();color([.6,.3,.7,.4])flexbody40();
color([.6,.6,.7,.35])mechanism41();color([.9,.1,.1,.2])main35();
color([.2,.65,.3,.4])pose(angle)moving38();color([.3,.6,.8,.4])pose(angle)carrier38();color([.9,.5,.1,.4])pose(angle)camera38();color([.5,.6,.8,.15])guard38(angle);color([.2,.7,.7])coil38();
