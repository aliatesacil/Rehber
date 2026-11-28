import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v64 ESP32-S3 host board: cost of having it made with all its parts (JLC fab + JLC standard PCBA).
JLC standard PCBA assembles at least 2 boards, so the order is: 5 bare boards, 2 assembled.
Prices: 'quote' = seen at a distributor (v62/v65 records), 'est' = estimate. No order was placed.
The board is NOT ready to order (no copper routing, TMC2300 pads unassigned): this is the price it
will cost once it is."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v64-esp32-host'
FX=49.94;VAT=1.2;ASSEMBLED=2
PARTS=[('U1','ESP32-S3FH4R2',1,3.99,'quote: LCSC C3013940'),('Y1','40 MHz crystal 2016',1,.25,'est'),('AE1','Johanson 2450AT18A100',1,.60,'est'),
 ('U2','nRF9151-LACA-R7',1,20.65,'quote: findchips qty 1; DigiKey EU 17.43 EUR'),('U3','ST4SIM-200M eSIM (MFF2)',1,3.00,'est; stock risk (v65)'),
 ('U6','TMC2300-LA',1,3.42,'quote: DigiKey'),('U7','TMAG5273A1',1,.64,'quote: LCSC C3716049'),('U8','LIS2DW12',1,1.50,'est: DigiKey (LCSC C189624 0.36 but no stock)'),
 ('U9','MAX98357AEWL+T',1,.50,'quote: LCSC C2682619 (WLP)'),('U4,U5','TPS7A02 X2SON (2.8 V, 1.5 V)',2,.50,'est'),
 ('J2,J3','MHF4 u.FL receptacle',2,.40,'est'),('J4','Molex 503480-2400 24p FPC',1,1.20,'est'),('LS1','PUI AS01208MS-SC12-WP-R speaker',1,5.90,'quote range 5.41-6.34 (v65)'),
 ('Q1','N-MOSFET SOT-883',1,.10,'est'),('D1','Schottky 0402',1,.05,'est')]
PASSIVES=('~45 R/C (15 values), minimum cut-tape lots, shared by the order',6.0,'est (v66)')
FAB=[('6-layer 0.8 mm, ENIG, free via-in-pad (WLP/LGA escape), 5 pcs, JLC',30.0,'est: JLC lists 4-layer stackups 0.8-2.0 mm; 0.6 mm not offered; 4-layer via-in-pad is a paid option'),
 ('stencil',7.0,'est')]
PCBA=[('JLC standard PCBA setup/engineering',25.0,'est'),('extended-part fees (~12 types x 3 USD)',36.0,'est'),
 ('joint fee (~1100 joints/board)',.0017*1100*ASSEMBLED,'est: 0.0017 USD/joint'),('X-ray / BGA-LGA handling allowance',10.0,'est')]
SHIP=25.0;CUSTOMS_MIN=17.0
parts1=sum(n*u for _,_,n,u,_ in PARTS)
order_parts=ASSEMBLED*parts1+PASSIVES[1]
fab=sum(v for _,v,_ in FAB);pcba=sum(v for _,v,_ in PCBA)
goods=order_parts+fab+pcba;customs=max(.05*goods,CUSTOMS_MIN)
order=goods+SHIP+customs;per=order/ASSEMBLED
t=lambda usd:round(usd*FX)
out={'status':'V64_FAB_COST','board_ready_to_order':False,'blocking':['no copper routing: 0 tracks, 247 unconnected','TMC2300 (U6) pads unassigned (pin table not verified)',
  'ESP32-S3 QFN56 pin table and TPS7A02 pinout marked REVIEW','0.6 mm 4-layer not in JLC stackups: use 0.8 mm (CAD height check needed) or ask JLC'],
 'parts_per_board':[{'ref':r,'part':p,'qty':n,'usd':u,'basis':b}for r,p,n,u,b in PARTS],'parts_per_board_usd':round(parts1,2),
 'passives':{'item':PASSIVES[0],'usd':PASSIVES[1],'basis':PASSIVES[2]},'fab':[{'item':i,'usd':v,'basis':b}for i,v,b in FAB],'pcba':[{'item':i,'usd':round(v,2),'basis':b}for i,v,b in PCBA],
 'order':{'bare_boards':5,'assembled':ASSEMBLED,'parts_usd':round(order_parts,2),'fab_usd':fab,'pcba_usd':round(pcba,2),'shipping_usd':SHIP,'customs_usd':round(customs,2),
  'total_usd_ex_vat':round(order,2),'total_try_ex_vat':t(order),'total_try_with_vat':t(order*VAT)},
 'per_assembled_board':{'usd_ex_vat':round(per,2),'try_ex_vat':t(per),'try_with_vat':t(per*VAT)},
 'fx_USD_TRY':FX,'physical_test':False}
(O/'fab-cost.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
print('parts/board',round(parts1,2),'| order: parts',round(order_parts,2),'fab',fab,'pcba',round(pcba,2),'ship',SHIP,'customs',round(customs,2))
print('order total',round(order,2),'USD =',t(order),'TL ex VAT,',t(order*VAT),'TL with VAT; per assembled board',t(per*VAT),'TL with VAT')
