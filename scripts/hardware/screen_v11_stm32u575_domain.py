#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Source-backed pin/domain study, not a substitute for a complete product PCB."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib,json,math,re,subprocess,xml.etree.ElementTree as E

R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/stm32u575-io-domain'
S=O/'sources'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pages=(S/'st-ds13737-rev10-mirror.txt').read_text().split('\f')
assert len(pages)==347 and 'DS13737 Rev 10' in pages[93]
assert '4.20 x 3.95 mm' in pages[317] and '0,225 mm' in pages[318]

# Figure13 is a STAGGERED array: odd/even column numbers alternate by row.
# The 90-ball package is not a rectangular 9x10 numbered grid.
rows={
 'A':'VDD PC11 PD2 PG10 PG14 VDDIO2 PB6 PB9 VDD11',
 'B':'VSS PC12 PD5 PG12 VSS PB7 PB8 VSS VDD',
 'C':'VDDUSB PA14 PD0 PG9 PG13 PB4 PH3 PE3 VBAT',
 'D':'PA12 PA13 PD1 PD4 PB3 PB5 PE4 PE6 PC14',
 'E':'PA10 PA11 PA15 PC10 PG11 PA9 PE5 PC13 PC15',
 'F':'PC8 PC7 PC9 PA8 PA6 PC2 PC0 PH1 PH0',
 'G':'PD14 PD15 PB15 PC6 PC5 PA0 PC3 PC1 NRST',
 'H':'PB13 PB14 PB10 PE7 PA3 PA5 PA4 VREF+ VSSA',
 'J':'VDD VSS VSSSMPS PE10 PE8 PB1 PA1 PA2 VDDA',
 'K':'VDD11 VDDSMPS VLXSMPS PE9 PB2 PB0 PA7 VDD VSS',
}
balls={}
for row_index,(row,names) in enumerate(rows.items()):
 for k,name in enumerate(names.split()):
  col=2*k+1+(row_index%2)
  balls[f'{row}{col}']=dict(name=name,row_index=row_index,column=col,
   x_mm=(col-9.5)*.2,y_mm=(row_index-4.5)*math.sqrt(3)*.2)
assert len(balls)==90

# Independent Table26 extraction: the third package column is WLCSP90 SMPS.
pat=re.compile(r'^\s*((?:(?:-|[A-N]\d+|\d+)\s+){13})(.*)$')
table={}
for no in range(104,131):
 lines=pages[no-1].splitlines()
 for i,line in enumerate(lines):
  m=pat.match(line)
  if not m or m[1].split()[2]=='-':continue
  ball=m[1].split()[2];assert ball in balls and ball not in table,ball
  expected=balls[ball]['name']
  # Six wrapped pin names occur above/below their numeric row.
  if ball in ['D18','E17','F18','F16','D4','C3','D10']:
   name_region='\n'.join(x[180:206] for x in lines[max(0,i-3):i+4])
  else:name_region=m[2].split('I/O')[0].split(' S ')[0]
  assert re.search(re.escape(expected)+r'(?![\dA-Z])',name_region),(ball,expected,name_region)
  table[ball]=dict(name=expected,pdf_page=no,source_row=line.strip())
assert set(table)==set(balls)

class Bbox(HTMLParser):
 def __init__(self):super().__init__();self.pages=[];self.word=None
 def handle_starttag(self,t,a):
  if t=='page':self.pages.append([])
  if t=='word':self.word=dict(a)
 def handle_data(self,d):
  if self.word is not None:self.word['text']=self.word.get('text','')+d
 def handle_endtag(self,t):
  if t=='word':
   self.word['x']=(float(self.word['xmin'])+float(self.word['xmax']))/2
   self.word['y']=(float(self.word['ymin'])+float(self.word['ymax']))/2
   self.pages[-1].append(self.word);self.word=None
