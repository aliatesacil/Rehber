#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Integrate actual power/control and add MCU support, without claiming full PCB."""
from pathlib import Path
import copy,csv,json,os,shutil
from kicad_sexpr import parse,emit,children,child,symbol
from kicad_sheet_writer import q,ident,box_symbol,write_sheet
from v10_control_pins import ROOT,GPIO,PHYSICAL
OUT=ROOT/'hardware/v10/electrical'
for d in ('libraries','footprints','RehberMCU.pretty','reports','preview'):(OUT/d).mkdir(parents=True,exist_ok=True)
project='rehber-v10-electrical';rootid=ident('root');parts=[];custom={};libs={};sheets=[]
fpdir=Path(os.environ['KICAD9_FOOTPRINT_DIR'])
# Custom ESP32-S3FH4R2 land pattern, using package Fig7-2 (not generic EP4).
fpname='ESP32-S3FH4R2_QFN56_EP5p7_REVIEW'
f=[f'(footprint {q(fpname)} (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(descr "ESP32-S3 v2.2 Fig7-2: EP5.7 nominal, lead pitch .4, body7; engineering land pattern, stencil/via/assembly review pending")',
 '(fp_rect (start -3.5 -3.5) (end 3.5 3.5) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_rect (start -4 -4) (end 4 4) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_circle (center -3.9 -2.8) (end -3.8 -2.8) (stroke (width .1) (type default)) (fill none) (layer "F.SilkS"))',
 '(fp_text reference "REF**" (at 0 -4.5) (layer "F.SilkS") (effects (font (size .7 .7) (thickness .1))))',
 f'(fp_text value {q(fpname)} (at 0 4.5) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))']
for n in range(1,57):
 side,k=divmod(n-1,14)
 x,y,w,h=[(-3.4,-2.6+k*.4,.65,.2),(-2.6+k*.4,3.4,.2,.65),(3.4,2.6-k*.4,.65,.2),(2.6-k*.4,-3.4,.2,.65)][side]
 f.append(f'(pad "{n}" smd roundrect (at {x:.5f} {y:.5f}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .25) (solder_mask_margin .025))')
f.append('(pad "57" smd rect (at 0 0) (size 5.7 5.7) (layers "F.Cu" "F.Mask") (solder_mask_margin .025))')
for x in (-1.8,0,1.8):
 for y in (-1.8,0,1.8):f.append(f'(pad "" smd roundrect (at {x} {y}) (size 1.4 1.4) (layers "F.Paste") (roundrect_rratio .05))')
f.append(')');(OUT/'RehberMCU.pretty'/(fpname+'.kicad_mod')).write_text('\n'.join(f)+'\n')
# Extract verified physical pin definitions; improve the two ambiguous SPI labels.
mcu=symbol('MCU_Espressif:ESP32-S3');defs=[]
for u in children(mcu,'symbol'):
 for p in children(u,'pin'):
  n=child(p,'number')[1];name=child(p,'name')[1]
  if n=='36':name='GPIO48 / SPICLK_N'
  if n=='37':name='GPIO47 / SPICLK_P'
  defs.append((n,name,'power_out' if n=='29' else p[1]))
custom['RehberMCU:ESP32_S3FH4R2']=box_symbol('RehberMCU:ESP32_S3FH4R2',sorted(defs,key=lambda d:int(d[0])))
custom['RehberMCU:TPS3808G33DBV']=box_symbol('RehberMCU:TPS3808G33DBV',[(1,'RESET_N','open_collector'),(2,'GND','power_in'),(3,'MR_N','input'),(4,'CT','passive'),(5,'SENSE','input'),(6,'VDD','power_in')])
def add(ref,val,lib,fp,pins,g,note='',dnp=False,source=''):
 parts.append(dict(ref=ref,value=val,lib=lib,footprint=fp,pins={str(k):v for k,v in pins.items()},group=g,note=note,dnp=dnp,source=source))
counts={'R':200,'C':200,'L':200}
def pas(kind,val,a,b,g,note='',dnp=False):
 counts[kind]+=1;ref=kind+str(counts[kind]);fp={'R':'Resistor_SMD:R_0402_1005Metric','C':'Capacitor_SMD:C_0402_1005Metric','L':'Inductor_SMD:L_0402_1005Metric'}[kind]
 add(ref,val,'Device:'+kind,fp,{1:a,2:b},g,note,dnp);return ref

