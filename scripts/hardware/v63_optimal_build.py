import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v63: best parts for ONE full-feature bracelet within 12,000 TL (VAT included), and how they connect.

1. Selection (CP-SAT): one option per function slot; maximise the weighted quality score under the
   budget. Cost model = v62_single_unit.py (team assembly): per-unit parts + fixed lots + customs
   (max(5 %, 17 USD)) + 20 % VAT, 49.94 TL/USD. Scores are engineering judgement (0-10, per criterion),
   written next to each option so they can be argued with; prices are qty-1 ('quote' or 'est').
2. Integration: ESP32-S3FH4R2 pin assignment (CP-SAT) with boot-strap, deep-sleep wake (RTC GPIO),
   ADC1, in-package flash/PSRAM (GPIO26-32) and USB (GPIO19/20) rules; I2C address map.
No purchase, no hardware test."""
from pathlib import Path
import json,sys
from ortools.sat.python import cp_model
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v63-optimal-build';O.mkdir(exist_ok=True)
FX=49.94;VAT=1.2;BUDGET_TRY=12250;CUSTOMS_MIN=17.   # the level the user accepted (v62 full version: 12,247 TL)
FIXED=[('passives: minimum cut lots (~35 values)',10.),('main board 6-layer 50x50 class, 5 pcs (JLC)',7.),('3 small cards panelised',2.),
 ('FFC jumper (static link)',2.),('stencils',5.),('solder paste, flux',5.),('consumable packs: silicone kit, adhesives, coating, pogo pins',12.),
 ('shipping: one JLC/LCSC parcel + one marketplace parcel',25.)]
# Criteria and weights: what matters most to a blind user reading and walking with the device.
W={'read':5,'speech':3,'haptic':4,'nav':4,'health':2,'rugged':3,'battery':3,'quiet':4}
# slot -> options: (name, usd, basis, scores{criterion: 0-10}, extra{pins, ...}, note)
S={
 'host':[('ESP32-S3FH4R2 (4 MB flash, 2 MB PSRAM in package) + crystal + chip antenna',4.60,'quote: LCSC 3.99 + est .6',{'read':8},{},'2 MB PSRAM holds a QXGA JPEG with double buffering; quad PSRAM leaves GPIO33-37 free'),
  ('ESP32-S3R8 (8 MB octal PSRAM) + 8 MB flash',5.40,'est',{'read':9},{'pins_lost':5},'octal PSRAM takes GPIO33-37: pin budget fails (checked below)')],
 'cellular':[('nRF9151 LTE-M/NB-IoT + GNSS SiP + ST4SIM-200M eSIM',23.65,'quote 20.65 + est 3.0',{'nav':8},{},'full feature set kept: no phone needed')],
 'gnss_lna':[('none (nRF9151 internal LNA)',0.,'-',{'nav':6},{},''),('SKY65943-11 GNSS LNA + SAW',2.0,'est',{'nav':8},{},'better fixes between buildings, where a blind walker needs them most')],
 'modem_supply':[('nRF9151 straight from the battery',0.,'-',{'battery':6},{},'modem may drop out in the last ~5-10 % of charge'),
  ('TPS63811 buck-boost modem rail',2.2,'est',{'battery':8},{},'full battery usable for LTE bursts')],
 'antennas':[('generic LTE flex + GNSS chip antenna + u.FL',4.3,'est',{'nav':6},{},''),('branded LTE flex (Molex/Taoglas class) + GNSS chip + u.FL',7.8,'est',{'nav':8},{},'documented efficiency on a small ground plane')],
 'ppg':[('MAX30101 (red, IR, green)',11.70,'quote: LCSC ref',{'health':8},{},'green LED kept for wrist heart rate under motion'),
  ('MAX30102 (red, IR)',13.11,'quote: JLC/LCSC',{'health':7},{},'dearer and no green LED: dominated')],
 'accel':[('LIS2DW12',1.6,'est',{'haptic':8,'health':8},{},'1600 Hz mode needed for ERM calibration; wake on motion')],
 'erm':[('generic 3 V coin ERM (>= 11,000 rpm, tau <= 50 ms)',0.6,'est',{'haptic':7,'rugged':6},{},'tested spec: 0.4 % tone error after calibration'),
  ('Precision Microdrives 307-105',4.0,'est',{'haptic':8,'rugged':8},{},'documented life and start voltage')],
 'drum_driver':[('TMC2300 StealthChop',3.42,'quote: DigiKey',{'quiet':9},{'pins':4},'current-regulated sine microstepping: the v61 vibration model assumes it'),
  ('DRV8833 voltage-mode H-bridge',0.6,'est',{'quiet':4},{'pins':4,'violates':'camera motion must not be felt (user requirement, v61 model)'},'coarser current ripple: camera motion may be felt')],
 'angle':[('TMAG5273 3D Hall (I2C)',1.5,'est',{'read':9},{},''),('DRV5056 linear Hall (ADC)',0.6,'est',{'read':7},{'adc':1,'pins':1},'one axis; needs an ADC1 pin')],
 'amp':[('MAX98357A I2S class-D (WLCSP/TQFN)',2.6,'est',{'speech':8},{},'NS4168 rejected: SOP-8 does not fit')],
 'speaker':[('LS401 waterproof micro speaker',3.0,'est',{'speech':8,'rugged':8},{},''),('generic 10x15 micro speaker',1.2,'est',{'speech':6,'rugged':6},{},'water sealing comes from the duct ePTFE acoustic membrane; louder distortion')],
 'battery':[('270 mAh LiPo with PCM + NTC (named cell maker)',6.0,'est',{'battery':8,'rugged':8},{},'generic cells without documented PCM/NTC are excluded: wearable safety rule; BQ25628 TS input needs the NTC')],
 'vent':[('generic ePTFE adhesive vent',0.5,'est',{'rugged':6},{},''),('Gore VE80510',3.0,'est',{'rugged':9},{},'rated IP67 membrane')],
 'enclosure':[('in-house resin print + PC window + Al frame + cast silicone',8.0,'est',{'rugged':5},{},''),
  ('MJF PA12 body from a service bureau (+ same window, frame, silicone)',28.0,'est',{'rugged':8},{},'tougher for drop tests')],
 'camera':[('OV3660 + M5 FL2.9 lens, custom 6x6 mm module (sample)',30.0,'est',{'read':8},{},'only module that fits the drum')],
 'fixed_parts':[('BQ25628, TPS63802, TPS62840, LDOs, load switches, logic/level shift, ERM FET, stepper, gel/V-rings, keys',17.9,'est: v62 rows (5.3+4.0+1.5+0.4+2.5+3.0+1.2)',{},{},'common to every build')]}
fixed_usd=sum(v for _,v in FIXED)
cap_ex=BUDGET_TRY/VAT/FX                     # USD ex VAT
# customs: 5 % of imported vs the 17 USD minimum; at these totals 5 % < 17, checked after solving
m=cp_model.CpModel();x={}
for s,opts in S.items():
    for i,_ in enumerate(opts):x[s,i]=m.NewBoolVar(f'{s}{i}')
    m.AddExactlyOne(x[s,i]for i in range(len(opts)))
C=100                                        # cents
m.Add(sum(int(round(o[1]*C))*x[s,i]for s,opts in S.items()for i,o in enumerate(opts))<=int((cap_ex-fixed_usd-CUSTOMS_MIN)*C))
# pin budget: ESP32-S3FH4R2 has 35 usable GPIOs (38 minus USB 19/20 minus GPIO43); base need 35 (SIG below) + option extras
for s,opts in S.items():
    for i,o in enumerate(opts):
        if 'violates'in o[4]:m.Add(x[s,i]==0)   # hard requirements are not traded for score
m.Add(35+sum(o[4].get('pins_lost',0)*x[s,i]+(o[4].get('pins',0) if s=='angle' else 0)*x[s,i]for s,opts in S.items()for i,o in enumerate(opts))<=35)
score=lambda o:sum(W[k]*v for k,v in o[3].items())
m.Maximize(sum(score(o)*x[s,i]for s,opts in S.items()for i,o in enumerate(opts)))
sv=cp_model.CpSolver();sv.parameters.num_workers=1;sv.parameters.random_seed=0;st=sv.Solve(m);assert st==cp_model.OPTIMAL,sv.StatusName(st)
pick={s:next(i for i in range(len(o))if sv.Value(x[s,i]))for s,o in S.items()}
parts=sum(S[s][i][1]for s,i in pick.items())
customs=max(.05*(parts+fixed_usd),CUSTOMS_MIN);ex=parts+fixed_usd+customs
# value of each rejected upgrade: score gain per extra TL (for the user's own trade-offs)
alts=[]
for s,opts in S.items():
    a=opts[pick[s]]
    for i,o in enumerate(opts):
        if i!=pick[s]:alts.append({'pin_infeasible':bool(o[4].get('pins_lost')),'violates':o[4].get('violates'),'slot':s,'instead_of':a[0],'option':o[0],'extra_try_with_vat':round((o[1]-a[1])*VAT*FX),'score_change':score(o)-score(a),'note':o[5]})
# ---------- ESP32-S3FH4R2 pin assignment ----------
GPIO=list(range(0,22))+list(range(33,49))     # GPIO22-25 do not exist; 26-32 = in-package flash/PSRAM
FIXEDPIN={'USB_DM':19,'USB_DP':20}
STRAP={0:'high at boot (pull-up)',3:'JTAG source strap, floating ok',45:'low at boot (VDD_SPI 3.3 V)',46:'low at boot'}
# signal -> (kind, needs)  kinds: in/out/io; needs: rtc (deep-sleep wake), boot_low (must idle low with pull-down), boot_high_in (input pulled up)
SIG={**{f'CAM_D{i}':('in',set())for i in range(8)},'CAM_VSYNC':('in',set()),'CAM_HREF':('in',set()),'CAM_PCLK':('in',set()),'CAM_XCLK':('out',set()),
 'CAM_SDA':('io',set()),'CAM_SCL':('out',set()),'CAM_PWDN':('out',set()),'CAM_PWR_EN':('out',set()),
 'I2C_SDA':('io',set()),'I2C_SCL':('out',set()),'IRQ_SHARED':('in',{'rtc'}),
 'I2S_BCLK':('out',set()),'I2S_LRCK':('out',set()),'I2S_DOUT':('out',set()),
 'NRF_TXD':('out',{'no_boot_log'}),'NRF_RXD':('in',{'no_boot_log'}),'NRF_RTS':('out',set()),'NRF_CTS':('in',set()),'NRF_EN':('out',{'boot_low'}),'NRF_RESET':('out',set()),
 'TMC_STEP':('out',set()),'TMC_DIR':('out',set()),'TMC_EN':('out',{'boot_low'}),'TMC_UART':('io',{'no_boot_log'}),
 'ERM_PWM':('out',{'boot_low'}),'KEY_READ':('in',{'rtc','boot_high_in'}),'KEY_STOP':('in',{'rtc'})}
assert len(SIG)==35,len(SIG)
def allowed(sig,p):
    kind,need=SIG[sig]
    if p in FIXEDPIN.values():return False
    if 'rtc'in need and p>21:return False
    if p==43:return False                               # U0TXD drives the ROM log at reset: would back-feed an unpowered part; kept spare
    if 'no_boot_log'in need and p==44:return False
    if p==0:return 'boot_high_in'in need               # GPIO0 low at reset = download mode: only a pulled-up key
    if p in(45,46):return 'boot_low'in need             # must idle low: outputs held low by a pull-down
    if p==3:return kind=='in'                           # strap read only if eFuse selects it; camera input is safe
    return True
pm=cp_model.CpModel();y={}
pins=[p for p in GPIO if p not in FIXEDPIN.values()]
for s in SIG:
    for p in pins:
        if allowed(s,p):y[s,p]=pm.NewBoolVar(f'{s}_{p}')
    pm.AddExactlyOne(y[s,p]for p in pins if (s,p)in y)
for p in pins:pm.AddAtMostOne(y[s,p]for s in SIG if (s,p)in y)
# preferences: key on GPIO0 (hold READ at power-on = firmware download), strap pins used, camera bus on 33+ (near the drum FPC)
pref=[(y['KEY_READ',0],5)]+[(y[s,p],3)for s in('ERM_PWM','TMC_EN','NRF_EN')for p in(45,46)if (s,p)in y]+[(y[s,p],1)for s in SIG if s.startswith('CAM_')for p in pins if p>=33 and (s,p)in y]
pm.Maximize(sum(w*v for v,w in pref))
ps=cp_model.CpSolver();ps.parameters.num_workers=1;ps.parameters.random_seed=0;ps.parameters.max_deterministic_time=5.0;pst=ps.Solve(pm);assert pst in(cp_model.OPTIMAL,cp_model.FEASIBLE),ps.StatusName(pst)
pinmap={s:next(p for p in pins if (s,p)in y and ps.Value(y[s,p]))for s in SIG}|FIXEDPIN
free=[p for p in GPIO if p not in pinmap.values()]
# independent re-check of the assignment
assert len(set(pinmap.values()))==len(pinmap)
for s,p in pinmap.items():
    assert not 26<=p<=32 and p in GPIO
    if s in SIG:assert allowed(s,p),(s,p)
I2C={'main bus (I2C_SDA/SCL, 400 kHz)':{'MAX30101':'0x57','LIS2DW12':'0x19','TMAG5273':'0x35','BQ25628':'0x6A'},'camera bus (CAM_SDA/SCL, SCCB)':{'OV3660':'0x3C'}}
addrs=[a for b in I2C.values()for a in b.values()];assert len(addrs)==len(set(addrs))
out={'status':'V63_OPTIMAL_BUILD','budget_try_with_vat':BUDGET_TRY,'weights':W,
 'selection':{s:{'part':S[s][i][0],'usd':S[s][i][1],'basis':S[s][i][2],'note':S[s][i][5]}for s,i in pick.items()},
 'cost':{'parts_usd':round(parts,2),'fixed_usd':fixed_usd,'customs_usd':round(customs,2),'total_ex_vat_usd':round(ex,2),
  'total_ex_vat_try':round(ex*FX),'total_with_vat_try':round(ex*VAT*FX),'headroom_try':round(BUDGET_TRY-ex*VAT*FX)},
 'score':sum(score(S[s][i])for s,i in pick.items()),'rejected_options':alts,
 'pins':{'map':dict(sorted(pinmap.items(),key=lambda kv:kv[1])),'free':free,'strap_rules':STRAP,
  'rules':['GPIO26-32 = in-package flash/PSRAM','GPIO19/20 = USB (charging cradle data, firmware, debug)','wake sources on RTC GPIO 0-21',
   'shared open-drain IRQ (MAX30101, LIS2DW12, TMAG5273, BQ25628 INT) -> read status registers','GPIO43 (ROM log TX at reset) left spare; GPIO44 not used for nRF/TMC links']},
 'i2c':I2C,'physical_test':False}
(O/'optimal-build.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
print(json.dumps(out['cost']),'score',out['score'])
for s,v in out['selection'].items():print(f"{s:13s} {v['usd']:6.2f}  {v['part']}")
print('pins used',len(pinmap),'free',free)