parser=Bbox();parser.feed((S/'st-ds13737-bbox.html').read_text())
assert len(parser.pages)==346
matrix={}
for no in range(132,150):
 words=parser.pages[no-1]
 header=[w for w in words if re.fullmatch(r'AF\d+',w['text']) and 80<w['y']<95]
 assert len(header)==8,(no,header)
 header.sort(key=lambda w:w['x'])
 centers=[w['x'] for w in header]
 bounds=[(centers[0]+152)/2]+[(a+b)/2 for a,b in zip(centers,centers[1:])]+[centers[-1]+40]
 anchors=sorted([w for w in words if re.fullmatch(r'P[A-I]\d+',w['text']) and 130<w['x']<170],key=lambda w:w['y'])
 for i,pin in enumerate(anchors):
  lo=(anchors[i-1]['y']+pin['y'])/2 if i else pin['y']-17
  hi=(pin['y']+anchors[i+1]['y'])/2 if i+1<len(anchors) else pin['y']+17
  for j,h in enumerate(header):
   cell=sorted([w for w in words if bounds[j]<w['x']<bounds[j+1] and lo<w['y']<hi],key=lambda w:(round(w['y'],1),w['x']))
   text=''.join(w['text'] for w in cell)
   matrix[(pin['text'],int(h['text'][2:]))]=dict(text=text,pdf_page=no)

alloc=[]
def use(net,pin,function=None,af=None,domain='HOST_1V8',direction='bidirectional',note=''):
 physical=[b for b,v in balls.items() if v['name']==pin];assert len(physical)==1,pin
 item=dict(net=net,pin=pin,ball=physical[0],domain=domain,direction=direction,note=note)
 if af is not None:
  cell=matrix[(pin,af)];assert function in cell['text'],(pin,af,function,cell)
  item.update(function=function,AF=af,source_cell=cell)
 elif function:item.update(function=function,AF=None)
 alloc.append(item)

for i,pin in enumerate(['PC6','PC7','PC8','PC9','PE4','PB6','PE5','PE6']):
 use(f'CAM_D{i}_1V8',pin,f'DCMI_D{i}',4 if pin=='PC9' else 10,direction='input')
use('CAM_PCLK_1V8','PA6','DCMI_PIXCLK',4,direction='input')
use('CAM_HREF_1V8','PA4','DCMI_HSYNC',10,direction='input')
use('CAM_VSYNC_1V8','PB7','DCMI_VSYNC',10,direction='input')
use('CAM_XCLK_1V8','PA8','TIM1_CH1',1,direction='output',note='Proposed20MHz PWM:160MHz timer /8,50%; clock tree not implemented.')
use('CAM_RESET_N_1V8','PC2',direction='output')
use('CAM_PWDN_1V8','PC3',direction='output')
use('CAM_SCL_1V8','PC0','I2C3_SCL',4,note='Pullups only to switched CAM_DOVDD; dedicated bus.')
use('CAM_SDA_1V8','PC1','I2C3_SDA',4,note='Pullups only to switched CAM_DOVDD; dedicated bus.')
for net,pin,f in [('HOST_TX','PA2','USART2_TX'),('HOST_RX','PA3','USART2_RX'),('HOST_CTS','PA0','USART2_CTS'),('HOST_RTS','PA1','USART2_RTS')]:
 use(net,pin,f,7,direction='input' if net in ['HOST_RX','HOST_CTS'] else 'output',note='Retain both existing UART translators and independent OEs; change their VCCA to HOST_1V8, qualify OE input.')
for net,pin,f in [('I2S_BCLK','PG9','SAI2_SCK_A'),('I2S_LRCLK','PG10','SAI2_FS_A'),('I2S_DOUT','PG12','SAI2_SD_A')]:use(net,pin,f,13,domain='HOST_IO2_3V3',direction='output')
use('PWR_SCL','PG14','I2C1_SCL',4,domain='HOST_IO2_3V3')
use('PWR_SDA','PG13','I2C1_SDA',4,domain='HOST_IO2_3V3')
use('IOX_RESET_N','PG11',domain='HOST_IO2_3V3',direction='output')
for net,pin,f in [('HOST18_MOTOR_L_PWM','PB8','TIM4_CH3'),('HOST18_MOTOR_R_PWM','PB9','TIM4_CH4')]:use(net,pin,f,2,direction='output',note='Existing motor gate drive is3.3V; buffer/drive qualification required. No buffer area removed/claimed.')
for net,pin in [('HOST18_BB_EN','PD0'),('HOST18_CHARGE_ALLOW','PD1'),('HOST18_NRF_MAIN_REQ','PD4')]:use(net,pin,direction='output',note='1.8V external control threshold/drive and off-state gate unresolved; preserve old functions.')
use('HOST18_NRF_MAIN_PG','PD5',direction='input',note='Existing PG pullup/interface requires domain and off-state audit.')
use('BUTTON_READ','PD14',direction='input',note='Pullup must move to HOST_1V8; separate EXTI14 wake.')
use('BUTTON_STOP','PD15',direction='input',note='Pullup must move to HOST_1V8; separate EXTI15 wake.')
for net,pin,ch in [('ADC_PRE','PB0',15),('ADC_NRF_VDD','PB1',16),('ADC_SYS','PB2',17)]:
 use(net,pin,f'ADC1_IN{ch}',domain='HOST_VDDA_3V3',direction='input',note='Independent VDDA3.3/reference; existing divider/filter values must be audited.')
 assert f'ADC1_IN{ch}' in pages[table[alloc[-1]['ball']]['pdf_page']-1]