# Stock land dimensions checked against TC2030-IDC-NL RevB p1.
# Unlike the stock library, enforce the manufacturer's no-track centre region.
ip=OUT/'footprints/RehberInterface.pretty';ip.mkdir(exist_ok=True)
it=(fpdir/'Connector.pretty/Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical.kicad_mod').read_text()
it=it.replace('Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical','TC2030_IDC_NL').replace('(tracks allowed)','(tracks not_allowed)')
(ip/'TC2030_IDC_NL.kicad_mod').write_text(it)

g='mcu_core';p={str(i):None for i in range(1,58)}
p.update({str(PHYSICAL[v]):k for k,v in GPIO.items()})
p.update({'1':'MCU_RF','2':'MCU_RF_3V3','3':'MCU_RF_3V3','4':'MCU_EN','5':'MCU_BOOT_N','8':'MCU_STRAP3','20':'MCU_3V3','29':'MCU_VDD_SPI','46':'MCU_3V3','52':'MCU_STRAP46','53':'XTAL_N','54':'XTAL_P','55':'MCU_3V3','56':'MCU_3V3','57':'GND'})
add('U201','ESP32-S3FH4R2','RehberMCU:ESP32_S3FH4R2','RehberMCU:'+fpname,p,g,'4MB Quad flash + 2MB Quad PSRAM in package; pins28,30..35 intentionally externally NC',source='https://documentation.espressif.com/esp32-s3_datasheet_en.pdf')
for net,val,note in [('MCU_3V3','10uF 10V','Main supply bulk'),('MCU_3V3','100nF','At pin20 RTC'),('MCU_3V3','100nF','At pin46 CPU'),('MCU_3V3','100nF','At pin55 VDDA'),('MCU_3V3','100nF','At pin56 VDDA'),('MCU_RF_3V3','10uF 10V','RF burst bulk'),('MCU_RF_3V3','1uF','At pins2/3'),('MCU_VDD_SPI','100nF','Internal memory rail'),('MCU_VDD_SPI','1uF','Do not directly tie to MCU_3V3')]:pas('C',val,net,'GND',g,note)
pas('L','2nH / >=500mA','MCU_3V3','MCU_RF_3V3',g,'Candidate value; exact part and RF validation pending')
add('#FLG201','PWR_FLAG','power:PWR_FLAG','',{1:'MCU_RF_3V3'},g,'Driven through L201 from regulated MCU_3V3')
g='reset_and_clock'
add('U202','TPS3808G33DBVR','RehberMCU:TPS3808G33DBV','Package_TO_SOT_SMD:SOT-23-6',{1:'MCU_EN',2:'GND',3:'MCU_MR_N',4:None,5:'MCU_3V3',6:'MCU_3V3'},g,'3.07V threshold; CT open gives nominal20ms release. DBV max1.45mm needs top-side placement.',source='https://www.ti.com/lit/ds/symlink/tps3808.pdf')
pas('C','100nF','MCU_3V3','GND',g,'At supervisor pin6')
pas('R','10k','MCU_3V3','MCU_EN',g)
pas('C','1uF','MCU_EN','GND',g,'RC plus supervisor; validate discharge and power ramp')
pas('R','10k','MCU_3V3','MCU_MR_N',g)
add('Y201','ABM8-40.000MHZ-10-D1G-T','Device:Crystal_GND24','Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',{1:'XTAL_DRIVE',2:'GND',3:'XTAL_N',4:'GND'},g,'40MHz CL10pF; ±10ppm initial, ±15ppm temperature. Frequency trim and full-temperature validation required.',source='https://abracon.com/Resonators/abm8.pdf')
pas('L','24nH','XTAL_P','XTAL_DRIVE',g,'Espressif starting value; exact part/tuning pending')
pas('C','15pF C0G','XTAL_DRIVE','GND',g,'CL10pF estimate assumes2.5pF stray; tune measured frequency')
pas('C','15pF C0G','XTAL_N','GND',g,'Matching starting value, not qualified trim')
pas('R','10k','MCU_3V3','MCU_BOOT_N',g,'Panasonic ERJ2RKF1002X candidate,0402,1%,0.1W; land/assembly and boot timing unqualified. https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ2RKF1002X')
pas('R','10k','MCU_STRAP3','GND',g,'Deterministic JTAG selection')
pas('R','10k','MCU_STRAP46','GND',g,'Download boot requires low when GPIO0 is low')
pas('R','100k','CHARGE_ALLOW','GND',g,'GPIO45 strapping LOW; never high until boot completed and qualified charge profile. Panasonic ERJ2RKF1003X candidate;0402,1%,0.1W; land/assembly unqualified.')
for net in ('MOTOR_L_PWM','MOTOR_R_PWM'):pas('R','100k',net,'GND',g,'Motor control defaults off; local47k gate pulldown also provided on haptic sheet')
g='service_and_rf'
for net in ('BUTTON_READ','BUTTON_STOP'):
 pas('R','10k','MCU_3V3',net,g)
 pas('C','100nF',net,'GND',g,'1ms nominal RC; software debounce still required for5ms switch bounce')
 add('R230' if net=='BUTTON_READ' else 'R231','330R 1%','Device:R','Resistor_SMD:R_0402_1005Metric',{1:net,2:net+'_CONTACT'},g,'Limit100nF discharge into button to about10mA at3.3V; pressed input about0.105V with10k pullup. Validate leakage,tolerance and EMI.')
 add('SW201' if net=='BUTTON_READ' else 'SW202','B3U-1000P / Read' if net=='BUTTON_READ' else 'B3U-1000P / Stop','Switch:SW_Push','RehberPower:Omron_B3U_1000P',{1:net+'_CONTACT',2:'GND'},g,'Top switch max1.75mm actuator height. Nominal0.32mA steady contact current; case actuator,seal,debounce and accessibility unqualified.',source='https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3u.pdf')
