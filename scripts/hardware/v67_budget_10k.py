import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v67: best full-feature single bracelet for a 10,000 TL budget (VAT included).

Same method as v63_optimal_build.py (one option per slot, weighted quality score, hard requirements
not traded), but with the v65/v66 prices and the v66 options (off-the-shelf OV3660 module, generic IP67
speaker, Ø7 coin ERM that fits the v64 slot). Every slot has <= 3 options, so all combinations are
enumerated exactly (no solver needed). Two cases for the consumables (solder paste, flux, silicone kit,
adhesives, coating, pogo pins): from the school / Deneyap workshop, or bought (+17 USD).
Cost model = v62/v66: parts + fixed lots + customs max(5 %, 17 USD) + 20 % VAT, 49.94 TL/USD.
Check: the v66 selection must reproduce v66's 9,329 TL. No purchase, no hardware test."""
from pathlib import Path
from itertools import product
import json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v67-butce-10bin';O.mkdir(exist_ok=True)
FX=49.94;VAT=1.2;BUDGET_TRY=10000;CUSTOMS_MIN=17.
W={'read':5,'speech':3,'haptic':4,'nav':4,'health':2,'rugged':3,'battery':3,'quiet':4}   # v63 weights
FIXED=[('passives: minimum cut lots (~20 values after merging)',6.),('main board 4-layer, 5 pcs (JLC)',7.),('3 small cards panelised, 5 pcs',2.),
 ('FFC jumper instead of the static flex',2.),('stencils (main + panel)',5.),('shipping: one JLC/LCSC parcel + one marketplace parcel',25.)]
CONSUMABLES=[('solder paste, flux',5.),('consumable packs: silicone kit, adhesives, coating, pogo pins',12.)]
# slot -> options (name, usd, basis, scores, flags)
S={
 'host':[('ESP32-S3FH4R2 + 40 MHz crystal + chip antenna',4.60,'quote: LCSC C3013940 3.99 + est .6',{'read':8},{}),
  ('ESP32-S3R8 (octal PSRAM) + 8 MB flash',5.40,'est',{'read':9},{'infeasible':'octal PSRAM takes GPIO33-37: pin budget fails (v63)'})],
 'cellular':[('nRF9151 + ST4SIM-200M eSIM',23.65,'quote 20.65 + est 3.0',{'nav':8},{})],
 'gnss_lna':[('none (nRF9151 internal LNA)',0.,'-',{'nav':6},{}),('SKY65943-11 GNSS LNA + SAW',2.0,'est',{'nav':8},{})],
 'modem_supply':[('nRF9151 straight from the battery',0.,'-',{'battery':6},{}),('TPS63811 buck-boost modem rail',2.2,'est',{'battery':8},{})],
 'antennas':[('generic LTE flex + GNSS chip antenna + u.FL',4.3,'est',{'nav':6},{}),('branded LTE flex (Molex/Taoglas class) + GNSS chip + u.FL',7.8,'est',{'nav':8},{})],
 'ppg':[('MAX30101 (red, IR, green)',11.70,'quote: LCSC',{'health':8},{})],
 'accel':[('LIS2DW12',.36,'quote: LCSC C189624 (stock 0: JLC sourcing / DigiKey)',{'haptic':8,'health':8},{})],
 'erm':[('Ø7 x 2.0 coin ERM, LEADER LCM0720A3134F',.59,'quote: LCSC C2895081; rpm >= 11,000 at 3 V not yet confirmed',{'haptic':7,'rugged':6},{}),
  ('Precision Microdrives 307-105',4.0,'est',{'haptic':8,'rugged':8},{}),
  ('Ø10 coin ERM (Robotistan / Direnc.net)',.6,'est',{'haptic':7,'rugged':6},{'infeasible':'does not fit the 7.5 mm slot (mechanical/v66 probe 40)'})],
 'drum_driver':[('TMC2300 StealthChop',3.42,'quote: DigiKey',{'quiet':9},{}),
  ('DRV8833 voltage-mode H-bridge',.6,'est',{'quiet':4},{'infeasible':'camera motion must not be felt (user requirement, v61 model)'})],
 'angle':[('TMAG5273 3D Hall (I2C)',.64,'quote: LCSC C3716049',{'read':9},{}),
  ('DRV5056 linear Hall (ADC)',.6,'est',{'read':7},{'infeasible':'needs one more GPIO: 36 > 35 (v63 pin budget)'})],
 'amp':[('MAX98357A',.50,'quote: LCSC C2682619',{'speech':8},{})],
 'speaker':[('generic IP67 12 x 8 mm micro speaker (CS12-00P43-02-1X class)',1.5,'est',{'speech':6,'rugged':7},{}),
  ('PUI LS401 AS01208MS-SC12-WP-R',5.41,'quote: findchips low qty-1',{'speech':8,'rugged':8},{})],
 'battery':[('270 mAh LiPo with PCM + NTC (named cell maker)',6.0,'est',{'battery':8,'rugged':8},{})],
 'vent':[('generic ePTFE adhesive vent',.5,'est',{'rugged':6},{}),('Gore VE80510',3.0,'est',{'rugged':9},{})],
 'enclosure':[('in-house resin print + PC window + Al frame + cast silicone',8.0,'est',{'rugged':5},{}),
  ('MJF PA12 body from a service bureau',28.0,'est',{'rugged':8},{})],
 'camera':[('off-the-shelf OV3660 24-pin FPC module',8.0,'quote: Electropeak 4.95 + 3 margin',{'read':7},{}),
  ('OV3660 + M5 FL2.9 lens custom 6x6 mm module (sample)',30.0,'est',{'read':8},{})],
 'fixed_parts':[('BQ25628, TPS63802, TPS62840, LDOs, load switches, level shift, ERM FET, stepper, gel/V-rings, keys',17.9,'est: v62 rows',{},{})]}
