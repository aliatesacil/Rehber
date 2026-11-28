import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v72 PoC prototype from parts IN STOCK in Turkey on 2026-11-06, KDV dahil. Limit: about 3,000 TL.
'stok' = the shop page said in stock that day (schema.org availability InStock, or Trendyol 'Sepete Ekle'),
'est' = estimate. Nothing was ordered. Stock changes daily: check again on the order day."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v72-poc-stok';O.mkdir(parents=True,exist_ok=True)
LIMIT=3000.0
TY='Trendyol';RB='Robotistan';DN='Direnc.net';AK='Trendyol (Alkatronik)';LO='local'
# (item, qty, unit TL, shop, basis, optional)
B=[('ESP32-CAM + ESP32-CAM-MB USB-C programmer + 75 mm OV2640 (set)',1,1119.00,TY,'stok: Trendyol Noname p-1099656165, free shipping, "Son 1 Urun"; same set Hepsiburada 1,149 TL',False),
 ('MAX30102 pulse / SpO2 module',1,276.50,AK,'stok: Trendyol Alkatronik (another seller 179 TL)',False),
 ('Speaker 14 x 20 mm, 1 W 8 ohm',1,89.90,AK,'stok: Trendyol Alkatronik',False),
 ('SG90 9 g servo',1,82.94,RB,'stok: robotistan.com',False),
 ('PAM8403 amp',1,21.96,RB,'stok: robotistan.com',False),
 ('MPU6050 (GY-521)',1,121.98,RB,'stok: robotistan.com',False),
 ('Coin vibration motor 10 x 3 mm (13500 rpm at 3 V)',1,71.36,RB,'stok: robotistan.com',False),
 ('Slide switch IC206',1,6.28,RB,'stok: robotistan.com',False),
 ('Perfboard 10 x 10 cm',1,43.30,RB,'stok: robotistan.com',False),
 ('M2 x 8 screws',4,0.69,RB,'stok: robotistan.com',False),
 ('GY-NEO6MV2 GPS + patch antenna',1,246.39,RB,'stok: robotistan.com',True),
 ('3.7 V 400 mAh LiPo, protection circuit, 35 x 25 x 5',1,202.65,DN,'stok: direnc.net 16406',False),
 ('ADS1115 16-bit ADC module (keys + cell voltage)',1,145.18,DN,'stok: direnc.net',False),
 ('TP4056 USB-C charger',1,17.01,DN,'stok: direnc.net',False),
 ('LR9102 3.3 V 400 mA LDO',1,5.00,DN,'stok: direnc.net',False),
 ('1N5819 Schottky',1,1.57,DN,'stok: direnc.net',False),
 ('Small parts: 2 tact keys, MOSFET, resistors, caps, wire, JST',1,60.0,LO,'est',False),
 ('4 M2 heat-set inserts',1,50.0,LO,'est (not found in stock at these shops; M2 screws can self-tap into the posts instead)',False),
 ('3D-printed PETG case (~45 g) + hook-and-loop strap',1,100.0,LO,'est',False)]
SHIP={RB:100.0,DN:100.0,AK:50.0}   # est: each of these orders is below the shop's free-shipping limit (1,500 TL)
def total(with_opt=True):
    rows=[r for r in B if with_opt or not r[5]];goods=sum(n*u for _,n,u,_,_,_ in rows)
    shops={s for _,_,_,s,_,_ in rows};ship=sum(v for s,v in SHIP.items()if s in shops)
    by={s:round(sum(n*u for _,n,u,ss,_,_ in rows if ss==s),2)for s in sorted(shops)}
    return round(goods+ship,2),round(ship,2),by
tg,sg,bg=total(True);tn,sn,bn=total(False)
INS=next(n*u for i,n,u,_,_,_ in B if 'heat-set' in i)   # v73 (print-ready case): M2 x 8 self-tap into the posts, no inserts
stok=round(sum(n*u for _,n,u,_,b,_ in B if b.startswith('stok')),2);est=round(tg-stok,2)
out={'status':'V72_POC_STOCK_BUDGET','date':'2026-11-06','limit_try_with_vat':LIMIT,'all_parts_in_stock_except_est':True,
 'items':[{'item':i,'qty':n,'unit_try':u,'shop':s,'basis':b,'optional':o}for i,n,u,s,b,o in B],
 'with_gps':{'total_try':tg,'shipping_try_est':sg,'by_shop':bg,'margin_try':round(LIMIT-tg,2)},
 'without_gps':{'total_try':tn,'shipping_try_est':sn,'by_shop':bn,'margin_try':round(LIMIT-tn,2)},
 'in_stock_priced_try':stok,'estimated_try':est,
 'v73_print_ready':{'note':'case v73: lid screws self-tap, heat-set inserts not bought','with_gps_try':round(tg-INS,2),'without_gps_try':round(tn-INS,2)},
 'changes_from_v71':['ESP32-S3 N16R8 CAM (out of stock) + imported 75 mm camera -> ESP32-CAM set with a 75 mm OV2640 (ESP32, not S3)',
  'ADS1115 added: the ESP32-CAM has no free ADC1 pin for the key ladder and cell voltage',
  'MT3608 removed: SG90 and PAM8403 on the cell, LR9102 for 3.3 V','NEO-6M mini (out of stock) -> GY-NEO6MV2',
  'pager ERM (out of stock) -> 10 x 3 coin ERM','MAX30102 from Trendyol (out of stock at Direnc.net)','15 mm import speaker -> 14 x 20 mm local speaker',
  'case v72: 70 x 63 x 28 mm (board lengthwise so the 75 mm cable reaches)'],
 'physical_test':False,'ordered':False}
(O/'budget.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
for i,n,u,s,b,o in B:print(f'{n*u:8.2f}  {s:22s} {i}{"  (optional)" if o else ""}')
print('with GPS   ',tg,'TL  shipping est',sg,' margin',round(LIMIT-tg,2),bg)
print('without GPS',tn,'TL  shipping est',sn,' margin',round(LIMIT-tn,2))
print('in-stock priced',stok,' estimated',est)
print('v73 (no inserts): with GPS',round(tg-INS,2),' without GPS',round(tn-INS,2))
