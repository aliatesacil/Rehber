// CATALOG ENVELOPES, NOT DETAILED SOLID MODELS
include <battery_flex.scad>
module electronic_envelopes(){
color([.9,.55,.1])battery_flex_path();
color([0.7, 0.72, 0.74])translate([3.2, 2, 1.2])cube([19, 28, 7.1]); // BAT
color([0.12, 0.12, 0.12])translate([23.5, 26.5, 3.3])cube([21, 12.5, 6.15]); // CAM
color([0.55, 0.57, 0.6])translate([24.9, 2.1, 3.2])cube([17.9, 16.0, 2.75]); // LTE maximum body + assumed solder
color([0.3, 0.3, 0.3])translate([4, 31.2, 3.2])cube([15.2, 8.2, 4.05]); // SPK
color([0.2, 0.4, 0.6])translate([26, 9.5, 1.5])cube([7, 7, 1.1]); // MCU
color([0.2, 0.4, 0.6])translate([25.25, 21.6, 3.2])cube([3.1, 3.6, 1.6]); // SUP
color([0.1, 0.7, 0.65])translate([36.0, 22.05, 3.2])cube([5.7, 3.4, 1.5]); // BATCONN
color([0.2, 0.4, 0.6])translate([31.625, 25.625, 1.6])cube([4.15, 4.15, 1.0]); // IOX
color([0.2, 0.4, 0.6])translate([33.875, 24.325, 1.6])cube([1.05, 0.55, 1.0]); // IOX_C101
color([0.2, 0.4, 0.6])translate([36.525, 25.675, 1.6])cube([0.55, 1.05, 1.0]); // IOX_C102
color([0.2, 0.4, 0.6])translate([32.125, 30.975, 2.0])cube([0.55, 1.05, 0.6]); // I2C_R15
color([0.2, 0.4, 0.6])translate([33.925, 30.975, 2.0])cube([0.55, 1.05, 0.6]); // I2C_R16
color([0.2, 0.4, 0.6])translate([36.725, 31.675, 2.0])cube([0.55, 1.05, 0.6]); // IOX_R111
color([0.2, 0.4, 0.6])translate([34.325, 14.325, 1.6])cube([1.05, 0.55, 1.0]); // MCU_C211
color([0.2, 0.4, 0.6])translate([34.675, 17.225, 2.0])cube([1.05, 0.55, 0.6]); // MCU_R203
color([0.2, 0.4, 0.6])translate([38, 26.5, 1.5])cube([4.5, 4.5, 1.1]); // GNSS
color([0.2, 0.4, 0.6])translate([25, 26, 1.5])cube([5, 6, 1.1]); // ESIM
color([0.2, 0.4, 0.6])translate([40.0, 20.95, 1.4])cube([1.6, 2.1, 1.2]); // BUCK
color([0.2, 0.4, 0.6])translate([36.4, 20.85, 1.2])cube([2.2, 1.8, 1.4]); // L3
color([0.2, 0.4, 0.6])translate([5.75, 33.3, 1.3])cube([2.5, 3.0, 1.3]); // CHG_Q1
color([0.2, 0.4, 0.6])translate([9.475, 36.725, 2.0])cube([1.05, 0.55, 0.6]); // CHG_R5
color([0.2, 0.4, 0.6])translate([4.475, 32.025, 2.0])cube([1.05, 0.55, 0.6]); // CHG_R6
color([0.2, 0.4, 0.6])translate([9.525, 34.275, 2.0])cube([0.55, 1.05, 0.6]); // CHG_R7
color([0.2, 0.4, 0.6])translate([7.475, 32.025, 2.0])cube([1.05, 0.55, 0.6]); // CHG_R206
color([0.2, 0.4, 0.6])translate([20.45, 33.5, 1.6])cube([3.1, 2.6, 1.0]); // CHARGER
color([0.2, 0.4, 0.6])translate([12.125, 33.025, 1.2])cube([3.35, 3.65, 1.4]); // L1
color([0.2, 0.4, 0.6])translate([20.4, 32.2, 3.2])cube([1.0, 1.4, 1.0]); // BOOTCAP
color([0.2, 0.4, 0.6])translate([19.425, 34.675, 1.85])cube([0.55, 1.05, 0.75]); // PMIDCAP
color([0.2, 0.4, 0.6])translate([24.225, 32.675, 2.0])cube([1.05, 0.55, 0.6]); // NTC_R2
color([0.2, 0.4, 0.6])translate([26.175, 32.675, 2.0])cube([1.05, 0.55, 0.6]); // NTC_R3
color([0.2, 0.4, 0.6])translate([31.275, 21.575, 3.2])cube([0.55, 1.05, 0.6]); // ADC_R19
color([0.2, 0.4, 0.6])translate([30.675, 23.475, 3.2])cube([1.05, 0.55, 0.6]); // ADC_R20
color([0.2, 0.4, 0.6])translate([29.975, 24.625, 3.2])cube([1.05, 0.55, 1.0]); // ADC_C23
color([0.2, 0.4, 0.6])translate([27.425, 21.5, 1.6])cube([1.35, 1.6, 1.0]); // LOAD_U3
color([0.2, 0.4, 0.6])translate([25.475, 22.225, 1.6])cube([1.05, 0.55, 1.0]); // LOAD_C13
color([0.2, 0.4, 0.6])translate([30.275, 22.825, 1.6])cube([1.05, 0.55, 1.0]); // LOAD_C14
color([0.2, 0.4, 0.6])translate([30.475, 21.025, 2.0])cube([1.05, 0.55, 0.6]); // LOAD_R11
color([0.2, 0.4, 0.6])translate([28.225, 24.025, 2.0])cube([0.55, 1.05, 0.6]); // LOAD_R12
color([0.2, 0.4, 0.6])translate([25.675, 20.025, 2.0])cube([1.05, 0.55, 0.6]); // LOAD_R13
color([0.2, 0.4, 0.6])translate([23.775, 9.325, 1.6])cube([1.05, 0.55, 1.0]); // LTE_C601
color([0.2, 0.4, 0.6])translate([23.775, 10.325, 1.6])cube([1.05, 0.55, 1.0]); // LTE_C602
color([0.2, 0.4, 0.6])translate([23.775, 11.325, 1.6])cube([1.05, 0.55, 1.0]); // LTE_C603
color([0.2, 0.4, 0.6])translate([25.8, 17.3, 1.2])cube([1.8, 1.0, 1.4]); // LTE_C15
color([0.2, 0.4, 0.6])translate([23.9, 18.1, 1.2])cube([1.0, 1.8, 1.4]); // LTE_C16
color([0.2, 0.4, 0.6])translate([27.8, 19.3, 1.2])cube([1.8, 1.0, 1.4]); // LTE_C17
color([0.2, 0.4, 0.6])translate([23.725, 13.075, 1.6])cube([0.55, 1.05, 1.0]); // LTE_C18
color([0.2, 0.4, 0.6])translate([42.35, 21.5, 3.2])cube([1.8, 1.0, 1.4]); // CONVERTER_C9
color([0.2, 0.4, 0.6])translate([42.35, 23.1, 3.2])cube([1.8, 1.0, 1.4]); // CONVERTER_C10
color([0.2, 0.4, 0.6])translate([42.35, 24.7, 3.2])cube([1.8, 1.0, 1.4]); // CONVERTER_C11
color([0.2, 0.4, 0.6])translate([33.975, 19.175, 2.0])cube([1.05, 0.55, 0.6]); // CONVERTER_R10
color([0.2, 0.4, 0.6])translate([27.325, 7.475, 1.6])cube([0.55, 1.05, 1.0]); // MCU_C203
color([0.2, 0.4, 0.6])translate([36.813, 15.8575, 1.775])cube([1.374, 2.285, 0.825]); // CONVERTER_U2
color([0.2, 0.4, 0.6])translate([39.35, 12.35, 1.2])cube([4.3, 4.3, 1.4]); // CONVERTER_L2
color([0.2, 0.4, 0.6])translate([36.7, 18.7, 1.2])cube([1.8, 1.0, 1.4]); // CONVERTER_C8
color([0.2, 0.4, 0.6])translate([36.925, 14.625, 1.6])cube([1.05, 0.55, 1.0]); // CONVERTER_C12
color([0.8, 0.48, 0.12])translate([34, 4, 1.3])cube([9, 8, 1.3]); // RF
color([0.8, 0.48, 0.12])translate([32, 33, 1.5])cube([11, 5, 1.1]); // AUDIO
color([0.2, 0.4, 0.6])translate([-20, 17, 1.1])cube([9.8, 7.1, 2.4]); // HAPTIC_L
color([0.2, 0.4, 0.6])translate([57.2, 17, 1.1])cube([9.8, 7.1, 2.4]); // HAPTIC_R
}

module modem_envelope(){translate([24.9, 2.1, 3.2])cube([17.9, 16.0, 2.75]);}
module modem_max_body(){translate([24.9, 2.1, 3.35])cube([17.9, 16.0, 2.6]);}
