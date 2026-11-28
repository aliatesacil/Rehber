import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v71 PoC prototype: whole-prototype budget, KDV dahil, limit 3,000 TL.
'shop' = price read on the shop page on 2026-11-06 (KDV dahil), 'est' = estimate. Nothing was ordered.
Most parts come from one shop (Direnc.net), which ships free at 1,500 TL or more."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v71-poc-3000';O.mkdir(parents=True,exist_ok=True)
LIMIT=3000.0;FREE_SHIP=1500.0;SHIP_FEE=90.0   # SHIP_FEE: est, paid only if the Direnc.net order is below 1,500 TL
D='direnc.net';I='import (one small parcel)';L='local'
# (item, qty, unit TL, store, basis, optional)
B=[('ESP32-S3 N16R8 CAM board (OV2640 in the box)',1,786.40,D,'shop: direnc.net, ESP32-S3 N16R8 OV2640 WiFi-Bluetooth Kamera Board',False),
 ('SG90 9 g micro servo (drum +/-45 deg)',1,90.50,D,'shop: direnc.net SG90 9G Servo Motor Mini (Robotistan 82.94)',False),
 ('MT3608 boost module, 5 V for the servo',1,39.32,D,'shop: direnc.net MT3608 2A',False),
 ('PAM8403 class-D amp, 18.5 x 21.1 mm',1,16.56,D,'shop: direnc.net PAM8403 HW-104',False),
 ('TP4056 USB-C charger',1,17.01,D,'shop: direnc.net',False),
 ('LR9102 3.3 V 400 mA LDO',1,5.00,D,'shop: direnc.net',False),
 ('MPU6050 (GY-521) accelerometer',1,103.80,D,'shop: direnc.net',False),
 ('MAX30102 pulse / SpO2 module',1,103.44,D,'shop: direnc.net (OUT OF STOCK on 2026-11-06)',False),
 ('3.7 V 400 mAh LiPo, protection circuit, 35 x 25 x 5 mm',1,202.65,D,'shop: direnc.net Power-Xtra 16406 ("Devreli, Kablolu")',False),
 ('Pager vibration motor 6.7 x 14.5 mm, 14000 rpm at 3 V',1,27.83,D,'shop: direnc.net Titresim Motoru (Tilt Motor)',False),
 ('NEO-6M mini GPS module',1,411.35,D,'shop: direnc.net Neo-6m Arduino Shield Mini Gps Modulu (Robotistan GY-NEO6MV2 246.39, larger)',True),
 ('Small parts: 2 tact keys, slide switch, MOSFET, Schottky, resistors, perfboard, wire, JST',1,120.0,D,'est',False),
 ('OV2640 camera with 75 mm FPC + 15 mm 8 ohm speaker',1,450.0,I,'est: ~7 USD goods+postage abroad, plus Turkish import tax (no duty-free limit since Feb 2026); range 300-600; not needed if the boxed camera already has a 75 mm cable',False),
 ('4 M2 heat-set inserts + 4 M2 x 6 screws',1,50.0,L,'est',False),
 ('3D-printed PETG case + hook-and-loop strap',1,100.0,L,'est',False)]
def total(with_opt=True):
    rows=[r for r in B if with_opt or not r[5]]
    direnc=sum(n*u for _,n,u,s,_,_ in rows if s==D);ship=0.0 if direnc>=FREE_SHIP else SHIP_FEE
    return round(sum(n*u for _,n,u,_,_,_ in rows)+ship,2),round(direnc,2),ship
t_gps,dir_gps,ship_gps=total(True);t_nogps,dir_nogps,ship_nogps=total(False)
shop=round(sum(n*u for _,n,u,_,b,_ in B if b.startswith('shop')),2);est=round(t_gps-shop-ship_gps,2)
out={'status':'V71_POC_BUDGET','date':'2026-11-06','limit_try_with_vat':LIMIT,
 'items':[{'item':i,'qty':n,'unit_try':u,'store':s,'basis':b,'optional':o}for i,n,u,s,b,o in B],
 'with_gps':{'total_try':t_gps,'direnc_order_try':dir_gps,'shipping_try':ship_gps,'under_limit':t_gps<=LIMIT,'margin_try':round(LIMIT-t_gps,2)},
 'without_gps':{'total_try':t_nogps,'direnc_order_try':dir_nogps,'shipping_try':ship_nogps,'under_limit':t_nogps<=LIMIT,'margin_try':round(LIMIT-t_nogps,2)},
 'shop_verified_try':shop,'estimated_try':est,
 'worst_case_with_gps_try':round(t_gps+150+80,2),   # import parcel at 600 instead of 450, small parts at 200 instead of 120
 'changes_from_v70':['AFRC D1602 (import, ~950 TL with tax) -> SG90 + MT3608 5 V boost (case v71: 70 mm long, servo hood on the lid)',
  'MAX98357A I2S amp (not sold locally) -> PAM8403 analog amp fed by ESP32-S3 PDM/sigma-delta output + RC filter',
  'ADXL345 (246-270 TL) -> MPU6050 (103.80 TL)','BN-180 GPS (not sold locally) -> NEO-6M mini','602030 LiPo -> 400 mAh 35 x 25 x 5 mm protected LiPo',
  'coin ERM (second shop) -> pager ERM from the same shop'],
 'physical_test':False,'ordered':False}
(O/'budget.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
for i,n,u,s,b,o in B:print(f'{n*u:8.2f}  {i}{"  (optional)" if o else ""}  [{b.split(":")[0]}]')
print('with GPS',t_gps,'TL (Direnc.net order',dir_gps,'shipping',ship_gps,') margin',round(LIMIT-t_gps,2))
print('without GPS',t_nogps,'TL (Direnc.net order',dir_nogps,'shipping',ship_nogps,') margin',round(LIMIT-t_nogps,2))
print('shop-verified',shop,'estimated',est,'worst case with GPS',out['worst_case_with_gps_try'])