pas('R','22R','USB_DM','USB_SERVICE_DM',g,'Close to MCU; impedance routing and ESD stage pending')
pas('R','22R','USB_DP','USB_SERVICE_DP',g,'Close to MCU')
add('J201','TC2030-IDC-NL / Service','Connector_Generic:Conn_01x06','RehberInterface:TC2030_IDC_NL',{1:'GND',2:'MCU_3V3',3:'USB_SERVICE_DM',4:'USB_SERVICE_DP',5:'MCU_BOOT_N',6:'MCU_MR_N'},g,'PCB contacts ONLY; no fitted connector. Custom USB12Mbps fixture pinout,not SWD. Pin2 target-voltage sense ONLY. No external3V3/5V drive. ESD,fixture signal integrity and probe/clip clearance pending.',source='https://www.tag-connect.com/wp-content/uploads/bsk-pdf-manager/2019/12/TC2030-IDC-NL-Datasheet-Rev-B.pdf')
parts[-1]['exclude_from_bom']=True
pas('C','DNP RF tune','MCU_RF','GND',g,'RF match tuned with final antenna and enclosure',True)
pas('L','2nH RF tune','MCU_RF','WIFI_RF_50R',g,'Initial matching value, not qualified antenna match')
pas('C','DNP RF tune','WIFI_RF_50R','GND',g,'Antenna-side shunt',True)
add('J202','2.4GHz antenna feed','Connector_Generic:Conn_01x02','',{1:'WIFI_RF_50R',2:'GND'},g,'50ohm route and real antenna/coax attachment not yet designed')

from v10_gnss_circuit import extend
gnss_groups=extend(parts,custom,OUT)
from v10_audio_circuit import extend as extend_audio
audio_groups=extend_audio(parts,custom,OUT)
from v10_haptic_circuit import extend as extend_haptic
haptic_groups=extend_haptic(parts,custom,OUT)
from v10_lte_circuit import extend as extend_lte
lte_groups=extend_lte(parts,custom,OUT)
from v10_camera_circuit import extend as extend_camera
camera_groups=extend_camera(parts,custom,OUT)

