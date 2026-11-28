import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v60: cheaper/lighter design decisions applied to the v57 cost and mass models, then a
full Turkey production price (one-time costs, unit cost at 1k/5k, taxes, retail).

Every number is labelled: 'quote' = read from a vendor/distributor page on 2026-11-01,
'official' = published rate, 'est' = engineering estimate awaiting a quote."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v60-cost-turkey';O.mkdir(exist_ok=True)
base=json.loads((R/'hardware/v10/research/v57-decisions/cost-model.json').read_text())
mass=json.loads((R/'hardware/v10/research/v57-decisions/mass-budget.json').read_text())
rows={r['item']:dict(r)for r in base['rows']}
def cut(item,new_unit=None,qty=None,name=None,basis=None):
 r=rows.pop(item);old=r['ext_usd']
 if new_unit is None:return{'removed':item,'saving_usd':round(old,2)}
 q=qty if qty is not None else r['qty'];n=name or item
 rows[n]={**r,'item':n,'qty':q,'unit_usd':new_unit,'ext_usd':round(q*new_unit,3),'basis':basis or r['basis']}
 return{'changed':item,'to':n,'saving_usd':round(old-q*new_unit,2)}
def add(group,item,qty,unit,basis):rows[item]={'group':group,'item':item,'qty':qty,'unit_usd':unit,'ext_usd':round(qty*unit,3),'basis':basis}
D=[]
# 1. Camera bridge removed: the drum camera FPC carries DVP straight to the STM32U575 DCMI
#    (already used by RehberU575CameraDma). The bridge existed only for the old moving lid.
D.append({'decision':'remove ESP32-S3 camera bridge; OV3660 DVP straight to STM32U575 DCMI',**cut('ESP32-S3-PICO-1-N8R2 camera bridge')})
D.append({'decision':'bridge level shifters/LDO share removed (TXU0104 x4, TCA9406, one LDO)',**cut('logic, level shifters, IO expander, mux (~19)',1.70,basis='est: ~13 parts after bridge removal')})
D.append({'decision':'moving camera card removed',**cut('4 small rigid cards (power, eSIM, health, camera)',.45,3,'3 small rigid cards (power, eSIM, health)')})
D.append({'decision':'dynamic camera flex removed (module FPC goes to the host)',**cut('flex circuits (camera dynamic + 3 static laps)',1.0,3,'flex circuits (3 static laps)')})
# 2. Linear servo + helical cam + slip clutch -> 6 mm micro gearmotor with a worm stage
#    (self-locking: the drum holds its angle unpowered), H-bridge, angle from TMAG5273 + magnet.
D.append({'decision':'servo -> 6 mm coreless micro gearmotor with worm stage (self-locking)',**cut('AFRC D1015 Pro linear servo',2.80,name='6 mm micro gearmotor + worm stage',basis='est: retail 5.95 USD/pc (robotshop 6 mm planetary 47 RPM); 1k OEM price not quoted')})
add('silicon','DRV8837 H-bridge for the gearmotor',1,.45,'est')
# 3. Optical health chain -> integrated MAX30101 + HR/SpO2 algorithm on the STM32
D.append({'decision':'MAX86141 + MAX32664 + SFH7016 + 2x VEMD8080 -> MAX30101 (algorithm on STM32)',
 **cut('MAX86141 optical AFE',6.00,name='MAX30101 integrated PPG sensor',basis='quote range: 5.34-6.87 USD @1k (aggregator listings for MAX30101EFD+T)')})
