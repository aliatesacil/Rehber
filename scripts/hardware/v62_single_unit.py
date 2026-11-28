import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v62: ONE bracelet (built alone, not a batch) under 10,000 TL.

What changes against v62_cost_down.py's single unit (18,316 TL):
 - host MCU: ESP32-S3FH4R2 (camera DVP, 2 MB PSRAM for JPEG, I2S, BLE + WiFi) instead of STM32U575.
   The project's ESP32-S3 firmware already covers camera capture, I2S speech, haptics, GNSS/modem
   UART, modem power and nRF9151 control (host tests pass); the v61 drum/ERM/PPG code builds for
   ESP32-S3 (4.8 kB, no double-precision calls). No IO expander, fewer level shifters (all 3.0 V IO).
 - nRF9151 straight from the battery (its supply range is 3.0-5.5 V): no TPS63811; no external GNSS LNA.
 - main board: standard 4-layer (no WLCSP left, so no via-in-pad); small cards panelised in one order;
   the static flex replaced by an off-the-shelf FFC; one combined parcel (JLC/LCSC, nRF9151 via
   their parts sourcing) + one marketplace parcel.
Two versions: FULL keeps LTE-M + GNSS on the wrist; PHONE leaves the nRF9151 footprint empty (LTE
plug-in later) and uses the phone over BLE/WiFi. Labour: team assembly (no cash cost) or a paid
technician. Prices: 'quote' seen at a distributor, otherwise estimates. No purchase was made."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v62-cost-down'
FX=49.94;RATE_H=9.5;HOURS=3
COMMON=[('silicon','MAX30101 PPG',11.70,'quote: LCSC qty 1'),
 ('silicon','ESP32-S3FH4R2 + 40 MHz crystal + chip antenna',4.60,'quote: LCSC C3013940 3.99 USD qty 1; crystal + antenna est 0.6'),
 ('silicon','TMC2300 stepper driver',3.42,'quote: DigiKey qty 1'),
 ('silicon','TMAG5273 drum angle',1.50,'est'),('silicon','MAX98357 speech amplifier',2.60,'est'),
 ('silicon','power: BQ25628, TPS63802, TPS62840',5.30,'est: LCSC qty 1'),
 ('silicon','LDOs (camera 1.8/2.8 V), load switches, supervisors',4.00,'est'),
 ('silicon','logic / level shift (few)',1.50,'est'),('silicon','LIS2DW12 accelerometer',1.60,'est'),
 ('silicon','ERM driver FET + diode',.40,'est'),
 ('camera','OV3660 + M5 lens custom 6x6 mm module sample',30.0,'est'),
 ('electromech','6 mm lead-screw micro linear stepper',2.50,'est: marketplace listings from ~1.3 USD'),
 ('electromech','3 V coin ERM (>= 11,000 rpm, tau <= 50 ms; tested spec)',.60,'est'),
 ('electromech','LS401 micro speaker',3.00,'est'),('electromech','LiPo 270 mAh with PCM/NTC',6.00,'est'),
 ('electromech','tactile switches x2',1.20,'est'),('electromech','ePTFE vent',.50,'est'),
 ('electromech','gel pads, V-rings, magnet, pin, rail',3.00,'est'),
 ('mechanical','resin, PC window, Al frame blank, silicone used, buckle',8.00,'est'),
 ('fixed','passives: minimum cut lots (~35 values)',10.0,'est'),
 ('fixed','main board 4-layer, 5 pcs (JLC)',7.0,'est'),('fixed','3 small cards panelised, 5 pcs',2.0,'est'),
 ('fixed','FFC jumper instead of the static flex',2.0,'est'),('fixed','stencils (main + panel)',5.0,'est'),
 ('fixed','solder paste, flux',5.0,'est'),('fixed','consumable packs: silicone kit, adhesives, coating, pogo pins',12.0,'est'),
 ('fixed','shipping: one JLC/LCSC parcel + one marketplace parcel',25.0,'est')]
LTE=[('silicon','nRF9151-LACA LTE-M/NB-IoT/GNSS SiP',20.65,'quote: findchips qty-1 listing 20.65 USD; DigiKey EU 17.43 EUR qty 1 (Mouser 23.06)'),
 ('electromech','ST4SIM-200M eSIM',3.00,'est'),('electromech','LTE flex antenna + GNSS chip antenna + u.FL',4.30,'est')]
IMPORTED={'silicon','camera','electromech','fixed'}
def price(rows,paid,n=1):
    # n bracelets from the same orders: fixed lots (PCB 5 pcs, stencils, passives, packs, parcels) are shared
    unit=sum(r[2]for r in rows if r[0]!='fixed');fixed=sum(r[2]for r in rows if r[0]=='fixed')
    imp=n*sum(r[2]for r in rows if r[0]in IMPORTED and r[0]!='fixed')+sum(r[2]for r in rows if r[0]=='fixed' and not r[1].startswith(('solder','consumable')))
    customs=max(.05*imp,17.);lab=HOURS*RATE_H if paid else 0;ex=(n*(unit+lab)+fixed+customs)/n   # DHL brokerage minimum ~17 USD (forum reports)
    return{'usd_ex_vat':round(ex,2),'try_ex_vat':round(ex*FX),'try_with_vat':round(ex*1.2*FX),'customs_usd':round(customs/n,2),'labour_usd':lab}
cfg={'FULL_lte_gnss':COMMON+LTE,'PHONE_lte_plugin_empty':COMMON}
res={k:{'team_assembly':price(v,False),'paid_technician_3h':price(v,True),'two_units_team_each':price(v,False,2),'two_units_paid_each':price(v,True,2),'groups_usd':{g:round(sum(r[2]for r in v if r[0]==g),2)for g in('silicon','camera','electromech','mechanical','fixed')}}for k,v in cfg.items()}
out={'status':'V62_SINGLE_UNIT','fx_USD_TRY':FX,'units_built':1,'configs':res,
 'kept_in_both':['camera drum +/-45 deg on the isolated stepper drive','internal multi-tone user motor','MAX30101 heart rate / SpO2','speech','keys, IP67 drum box, vent'],
 'phone_version_gives_up':'stand-alone LTE and wrist GNSS while away from the phone (BLE/WiFi to the phone instead; nRF9151 footprint stays for a later plug-in)',
 'trade_offs':['ESP32-S3 instead of STM32U575: the STM32-specific firmware and host KiCad section are replaced by the existing ESP32-S3 path; deep sleep ~8 uA vs ~2 uA',
  'no external GNSS LNA (nRF9151 internal LNA only): somewhat weaker fixes in poor sky view','no TPS63811: modem runs from the battery down to 3.0 V'],
 'rows':{k:[{'group':g,'item':i,'usd':u,'basis':b}for g,i,u,b in v]for k,v in cfg.items()},
 'tools_not_costed':'resin printer, hot plate/hot-air station, microscope (school/fablab/Deneyap workshop)','physical_test':False}
(O/'single-unit.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
for k,v in res.items():print(k,'\n team:',v['team_assembly'],'\n paid:',v['paid_technician_3h'],'\n 2 units team each:',v['two_units_team_each'],'\n 2 units paid each:',v['two_units_paid_each'])
