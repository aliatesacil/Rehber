#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Generate an auditable candidate layout using catalog parts, never fabrication files."""
from pathlib import Path
import json
from battery_flex_geometry import geometry
root=Path(__file__).resolve().parents[2]; out=root/'mechanical/v10'
for sub in ['stl','preview','reports']: (out/sub).mkdir(parents=True,exist_ok=True)
parts=json.loads((root/'hardware/v10/research/selected-candidates.json').read_text())['parts']; by={p['ref']:p for p in parts}
flex,flex_scad=geometry()
(out/'battery_flex.scad').write_text(flex_scad)
(root/'hardware/v10/research/battery-flex-path.json').write_text(json.dumps(flex,indent=2)+'\n')
items=[]
def item(ref,name,xyz,size,status,source=''):
 items.append(dict(ref=ref,name=name,origin=xyz,size=size,status=status,source=source))
item('BAT',by['BAT']['part'],[3.2,2,1.2],[19,28,7.1],'catalog cell + UNQUALIFIED pack/tolerance allowance',by['BAT']['source'])
item('CAM',by['CAM']['part'],[23.5,26.5,3.3],[21,12.5,6.15],'catalog module + assumed height allowance; flex connector path unresolved',by['CAM']['source'])
item('LTE','EG800Q-EU rotated 90 deg',[25,2.2,3.2],[17.7,15.8,2.4],'published package, solder allowance unresolved',by['LTE']['source'])
item('SPK',by['SPK']['part'],[4,31.2,3.2],[15.2,8.2,4.05],'max body plus uncompressed contact projection allowance; spring compression/retention unqualified',by['SPK']['source'])
item('MCU','ESP32-S3FH4R2',[26,9.5,1.5],[7,7,1.1],'published XY; package+solder height allocation','https://documentation.espressif.com/esp32_s3_datasheet_en.pdf')
item('SUP','TPS3808G33DBVR',[25.25,21.6,3.2],[3.1,3.6,1.6],'TI DBV max body/lead span + mold allowance; 1.45mm height +0.15mm solder allocation','https://www.ti.com/lit/ds/symlink/tps3808.pdf')
item('BATCONN','BM25 battery connector CANDIDATE',[36.0,22.05,3.2],[5.7,3.4,1.5],'CANDIDATE envelope only; electrical J2 remains DF65; raised FPC path is nominal only; pack exit and retention NOT qualified','https://www.hirose.com/product/series/catalogdownload?category=BM25')
item('IOX','TCA9539RTWR',[31.625,25.625,1.6],[4.15,4.15,1.0],'maximum package body0.8mm +0.2mm assumed solder; EP and assembly unqualified','https://www.ti.com/lit/ds/symlink/tca9539.pdf')
item('IOX_C101','C101 100nF provisional envelope',[33.875,24.325,1.6],[1.05,.55,1.0],'PROVISIONAL generic0402 maximum-height allocation; exact capacitor SKU and effective capacitance unresolved')
item('IOX_C102','C102 1uF provisional envelope',[36.525,25.675,1.6],[.55,1.05,1.0],'PROVISIONAL generic0402 maximum-height allocation; exact capacitor SKU and effective capacitance unresolved')
item('I2C_R15','R15 ERJ2RKF4701X',[32.125,30.975,2.0],[.55,1.05,.6],'maximum ERJ2R body +0.2mm assumed solder; generic land unqualified','https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf')
item('I2C_R16','R16 ERJ2RKF4701X',[33.925,30.975,2.0],[.55,1.05,.6],'maximum ERJ2R body +0.2mm assumed solder; generic land unqualified','https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf')
item('IOX_R111','R111 ERJ2RKF1003X',[36.725,31.675,2.0],[.55,1.05,.6],'maximum ERJ2R body +0.2mm assumed solder; generic land unqualified','https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf')
item('MCU_C211','C211 1uF provisional envelope',[34.325,14.325,1.6],[1.05,.55,1.0],'PROVISIONAL generic0402 envelope; exact SKU,height and reset RC timing unresolved')
item('MCU_R203','R203 ERJ2RKF1002X',[34.675,17.225,2.0],[1.05,.55,.6],'maximum ERJ2R body +0.2mm assumed solder; generic land unqualified','https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf')
item('GNSS','MIA-M10Q',[38,26.5,1.5],[4.5,4.5,1.1],'published XY; package+solder height allocation','https://www.u-blox.com/en/product/mia-m10-series')
item('ESIM','ST4SIM-200M MFF2',[25,26,1.5],[5,6,1.1],'published XY; provisioned SKU and package tolerance pending','https://www.st.com/en/secure-mcus/st4sim-200m.html')
item('BUCK','TPS62840DLCR',[40.0,20.95,1.4],[1.6,2.1,1.2],'maximum package envelope +0.2mm solder allocation; assembly not qualified','https://www.ti.com/lit/ds/symlink/tps62840.pdf')
item('L3','DFE201612E-2R2M=P2',[36.4,20.85,1.2],[2.2,1.8,1.4],'maximum body +0.2mm solder allocation; bottom clearance critical','https://pim.murata.com/asset/pim4/inductor/J(E)TE243A-0006_PDF_INDUCTOR?lastModifiedDatetime=20250708072023')
# Prior39mm2 CHG reservation replaced by placed control parts; input has no allocation yet.
item('CHG_Q1','Q1 Nexperia 2N7002 candidate',[5.75,33.3,1.3],[2.5,3.0,1.3],'maximum lead/body span and1.1mm height +0.2mm assumed solder; gate-drive and assembly unqualified','https://assets.nexperia.com/documents/data-sheet/2N7002.pdf')
item('CHG_R5','R5 charge-arm DNP allocation',[9.475,36.725,2.0],[1.05,.55,.6],'DNP only; hypothetical0402 body allocation, no populated part approved')
item('CHG_R6','R6 ERJ2RKF1000X',[4.475,32.025,2.0],[1.05,.55,.6],'maximum ERJ2R body +0.2mm assumed solder; generic land unqualified','https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf')
item('CHG_R7','R7 ERJ2RKF1003X',[9.525,34.275,2.0],[.55,1.05,.6],'maximum ERJ2R body +0.2mm assumed solder; generic land unqualified','https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf')
item('CHG_R206','R206 ERJ2RKF1003X',[7.475,32.025,2.0],[1.05,.55,.6],'maximum ERJ2R body +0.2mm assumed solder; generic land unqualified','https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf')
item('CHARGER','BQ25628RYKR rotated90',[20.45,33.5,1.6],[3.1,2.6,1.0],'TI max body;0.8mm package +0.2mm solder allocation','https://www.ti.com/lit/ds/symlink/bq25628.pdf')
item('L1','XGL3512-102MEC',[12.125,33.025,1.2],[3.35,3.65,1.4],'maximum body +0.2mm solder allocation; zero spare bottom tolerance','https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xgl/xgl3512/')
item('BOOTCAP','C1 bootstrap0402 allocation',[20.4,32.2,3.2],[1.0,1.4,1.0],'height/XY reservation only; exact capacitor SKU unqualified')
item('PMIDCAP','C25 TDK C1005X7R1H104K050BB',[19.425,34.675,1.85],[.55,1.05,.75],'published maximum body +0.2mm solder allocation; actual assembly/DC-bias unqualified','https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X7R1H104K050BB')
item('NTC_R2','R2 ERJ2RKF5231X',[24.225,32.675,2.0],[1.05,.55,.6],'published ERJ2R maximum body0.4mm +0.2mm solder allocation; generic land/assembly unqualified','https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf')
item('NTC_R3','R3 ERJ2RKF3012X',[26.175,32.675,2.0],[1.05,.55,.6],'published ERJ2R maximum body0.4mm +0.2mm solder allocation; generic land/assembly unqualified','https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf')
item('ADC_R19','R19 47k1% provisional0402',[31.275,21.575,3.2],[.55,1.05,.6],'PROVISIONAL body and solder allocation; exact SKU and divider calibration unresolved')
item('ADC_R20','R20 47k1% provisional0402',[30.675,23.475,3.2],[1.05,.55,.6],'PROVISIONAL body and solder allocation; exact SKU and divider calibration unresolved')
item('ADC_C23','C23 100nF10V provisional0402',[29.975,24.625,3.2],[1.05,.55,1.0],'PROVISIONAL body and solder allocation; exact SKU and RC/ADC behavior unresolved')
item('LOAD_U3','TPS22992RXPR',[27.425,21.5,1.6],[1.35,1.6,1.0],'TI RXP max body1.35x1.6x0.8mm +0.2mm assumed solder; assembly unqualified','https://www.ti.com/lit/ds/symlink/tps22992.pdf')
item('LOAD_C13','C13 1uF provisional0402',[25.475,22.225,1.6],[1.05,.55,1.0],'PROVISIONAL exact SKU, effective capacitance and height unqualified')
item('LOAD_C14','C14 4.7nF50V C0G provisional0402',[30.275,22.825,1.6],[1.05,.55,1.0],'PROVISIONAL exact SKU, CT ramp and height unqualified')
item('LOAD_R11','R11 100R provisional0402',[30.475,21.025,2.0],[1.05,.55,.6],'ERJ2R family max body +0.2mm solder; QOD pulse and actual SKU unqualified')
item('LOAD_R12','R12 100k provisional0402',[28.225,24.025,2.0],[.55,1.05,.6],'ERJ2R family max body +0.2mm solder; actual SKU/assembly unqualified')
item('LOAD_R13','R13 10k provisional0402',[25.675,20.025,2.0],[1.05,.55,.6],'ERJ2R family max body +0.2mm solder; actual SKU/assembly unqualified')
# Conservative storage body allocations; nominal Murata family data is not DC-bias qualification.
item('LTE_C601','C601 100nF provisional0402',[23.775,9.325,1.6],[1.05,.55,1.0],'PROVISIONAL exact SKU, effective capacitance and assembly height unqualified')
item('LTE_C602','C602 33pF C0G provisional0402',[23.775,10.325,1.6],[1.05,.55,1.0],'PROVISIONAL exact SKU, RF behavior and assembly height unqualified')
item('LTE_C603','C603 10pF C0G provisional0402',[23.775,11.325,1.6],[1.05,.55,1.0],'PROVISIONAL exact SKU, RF behavior and assembly height unqualified')
item('LTE_C15','C15 47uF provisional0603',[25.8,17.3,1.2],[1.8,1.0,1.4],'PROVISIONAL body/height including solder; exact SKU, biased capacitance and transient droop unqualified')
item('LTE_C16','C16 47uF provisional0603',[23.9,18.1,1.2],[1.0,1.8,1.4],'PROVISIONAL body/height including solder; exact SKU, biased capacitance and transient droop unqualified')
item('LTE_C17','C17 47uF provisional0603',[27.8,19.3,1.2],[1.8,1.0,1.4],'PROVISIONAL body/height including solder; exact SKU, biased capacitance and transient droop unqualified')
item('LTE_C18','C18 100nF provisional0402',[23.725,13.075,1.6],[.55,1.05,1.0],'PROVISIONAL exact SKU and assembly height unqualified')
item('CONVERTER_C9','C9 22uF provisional0603',[42.35,21.5,3.2],[1.8,1.0,1.4],'PROVISIONAL body/height allocation; exact capacitor SKU/effective capacitance unqualified')
item('CONVERTER_C10','C10 22uF provisional0603',[42.35,23.1,3.2],[1.8,1.0,1.4],'PROVISIONAL body/height allocation; exact capacitor SKU/effective capacitance unqualified')
item('CONVERTER_C11','C11 22uF provisional0603',[42.35,24.7,3.2],[1.8,1.0,1.4],'PROVISIONAL body/height allocation; exact capacitor SKU/effective capacitance unqualified')
item('CONVERTER_R10','R10 100k ERJ2R family candidate',[33.975,19.175,2.0],[1.05,.55,.6],'ERJ2R maximum envelope +0.2mm assumed solder; exact BOM ordering code and assembly unresolved','https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf')
item('MCU_C203','C203 100nF provisional0402 envelope',[27.325,7.475,1.6],[.55,1.05,1.0],'PROVISIONAL body/height allocation; exact SKU and solder unresolved')
item('CONVERTER_U2','TPS63811YFFR',[36.813,15.8575,1.775],[1.374,2.285,.825],'TI maximum package0.625mm +0.2mm assumed solder allocation; assembly unqualified','https://www.ti.com/lit/ds/symlink/tps63810.pdf')
item('CONVERTER_L2','XFL4012-471MEC',[39.35,12.35,1.2],[4.3,4.3,1.4],'maximum body1.2mm +0.2mm assumed solder uses full lower clearance; current/thermal unqualified','https://www.coilcraft.com/getmedia/2d7c4d90-1677-4c05-9569-33b6dc7153e7/xfl4012.pdf')
item('CONVERTER_C8','C8 10uF provisional0603 envelope',[36.7,18.7,1.2],[1.8,1.0,1.4],'PROVISIONAL body/height allocation; exact SKU, effective capacitance and solder unresolved')
item('CONVERTER_C12','C12 100nF provisional0402 envelope',[36.925,14.625,1.6],[1.05,.55,1.0],'PROVISIONAL body/height allocation; exact SKU and solder unresolved')
item('RF','RF matching area; crystal now outside reservation',[34,4,1.3],[9,8,1.3],'AREA reservation; antennas and matching unresolved')
item('AUDIO','Audio amplifier and passives',[32,33,1.5],[11,5,1.1],'AREA reservation; exact components pending')
item('HAPTIC_L',by['HAPTIC']['part'],[-20,17,1.1],[9.8,7.1,2.4],'max motor + tab and adhesive allowance; within strap root',by['HAPTIC']['source'])
item('HAPTIC_R',by['HAPTIC']['part'],[57.2,17,1.1],[9.8,7.1,2.4],'max motor + tab and adhesive allowance; within strap root',by['HAPTIC']['source'])
outline=[[23,2],[43,2],[45,4],[45,37],[43,39],[4,39],[2,37],[2,31],[23,31]]
data=dict(revision='v10 catalog-based layout work in progress',body_mm=[47,41,10.7],mass_limit_including_strap_g=60,
 board=dict(outline_xy=outline,z=2.6,thickness=.6,layers_target=6,cutout_reason='Battery alongside low-mounted L-shaped PCB; camera no longer stacked over battery'),
 strap=dict(width=24,halves=[55,145],thickness=1.5,root_thickness=3.6,root_thick_length=26,one_closure=True),
 battery_capacity_catalog_mAh=270,items=items,battery_flex_study={k:v for k,v in flex.items() if k!="polygon_xz_mm"},
 warnings=['Complete pack maximum dimensions, NTC, PCM, swelling and cell charge limits not confirmed',
 'BATCONN is a BM25 candidate reservation only; main electrical J2 is still DF65; straight battery FPC conflicts with SUP/U202; raised R3mm path added but pack exit, carrier, mating lands and assembly unresolved',
 'Camera FFC pinout, connector placement, optical center and bending path not verified',
 'Antenna routing within strap, coax and wrist RF performance not designed',
 'Motor pocket and cable strain relief only proposed; manufacturability and skin comfort pending',
 'Shared electrical PCB has partial MCU routes; most footprints are outside the outline and complete fit is not proven',
 'MCU moved to match electrical PCB; PWR reservation replaced by U3 and five local passives; U2/L2/C8/C12 placed separately at upper right; output bulk placed in right top strip with BATCONN0.65mm left shift; load-switch output/control and C15-C18 local storage now routed; C601-C603 bypass connected; 24modem GND pads connected and2mm main VBAT corridor present; narrow fanouts/current/RF/input protection and full placement unresolved; ADC_LTE divider/filter placed, other ADC channels remain staged',
 'Charger L1 uses entire1.4mm lower allowance;CHG reservation replaced by Q1/R5/R6/R7/R206 envelopes; input protection/contact allocation absent; C25 and NTC envelopes included; other capacitor heights and loop qualification remain open',
 'Clock and MCU passives now placed electrically; their complete height/tolerance envelopes are not yet in this coarse mechanical model',
 'Speaker spring preload, acoustic cavity, water seal and sound level pending',
 'HV battery must NEVER directly supply EG800Q: 4.35V exceeds modem 4.3V limit',
 'Single-MCU firmware port, current budget validation and RF/thermal measurements pending'],
 fit_qualified=False,manufacturing_ready=False,actual_mass_g=None)
(out/'interface.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
scad=['// CATALOG ENVELOPES, NOT DETAILED SOLID MODELS','include <battery_flex.scad>','module electronic_envelopes(){','color([.9,.55,.1])battery_flex_path();']
colors={'BAT':[.7,.72,.74],'CAM':[.12,.12,.12],'LTE':[.55,.57,.6],'SPK':[.3,.3,.3],'BATCONN':[.1,.7,.65]}
for p in items:
 c=colors.get(p['ref'],[.8,.48,.12] if p['status'].startswith('AREA') else [.2,.4,.6])
 scad.append(f"color({c})translate({p['origin']})cube({p['size']}); // {p['ref']}")
scad.append('}')
(out/'components.scad').write_text('\n'.join(scad)+'\n')