# Write MCU and GNSS pages.
for group in ['mcu_core','reset_and_clock','service_and_rf']+gnss_groups+audio_groups+haptic_groups+lte_groups+camera_groups:
 subset=[p for p in parts if p['group']==group];big=small=0
 for c in subset:
  if c['ref'].startswith('U') or c['ref']=='J701':c['xy']=[68.58,88.9+big*99.06];big+=1
  else:
   c['xy']=[172.72+(small//7)*83.82,35.56+(small%7)*30.48];small+=1
 sid=ident('sheet-'+group);sheets.append((group,group+'.kicad_sch',sid))
 notes=([
  'M0031 OV2640:1.8V IO /1.3V core /2.8V analog. Sequence IO->core->analog; shutdown reverse.',
  'MCU3.3V and camera1.8V domains isolated; SCCB enabled by RESET release only. Capture halted before clocks/rails.',
  'FPC orientation/bend,lens focus,power ramps,DVP timing,full placement and physical image capture unqualified.'
 ] if group.startswith('camera') else [
  'EG800Q: regulated3.8V/2A supply; VDD_EXT1.8V. Never connect UART directly to MCU3.3V.',
  'VBATstable>=30ms; PWRKEY on>=500ms/off>=650ms. Keep IO isolated during ROM boot and rail ramp.',
  'eSIM provisioning, SIM capacitance deviation, ESD, antennas and complete placement remain unqualified.'
 ] if group.startswith('lte') else [
  '3.0V dedicated rail from SYS. Motor maximum3.6V: NEVER connect directly to the4.35V pack.',
  'M501/M502 footprints are mainboard wire pads ONLY;7mm motor bodies are inside strap roots.',
  'Only one motor active at a time; STOP drives both GPIOs LOW. Timing, heat and wrist perception unqualified.'
 ] if group.startswith('haptic') else [
  'I2S16-bit stereo /16kHz. Duplicate mono to L/R. 3dB analog gain; digital gain capped at half scale.',
  'SD low before stopping clocks; 10ms zero frames on startup. SYS2.5..5.5V required; audio rail is not MCU3V3.',
  'Bridge output: neither speaker terminal is GND. Thermal/RF/acoustic/retention qualification still required.'
 ] if group.startswith('audio') else [
  '3.3V VCC/V_IO switch together. UART isolated before ramp/off; backup supply stays on.',
  'PG means pass-FET gate ready, NOT measured rail voltage. Verify V_IO ramp25..35000us/V.',
  'Passive antenna feed only. Antenna, RF coexistence, RTC keepout and full placement require validation.'
 ] if group.startswith('gnss') else [
  'Actual MCU support circuit; peripheral endpoints and complete PCB remain unfinished.',
  'GPIO48 = package pin36; GPIO47 = package pin37. Quad in-package memory pins remain externally NC.',
  'RF/clock values require tuning. Footprint stencil/vias and full placement are not qualified.'])
 libs.update(write_sheet(OUT/(group+'.kicad_sch'),project,rootid,sid,subset,custom,notes))

# Flatten existing subsystem sheets into one root; preserve part UUIDs and nets.
for source_dir,filenames in [('power',['charger','modem_rail','logic_and_sense']),('control',['rehber-v10-control'])]:
 src=ROOT/'hardware/v10'/source_dir
 for stem in filenames:
  doc=parse((src/(stem+'.kicad_sch')).read_text());name=source_dir+'_'+stem;sid=ident('sheet-'+name)
  sheets.append((name,name+'.kicad_sch',sid))
  for s in children(child(doc,'lib_symbols'),'symbol'):libs[s[1]]=copy.deepcopy(s)
  for c in children(doc,'symbol'):
   inst=child(c,'instances');ref=next(p[2] for p in children(c,'property') if p[1]=='Reference')
   inst[:]=['instances',['project',project,['path','/'+rootid+'/'+sid,['reference',ref],['unit','1']]]]
  # Control flags only describe standalone external supply; real power sheet drives it here.
  if source_dir=='control':
   flag_positions={tuple(child(e,'at')[1:3]) for e in children(doc,'symbol') if child(e,'lib_id')[1]=='power:PWR_FLAG'}
   doc[:]=[e for e in doc if not (isinstance(e,list) and e and ((e[0]=='symbol' and child(e,'lib_id')[1]=='power:PWR_FLAG') or (e[0]=='global_label' and tuple(child(e,'at')[1:3]) in flag_positions)))]
  (OUT/(name+'.kicad_sch')).write_text(emit(doc)+'\n')
 for libpath in (src/'footprints').glob('*.pretty'):
  shutil.copytree(libpath,OUT/'footprints'/libpath.name,dirs_exist_ok=True)
 for libpath in src.glob('*.pretty'):shutil.copytree(libpath,OUT/'footprints'/libpath.name,dirs_exist_ok=True)

root=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A3") (lib_symbols)',
 '(title_block (title "REHBER / integrated power, control and MCU / DRAFT") (rev "0.10-electrical"))']
for idx,(name,file,sid) in enumerate(sheets):
 x=15.24+(idx//6)*99.06;y=25.4+(idx%6)*33.02
 root.append(f'(sheet (at {x} {y}) (size 88.9 22) (stroke (width .1524) (type default)) (fill (color 0 0 0 0)) (uuid {sid}) (property "Sheetname" {q(name)} (at {x} {y-1} 0) (effects (font (size 1 1)))) (property "Sheetfile" {q(file)} (at {x} {y+23} 0) (effects (font (size 1 1)))) (instances (project {q(project)} (path "/{rootid}" (page "{idx+2}")))))')
for i,t in enumerate(['Current body target:47 x 41 x 9.85 mm / <=60g. Shared draft; incomplete and unrouted.',
 'Camera and cellular/eSIM circuits are drafts; full integration and physical qualification remain incomplete.',
 'Power ARM resistor stays DNP. Battery, RF, clock, thermal, placement and enclosure are not qualified.']):root.append(f'(text {q(t)} (at 25.4 {220+i*5} 0) (effects (font (size 1 1)) (justify left)) (uuid {ident("rootnote"+str(i))}))')
root.append('(embedded_fonts no))');(OUT/(project+'.kicad_sch')).write_text('\n'.join(root)+'\n')
(OUT/(project+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':project+'.kicad_pro','version':1},'net_settings':{'meta':{'version':5},'classes':[{'name':'Default','clearance':.15,'track_width':.2,'via_diameter':.5,'via_drill':.25,'priority':-1}],'netclass_patterns':[]}},indent=2)+'\n')
bylib={}
for libid,s in libs.items():
 lib,n=libid.split(':');s=copy.deepcopy(s);s[1]=n;bylib.setdefault(lib,[]).append(emit(s))
for lib,syms in bylib.items():(OUT/'libraries'/(lib+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(syms)+')\n')
(OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) '+' '.join(f'(lib (name {q(lib)}) (type "KiCad") (uri "${{KIPRJMOD}}/libraries/{lib}.kicad_sym") (options "") (descr "Local copy"))' for lib in bylib)+')\n')
for p in parts:
 if not p['footprint']:continue
 lib,n=p['footprint'].split(':')
 if lib.startswith('Rehber'):continue
 dest=OUT/'footprints'/(lib+'.pretty');dest.mkdir(exist_ok=True);shutil.copyfile(fpdir/(lib+'.pretty')/(n+'.kicad_mod'),dest/(n+'.kicad_mod'))
fplibs={p.stem:'footprints/'+p.name for p in (OUT/'footprints').glob('*.pretty')};fplibs['RehberMCU']='RehberMCU.pretty'
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) '+' '.join(f'(lib (name {q(lib)}) (type "KiCad") (uri "${{KIPRJMOD}}/{path}") (options "") (descr "Local footprint"))' for lib,path in sorted(fplibs.items()))+')\n')
parts=[p for p in parts if not p['ref'].startswith('#')]
(OUT/'mcu-design.json').write_text(json.dumps([p for p in parts if p['group'] in ('mcu_core','reset_and_clock','service_and_rf')],indent=2)+'\n')
(OUT/'gnss-design.json').write_text(json.dumps([p for p in parts if p['group'].startswith('gnss')],indent=2)+'\n')
(OUT/'audio-design.json').write_text(json.dumps([p for p in parts if p['group'].startswith('audio')],indent=2)+'\n')
(OUT/'camera-design.json').write_text(json.dumps([p for p in parts if p['group'].startswith('camera')],indent=2)+'\n')
(OUT/'lte-design.json').write_text(json.dumps([p for p in parts if p['group'].startswith('lte')],indent=2)+'\n')
(OUT/'haptic-design.json').write_text(json.dumps([p for p in parts if p['group'].startswith('haptic')],indent=2)+'\n')
allparts=json.loads((ROOT/'hardware/v10/power/design.json').read_text())+json.loads((ROOT/'hardware/v10/control/design.json').read_text())+parts
(OUT/'design.json').write_text(json.dumps(allparts,indent=2)+'\n')
with (OUT/'bom.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['Reference','Value','Footprint','DNP','Notes'])
 for p in allparts:
  if not p.get('exclude_from_bom'):w.writerow([p.get(k,'') for k in ('ref','value','footprint','dnp','note')])
print(len(parts),'MCU/GNSS/audio/support components;',len(allparts),'combined parts;',len(sheets),'subsystem sheets')
