import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v61: cost of building ONE REHBER bracelet (prototype, single unit, assembled in Turkey) with the
v61 features (isolated stepper drum drive + TMC2300, internal 307-105 user motor, MAX30101 vitals),
plus the v60 series unit cost updated for the same changes.

Single unit = qty-1 distributor prices, minimum-order PCB/FPC/PCBA lots charged in full to the one
unit, one-off mechanical parts (printed/CNC/cast), shipping and import charges, technician hours.
'quote' = price seen at a distributor; 'est' = engineering estimate. No purchase was made."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v61-drive-haptics-vitals'
FX=49.94;FX_DATE='2026-11-01'                  # USD/TRY, same as v60
rows=[  # group, item, usd, basis
 ('silicon','nRF9151-LACA LTE-M/NB-IoT/GNSS SiP',23.06,'quote: Mouser qty 1'),
 ('silicon','MAX30101 PPG (heart rate / SpO2)',11.70,'quote: LCSC qty 1'),
 ('silicon','STM32U575 host MCU (1 MB)',9.50,'est: STM32U575RIT6Q 9.15 USD qty 1 at DigiKey/Mouser as proxy'),
 ('silicon','TMC2300 stepper driver (StealthChop)',3.42,'quote: DigiKey qty 1'),
 ('silicon','INA301, TMAG3001 x2, TMAG5273 (drum angle), MAX98357, SKY65943',11.0,'est qty 1'),
 ('silicon','power: TPS63811, TPS63802, TPS62840, BQ25628',9.2,'est qty 1'),
 ('silicon','LDOs x6, load switches x4, supervisors x4',7.0,'est qty 1'),
 ('silicon','logic, level shifters, IO expander, mux (~13)',8.0,'est qty 1'),
 ('silicon','LIS2DW12 accelerometer (motion gate, ERM calibration)',2.2,'est qty 1'),
 ('passive','~300 R/C 0201/0402, inductors, FETs, diodes, TVS, crystal (minimum cut-tape lots)',19.0,'est'),
 ('optics','camera: OV3660 + iadiy M5 FL2.9 lens, custom 6x6 mm module sample',45.0,'est: module-house sample, no quote'),
 ('electromech','6 mm lead-screw micro linear stepper (M2 x 0.4)',15.0,'est: retail listings 15-23 USD'),
 ('electromech','307-105 ERM user motor (one, inside the body)',4.0,'est qty 1'),
 ('electromech','LS401 waterproof micro speaker',3.0,'est qty 1'),
 ('electromech','ST4SIM-200M eSIM sample',3.0,'est'),
 ('electromech','u.FL connectors + LTE and GNSS flex antennas',10.0,'est qty 1'),
 ('electromech','LiPo 270 mAh with PCM/NTC (sample cell)',12.0,'est'),
 ('electromech','EVPBB1AAE000 tactile switches x2',1.2,'est qty 1'),
 ('mechanical','Gore VE80510 vent sample',3.0,'est'),
 ('mechanical','gel pads, LSR V-rings, magnet, steel pin + guide rail',5.0,'est'),
 ('pcb','main 4-layer 0.6 mm board, via-in-pad (minimum lot of 5)',70.0,'est: China prototype fab'),
 ('pcb','3 small rigid cards (power, eSIM, health), minimum lots',20.0,'est'),
 ('pcb','3 flex circuits, minimum lots of 5',75.0,'est'),
 ('assembly','prototype PCBA all boards: setup, stencils, extended-part fees, BGA/SiP X-ray',180.0,'est'),
 ('mechanical','case + drum + carrier: SLA/CNC one-off, PC window cut and polish',90.0,'est: Turkish service bureau'),
 ('mechanical','5052 aluminium drive frame: laser cut + bend',20.0,'est'),
 ('mechanical','silicone keypad, wipers, strap cast in printed moulds; POM buckle',45.0,'est'),
 ('mechanical','adhesives, PORON foam, conformal coating (smallest packs)',15.0,'est'),
 ('mechanical','charger cradle prototype (pogo pins + print)',10.0,'est'),
 ('labour','technician: assembly, bonding, flashing, ERM/PPG/camera calibration, leak test (8 h x 9.5 USD)',76.0,'est: v60 Turkish labour rate'),
 ('logistics','international shipping, 3-4 parcels (distributors, PCB/PCBA)',90.0,'est'),
]
imported_groups={'silicon','passive','optics','electromech','pcb','assembly'}
sub=sum(r[2]for r in rows);imported=sum(r[2]for r in rows if r[0]in imported_groups)
customs=round(.05*imported,2)          # duty + broker on imported goods (company import)
ex_vat=sub+customs;vat=round(.20*ex_vat,2)
groups={}
for g,_,u,_ in rows:groups[g]=round(groups.get(g,0)+u,2)
# v60 series unit cost updated for the v61 changes (1000 pcs, USD)
v60=json.loads((R/'hardware/v10/research/v60-cost-turkey/v60-cost-mass-turkey.json').read_text())
delta=[('6 mm micro gearmotor + worm -> 6 mm lead-screw linear stepper',-2.8+3.5),('DRV8837 -> TMC2300 (1k)',-.45+1.6),
 ('gel pads, V-rings, guide rail, magnet',.3),('two strap-root 307-105 -> one internal',-1.0)]
bom=v60['cost']['v60_unit_usd']+sum(d for _,d in delta)
out={'status':'V61_SINGLE_UNIT_COST','fx_USD_TRY':FX,'fx_date':FX_DATE,
 'single_unit':{'rows':[{'group':g,'item':i,'usd':u,'basis':b}for g,i,u,b in rows],'by_group_usd':groups,
  'subtotal_usd':round(sub,2),'customs_broker_5pct_of_imported_usd':customs,'total_ex_vat_usd':round(ex_vat,2),'total_ex_vat_try':round(ex_vat*FX),
  'vat_20pct_usd':vat,'total_with_vat_usd':round(ex_vat+vat,2),'total_with_vat_try':round((ex_vat+vat)*FX),
  'range_try':[round(ex_vat*FX*.8,-2),round(ex_vat*FX*1.35,-2)],
  'quoted_share':round(sum(u for _,_,u,b in rows if b.startswith('quote'))/sub,3),
  'not_included':['design/engineering time','CE/RED, SAR, operator tests','moulds (v60: ~26 k USD)','failed-build spares','cellular plan and cloud services']},
 'series_unit_v61':{'v60_parts_usd':v60['cost']['v60_unit_usd'],'changes':[{'item':i,'usd':round(d,2)}for i,d in delta],'v61_parts_usd':round(bom,2),
  'note':'parts incl. SMT/test/tooling share as in v60 rows; for comparison with the single unit only'},
 'physical_test':False}
(O/'single-unit-cost.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
s=out['single_unit'];print(json.dumps({k:s[k]for k in['by_group_usd','subtotal_usd','total_ex_vat_usd','total_ex_vat_try','total_with_vat_try','range_try','quoted_share']},indent=1,ensure_ascii=False))
print('series parts',out['series_unit_v61']['v60_parts_usd'],'->',out['series_unit_v61']['v61_parts_usd'])