D.append({'decision':'MAX32664 hub removed (algorithm on STM32)',**cut('MAX32664 sensor hub')})
D.append({'decision':'discrete LED + photodiodes removed (inside MAX30101)',**cut('SFH7016 LED + VEMD8080 x2 photodiodes')})
# 4. Host MCU 2 MB -> 1 MB (firmware 137 KB flash; SRAM 786 KB unchanged)
D.append({'decision':'STM32U575OIY6Q (2 MB) -> STM32U575OGY6Q (1 MB, same 786 KB SRAM)',**cut('STM32U575OIY6Q host MCU (2 MB)',5.00,name='STM32U575OGY6Q host MCU (1 MB)',basis='est: 4.47 USD @10k on ST eStore')})
# 5. Mechanics: one vent (no bellows pumping since v58), no clutch/cam, Al plates
D.append({'decision':'one Gore vent instead of two (drum does not pump air)',**cut('Gore VE80510 adhesive vents',.45,1)})
D.append({'decision':'steel cam/yoke/clutch spring removed; plates 0.2 mm anodised 5052 Al',**cut('316L etched plates, cam/yoke, clutch spring, screws',.55,name='anodised Al plates, worm wheel, screws')})
D.append({'decision':'bellows mould -> keypad/wiper mould (smaller LSR tool)',**cut('LSR bellows/skin mould 6 k$ / 5k',4500/5000,name='LSR keypad + wiper mould 4.5 k$ / 5k')})
D.append({'decision':'SMT: ~85 fewer placements, one board fewer',**cut('SMT ~480 placements, 2 sides x 6 boards, X-ray for BGA/SiP',4.20,name='SMT ~395 placements, 5 boards, X-ray for BGA/SiP')})
v60=sorted(rows.values(),key=lambda r:-r['ext_usd']);unit=sum(r['ext_usd']for r in v60)
cost={'v57_unit_usd':base['unit_total_usd'],'v60_unit_usd':round(unit,2),'saving_usd':round(base['unit_total_usd']-unit,2),'decisions':D,'rows':v60}
# ---- mass (g) ----
M=[('moving camera card + bridge parts removed',-.60,'0.24 g PCB + ~0.35 g parts'),('servo 1.5 g -> micro gearmotor + worm ~1.2 g',-.30,'est'),
 ('old carrier/cam/yoke/bellows -> PC drum (~0.25 g)',-(0.483+0.109+0.042)+.25,'CAD volumes of v57 parts vs drum estimate'),
 ('316L plates -> anodised 5052 Al (2.70 vs 7.95 g/cm3)',-round(2.071*(1-2.70/7.95),2),'same plate volumes'),
 ('health optics -> MAX30101',-.05,'est'),('one vent instead of two',-.02,'est')]
body=mass['body_mass_g']+sum(m[1]for m in M);strap_old=mass['strap_decision']['mass_g']
strap=round(strap_old*1.4/1.6,2)   # LSR strap 1.6 -> 1.4 mm (same 24 mm width and 55/130 mm arms)
tot=body*1.2+strap
massr={'v57_total_g':mass['total_mass_g'],'changes':[{'item':a,'delta_g':round(b,3),'basis':c}for a,b,c in M],'strap_1p4mm_g':strap,
 'body_g':round(body,2),'body_with_20pct_contingency_g':round(body*1.2,2),'v60_total_g':round(tot,2),'limit_g':60}
# ---- Turkey production ----
FX=49.94            # official-ish: USD/TRY on 2026-11-01 (Ekonomim/TLKUR ~49.92-49.96)
EUR=55.81/49.94     # EUR/USD from the same day (EUR/TRY 55.81)
wage=39223          # official: 2026 minimum-wage employer cost, manufacturing incentive (TRY/month)
hours=165;overhead=2.0   # est: productive hours/month; facility, supervision, QA multiplier
labour_h=wage/FX/hours*overhead
grp=lambda g:sum(r['ext_usd']for r in v60 if r['group']==g)
components=sum(grp(g)for g in['silicon','passive','optics/sensors','electromech','strap'])+sum(r['ext_usd']for r in v60 if r['group']=='mechanical')
pcb=grp('pcb')
one_time={
 'injection moulds made in Turkey (PC case + drum, LSR keypad/wipers, LSR strap)':(26000,'est: 1.4x the v57 China tooling (13k + 4.5k + 3k USD)'),
 'SMT programming, stencils, AOI/X-ray setup (Turkish EMS)':(2500,'est'),
 'test fixtures: charge pogo, RF/cellular, camera, IP leak':(15000,'est: includes a rented cellular tester / call-box time'),
 'CE/RED (RF, EMC, safety) + SAR for a wrist-worn transmitter':(round(13800*EUR+4000*EUR),'quote-range: DEKRA CE package from 13,800 EUR; SAR est 4,000 EUR'),
 'battery UN38.3 + IEC 62133 (cell supplier usually provides)':(3000,'est'),
 'operator acceptance / GCF-class field tests (Turkcell, Vodafone TR, TT)':(round(15000*EUR),'est: forum figure 10-20k EUR for GCF'),
 'GSMA TAC allocation + BTK/MCKS manufacturer registration':(2500,'est: per-unit IMEI fee for manufacturers not confirmed'),
 'pilot run scrap and line validation (200 units)':(None,'computed below')}
