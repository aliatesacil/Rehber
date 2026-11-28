import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v62 cost-down: price of one REHBER bracelet without dropping a feature (camera drum +/-45 deg,
LTE-M + GNSS, internal multi-tone user motor, heart rate / SpO2, speech, IP67 concept).

Three levers:
 1. BOM: servo-era parts removed (INA301 servo current monitor, 2 x TMAG3001 servo position sensors,
    lid interlock parts), the haptic LDO and second motor channel dropped (ErmTone already scales
    the PWM duty to the battery voltage), generic ERM/vent for prototypes.
 2. Build: 6-layer JLC main board with free via-in-pad (43 x 37 mm fits the 50 x 50 mm price class)
    instead of HDI; two flex circuits instead of three (the camera tail comes with the module);
    resin-printed case/drum, laser-cut frame, silicone cast in printed moulds; one order per supplier.
 3. Batch size: fixed costs (PCB lots, stencils, setup, shipping, consumable packs) are shared.
Prices: 'quote' = seen at a distributor; everything else is an estimate. No purchase was made."""
from pathlib import Path
import json,math
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v62-cost-down';O.mkdir(exist_ok=True)
FX=49.94;RATE_H=9.5                       # USD/TRY (v60); technician cost per hour (v60 Turkish labour)
# per-unit parts at qty 1 (USD), with how the price falls at 5/10/20 pcs
SIL=[('nRF9151-LACA LTE-M/NB-IoT/GNSS SiP',23.06,'quote: Mouser qty 1'),
 ('MAX30101 PPG',11.70,'quote: LCSC qty 1'),
 ('STM32U575OG host MCU (WLCSP90)',9.50,'est: STM32U575RIT6Q 9.15 qty 1 (DigiKey/Mouser), U575CIU6Q 11.16 (TME)'),
 ('TMC2300 stepper driver',3.42,'quote: DigiKey qty 1'),
 ('TMAG5273 (drum angle), MAX98357 (speech), SKY65943 (GNSS LNA)',6.1,'est qty 1'),
 ('power: TPS63811, TPS63802, TPS62840, BQ25628',7.5,'est: LCSC qty 1'),
 ('LDOs, load switches, supervisors (11 after servo parts removed)',5.0,'est'),
 ('logic, level shifters, IO expander (10)',6.0,'est'),
 ('LIS2DW12 accelerometer',1.6,'est'),
 ('ERM driver: one FET + flyback diode',.4,'est')]
EM=[('6 mm lead-screw micro linear stepper',4.0,'est: marketplace listings ~1.3-23 USD'),
 ('user ERM, 3 V coin, calibrated per unit (series: 307-105)',.6,'est'),
 ('LS401 waterproof micro speaker',3.0,'est'),('ST4SIM-200M eSIM',3.0,'est'),
 ('LTE flex + GNSS chip antenna, u.FL',6.0,'est'),('LiPo 270 mAh with PCM/NTC',6.0,'est'),
 ('EVPBB1AAE000 tactile switches x2',1.2,'est'),('ePTFE adhesive vent (generic, IP67)',.5,'est'),
 ('gel pads, LSR V-rings, magnet, steel pin + rail',3.0,'est')]
CAMERA={1:30.,5:22.,10:18.,20:15.}       # OV3660 + M5 lens custom 6x6 module, sample / small lot (est)
TIER={1:1.,5:.93,10:.88,20:.84}            # distributor quantity breaks on silicon/electromech
def batch(n):
    t=TIER[n]
    unit={'silicon':sum(p for _,p,_ in SIL)*t,'electromech':sum(p for _,p,_ in EM)*t,'camera':CAMERA[n]}
    fixed={'passives (minimum reel-cut lots, ~40 values)':10.,
     'main board 6-layer 0.6-0.8 mm, free via-in-pad (JLC 50x50 class)':{1:15,5:15,10:22,20:35}[n],
     '3 small 2-layer cards':{1:6,5:6,10:8,20:12}[n],'2 flex circuits':{1:50,5:50,10:65,20:90}[n],'3 stencils':6.,
     'main-board PCBA (JLC standard, both sides, X-ray) or in-house paste':5. if n<10 else 154+2*n,
     'consumable packs: silicone kit, adhesives, coating, foam, pogo pins':22.,
     'shipping (LCSC/JLC, Mouser, marketplace)':{1:45,5:45,10:60,20:80}[n]}
    mech_unit=8.                            # resin, PC window, Al frame blank, silicone used, buckle
    hours={1:6,5:4,10:3,20:3}[n]            # assembly, flashing, ERM/PPG/camera calibration, leak test
    imported=n*(unit['silicon']+unit['electromech']+unit['camera'])+sum(v for k,v in fixed.items()if k.split(' ')[0]in('passives','main','3','2','main-board'))
    customs=.05*imported
    total=n*(sum(unit.values())+mech_unit+hours*RATE_H)+sum(fixed.values())+customs
    per=total/n
    return{'units':n,'per_unit_usd':{k:round(v,2)for k,v in unit.items()}|{'mechanical_materials':mech_unit,'labour':round(hours*RATE_H,2)},
     'batch_fixed_usd':fixed,'customs_broker_usd':round(customs,2),'batch_total_usd':round(total,2),'batch_total_try':round(total*FX),
     'per_bracelet_usd':round(per,2),'per_bracelet_try_ex_vat':round(per*FX),'per_bracelet_try_with_vat':round(per*FX*1.2),
     'per_bracelet_try_ex_vat_own_labour':round((per-hours*RATE_H)*FX)}
runs={n:batch(n)for n in(1,5,10,20)}
v61=json.loads((R/'hardware/v10/research/v61-drive-haptics-vitals/single-unit-cost.json').read_text())
series=[('INA301 servo current monitor (also 700 uA standby)',-.9),('2 x TMAG3001 servo position sensors + magnet',-.75),
 ('lid interlock comparator/supervisor parts',-.3),('haptic LDO + second motor channel',-.25)]
out={'status':'V62_COST_DOWN','fx_USD_TRY':FX,'features_kept':['camera drum +/-45 deg, 0.44 s, isolated drive','LTE-M/NB-IoT + GNSS (nRF9151) and eSIM',
  'internal user ERM, 100/150/210 Hz tones','MAX30101 heart rate / SpO2','speech (speaker + amplifier)','IP67 drum box, keys, vent'],
 'bom_changes':['removed INA301, 2 x TMAG3001, lid interlock parts (servo era; TMC2300 limits current, TMAG5273 reads the drum)',
  'removed haptic LDO TPS7A02 and the second motor channel (one internal ERM; ErmTone scales duty to battery voltage)',
  'prototypes: generic 3 V coin ERM and generic ePTFE vent (per-unit calibration covers the motor spread)'],
 'build_changes':['main board: JLC 6-layer with free via-in-pad instead of HDI (open: 0.6 mm thickness availability for 6 layers)',
  'two flex circuits; camera tail from the module house','case/drum: resin print; frame: laser-cut 5052; LSR parts cast in printed moulds',
  'single unit: paste + hot plate assembly in a school/fablab workshop (tools not costed); 10+ units: JLC assembles the main board'],
 'tools_not_costed':'resin printer, hot plate/hot-air station, microscope, bench supply (school/fablab/Deneyap workshop)',
 'single_unit_v61_try_ex_vat':v61['single_unit']['total_ex_vat_try'],'batches':runs,
 'series_parts_usd':{'v61':v61['series_unit_v61']['v61_parts_usd'],'v62':round(v61['series_unit_v61']['v61_parts_usd']+sum(d for _,d in series),2),
  'changes':[{'item':i,'usd':d}for i,d in series]},
 'bom_rows':{'silicon':[{'item':i,'usd':p,'basis':b}for i,p,b in SIL],'electromech':[{'item':i,'usd':p,'basis':b}for i,p,b in EM],'camera_by_qty':CAMERA,'tiers':TIER},
 'physical_test':False}
(O/'cost-down.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
for n,r in runs.items():print(n,'pcs: per bracelet',r['per_bracelet_usd'],'$ =',r['per_bracelet_try_ex_vat'],'TL ex VAT,',r['per_bracelet_try_with_vat'],'TL with VAT; own labour',r['per_bracelet_try_ex_vat_own_labour'],'| batch',r['batch_total_try'],'TL')
print('series parts',out['series_parts_usd'])
