// REVIEW ONLY: native host slab remains UNCUT; full host component heights/routing incomplete.
use <vertical_esim.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v36-clearance-moving/clearance_moving.scad>
use <../v38-guard-fit-mount/guard_fit_mount.scad>
use <../v38-guard-fit-mount/guard_seam.scad>
angle=0;hostF=2.4;$fn=48;
color([.45,.5,.6,.15])fixed25();
color([.3,.7,.4,.45])battery25();
color([.85,.6,.2,.45])servo();
color([.25,.65,.35])card40();
color([.95,.6,.1,.75])parts40();
color([.65,.3,.7,.65])flexbody40(hostF);
color([.5,.5,.55])holder40();
color([.7,.35,.45])caps40();
color([.85,.1,.1,.3])main35(); // Known main/camera collisions intentionally visible.
color([.2,.5,.75,.4])pose(angle)carrier38();
color([.2,.65,.35,.35])pose(angle)moving38();
color([.95,.5,.2,.4])pose(angle)camera38();
color([.6,.7,.8,.15])guard38(angle);
