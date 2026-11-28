import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""3V motor rail and two low-side ERM switches. Off-board motors terminate at wire pads."""
from kicad_sheet_writer import box_symbol
from v10_gnss_circuit import footprint
LDO='https://www.ti.com/lit/ds/symlink/tps7a02.pdf'
FET='https://assets.nexperia.com/documents/data-sheet/PMV20XNE.pdf'
DIODE='https://assets.nexperia.com/documents/data-sheet/BAT54H.pdf'
MOTOR='https://precisionmicrodrives.com/cdn/catalog_product/396d1ea7-4702-4e8e-9a74-30515124a196/307-105-datasheet.pdf'
def extend(parts,custom,out):
 fp=out/'footprints/RehberHaptic.pretty';fp.mkdir(parents=True,exist_ok=True)
 footprint(fp,'Motor_Lead_Termination_2Pads',4,3,[(1,-1.25,0,1.5,2),(2,1.25,0,1.5,2)],'Engineering wire solder lands ONLY; motor body is in strap. No paste. Wire gauge, strain relief, sealing and assembly process unqualified.')
 p=fp/'Motor_Lead_Termination_2Pads.kicad_mod';p.write_text(p.read_text().replace('(layers "F.Cu" "F.Paste" "F.Mask")','(layers "F.Cu" "F.Mask")'))
 custom['RehberHaptic:TPS7A02_DBV']=box_symbol('RehberHaptic:TPS7A02_DBV',[(1,'IN','power_in'),(2,'GND','power_in'),(3,'EN','input'),(4,'NC','no_connect'),(5,'OUT','power_out')])
 custom['RehberHaptic:PMV20XNE']=box_symbol('RehberHaptic:PMV20XNE',[(1,'G','input'),(2,'S','passive'),(3,'D','passive')])
 def add(ref,val,lib,foot,pins,note='',source=''):
  parts.append(dict(ref=ref,value=val,lib=lib,footprint=foot,pins={str(k):v for k,v in pins.items()},group='haptic_motors',note=note,dnp=False,source=source))
 add('U501','TPS7A0230PDBVR','RehberHaptic:TPS7A02_DBV','Package_TO_SOT_SMD:SOT-23-5',{1:'SYS',2:'GND',3:'SYS',4:None,5:'MOTOR_3V0'},'Always-enabled3.0V/200mA LDO; independent of MCU3V3. DBV max1.45mm requires TOP placement; not lower1.4mm reserve.',LDO)
 for ref,value,net in [('C501','2.2uF 10V X5R','SYS'),('C502','4.7uF 10V X5R','MOTOR_3V0')]:
  add(ref,value,'Device:C','Capacitor_SMD:C_0603_1608Metric',{1:net,2:'GND'},'At regulator. Output effective capacitance must stay0.5..22uF over voltage and temperature.')
 for idx,side in enumerate(('L','R')):
  n=501+idx;gate='MOTOR_'+side+'_GATE';sw='MOTOR_'+side+'_RETURN'
  add('Q'+str(n),'PMV20XNER','RehberHaptic:PMV20XNE','Package_TO_SOT_SMD:SOT-23',{1:gate,2:'GND',3:sw},'Gate1/source2/drain3;30mohm max at2.5V gate25C; not threshold-only selection.',FET)
  add('R'+str(501+2*idx),'330R','Device:R','Resistor_SMD:R_0402_1005Metric',{1:'MOTOR_'+side+'_PWM',2:gate},'GPIO7/8 used as full-on pulse outputs; no high-frequency PWM needed')
  add('R'+str(502+2*idx),'47k','Device:R','Resistor_SMD:R_0402_1005Metric',{1:gate,2:'GND'},'Local gate pulldown; MCU-side100k remains')
  add('D'+str(n),'BAT54H,115','Device:D_Schottky','Diode_SMD:D_SOD-123F',{1:'MOTOR_3V0',2:sw},'Cathode1 to3V; anode2 to switched return. Clamp inductive flyback; validate cable ringing.',DIODE)
  add('M'+str(n),'307-105 / '+side,'Motor:Motor_DC','RehberHaptic:Motor_Lead_Termination_2Pads',{1:'MOTOR_3V0',2:sw},'OFF-BOARD motor in strap; footprint represents mainboard lead termination ONLY. Prototype sampling specification; final availability/qualification pending.',MOTOR)
  add('C'+str(503+idx),'100nF 10V','Device:C','Capacitor_SMD:C_0402_1005Metric',{1:'MOTOR_3V0',2:'GND'},'Near motor cable termination; not a verified EMI filter')
 return ['haptic_motors']