score=lambda o:sum(W[k]*v for k,v in o[3].items())
def total(parts_usd,cons):
    fixed=sum(v for _,v in FIXED)+(sum(v for _,v in CONSUMABLES)if cons else 0)
    imp=parts_usd+sum(v for _,v in FIXED)          # consumables are bought locally (v62 rule)
    ex=parts_usd+fixed+max(.05*imp,CUSTOMS_MIN)
    return round(ex*VAT*FX),round(ex,2)
slots=list(S)
feasible=[[i for i,o in enumerate(S[s])if not o[4].get('infeasible')]for s in slots]
def solve(cons,budget=BUDGET_TRY):
    best=None
    for c in product(*feasible):
        parts=sum(S[s][i][1]for s,i in zip(slots,c));tl,_=total(parts,cons)
        if tl>budget:continue
        key=(sum(score(S[s][i])for s,i in zip(slots,c)),-tl)
        if best is None or key>best[0]:best=(key,c,tl)
    if best is None:
        low=min(total(sum(S[s][i][1]for s,i in zip(slots,c)),cons)[0]for c in product(*feasible))
        return{'feasible':False,'cheapest_try_with_vat':low,'over_budget_try':low-budget}
    (sc,_),c,tl=best;pick=dict(zip(slots,c));parts=sum(S[s][i][1]for s,i in pick.items())
    up=[]
    for s in slots:
        a=S[s][pick[s]]
        for i,o in enumerate(S[s]):
            if i==pick[s] or o[4].get('infeasible'):continue
            extra=total(parts-a[1]+o[1],cons)[0]-tl;gain=score(o)-score(a)
            if gain>0:up.append({'slot':s,'option':o[0],'instead_of':a[0],'extra_try_with_vat':extra,'score_change':gain,'fits_budget':tl+extra<=budget})
    up.sort(key=lambda u:-u['score_change']/max(u['extra_try_with_vat'],1))
    return{'feasible':True,'budget_try':budget,'try_with_vat':tl,'usd_ex_vat':total(parts,cons)[1],'headroom_try':BUDGET_TRY-tl,'score':sc,
     'pick':{s:{'part':S[s][i][0],'usd':S[s][i][1],'basis':S[s][i][2]}for s,i in pick.items()},'next_upgrades':up}
# reproduce v66 (same parts, consumables from the workshop)
v66={'erm':0,'speaker':0,'camera':0,'gnss_lna':0,'modem_supply':0,'antennas':0,'vent':0,'enclosure':0}
v66_parts=sum(S[s][v66.get(s,0)][1]for s in slots)
v66_json=json.loads((R/'hardware/v10/research/v66-ucuz-yapim/cheap-build.json').read_text())
assert abs(total(v66_parts,False)[0]-v66_json['v66_full']['try_with_vat'])<=2,(total(v66_parts,False),v66_json['v66_full'])
res={'workshop_consumables':solve(False),'workshop_consumables_5pct_reserve':solve(False,round(BUDGET_TRY*.95)),'bought_consumables':solve(True),
 'bought_paste_flux_only':None}
# paste + flux bought, silicone kit / adhesives / coating / pogo pins from the workshop
_c=CONSUMABLES;CONSUMABLES=[_c[0]];res['bought_paste_flux_only']=solve(True);CONSUMABLES=_c
out={'status':'V67_BUDGET_10000_TRY','budget_try_with_vat':BUDGET_TRY,'fx_USD_TRY':FX,'weights':W,'v66_reproduced_try':total(v66_parts,False)[0],
 'cases':res,'infeasible_options':{f'{s}: {o[0]}':o[4]['infeasible']for s in slots for o in S[s]if o[4].get('infeasible')},
 'purchase_made':False,'physical_test':False}
(O/'budget-10k.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
for k,v in res.items():
    if not v['feasible']:print(f"\n== {k}: NOT feasible, cheapest {v['cheapest_try_with_vat']} TL (+{v['over_budget_try']})");continue
    print(f"\n== {k} (cap {v['budget_try']}): {v['try_with_vat']} TL (headroom to 10k {v['headroom_try']}), score {v['score']}")
    for s,p in v['pick'].items():print(f'  {s:13s} {p["part"]}')
    for u in v['next_upgrades'][:6]:print(f"  upgrade +{u['extra_try_with_vat']} TL  +{u['score_change']}  {u['option']}  fits={u['fits_budget']}")