use('USB_DM','PA11','OTG_FS_DM',domain='HOST_USB_3V3')
use('USB_DP','PA12','OTG_FS_DP',domain='HOST_USB_3V3')
use('HOST_USB_VBUS_SENSE','PA9','OTG_FS_VBUS',domain='HOST_USB_3V3',direction='input',note='Reserve dedicated USB VBUS sense; external VBUS circuit unimplemented.')
use('HOST_SWDIO','PA13','JTMS/SWDIO',0)
use('HOST_SWCLK','PA14','JTCK/SWCLK',0,direction='input')
use('HOST_OSC_IN','PH0','OSC_IN',direction='input')
use('HOST_OSC_OUT','PH1','OSC_OUT',direction='output')
use('HOST_BOOT0','PH3',direction='input',note='External pulldown and option-byte settings required.')
use('HOST_NRST','NRST',direction='bidirectional',note='Reset/supervisor/SWD required.')
assert len(set(x['ball'] for x in alloc))==len(alloc)

# Map every old application signal, or explicitly retain it at a changed interface.
old=R/'hardware/v10/research/nrf9151-joint-layout/dtq-full-candidate/netlist.xml'
t=E.parse(old).getroot()
oldnets={net.get('name') for net in t.findall('nets/net') if any(n.get('ref')=='U201' for n in net.findall('node')) and not net.get('name').startswith('unconnected-')}
components={c.get('ref'):c.findtext('value') for c in t.findall('components/comp')}
translator_refs=['U704','U705','U706','U707'];sccb_ref='U708'
assert all(components[ref]=='TXU0104DTRR' for ref in translator_refs)
assert components[sccb_ref]=='TCA9406YZPR'
groups=json.loads((R/'hardware/v10/research/nrf9151-joint-layout/dtq-group-problem.json').read_text())
inventory=[]
for ref in translator_refs+[sccb_ref]:
 entry=next(e for e in groups['entries'] if e['ref']==ref)
 members=[m['ref'] for m in entry['options'][0]['members']]
 assert len(members)==3 and all(m in components for m in members)
 inventory.append(dict(ref=ref,value=components[ref],members=members,
  old_model_bbox_area_mm2=entry['options'][0]['w']*entry['options'][0]['h']/1e6))
assert len({m for g in inventory for m in g['members']})==15
mapped={x['net'].removeprefix('HOST18_') for x in alloc}
mapped|={f'CAM_D{i}' for i in range(8)}|{'CAM_PCLK','CAM_HREF','CAM_VSYNC','CAM_XCLK'}
obsolete={'GND','MCU_3V3','MCU_BOOT_N','MCU_EN','MCU_RF','MCU_STRAP3','MCU_STRAP46'}
assert oldnets-mapped-obsolete==set(),oldnets-mapped-obsolete

power={'VDD':'HOST_1V8','VDDIO2':'HOST_IO2_3V3','VDDUSB':'HOST_USB_3V3','VDDA':'HOST_VDDA_3V3','VREF+':'HOST_VDDA_3V3','VBAT':'HOST_1V8','VDD11':'HOST_CORE_1V1',
 'VSS':'GND','VSSA':'GND','VSSSMPS':'GND','VDDSMPS':'GND','VLXSMPS':'GND'}
