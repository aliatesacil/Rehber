// v66: cheap single unit (hardware/v10/research/v66-ucuz-yapim) on the v64 mechanics.
// Only the user motor changes in CAD so far: v62 picked a generic 3 V coin ERM for the prototype, but the
// v64 CAD still reserves the 307-105 envelope (7.1 x 9.8 x 2.4 mm). Coin candidates sold in Turkey / LCSC:
//   coin10: 10 x 3.0 mm (Robotistan 10x3, Direnc.net FIT0774 10 x 2.7) + 0.1 mm adhesive
//   coin8 :  8 x 2.7 mm (LCSC KOTL C0827 class)                    + 0.1 mm adhesive
//   coin7 :  7 x 2.0 mm (LCSC LEADER LCM0720A3134F, C2895081)    + 0.1 mm adhesive
// All are centred on the v64 ERM envelope centre. Result: only coin7 fits (p44/p45 empty); see README.md. Camera module and speaker are NOT modelled yet
// (no verified drawing of the off-the-shelf OV3660 module / generic IP67 speaker).
// Run from this folder: openscad -o checks/p40.stl -D probe=40 cheap66.scad
include <../v64-esp32-host/drive64.scad>
ERM64_C=[ERM[0]+ERM_S[0]/2,ERM[1]+ERM_S[1]/2];
module coin66(d,h){translate([ERM64_C[0],ERM64_C[1],PCB_TOP])cylinder(d=d,h=h+.1,$fn=64);}
module erm_neighbours66(){union(){host64_F();module61(-45);module61(45);bodies61();case61();card58();card_parts58();hall61();keypad_sheet58();}}
if(probe==40)intersection(){coin66(10,3.0);erm_neighbours66();}
if(probe==41)intersection(){coin66(8,2.7);erm_neighbours66();}
if(probe==42)intersection(){coin66(10,3.0);drum_sweep61();}
if(probe==43)intersection(){coin66(8,2.7);drum_sweep61();}
if(probe==44)intersection(){coin66(7,2.0);erm_neighbours66();}
if(probe==45)intersection(){coin66(7,2.0);drum_sweep61();}