def unit_cost(qty):
 parts=components*1.06+pcb*1.06        # 6 % freight, insurance, customs broker on imported parts (est)
 smt=next(r['ext_usd']for r in v60 if r['group']=='assembly')*1.6   # est: Turkish EMS ~1.6x the China rate
 mech_parts=0                          # moulded parts included in 'mechanical' group above (made locally, same price est)
 assembly=labour_h*12/60               # 12 min: build, bond/cure, leak test, RF/camera test, pack
 pack=2.50                             # est: printed box, pogo charging cradle, cable
 warranty=.03                          # est: 3 % returns/warranty reserve on factory cost
 fixed=sum(v[0]for v in one_time.values()if v[0])+200*(parts+smt+assembly+pack)   # pilot run of 200 units as cost
 per=(parts+smt+assembly+pack)*(1+warranty)
 return{'qty':qty,'parts_usd':round(parts,2),'smt_usd':round(smt,2),'assembly_test_usd':round(assembly,2),'packaging_usd':pack,
  'variable_unit_usd':round(per,2),'one_time_total_usd':round(fixed),'one_time_per_unit_usd':round(fixed/qty,2),'factory_unit_usd':round(per+fixed/qty,2),'factory_unit_TRY':round((per+fixed/qty)*FX)}
runs=[unit_cost(q)for q in[1000,5000]]
def retail(f):
 ga=f*1.10                       # 10 % G&A (office, accounting, insurance)
 ex=ga*1.25                      # 25 % manufacturer margin
 shelf=ex*1.35                   # 35 % distribution/retail
 return{'ex_works_usd':round(ex,2),'retail_ex_VAT_usd':round(shelf,2),'retail_with_KDV20_usd':round(shelf*1.20,2),'retail_with_KDV20_TRY':round(shelf*1.20*FX,-1)}
turkey={'fx_USD_TRY':FX,'fx_date':'2026-11-01','labour':{'min_wage_employer_cost_TRY_month':wage,'source':'2026 minimum wage gross 33,030 TL; employer cost with 5-point manufacturing SGK incentive 39,223 TL','loaded_USD_per_hour':round(labour_h,2)},
 'one_time_USD':{k:{'usd':v[0],'basis':v[1]}for k,v in one_time.items()if v[0]},'runs':runs,'retail':{str(r['qty']):retail(r['factory_unit_usd'])for r in runs},
 'service_costs_excluded':['cellular data plan (per month)','cloud OCR / speech service','firmware and app development (team NRE)'],
 'tax_risks':['KDV 20 % on the consumer price (included above)',
  'customs classification: if treated as a mobile phone (GTIP 8517.13) OeTV and the TRT share could apply; a smart wearable is normally 8517.62 -> obtain a binding tariff information (BTB) before launch',
  'BTK IMEI registration fee for manufacturers is unconfirmed (individual import fee 54,258 TL is NOT the manufacturer fee)'],
 'not_included':['company setup, certification consultant fees','marketing and sales','TUeBITAK/KOSGEB grants that may reduce the one-time costs']}
report={'status':'V60_CHEAPER_LIGHTER_AND_TURKEY_PRICE','cost':cost,'mass':massr,'turkey':turkey,'physical_test':False}
(O/'v60-cost-mass-turkey.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('unit BOM+build v57 -> v60:',base['unit_total_usd'],'->',round(unit,2),'saving',round(base['unit_total_usd']-unit,2))
print('mass v57 -> v60:',mass['total_mass_g'],'->',round(tot,2),'g')
for r in runs:print(r['qty'],'pcs: variable',r['variable_unit_usd'],'one-time/unit',r['one_time_per_unit_usd'],'factory',r['factory_unit_usd'],'USD =',r['factory_unit_TRY'],'TL')
for q,v in turkey['retail'].items():print(q,'retail incl KDV',v['retail_with_KDV20_usd'],'USD =',v['retail_with_KDV20_TRY'],'TL')
print('one-time total',runs[0]['one_time_total_usd'])