pin_nets={b:power.get(v['name']) for b,v in balls.items()}
pin_nets.update({a['ball']:a['net'] for a in alloc})
record=dict(status='SOURCE_BALL_MAP_AND_SIMULTANEOUS_PIN_ALLOCATION_PASS',body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,
 candidate='STM32U575OIY6Q / WLCSP90 / 2MB',exact_SKU_availability_verified=False,package_top_view=True,
 balls=balls,independent_table26_check=table,allocated_pins=len(alloc),allocations=alloc,pin_nets=pin_nets,
 all_old_application_signals_accounted_for=True,old_host_nets=sorted(oldnets),obsolete_host_specific_nets=sorted(obsolete),
 recommended_land=dict(copper_diameter_mm=.225,mask_diameter_mm=.290,paste_diameter_mm=.250,stencil_thickness_mm=.100,
  nearest_ball_pitch_mm=.4,x_column_step_mm=.2,y_row_step_mm=math.sqrt(3)*.2,body_max_mm=[4.21,3.97,.59],
  pitch_derivation='ST triangular staggered grid; exact sqrt(3)*0.2 vertical step. ST rounded e2=3.12,F=.400,G=.416; positions need fabrication acceptance.'),
 nominal_only_camera_DC=dict(camera_VOH_min_V=1.62,camera_VOL_max_V=.18,camera_VIH_min_V=1.26,camera_VIL_max_V=.54,
  MCU_VIH_min_V=1.26,MCU_VIL_max_V=.54,MCU_VOH_min_V=1.4,MCU_VOL_max_V=.4,
  camera_to_MCU_high_margin_V=.36,camera_to_MCU_low_margin_V=.36,MCU_to_camera_high_margin_V=.14,MCU_to_camera_low_margin_V=.14,
  condition='Camera tables at typical1.8V DOVDD/2.8V AVDD/1.5V DVDD,25pF output load,-20<Tj<70; MCU conservative CMOS0.7/0.3VDD and output1.8-.4V <=4mA. Not full supply/load/timing qualification.'),
 camera_translator_cells_potentially_removed=4,camera_translator_physical_parts_potentially_removed=12,
 camera_translator_and_SCCB_inventory=inventory,combined_translation_parts_potentially_removed=15,
 camera_regulators_U701_U702_U703_preserved=True,
 potential_camera_SCCB_translator_removed=True,
 power_option='Reference only: internal LDO, VDDSMPS/VLXSMPS/VSSSMPS GND. VDD11 total nominal4.7uF recommended. No bypass/clock/reset/regulator parts or routing on isolated reference.',
 RAM_plan=dict(SRAM3_bytes=512*1024,proposed_JPEG_limit_bytes=384*1024,SRAM3_reserve_bytes=128*1024,
  note='Allocation budget only; not a compiled linker map/DMA implementation or proof that every JPEG fits. Oversized frames must be rejected/retried.'),
 unresolved=['New always-on1.8V regulator and all bypass/clock/reset parts, low-power consumption',
  'Full supply-tolerance and temperature cameraDC/timing/load margins and exact module purchaseSKU',
  'Safe GPIO/SCCB clock/power transitions and removal of back-power paths, including faults/reset',
  'Motor/control drive domain, PG pullup, ADC divider, UART OE input qualification',
  'Complete replacement BOM/PCB escape and full-product joint placement/routing',
  'ARM firmware port, DCMI/GPDMA bounded JPEG capture, MP3/SAI, USB, persistence and power control',
  'ST errata, WLCSP HDI/stencil/assembly approval, RF/case/battery thickness, actual mass/runtime',
  'Türkiye eSIM profile/IMEI/operator network acceptance'],
 active_hardware_changed=False,active_firmware_changed=False,full_fit_proven=False,full_electrical_qualification=False,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),S/'st-ds13737-rev10-mirror.pdf',S/'st-ds13737-rev10-mirror.txt',S/'ov3660.pdf',S/'ov3660.txt',old,R/'hardware/v10/research/nrf9151-joint-layout/dtq-group-problem.json']})
(O/'pin-domain-check.json').write_text(json.dumps(record,indent=2)+'\n')
print(f'90-ball map independently matched; {len(alloc)} allocated nonconflicting pins; all old application functions accounted for. Conditional architecture only.')
