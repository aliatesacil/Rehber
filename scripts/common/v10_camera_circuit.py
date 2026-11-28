import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""OV2640 M0031 24-pin interface, three rails, DVP and SCCB domain isolation."""
from kicad_sheet_writer import box_symbol
from v10_gnss_circuit import footprint
from pathlib import Path
import os

SENSOR='https://dl.espressif.com/dl/schematics/Camera_OV2640.pdf'
MODULE='https://www.arducam.com/arducam-ov2640-camera-module-2mp-mini-ccm-compact-camera-modules-compatible-with-arduino_m0031esp32-esp8266-development-board-with-dvp-24-pin-interface_.html'
LDO='https://www.ti.com/lit/ds/symlink/tps7a20.pdf'
BUFFER='https://www.ti.com/lit/ds/symlink/txu0104.pdf'
BUS='https://www.ti.com/lit/ds/symlink/tca9406.pdf'

def extend(parts,custom,out):
    fp=out/'footprints/RehberCamera.pretty';fp.mkdir(parents=True,exist_ok=True)
    # Keep TI's mask-defined land geometry. Only this package requires the
    # candidate 0.10mm copper process; board-wide clearance remains 0.15mm.
    dqn=(Path(os.environ['KICAD9_FOOTPRINT_DIR'])/'Package_SON.pretty/Texas_X2SON-4_1x1mm_P0.65mm.kicad_mod').read_text()
    dqn=dqn.replace('Texas_X2SON-4_1x1mm_P0.65mm','TI_DQN0004A_TPS7A20')
    dqn=dqn.replace('(layer "F.Cu")','(layer "F.Cu")\n\t(clearance 0.1)',1)
    (fp/'TI_DQN0004A_TPS7A20.kicad_mod').write_text(dqn)
    # TI RUT0012A land drawing: side-row1.6 span, top/bottom1.7 span.
    # Stock TXB0104 footprint differs; use TXU0104 datasheet's0.7x0.2 lands.
    pads=[(n,-.7,-.8+(n-1)*.4,.7,.2) for n in range(1,6)]
    pads+=[(6,0,.85,.2,.7)]
    pads+=[(n,.7,.8-(n-7)*.4,.7,.2) for n in range(7,12)]
    pads+=[(12,0,-.85,.2,.7)]
    footprint(fp,'TI_RUT0012A_TXU0104',1.7,2,pads,'TI SCES937B RUT0012A land:12x0.7x0.2,R0.05;side pitch0.4,row centres1.4;top/bottom centres1.7. Max height0.55. Assembly review pending.')
    custom['RehberCamera:TPS7A20_DQN']=box_symbol('RehberCamera:TPS7A20_DQN',[(1,'OUT','power_out'),(2,'GND','power_in'),(3,'EN','input'),(4,'IN','power_in'),(5,'EP_GND','passive')])
    custom['RehberCamera:TXU0104RUT']=box_symbol('RehberCamera:TXU0104RUT',[(1,'VCCA','power_in'),(2,'A1','input'),(3,'A2','input'),(4,'A3','input'),(5,'A4','input'),(6,'GND','power_in'),(7,'B4Y','output'),(8,'B3Y','output'),(9,'B2Y','output'),(10,'B1Y','output'),(11,'VCCB','power_in'),(12,'OE','input')])
    custom['RehberCamera:TCA9406DCU']=box_symbol('RehberCamera:TCA9406DCU',[(1,'SDA_B','bidirectional'),(2,'GND','power_in'),(3,'VCCA','power_in'),(4,'SDA_A','bidirectional'),(5,'SCL_A','bidirectional'),(6,'OE','input'),(7,'VCCB','power_in'),(8,'SCL_B','bidirectional')])
    # Module signals are represented at the mating connector; this is not a
    # bare sensor package. MP are connector mounting pads, both same number.
    names=['STROBE','AGND','SDA','AVDD','SCL','RESET_N','VSYNC','PWDN','HREF','DVDD','DOVDD','D9','XCLK','D8','DGND','D7','PCLK','D6','D2','D5','D3','D4','D1','D0']
    custom['RehberCamera:M0031_FFC']=box_symbol('RehberCamera:M0031_FFC',[(n,name,'passive') for n,name in enumerate(names,1)]+[('MP','MOUNT_GND','passive')])
    def add(ref,value,lib,foot,pins,group,note='',source='',dnp=False):
        parts.append(dict(ref=ref,value=value,lib=lib,footprint=foot,pins={str(k):v for k,v in pins.items()},group=group,note=note,source=source,dnp=dnp))
    ci=ri=700
    def cap(value,net,g,note='',size='0402_1005'):
        nonlocal ci;ci+=1;add('C'+str(ci),value,'Device:C','Capacitor_SMD:C_'+size+'Metric',{1:net,2:'GND'},g,note)
    def res(value,a,b,g,note=''):
        nonlocal ri;ri+=1;add('R'+str(ri),value,'Device:R','Resistor_SMD:R_0402_1005Metric',{1:a,2:b},g,note)
    for num,part,net,en,g in [(701,'TPS7A2018PDQNR','CAM_DOVDD','CAM_IO_EN','camera_power_io_analog'),(702,'TPS7A2028PDQNR','CAM_AVDD','CAM_ANALOG_EN','camera_power_io_analog'),(703,'TPS7A2013DQNR','CAM_DVDD','CAM_CORE_EN','camera_power_core')]:
        add('U'+str(num),part,'RehberCamera:TPS7A20_DQN','RehberCamera:TI_DQN0004A_TPS7A20',{1:net,2:'GND',3:en,4:'MCU_3V3',5:'GND'},g,'1.8V IO /2.8V analog /1.3V core. 300mA LDO. Core13DQNR lacks active discharge (noP); external10k bleed. DQN mask-defined pads and local0.10mm copper clearance require fab review.',LDO)
        cap('2.2uF 10V X5R','MCU_3V3',g,'At IN4; effective inputC>=1uF',size='0603_1608')
        cap('2.2uF 10V X5R',net,g,'At OUT1; effective outputC>=0.5uF, nominal>=1uF; verify DC bias/temp',size='0603_1608')
        cap('100nF 10V',net,g,'At FFC supply pin')
    res('10k','CAM_DVDD','GND','camera_power_core','13DQNR non-discharge variant:2.2uF*10k=22ms nominal; off dwell250ms candidate, not a measured discharge bound.')
    # Three equal-delay-direction four-bit buffers for8 data+PCLK/HREF/VSYNC.
    def quad(ref,pairs,g,reverse=False):
        a,b=('MCU_3V3','CAM_DOVDD') if reverse else ('CAM_DOVDD','MCU_3V3')
        p={1:a,6:'GND',11:b,12:'CAM_IO_EN'}
        for k,(src,dst) in enumerate(pairs):p[2+k]=src;p[10-k]=dst
        add(ref,'TXU0104RUTR','RehberCamera:TXU0104RUT','RehberCamera:TI_RUT0012A_TXU0104',p,g,'Fixed A->B. OE from CAM_IO_EN; power-off isolation/Ioff. Unused inputGND/outputNC. DVP skew and PCLK sampling not yet qualified.',BUFFER)
        cap('100nF 10V',a,g,'At translatorVCCA1')
        cap('100nF 10V',b,g,'At translatorVCCB11')
    quad('U704',[(f'CAM_D{i}_1V8',f'CAM_D{i}_BUF') for i in range(4)],'camera_data')
    quad('U705',[(f'CAM_D{i}_1V8',f'CAM_D{i}_BUF') for i in range(4,8)],'camera_data')
    quad('U706',[(f'CAM_{s}_1V8',f'CAM_{s}_BUF') for s in ['PCLK','HREF','VSYNC']]+[('GND',None)],'camera_sync')
    for i in range(8):res('22R',f'CAM_D{i}_BUF',f'CAM_D{i}','camera_data','Place near translator output, not sensor. Match data/PCLK propagation; no timing qualification yet.')
    for name in ['PCLK','HREF','VSYNC']:res('22R','CAM_'+name+'_BUF','CAM_'+name,'camera_sync','Close to buffer; PCLK>=setup/hold margin must be measured on ESP32 pins')
    quad('U707',[('CAM_XCLK','CAM_XCLK_BUF'),('CAM_PWDN_CMD','CAM_PWDN_1V8'),('CAM_RESET_N_CMD','CAM_RESET_N_1V8'),('GND',None)],'camera_control_bus',True)
    res('22R','CAM_XCLK_BUF','CAM_XCLK_1V8','camera_control_bus','Clock source termination near U707; MCU must hold XCLK low before rail ramps and after stopping capture')
    res('47k','CAM_PWDN_1V8','CAM_DOVDD','camera_control_bus','Standby while control outputs disabled')
    res('47k','CAM_RESET_N_1V8','GND','camera_control_bus','Reset asserted while control outputs disabled')
    res('100k','CAM_XCLK_1V8','GND','camera_control_bus','Clock low when isolated')
    add('U708','TCA9406DCUR','RehberCamera:TCA9406DCU','Package_SO:VSSOP-8_2.3x2mm_P0.5mm',{1:'PWR_SDA',2:'GND',3:'CAM_DOVDD',4:'CAM_SDA_1V8',5:'CAM_SCL_1V8',6:'CAM_RESET_N_CMD',7:'MCU_3V3',8:'PWR_SCL'},'camera_control_bus','SCCB A1.8V/B3.3V; OE5.5V-tolerant. Enabled only when camera reset released. Internal10k pullups on both sides; existing host4.7k remains. Serialize shared I2C transactions.',BUS)
    cap('100nF 10V','CAM_DOVDD','camera_control_bus','At TCA9406VCCA')
    cap('100nF 10V','MCU_3V3','camera_control_bus','At TCA9406VCCB')
    # 10k internal ||4.7k external camera-side pullups for100kHz initial SCCB.
    for n in ['SDA','SCL']:res('4.7k','CAM_'+n+'_1V8','CAM_DOVDD','camera_control_bus','Includes internal10k; verify rise time and aggregate low current with module pullups')
    p={1:None,2:'GND',3:'CAM_SDA_1V8',4:'CAM_AVDD',5:'CAM_SCL_1V8',6:'CAM_RESET_N_1V8',7:'CAM_VSYNC_1V8',8:'CAM_PWDN_1V8',9:'CAM_HREF_1V8',10:'CAM_DVDD',11:'CAM_DOVDD',12:'CAM_D7_1V8',13:'CAM_XCLK_1V8',14:'CAM_D6_1V8',15:'GND',16:'CAM_D5_1V8',17:'CAM_PCLK_1V8',18:'CAM_D4_1V8',19:'CAM_D0_1V8',20:'CAM_D3_1V8',21:'CAM_D1_1V8',22:'CAM_D2_1V8',23:None,24:None,'MP':'GND'}
    add('J701','F32R-1A7H1-11024 / M0031','RehberCamera:M0031_FFC','Connector_FFC-FPC:Amphenol_F32R-1A7x1-11024_1x24-1MP_P0.5mm_Horizontal',p,'camera_connector','24pin0.5mm bottom-contact,2mm-high. Stock KiCad candidate footprint; manufacturer drawing download403 prevented visual comparison. FPC contact side,pin1,flex bend,optical axis and lens focus NOT proven. Join AGND/DGND near connector.',MODULE)
    return ['camera_power_io_analog','camera_power_core','camera_data','camera_sync','camera_control_bus','camera_connector']
