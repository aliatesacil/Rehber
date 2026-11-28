import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Unit cost model for v57 at 1k build quantity (tooling amortised over 5k units).

'quote' prices were read from a distributor/manufacturer page on 2026-11-01;
'est' prices are catalogue-typical estimates awaiting quotes. USD."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v57-decisions'
TOOL_UNITS=5000
# (group, item, qty, unit_usd, basis)
B=[('silicon','nRF9151-LACA LTE-M/NB/GNSS SiP',1,13.66,'quote: Avnet 1000+ NRF9151-LACA-R7'),
 ('silicon','STM32U575OIY6Q host MCU (2 MB)',1,6.50,'est: 1 MB sibling 4.47 @10k on ST eStore'),
 ('silicon','ESP32-S3-PICO-1-N8R2 camera bridge',1,3.80,'est'),
 ('silicon','MAX86141 optical AFE',1,5.16,'quote: Flywing 1000+ MAX86141ENP+T'),
 ('silicon','MAX32664 sensor hub',1,4.30,'quote: DigiKey India 1000 x INR 360 MAX32664GWEC+T, INR 84/USD'),
 ('silicon','LIS2DW12 accelerometer',1,.90,'est'),
 ('silicon','BQ25628 charger',1,1.74,'quote: DigiKey 1000 cut tape'),
 ('silicon','power ICs: TPS63811, TPS63802, TPS62840',1,2.20,'est'),
 ('silicon','LDOs x6, load switches x4, supervisors x4',1,3.10,'est'),
 ('silicon','logic, level shifters, IO expander, mux (~19)',1,2.90,'est'),
 ('silicon','INA301, TMAG3001 x2, TMAG5273, MAX98357, SKY65943',1,4.00,'est'),
 ('passive','~300 R/C 0201/0402 + 5 power inductors + ferrite',1,2.40,'est'),
 ('passive','FETs, diodes, TVS, crystal',1,.80,'est'),
 ('optics/sensors','OV3660 + iadiy M5 FL2.9 lens, custom 6x6 mm CCM (v58 drum)',1,5.00,'est: lens quote 0.8 USD @1k (iadiy), sensor/PCB/assembly estimated'),
 ('optics/sensors','SFH7016 LED + VEMD8080 x2 photodiodes',1,2.00,'est'),
 ('electromech','AFRC D1015 Pro linear servo',1,8.90,'quote: hk-afrc.com >=10 pcs'),
 ('electromech','LiPo 270 mAh with PCM/NTC',1,2.50,'est'),
 ('electromech','LS401 waterproof micro speaker',1,1.20,'est'),
 ('electromech','307-105 haptic motors',2,1.00,'est'),
 ('electromech','EVPBB1AAE000 tactile switches (READ, STOP)',2,.25,'est'),
 ('electromech','u.FL-class connectors + LTE/GNSS flex antennas',1,2.80,'est'),
 ('electromech','ST4SIM-200M eSIM (hardware only)',1,1.00,'est'),
 ('pcb','main 4-layer 0.6 mm FR-4 (~43x37 mm), standard vias',1,.90,'est: JLC-class 4L at 1k'),
 ('pcb','4 small rigid cards (power, eSIM, health, camera)',4,.45,'est'),
 ('pcb','flex circuits (camera dynamic + 3 static laps)',4,1.00,'est'),
 ('assembly','SMT ~480 placements, 2 sides x 6 boards, X-ray for BGA/SiP',1,5.00,'est'),
 ('mechanical','PC body shells + carrier + window (parts)',1,.90,'est'),
 ('mechanical','316L etched plates, cam/yoke, clutch spring, screws',1,.80,'est'),
 ('mechanical','LSR bellows + dual-key skin (part)',1,.35,'est'),
 ('mechanical','Gore VE80510 adhesive vents',2,.45,'est'),
 ('mechanical','adhesives, PORON foam, conformal coating',1,.90,'est'),
 ('strap','LSR strap 55/130 mm + POM buckle',1,.55,'est'),
 ('tooling','PC body/carrier moulds 13 k$ / 5k',1,13000/TOOL_UNITS,'est'),
 ('tooling','LSR bellows/skin mould 6 k$ / 5k',1,6000/TOOL_UNITS,'est'),
 ('tooling','strap mould 3 k$ / 5k',1,3000/TOOL_UNITS,'est'),
 ('tooling','test fixtures (charge pogo, RF, camera) 4 k$ / 5k',1,4000/TOOL_UNITS,'est'),
 ('labour','final assembly, bond/cure, IP leak test, RF/camera test (~10 min)',1,1.80,'est'),
 ('labour','packaging + charger cradle',1,2.50,'est')]
rows=[{'group':g,'item':i,'qty':q,'unit_usd':round(u,3),'ext_usd':round(q*u,3),'basis':s}for g,i,q,u,s in B]
total=sum(r['ext_usd']for r in rows);groups={}
for r in rows:groups[r['group']]=round(groups.get(r['group'],0)+r['ext_usd'],2)
quoted=sum(r['ext_usd']for r in rows if r['basis'].startswith('quote'))
saved={'SW1 B3U-1000P + its seal and opening (v57)':.45,'USB-C receptacle + seal avoided (flat contacts)':.60,'PC window instead of glass':.40,
 'strap 55/130x1.6 vs 55/145x2.0 LSR':.12,'4-layer standard vs 6-layer 0.4 mm HDI main board':3.50}
report={'status':'V57_UNIT_COST_ESTIMATE','quantity':1000,'tooling_amortised_over':TOOL_UNITS,'rows':rows,'by_group_usd':groups,'unit_total_usd':round(total,2),
 'quoted_share':round(quoted/total,3),'range_usd':[round(total*.85,2),round(total*1.25,2)],'v57_decision_savings_usd':saved,'savings_total_usd':round(sum(saved.values()),2),
 'excluded':['certification (CE/RED, operator/IMEI acceptance)','cellular data plan','firmware NRE','charger PSU','VAT/duties'],
 'largest_items':[r['item']for r in sorted(rows,key=lambda r:-r['ext_usd'])[:5]],
 'cost_reduction_candidate':'STM32U575 + ESP32-S3 + MAX32664 are three processors beside the nRF9151 app core; merging host duties could save ~6-10 USD but needs camera frame-buffer and firmware redesign; not adopted in v57'}
(O/'cost-model.json').write_text(json.dumps(report,indent=2)+'\n')
for k,v in sorted(groups.items(),key=lambda kv:-kv[1]):print(f'{v:7.2f} $  {k}')
print('UNIT',round(total,2),'range',report['range_usd'],'quoted share',report['quoted_share'],'v57 savings',report['savings_total_usd'])
