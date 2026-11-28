#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Rebuild KiCad schematic and placed board from one electrical definition.
Run with KiCad 9 pcbnew available; then route_board.py. No external Python packages.
"""
import os, re, json, uuid, csv, sys
from pathlib import Path
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2]; GPS='--gnss' in sys.argv
OUT=ROOT/'hardware'/('gnss' if GPS else ''); OUT.mkdir(parents=True,exist_ok=True)
LIB=Path(os.environ.get('KICAD9_SYMBOL_DIR','/usr/share/kicad/symbols'))
FP=Path(os.environ.get('KICAD9_FOOTPRINT_DIR','/usr/share/kicad/footprints'))
uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'rehber-v1/'+s))
def parse(s):
 ts=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s); stack=[]; result=[]
 for t in ts:
  if t=='(': stack.append([])
  elif t==')':
   v=stack.pop()
   if stack:stack[-1].append(v)
   else:result.append(v)
  else:stack[-1].append(json.loads(t) if t.startswith('"') else t)
 return result[0]
def emit(x):
 if isinstance(x,list):
  parts=[str(x[0])]
  for i,item in enumerate(x[1:],1):
   if not isinstance(item,list) and ((x[0] in ('symbol','name','number') and i==1) or (x[0]=='property' and i in (1,2))):parts.append(json.dumps(str(item),ensure_ascii=False))
   else:parts.append(emit(item))
  return '('+' '.join(parts)+')'
 if re.fullmatch(r'-?\d+(\.\d+)?',str(x)) or x in ('yes','no','default','background','outline','none','input','output','bidirectional','power_in','power_out','passive','no_connect','line','inverted','left','right','top','bottom','center'):return str(x)
 return json.dumps(str(x),ensure_ascii=False)
def children(x,k):return [a for a in x if isinstance(a,list) and a and a[0]==k]
def child(x,k):return children(x,k)[0]
def symbol(libid):
 lib,name=libid.split(':'); source_name='SAM-M8Q' if name=='SAM-M10Q' else name; src=parse((LIB/(lib+'.kicad_sym')).read_text())
 matches=[a for a in children(src,'symbol') if a[1]==source_name]
 assert matches, libid
 s=matches[0]
 if children(s,'extends'):
  import copy
  base=copy.deepcopy(symbol(lib+':'+child(s,'extends')[1]))
  base[1]=libid
  for unit in children(base,'symbol'): unit[1]=unit[1].replace(unit[1].rsplit('_',2)[0],name,1)
  base=[a for a in base if not (isinstance(a,list) and a and a[0]=='property')]+children(s,'property')
  s=base
 if name=='SAM-M10Q':
  for unit in children(s,'symbol'):unit[1]=unit[1].replace('SAM-M8Q','SAM-M10Q')
  for prop in children(s,'property'):
   if prop[1]=='Value':prop[2]='SAM-M10Q'
   if prop[1]=='Datasheet':prop[2]='https://content.u-blox.com/sites/default/files/documents/SAM-M10Q_DataSheet_UBX-22013293.pdf'
   if prop[1]=='Description':prop[2]='SAM-M10Q GNSS antenna module; M8Q-compatible land pattern'
 s[1]=libid;return s
# All dimensions in mm; board origin (100,100). Front view, USB toward top.
B=p.BOARD(); B.SetCopperLayerCount(2)
B.GetDesignSettings().SetBoardThickness(p.FromMM(1.0))
nets={}
def net(n):
 if n not in nets:
  nets[n]=p.NETINFO_ITEM(B,n);B.Add(nets[n])
 return nets[n]
components=[]
def add(ref,value,lib,foot,pins,xy,sch,rot=0):
 f=p.FootprintLoad(str(FP/(foot.split(':')[0]+'.pretty')),foot.split(':')[1]) if not foot.startswith('Rehber:') else p.FootprintLoad(str(OUT/'Rehber.pretty'),foot.split(':')[1])
 assert f,foot
 f.SetReference(ref);f.SetValue(value);f.SetPosition(p.VECTOR2I(p.FromMM(100+xy[0]),p.FromMM(100+xy[1])));f.SetOrientationDegrees(rot)
 f.SetPath(p.KIID_PATH('/'+uid('sheet')+'/'+uid(ref)))
 for pad in f.Pads():
  n=pins.get(pad.GetNumber());
  if n:pad.SetNet(net(n))
 f.Reference().SetTextSize(p.VECTOR2I(p.FromMM(.8),p.FromMM(.8)));f.Reference().SetTextThickness(p.FromMM(.12));f.Reference().SetVisible(False);f.Value().SetVisible(False)
 B.Add(f)
 components.append(dict(ref=ref,value=value,lib=lib,footprint=foot,pins=pins,xy=xy,sch=sch,rotation=rot))
 return f
(OUT/'Rehber.pretty').mkdir(exist_ok=True)
# Socket/header mounting avoids undocumented underside castellated pad geometry.
mod=['(footprint "XIAO_2x7_Socket" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr through_hole)',
 '(fp_rect (start -8.9 -10.5) (end 8.9 10.5) (stroke (width .15) (type default)) (fill none) (layer "F.SilkS"))',
 '(fp_rect (start -9.3 -11) (end 9.3 11) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_text reference "U1" (at 0 -8) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))',
 '(fp_text value "XIAO nRF52840" (at 0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness .15))))']
for i in range(7):
 for pin,x in [(i+1,-7.62),(14-i,7.62)]:
  mod.append(f'(pad "{pin}" thru_hole {"rect" if pin==1 else "circle"} (at {x} {-7.62+2.54*i:.2f}) (size 1.8 1.8) (drill 1) (layers "*.Cu" "*.Mask"))')
mod.append(')');(OUT/'Rehber.pretty/XIAO_2x7_Socket.kicad_mod').write_text('\n'.join(mod))
# Wire terminals with 2 mm pitch; no assumed connector polarity standard.
mod=['(footprint "Wire_2" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr through_hole)',
 '(fp_text reference "J" (at 0 -2) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',
 '(fp_text value "Wire" (at 0 2) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))',
 '(fp_rect (start -2 -1.1) (end 2 1.1) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(pad "1" thru_hole rect (at -1 0) (size 1.5 1.5) (drill .8) (layers "*.Cu" "*.Mask"))',
 '(pad "2" thru_hole circle (at 1 0) (size 1.5 1.5) (drill .8) (layers "*.Cu" "*.Mask")))']
(OUT/'Rehber.pretty/Wire_2.kicad_mod').write_text('\n'.join(mod))
R='Resistor_SMD:R_0805_2012Metric';C='Capacitor_SMD:C_0805_2012Metric';Q='Package_TO_SOT_SMD:SOT-23';J='Rehber:Wire_2'
if not GPS:
 add('J1','BATTERY 1S protected','Connector:Conn_01x02_Pin',J,{'1':'BAT_RAW','2':'GND'},(4,27),(28,35))
 add('F1','MF-NSMF050-2 0.5A','Device:Polyfuse','Fuse:Fuse_1206_3216Metric',{'1':'BAT_RAW','2':'BAT_FUSED'},(3,31),(63,35),90)
 add('SW1','JS102011SAQN ON/OFF','Switch:SW_SPDT','Button_Switch_SMD:SW_SPDT_CK_JS102011SAQN',{'1':'VBAT','2':'BAT_FUSED','3':None},(5,19),(100,35),90)
 add('J2','XIAO BAT solder wires','Connector:Conn_01x02_Pin',J,{'1':'VBAT','2':'GND'},(8,7),(140,35))
 add('U2','MCP1700T-3002E/TT','Regulator_Linear:MCP1700x-300xxTT',Q,{'1':'GND','2':'VMOTOR','3':'VBAT'},(21,30),(55,67))
 add('C1','1uF 10V X7R','Device:C',C,{'1':'VBAT','2':'GND'},(17,29),(25,66))
 add('C2','1uF 10V X7R','Device:C',C,{'1':'VMOTOR','2':'GND'},(25,29),(90,66))
 add('C3','47uF 10V X5R','Device:C','Capacitor_SMD:C_1210_3225Metric',{'1':'VMOTOR','2':'GND'},(21,35),(125,66))
 # Custom module symbol pins follow Seeed top-view numbering (not MCU pin numbers).
 xiao=['symbol','Rehber:XIAO_nRF52840',['pin_names',['offset','0.5']],['in_bom','yes'],['on_board','yes'],['property','Reference','U',['at','0','13','0'],['effects',['font',['size','1.27','1.27']]]],['property','Value','XIAO_nRF52840',['at','0','-13','0'],['effects',['font',['size','1.27','1.27']]]]]
 graphics=['symbol','XIAO_nRF52840_0_1',['rectangle',['start','-10','11'],['end','10','-11'],['stroke',['width','0.254'],['type','default']],['fill',['type','background']]]]
 pinpart=['symbol','XIAO_nRF52840_1_1']
 for i in range(7):
  for num,name,x,angle,kind in [(i+1,'D'+str(i),-15.24,0,'bidirectional'),(14-i,['5V_USB','GND','3V3','D10','D9','D8','D7'][i],15.24,180,'power_out' if i in (0,2) else 'power_in' if i==1 else 'bidirectional')]:
   pinpart.append(['pin',kind,'line',['at',str(x),str(7.62-i*2.54),str(angle)],['length','5.24'],['name',name,['effects',['font',['size','1','1']]]],['number',str(num),['effects',['font',['size','1','1']]]]])
 xiao += [graphics,pinpart]
 add('U1','Seeed XIAO nRF52840 (non-Sense)','Rehber:XIAO_nRF52840','Rehber:XIAO_2x7_Socket',{'1':'MOTOR_L','2':'MOTOR_R','3':'BUTTON_READ','4':'USB_SENSE','5':None,'6':None,'7':'GPS_RX','8':'GPS_TX','9':'BUTTON_STOP','10':None,'11':'GPS_EN','12':None,'13':'GND','14':'USB5V'},(21,11),(230,40))
 add('R5','1M 1%','Device:R',R,{'1':'USB5V','2':'USB_SENSE'},(35,7),(195,82))
 add('R6','1M 1%','Device:R',R,{'1':'USB_SENSE','2':'GND'},(35,11),(230,82))
 add('C6','10nF 10V','Device:C',C,{'1':'USB_SENSE','2':'GND'},(35,15),(265,82))
 for n,x,y,schemy,control,drain,gate in [(1,9,36,110,'MOTOR_L','DRAIN_L','GATE_L'),(2,33,36,157,'MOTOR_R','DRAIN_R','GATE_R')]:
  add('Q'+str(n),'AO3400A','Transistor_FET:Q_NMOS_GSD',Q,{'1':gate,'2':'GND','3':drain},(x,y),(90,schemy))
  add('R'+str(n),'100R','Device:R',R,{'1':control,'2':gate},(x-4,y-1),(28,schemy),90)
  add('R'+str(n+2),'100k','Device:R',R,{'1':gate,'2':'GND'},(x,y+4),(60,schemy))
  add('D'+str(n),'SS14','Device:D_Schottky','Diode_SMD:D_SMA',{'1':'VMOTOR','2':drain},(x+2,y-8),(125,schemy))
  add('J'+str(n+2),'MOTOR '+('LEFT' if n==1 else 'RIGHT'),'Connector:Conn_01x02_Pin',J,{'1':'VMOTOR','2':drain},(x+1,y-12),(168,schemy))
  add('C'+str(n+3),'100nF 10V','Device:C',C,{'1':'VMOTOR','2':drain},(x+5,y-3),(203,schemy))
 add('SW2','READ / REPEAT','Switch:SW_Push','Button_Switch_SMD:SW_SPST_TL3342',{'1':'BUTTON_READ','2':'GND'},(11,46),(248,112))
 add('SW3','STOP','Switch:SW_Push','Button_Switch_SMD:SW_SPST_TL3342',{'1':'BUTTON_STOP','2':'GND'},(31,46),(248,155))
 add('J5','GNSS cable to J6','Connector:Conn_01x05_Pin','Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical',{'1':'VBAT','2':'GND','3':'GPS_EN','4':'GPS_TX','5':'GPS_RX'},(15.92,40.5),(176,35),90)
else:
 # SAM-M10Q is pin/land compatible with SAM-M8Q (u-blox integration manual appendix A).
 add('U3','SAM-M10Q-00B','RF_GPS:SAM-M10Q','RF_GPS:ublox_SAM-M8Q',dict({str(n):'GND' for n in [1,4,5,6,10,11,15,16,20]},**{'2':'GPS_3V3','17':'GPS_3V3','13':'GPS_TX','14':'GPS_RX'}),(25,25),(210,65))
 add('U4','AP2112K-3.3TRG1','Regulator_Linear:AP2112K-3.3','Package_TO_SOT_SMD:SOT-23-5',{'1':'VBAT','2':'GND','3':'GPS_EN','4':None,'5':'GPS_3V3'},(26.9,6),(90,55))
 add('J6','To main J5: straight 1:1 cable','Connector:Conn_01x05_Pin','Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical',{'1':'VBAT','2':'GND','3':'GPS_EN','4':'GPS_TX','5':'GPS_RX'},(18,46),(30,50),90)
 add('R7','100k','Device:R',R,{'1':'GPS_EN','2':'GND'},(10,6),(40,110))
 add('C7','1uF 10V X7R','Device:C',C,{'1':'VBAT','2':'GND'},(21,6),(85,110),90)
 add('C8','1uF 10V X7R','Device:C',C,{'1':'GPS_3V3','2':'GND'},(34,6),(130,110),90)
 add('C9','100nF 10V','Device:C',C,{'1':'GPS_3V3','2':'GND'},(15,21),(175,110))
 add('C10','100nF 10V','Device:C',C,{'1':'GPS_3V3','2':'GND'},(26.9,15),(220,110))
# Real copper keepout under and beyond antenna, including battery/mechanical warning.
if not GPS:
 z=p.ZONE(B);z.SetIsRuleArea(True);z.SetLayerSet(p.LSET.AllCuMask());z.SetDoNotAllowCopperPour(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowPads(True);z.SetDoNotAllowFootprints(False)
 z.Outline().NewOutline()
 for a,b in [(15,18.8),(27,18.8),(27,25.5),(15,25.5)]:z.Outline().Append(p.FromMM(100+a),p.FromMM(100+b))
 B.Add(z)
width,height=(50,50) if GPS else (42,51)
for a,b in [((0,0),(width,0)),((width,0),(width,height)),((width,height),(0,height)),((0,height),(0,0))]:
 l=p.PCB_SHAPE();l.SetShape(p.SHAPE_T_SEGMENT);l.SetStart(p.VECTOR2I(p.FromMM(100+a[0]),p.FromMM(100+a[1])));l.SetEnd(p.VECTOR2I(p.FromMM(100+b[0]),p.FromMM(100+b[1])));l.SetLayer(p.Edge_Cuts);l.SetWidth(p.FromMM(.05));B.Add(l)
silk=[('GPS v0.2 SKY SIDE',25,3,1),('1+ 2- 3EN 4TX 5RX',25,49,.8)] if GPS else [('REHBER v0.2',21,26.5,.8),('READ',11,50,.8),('STOP',31,50,.8),('BAT+ -',4,25,.8),('L+ -',9,22,.8),('R+ -',34,22,.8),('USB',21,4,.8),('NO METAL',21,23,.8)]
for s,x,y,size in silk:
 t=p.PCB_TEXT(B);t.SetText(s);t.SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)));t.SetTextSize(p.VECTOR2I(p.FromMM(size),p.FromMM(size)));t.SetTextThickness(p.FromMM(.12));t.SetLayer(p.F_SilkS);B.Add(t)
if '--schematic-only' not in sys.argv:p.SaveBoard(str(OUT/'rehber.kicad_pcb'),B)
# Native self-contained schematic, labels on short stubs; no external library needed to open.
libsyms={c['lib']:(xiao if c['lib'].startswith('Rehber:') else symbol(c['lib'])) for c in components}
fx='(effects (font (size 1 1)))'; sheet=uid('sheet')
sch=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {sheet}) (paper "A4")',
 '(title_block (title "REHBER — Accessible wristband / prototype v0.2") (date "2026-10-01") (rev "0.2") (company "Open prototype — bench validation required"))',
 '(lib_symbols '+'\n'.join(emit(s) for s in libsyms.values())+')']
for c in components:
 ref=c['ref'];sx,sy=[round(v/1.27)*1.27 for v in c['sch']];su=uid(ref);s=libsyms[c['lib']]
 sch.append(f'(symbol (lib_id "{c["lib"]}") (at {sx} {sy} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {su})')
 for name,val,dy,hidden in [('Reference',ref,-24 if GPS and ref=='U3' else -16,False),('Value',c['value'],-21 if GPS and ref=='U3' else -13,False),('Footprint',c['footprint'],0,True)]:
  effects='(effects (font (size 1 1))'+(' (hide yes)' if hidden else '')+')'
  sch.append(f'(property "{name}" {json.dumps(val)} (at {sx} {sy+dy} 0) {effects})')
 sch.append(f'(instances (project "rehber" (path "/{sheet}" (reference "{ref}") (unit 1)))) )')
 drawn=set()
 for unit in children(s,'symbol'):
  for pin in children(unit,'pin'):
   num=child(pin,'number')[1]; at=child(pin,'at');px=sx+float(at[1]);py=sy-float(at[2]);angle=int(at[3]);n=c['pins'].get(num)
   if n is None:sch.append(f'(no_connect (at {px} {py}) (uuid {uid(ref+num+"nc")}))');continue
   if (px,py,n) in drawn:continue
   drawn.add((px,py,n))
   dx,dy={0:(-3.81,0),180:(3.81,0),90:(0,3.81),270:(0,-3.81)}[angle];ex=px+dx;ey=py+dy
   sch.append(f'(wire (pts (xy {px} {py}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {uid(ref+num+"wire")}))')
   if GPS and ref=='U3' and num=='2':
    sch.append(f'(wire (pts (xy {ex} {ey}) (xy {ex-2.54} {ey})) (stroke (width 0) (type default)) (uuid {uid(ref+num+"join")}))')
    continue
   # Local net labels all face right; labels on vertical pins offset naturally.
   sch.append(f'(label "{n}" (at {ex} {ey} 0) {fx} (uuid {uid(ref+num+"label")}))')
# Power flags at battery and ground: connector supplied, not driven by another IC.
flag=symbol('power:PWR_FLAG');sch[2]=sch[2][:-1]+' '+emit(flag)+')'
for i,(n,x) in enumerate([('VBAT',23),('GND',65)]):
 ref='#FLG0'+str(i+1);u=uid(ref);x=round(x/1.27)*1.27
 sch.append(f'(symbol (lib_id "power:PWR_FLAG") (at {x} 173.99 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {u}) (property "Reference" "{ref}" (at {x} 167 0) (effects (font (size 1 1)) (hide yes))) (property "Value" "PWR_FLAG" (at {x} 169 0) {fx}) (instances (project "rehber" (path "/{sheet}" (reference "{ref}") (unit 1)))))')
 sch.append(f'(label "{n}" (at {x} 173.99 0) {fx} (uuid {uid(ref+"label")}))')
notes=[('GPS daughterboard: 50x50 mm. Antenna faces sky; ground faces skin.',23,180),('J6 to main J5: 1=VBAT, 2=GND, 3=EN, 4=GPS TX, 5=GPS RX. Cable <=100 mm.',23,185),('V_BCKP left open. Power is off when idle. Plastic cover >=5 mm above patch.',23,190)] if GPS else [('Battery: protected 1S 500mAh. Charge ON, USB-C on XIAO. Motors inhibited while USB present.',23,180),('J2 wires go to underside BAT+ / BAT- pads of XIAO. Never connect battery to 3V3 or 5V.',23,185),('Motor + at pin 1; SS14 cathode at VMOTOR. Left/right motors physically separated on strap.',23,190)]
for t,x,y in notes:
 sch.append(f'(text "{t}" (at {x} {y} 0) (effects (font (size .9 .9)) (justify left)) (uuid {uid(t)}))')
sch.append('(embedded_fonts no))');(OUT/'rehber.kicad_sch').write_text('\n'.join(sch))
(OUT/'rehber.kicad_pro').write_text(json.dumps({'meta':{'filename':'rehber.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.2,'min_track_width':.25,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_copper_edge_clearance':.3}}},'net_settings':{'classes':[{'name':'Default','clearance':.2,'track_width':.3,'via_diameter':.65,'via_drill':.3}]}} ,indent=2))
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Rehber") (type "KiCad") (uri "${KIPRJMOD}/Rehber.pretty") (options "") (descr "Rehber local footprints")))')
(OUT/'design.json').write_text(json.dumps(components,indent=2))
with (OUT/'bom.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['Reference','Value / part','Footprint','Quantity']);
 for c in components:w.writerow([c['ref'],c['value'],c['footprint'],1])
 if not GPS:w.writerow(['BAT1','Protected 1S LiPo 500mAh, charge rating >=50mA, max 30x25x6 mm','Off-board',1]);w.writerow(['M1/M2','Pololu 1637 3V coin motor, 60mA typical','Strap pockets',2]);w.writerow(['Headers','1x7 2.54mm low profile sockets and matching headers','U1',2])
print('Generated',len(components),'components',len(nets),'nets')

import copy,shutil
(OUT/'libraries').mkdir(exist_ok=True)
allsyms=dict(libsyms);allsyms['power:PWR_FLAG']=flag
bylib={}
for libid,body in allsyms.items():
 lib,name=libid.split(':');b=copy.deepcopy(body);b[1]=name;bylib.setdefault(lib,[]).append(emit(b))
for lib,entries in bylib.items():(OUT/'libraries'/f'{lib}.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(entries)+')')
(OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) '+' '.join(f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/libraries/{lib}.kicad_sym") (options "") (descr "Local subset of KiCad 9 symbols"))' for lib in bylib)+')')
fplibs=set()
for c in components:
 lib,name=c['footprint'].split(':');fplibs.add(lib)
 if lib=='Rehber':continue
 dest=OUT/'footprints'/(lib+'.pretty');dest.mkdir(parents=True,exist_ok=True)
 shutil.copy(FP/(lib+'.pretty')/(name+'.kicad_mod'),dest)
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) '+' '.join(f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/'+('Rehber.pretty' if lib=='Rehber' else 'footprints/'+lib+'.pretty')+'") (options "") (descr "Local footprint"))' for lib in sorted(fplibs))+')')
