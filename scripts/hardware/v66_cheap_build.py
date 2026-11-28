import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v66: cheapest single bracelet without dropping a feature (LTE-M + GNSS kept).

Starts from the v62 FULL rows (hardware/v10/research/v62-cost-down/single-unit.json, written by
v62_single_unit.py) and applies the v65 sourcing findings (5 Nov 2026 web search):
 - real LCSC qty-1 prices for MAX98357A, LIS2DW12, TMAG5273 (the model had estimates);
 - LS401 real price is higher than the model; replaced by a same-size (12 x 8 mm) IP67 generic speaker;
 - custom OV3660 + M5 lens 6x6 mm sample replaced by an off-the-shelf 24-pin OV3660 FPC module;
 - passive values merged (~35 -> ~20 values) so fewer minimum-cut lots are bought;
 - solder paste, flux and consumable packs taken from the school / Deneyap workshop;
 - parts LCSC has no stock of (TMC2300, LIS2DW12) and nRF9151 / LS401-class parts go through JLC
   global sourcing into the same JLC parcel: still one JLC parcel + one marketplace parcel.
Kept on purpose: TMC2300 (drum motion must not be felt), named LiPo with PCM + NTC (safety), MAX30101.
No purchase was made; 'quote' = price seen on a distributor page, otherwise estimate."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];V=R/'hardware/v10/research'
O=V/'v66-ucuz-yapim';O.mkdir(exist_ok=True)
FX=49.94
base=json.loads((V/'v62-cost-down/single-unit.json').read_text())
rows=[dict(r)for r in base['rows']['FULL_lte_gnss']]
# item (v62 name) -> (new name or None, new usd, basis, trade-off or None)
CHANGES={
 'MAX98357 speech amplifier':(None,.50,'quote: LCSC C2682619 MAX98357AEWL+T 0.4998 USD qty 1',None),
 'LIS2DW12 accelerometer':(None,.36,'quote: LCSC C189624 LIS2DW12TR 0.3555 USD (stock 0 on 5 Nov 2026: JLC global sourcing / DigiKey)',None),
 'TMAG5273 drum angle':(None,.64,'quote: LCSC C3716049 TMAG5273A1QDBVR 0.6385 USD qty 1',None),
 'LS401 micro speaker':('generic IP67 12 x 8 mm 8 ohm micro speaker (CS12-00P43-02-1X class)',1.50,
   'est: LS401 real qty-1 price is 5.41-6.34 USD (findchips); IP67 15 x 11 mm Same Sky CMS-15113 is 1.90-2.44 USD',
   'speaker footprint LS1 changes; acoustic level and IP67 paperwork must be checked'),
 'OV3660 + M5 lens custom 6x6 mm module sample':('off-the-shelf OV3660 24-pin FPC module (ESP32-CAM pinout)',8.0,
   'quote: Electropeak 4.95 USD qty 1; +3 USD margin for a second source / shipping share',
   'module is not 6 x 6 mm and has its own lens holder: the drum camera pocket must be re-checked; J4 pin order = standard 24-pin pinout'),
 'passives: minimum cut lots (~35 values)':('passives: minimum cut lots (~20 values after merging)',6.0,'est: ~0.3 USD per 0201/0402 cut lot',
   'value merges must be checked against each datasheet before the BOM is frozen'),
 'solder paste, flux':(None,0.0,'school / Deneyap workshop stock (assumption)','buy them if the workshop has none: +5 USD'),
 'consumable packs: silicone kit, adhesives, coating, pogo pins':(None,0.0,'school / Deneyap workshop stock (assumption)','buy them if the workshop has none: +12 USD'),
}
diff=[]
for r in rows:
    c=CHANGES.get(r['item'])
    if not c:continue
    name,usd,basis,trade=c
    diff.append({'old_item':r['item'],'new_item':name or r['item'],'old_usd':r['usd'],'new_usd':usd,'delta_usd':round(usd-r['usd'],2),'basis':basis,'trade_off':trade})
    r.update(item=name or r['item'],usd=usd,basis=basis)
missing=set(CHANGES)-{d['old_item']for d in diff}
assert not missing,f'v62 rows renamed? {missing}'
IMPORTED={'silicon','camera','electromech','fixed'};WORKSHOP=('solder','consumable')
def price(rs):
    unit=sum(r['usd']for r in rs if r['group']!='fixed');fixed=sum(r['usd']for r in rs if r['group']=='fixed')
    imp=sum(r['usd']for r in rs if r['group']in IMPORTED and not r['item'].startswith(WORKSHOP))
    customs=max(.05*imp,17.)   # same rule as v62: DHL brokerage minimum ~17 USD
    ex=unit+fixed+customs
    return{'usd_ex_vat':round(ex,2),'try_ex_vat':round(ex*FX),'try_with_vat':round(ex*1.2*FX),'customs_usd':round(customs,2)}
old=base['configs']['FULL_lte_gnss']['team_assembly'];new=price(rows)
groups={g:round(sum(r['usd']for r in rows if r['group']==g),2)for g in('silicon','camera','electromech','mechanical','fixed')}
out={'status':'V66_CHEAP_SINGLE_UNIT','fx_USD_TRY':FX,'units_built':1,'labour':'team assembly',
 'v62_full':old,'v66_full':new,'saving_try_with_vat':old['try_with_vat']-new['try_with_vat'],
 'if_workshop_has_no_consumables_try_with_vat':round((new['usd_ex_vat']+17)*1.2*FX),
 'groups_usd':groups,'changes':diff,
 'kept':['nRF9151 LTE-M/GNSS + eSIM','TMC2300 silent drum drive','LiPo with PCM + NTC from a named maker','MAX30101'],
 'rows':rows,'physical_test':False,'purchase_made':False}
(O/'cheap-build.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
print('v62 FULL:',old,'\nv66 FULL:',new,'\nsaving (TL, VAT incl.):',out['saving_try_with_vat'])
for d in diff:print(f"{d['delta_usd']:+7.2f} USD  {d['old_item']} -> {d['new_item']}")
