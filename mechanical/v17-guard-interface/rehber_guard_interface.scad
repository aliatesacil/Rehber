// Four-side membrane/interface feasibility STUDY; unqualified, not safe product.
use <../v16-servo-spec/rehber_servo_spec.scad>
part="assembly";angle=0;$fn=48;
A=[[22.85, 22.0, 9.3], [46.0, 22.0, 9.3], [46.0, 22.7, 9.325], [46.0, 22.7, 9.325], [46.0, 40.0, 9.75], [22.85, 40.0, 9.75], [22.85, 22.7, 9.325], [22.85, 22.7, 9.325]];B=[[22.95, 25.05, 9.8], [45.25, 25.05, 9.8], [45.25, 25.8, 9.8], [45.25, 25.8, 3.6], [45.25, 39.45, 3.6], [22.95, 39.45, 3.6], [22.95, 25.8, 3.6], [22.95, 25.8, 9.8]];off=[[-0.1, -0.1, 0.0], [0.1, -0.1, 0.0], [0.1, 0.1, 0.0], [-0.1, 0.1, 0.0]];
function rot(v,a)=[v[0],25.1+(v[1]-25.1)*cos(a)-(v[2]-6.35)*sin(a),6.35+(v[1]-25.1)*sin(a)+(v[2]-6.35)*cos(a)];
function plus(a,b)=[for(i=[0:2])a[i]+b[i]];
function points(a)=concat([for(i=[0:3])plus(A[i],off[i])],[for(i=[0:3])rot(plus(B[i],off[i]),a)],A,[for(v=B)rot(v,a)]);
faces=[[0, 1, 5], [0, 5, 4], [9, 8, 12], [9, 12, 13], [0, 8, 9], [0, 9, 1], [5, 13, 12], [5, 12, 4], [1, 2, 6], [1, 6, 5], [10, 9, 13], [10, 13, 14], [1, 9, 10], [1, 10, 2], [6, 14, 13], [6, 13, 5], [2, 3, 7], [2, 7, 6], [11, 10, 14], [11, 14, 15], [2, 10, 11], [2, 11, 3], [7, 15, 14], [7, 14, 6], [3, 0, 4], [3, 4, 7], [8, 11, 15], [8, 15, 12], [3, 11, 8], [3, 8, 0], [4, 12, 15], [4, 15, 7]];

function sub(a,b)=[for(i=[0:2])a[i]-b[i]];
function normal(a,b,c)=let(n=cross(sub(b,a),sub(c,a)))n/norm(n);
// Rounded-edge triangle sheet allocation. Sphere facets approximate0.1mm skin.
// Shared rounded edge has positive overlap so panes do not merely touch at a line.
module film_triangle(a,b,c){hull(){for(v=[a,b,c])translate(v)sphere(r=.05,$fn=16);}}
module pane(i){j=(i+1)%len(A);a=A[i];b=A[j];c=rot(B[j],angle);d=rot(B[i],angle);film_triangle(a,b,c);film_triangle(a,c,d);}
module guard(){union(){for(i=[0:len(A)-1])pane(i);}}
if(part=="guard")guard();
if(part=="guard_fixed")intersection(){guard();fixed();}
if(part=="guard_moving")intersection(){guard();pose(angle)moving();}
if(part=="guard_servo")intersection(){guard();servo_reservation();}
if(part=="guard_BAT")intersection(){guard();battery();}
if(part=="guard_pin")intersection(){guard();pin();}
if(part=="guard_keepers")intersection(){guard();union(){keeper_left();keeper_right();}}
if(part=="guard_sector")intersection(){guard();sector_reservation();}
if(part=="front_moving")intersection(){pane(0);pose(angle)moving();}
if(part=="rear_moving")intersection(){pane(4);pose(angle)moving();}
if(part=="front_fixed")intersection(){pane(0);fixed();}
if(part=="rear_fixed")intersection(){pane(4);fixed();}
if(part=="assembly"){color([.4,.5,.6,.2])fixed();color([.2,.5,.8])pose(angle)moving();color([1,.4,.2,.5])guard();}
