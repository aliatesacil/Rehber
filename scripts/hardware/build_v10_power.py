#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Generate the real power-subsystem netlist and local KiCad symbols.

Not a whole-device design or a routed board. Values awaiting qualification are
recorded in BOM notes, rather than represented by fictitious approved parts.
"""
import copy
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import uuid
from kicad_sexpr import child, children, emit, symbol

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/v10/power'
for folder in ['libraries', 'footprints', 'preview', 'reports', 'RehberPower.pretty']:
    (OUT / folder).mkdir(parents=True, exist_ok=True)
FP = Path(os.environ['KICAD9_FOOTPRINT_DIR'])
uid = lambda name: str(uuid.uuid5(uuid.NAMESPACE_URL, 'rehber-v10-power/' + name))
q = lambda s: json.dumps(str(s), ensure_ascii=False)
custom = {}
parts = []


def ic(name, defs):
    half = math.ceil(len(defs) / 2)
    h = (half + 1) * 1.27
    libid = 'RehberPower:' + name
    sym = ['symbol', libid, ['pin_names', ['offset', '.5']],
           ['in_bom', 'yes'], ['on_board', 'yes']]
    for key, val, y in [('Reference', 'U', h+5), ('Value', name, h+2)]:
        sym.append(['property', key, val, ['at', '0', str(y), '0'],
                    ['effects', ['font', ['size', '1', '1']]]])
    sym.append(['symbol', name+'_0_1', ['rectangle', ['start', '-15.24', str(h)],
                ['end', '15.24', str(-h)], ['stroke', ['width', '.254'], ['type', 'default']],
                ['fill', ['type', 'background']]]])
    unit = ['symbol', name+'_1_1']
    for idx, (n, label, kind) in enumerate(defs):
        side, row = divmod(idx, half)
        y = (half-1)*1.27-row*2.54
        unit.append(['pin', kind, 'line', ['at', str(-20.32 if side == 0 else 20.32),
                     str(y), str(0 if side == 0 else 180)], ['length', '5.08'],
                     ['name', label, ['effects', ['font', ['size', '1', '1']]]],
                     ['number', str(n), ['effects', ['font', ['size', '1', '1']]]]])
    sym.append(unit)
    custom[libid] = sym
    return libid


def footprint(name, w, h, pads, source, circle=False):
    """Copper lands transcribed from manufacturer's top-view board drawing.

    Repeated numbers on the RYK corner lands form L-shaped lands. Stencil
    production review remains required; this is not a fabrication release.
    """
    cx=max(w/2,max(abs(x)+sx/2 for _,x,_,sx,_ in pads))+.25
    cy=max(h/2,max(abs(y)+sy/2 for _,_,y,_,sy in pads))+.25
    lines = [f'(footprint {q(name)} (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
             f'(descr {q(source)})',
             f'(fp_rect (start {-w/2} {-h/2}) (end {w/2} {h/2}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
             f'(fp_rect (start {-cx} {-cy}) (end {cx} {cy}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
             f'(fp_text reference "REF**" (at 0 {-h/2-.9}) (layer "F.SilkS") (effects (font (size .6 .6) (thickness .1))))',
             f'(fp_text value {q(name)} (at 0 {h/2+.9}) (layer "F.Fab") (effects (font (size .5 .5) (thickness .1))))',
             f'(fp_circle (center {-w/2-.2} {-h/2-.2}) (end {-w/2-.15} {-h/2-.2}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))']
    for num, x, y, sx, sy in pads:
        shape = 'circle' if circle else 'roundrect'
        rr = '' if circle else f'(roundrect_rratio {min(.05/min(sx, sy), .5)})'
        lines.append(f'(pad {q(num)} smd {shape} (at {x} {y}) (size {sx} {sy}) (layers "F.Cu" "F.Paste" "F.Mask") {rr} (solder_mask_margin .025))')
    lines.append(')')
    (OUT/'RehberPower.pretty'/f'{name}.kicad_mod').write_text('\n'.join(lines)+'\n')


footprint('TI_YFF0015_TPS63811', 1.374, 2.285,
          [(f'{row}{col+1}', (col-1)*.4, (ri-2)*.4, .23, .23)
           for ri, row in enumerate('ABCDE') for col in range(3)],
          'TI SLVSEK4C YFF0015 board layout p41: pitch .4, copper diameter .23; stencil/mask process review pending', True)
footprint('TI_DLC0008B_TPS62840', 1.5, 2,
          [(n, -.65 if n <= 4 else .65, (-.75+.5*(n-1)) if n <= 4 else (.75-.5*(n-5)), .6, .25)
           for n in range(1, 9)], 'TI SLVSEC6D DLC0008B board layout p37; 0.6 x 0.25 lands, .5 pitch')
footprint('TI_RXP0008A_TPS22992', 1.25, 1.5,
          [(1,-.6,-.5,.45,.25),(2,-.475,0,.7,.25),(3,-.6,.5,.45,.25),
           (4,0,.6625,.25,.575),(5,.6,.5,.45,.25),(6,.475,0,.7,.25),
           (7,.6,-.5,.45,.25),(8,0,-.6625,.25,.575)],
          'TI SLVSFT0A RXP0008A board layout p27; NOT RXN TPS22992S footprint')
bp = [(1,-1.3125,-.85,.775,.2),(1,-1.025,-1.1,.2,.7),
      (5,-1.3125,.85,.775,.2),(5,-1.025,1.15,.2,.6),
      (10,1.2875,.85,.825,.2),(10,.975,1.15,.2,.6),
      (14,1.2875,-.85,.825,.2),(14,.975,-1.1,.2,.7)]
bp += [(n,-1.3875,y,.625,.2) for n,y in [(2,-.393),(3,.007),(4,.407)]]
bp += [(n,1.4,y,.6,.2) for n,y in [(13,-.393),(12,.007),(11,.407)]]
bp += [(6,-.625,1.15,.2,.6),(7,-.225,1.15,.2,.6),
       (8,.175,.95,.2,1),(9,.575,.95,.2,1),
       (15,.575,-.95,.2,1),(16,.175,-.95,.2,1),(17,-.225,-.95,.2,1),
       (18,-.625,-1.1405,.2,.619)]
assert len(bp) == 22 and set(n for n,*_ in bp) == set(range(1,19))
footprint('TI_RYK0018A_BQ25628_REVIEW', 2.5, 3, bp,
          'TI SLUSEG4C RYK0018A board layout p87. 22 copper shapes/18 pins, L corner lands overlap. Production stencil and tolerances require review.')

# Nominal land dimensions from manufacturer drawings; maximum body envelopes
# are used for Fab/courtyard reservation. Coilcraft pin1 is the marked start lead.
for name,w,h,pitch,pw,ph,source in [
 ('Coilcraft_XGL3512',3.35,3.65,1.8,.81,3.2,'Coilcraft Doc1648-1 2026-02-19; land0.81x3.2,centres1.8; body3.2x3.5 +/-0.15,Hmax1.2; pin1 marked start lead'),
 ('Coilcraft_XFL4012',4.3,4.3,2.37,.98,3.4,'Coilcraft Doc935-2 2026-03-10; land0.98x3.4,centres2.37; body4x4 +/-0.3,Hmax1.2; pin1 marked start lead'),
 ('Murata_DFE201612E',2.2,1.8,1.6,.8,1.8,'Murata J(E)TE243A-0006D-01 p1/5/7; lands0.8x1.8,gap0.8,overall2.4; body2.0x1.6 +/-0.2,Hmax1.2; no polarity')]:
    footprint(name,w,h,[(1,pitch/2,0,pw,ph),(2,-pitch/2,0,pw,ph)],source)
    path=OUT/'RehberPower.pretty'/f'{name}.kicad_mod'
    lines=[line for line in path.read_text().splitlines() if '(fp_circle' not in line]
    # Manufacturer lands are rectangular, not a generic chip roundrect.
    lines=[line.replace('smd roundrect','smd rect') if '(pad ' in line else line for line in lines]
    import re
    lines=[re.sub(r'\(roundrect_rratio [^)]*\)', '',line) for line in lines]
    if name.startswith('Coilcraft'):
        lines.insert(-1,f'(fp_text user "START/1" (at {w/2+.6} 0 90) (layer "F.Fab") (effects (font (size .4 .4) (thickness .07))))')
    else:
        # Low-insulation core: no exposed copper or vias between electrodes.
        # Surface keepout follows footprint on flip. Inner-layer review remains.
        lines.insert(-1,'(zone (net 0) (net_name "") (layer "F.Cu") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.01) (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed)) (fill (thermal_gap 0.3) (thermal_bridge_width 0.3)) (polygon (pts (xy -0.4 -0.9) (xy 0.4 -0.9) (xy 0.4 0.9) (xy -0.4 0.9))))')
    path.write_text('\n'.join(lines)+'\n')

# Omron A162-E1-07 p2: exact nominal land4.2 outer /2.6 gap =>0.8width.
footprint('Omron_B3U_1000P',3.2,2.7,[(1,1.7,0,.8,1.7),(2,-1.7,0,.8,1.7)],
          'Omron A162-E1-07 p2; no boss/no ground; body3x2.5 +/-0.2; overall terminals4 +/-0.2; actuator1.6+0.15/-0.10. TOP placement.')
sp=OUT/'RehberPower.pretty/Omron_B3U_1000P.kicad_mod'
sp.write_text('\n'.join(line for line in sp.read_text().splitlines() if '(fp_circle' not in line)+'\n')

# Hirose DF65 catalog p3, top-view recommended PCB lands (reference PCB t=1mm).
# Origin: middle electrical contact. The two unnumbered lands are hold-downs.
# Courtyard deliberately includes a provisional mated-housing envelope;
# it does NOT reserve the cable bend or assembly-tool access.
df65 = ['(footprint "Hirose_DF65_3P_1p7V_REVIEW" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(descr "DF65-3P-1.7V(21); Hirose catalog p3 lands. 4A only with AWG24; TOP only; board0.6mm vs reference1mm unqualified")',
 '(fp_text reference "REF**" (at 0 -1.6) (layer "F.SilkS") (effects (font (size .6 .6) (thickness .1))))',
 '(fp_text value "DF65-3P-1.7V(21)" (at 0 7) (layer "F.Fab") (effects (font (size .5 .5) (thickness .1))))',
 '(fp_text user "1" (at -2.3 0) (layer "F.Fab") (effects (font (size .5 .5) (thickness .1))))',
 '(fp_rect (start -4.15 -1) (end 4.15 6.4) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_text user "MATED/CABLE ENVELOPE REVIEW" (at 0 3) (layer "F.Fab") (effects (font (size .35 .35) (thickness .05))))']
for n,x,y,w,h in [('1',-1.7,0,.6,1),('2',0,0,.6,1),('3',1.7,0,.6,1),('',-3.075,5.05,.7,1.8),('',3.075,5.05,.7,1.8)]:
    df65.append(f'(pad {q(n)} smd rect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask"))')
df65.append(')')
(OUT/'RehberPower.pretty/Hirose_DF65_3P_1p7V_REVIEW.kicad_mod').write_text('\n'.join(df65)+'\n')

bq = ic('BQ25628RYK', [(1,'BTST','passive'),(2,'REGN','power_out'),(3,'PMID_GD','open_collector'),
    (4,'ILIM','passive'),(5,'TS_BIAS','power_out'),(6,'TS','input'),(7,'QON','input'),
    (8,'BAT','power_in'),(9,'SYS','power_out'),(10,'STAT','open_collector'),(11,'INT','open_collector'),
    (12,'SDA','bidirectional'),(13,'SCL','input'),(14,'CE_N','input'),(15,'GND','power_in'),
    (16,'SW','passive'),(17,'PMID','passive'),(18,'VBUS','power_in')])
boost = ic('TPS63811YFF', [('A1','EN','input'),('A2','VIN','power_in'),('A3','VIN','passive'),
    ('B1','VSEL','input'),('B2','LX1','passive'),('B3','LX1','passive'),('C1','AGND','power_in'),
    ('C2','GND','passive'),('C3','GND','passive'),('D1','SCL','input'),('D2','LX2','passive'),
    ('D3','LX2','passive'),('E1','SDA','bidirectional'),('E2','VOUT','power_out'),('E3','VOUT','passive')])
load = ic('TPS22992RXP', [(1,'VBIAS','power_in'),(2,'VIN','power_in'),(3,'PG','open_collector'),
    (4,'GND','power_in'),(5,'QOD','passive'),(6,'VOUT','power_out'),(7,'CT','passive'),(8,'ON','input')])
buck = ic('TPS62840DLC', [(1,'GND','power_in'),(2,'VIN','power_in'),(3,'MODE','input'),
    (4,'EN','input'),(5,'VSET','passive'),(6,'STOP','input'),(7,'SW','power_out'),(8,'VOS','input')])


def add(ref, value, lib, fp, pins, group, note='', dnp=False, source=''):
    parts.append(dict(ref=ref, value=value, lib=lib, footprint=fp,
                      pins={str(k):v for k,v in pins.items()}, group=group,
                      note=note, dnp=dnp, source=source))


counts = {'R':0,'C':0}
def passive(kind, value, a, b, group, note='', fp=None, dnp=False):
    counts[kind] += 1
    ref = kind+str(counts[kind])
    fp = fp or ('Resistor_SMD:R_0402_1005Metric' if kind == 'R' else 'Capacitor_SMD:C_0402_1005Metric')
    add(ref, value, 'Device:'+kind, fp, {1:a,2:b}, group, note, dnp)
    return ref


def cap(value, net, group, note='', large=False):
    return passive('C', value, net, 'GND', group, note,
                   fp='Capacitor_SMD:C_0603_1608Metric' if large else None)


g = 'charger'
add('U1','BQ25628RYKR',bq,'RehberPower:TI_RYK0018A_BQ25628_REVIEW',
    {1:'CHG_BTST',2:'CHG_REGN',3:None,4:'CHG_ILIM',5:'TS_BIAS',6:'BAT_NTC',7:'CHG_QON',
     8:'BAT_PACK',9:'SYS',10:'CHG_STAT',11:'CHG_INT',12:'PWR_SDA',13:'PWR_SCL',14:'CHG_CE_N',
     15:'GND',16:'CHG_SW',17:'CHG_PMID',18:'CHARGE_5V'},g,
    'Requires qualified protected battery pack and charger profile; R_ARM omitted initially',
    source='https://www.ti.com/lit/ds/symlink/bq25628.pdf')
add('L1','1uH XGL3512-102MEC','Device:L','RehberPower:Coilcraft_XGL3512',{1:'CHG_SW',2:'SYS'},g,
    'Manufacturer land; marked start lead1 to SW. 1.2mm max. Charge/system peak and thermal qualification pending.',source='https://www.coilcraft.com/getmedia/224873f4-ad46-4ca9-b3ca-8ee48be0a630/xgl3512.pdf')
passive('C','47nF 10V','CHG_BTST','CHG_SW',g,'Bootstrap capacitor; not to ground')
cap('4.7uF 10V','CHG_REGN',g)
cap('1uF 10V','CHARGE_5V',g)
cap('10uF 10V','CHG_PMID',g,large=True)
cap('22uF 10V','SYS',g,large=True)
cap('22uF 10V','SYS',g,large=True)
cap('10uF 10V','BAT_PACK',g,large=True)
passive('R','3.01k 1%','CHG_ILIM','GND',g,'KILIM 2250..2750 Aohm; nominal 0.831A, maximum 0.923A including resistor -1%; external limit must remain enabled')
passive('R','5.23k 1%','TS_BIAS','BAT_NTC',g,'Panasonic ERJ2RKF5231X candidate,0402,1%,100ppm/K,0.1W; generic KiCad land not assembly-qualified. With pack103AT-2 10k NTC and30.1k parallel; never replace NTC with fixed resistor. https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ2RKF5231X')
passive('R','30.1k 1%','BAT_NTC','GND',g,'Panasonic ERJ2RKF3012X candidate,0402,1%,100ppm/K,0.1W; generic KiCad land not assembly-qualified. https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ2RKF3012X')
passive('R','100k','SYS','CHG_CE_N',g,'Charging disabled when Q1 is off, including MCU reset')
add('Q1','2N7002','Transistor_FET:2N7002','Package_TO_SOT_SMD:SOT-23',
    {1:'CHG_GATE',2:'GND',3:'CHG_ARM_DRAIN'},g,'Nexperia 2N7002 candidate; SOT23 max2.5x3.0x1.1mm lead/body envelope. RDSon not guaranteed at3.3V; CE sink/leakage across temperature and GPIO drive need qualification.',source='https://assets.nexperia.com/documents/data-sheet/2N7002.pdf')
arm = passive('R','0R ARM / DNP','CHG_ARM_DRAIN','CHG_CE_N',g,
    'Do not populate until cell charge voltage/current/temperature profile and firmware watchdog behavior are qualified',dnp=True)
passive('R','100R','CHARGE_ALLOW','CHG_GATE',g,'Panasonic ERJ2RKF1000X candidate;0402,1%,0.1W. Generic land and assembly unqualified.')
passive('R','100k','CHG_GATE','GND',g,'Panasonic ERJ2RKF1003X candidate;0402,1%,0.1W. Gate pulldown; leakage/temperature qualification pending.')
passive('R','10k','CHG_STAT','MCU_3V3',g)
passive('R','10k','CHG_INT','MCU_3V3',g)
add('J1','5V adapter pads','Connector_Generic:Conn_01x02','',{1:'CHARGE_5V',2:'GND'},g,
    'Dedicated regulated 5V >=1A source; pogo contact geometry/input ESD and polarity protection pending')
add('J2','DF65-3P-1.7V(21)','Connector_Generic:Conn_01x03','RehberPower:Hirose_DF65_3P_1p7V_REVIEW',{1:'BAT_PACK',2:'GND',3:'BAT_NTC'},g,
    'Candidate mate DF65-3S-1.7C +3x DF65-2428SCF, AWG24 power pair mandatory (4A; AWG26/28 only2.5A). Protected pack and NTC required; custom pinout, crimp, cable restraint, 0.6mm PCB and thermal qualification pending.',
    source='https://www.hirose.com/product/p/CL0666-6004-5-21')
add('SW1','B3U-1000P / Ship wake','Switch:SW_Push','RehberPower:Omron_B3U_1000P',{1:'CHG_QON',2:'GND'},g,
    'QON typical5V/250k gives20uA; minimum contact-load reference10uA/1V is not guaranteed lifetime. Recessed actuator,sealing and hardware wake/reset test pending.',source='https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3u.pdf')

g='modem_rail'
add('U2','TPS63811YFFR',boost,'RehberPower:TI_YFF0015_TPS63811',
    {'A1':'BB_EN','A2':'SYS','A3':'SYS','B1':'GND','B2':'BB_LX1','B3':'BB_LX1',
     'C1':'GND','C2':'GND','C3':'GND','D1':'PWR_SCL','D2':'BB_LX2','D3':'BB_LX2',
     'E1':'PWR_SDA','E2':'PRE_3V8','E3':'PRE_3V8'},g,
    'I2C 0x75; both VOUT registers 0x50, CONTROL range=0; EN must be high to program',
    source='https://www.ti.com/lit/ds/symlink/tps63810.pdf')
add('L2','0.47uH XFL4012-471MEC','Device:L','RehberPower:Coilcraft_XFL4012',{1:'BB_LX1',2:'BB_LX2'},g,
    'Manufacturer land;1.2mm max. Both ends switch; marked lead1 to LX1. Effective L/current/thermal qualification pending; not the TI reference XFL4015.',source='https://www.coilcraft.com/getmedia/2d7c4d90-1677-4c05-9569-33b6dc7153e7/xfl4012.pdf')
cap('10uF 10V','SYS',g,'TPS63811 requires >=5uF effective including DC bias',large=True)
for _ in range(3):
    cap('22uF 10V','PRE_3V8',g,'GRM187R61A226ME15 family candidate; >=16uF total EFFECTIVE required; verify exact ordering code/DC-bias curve',large=True)
cap('100nF 10V','PRE_3V8',g)
passive('R','100k','BB_EN','GND',g,'Converter disabled during GPIO high-impedance/reset')
add('U3','TPS22992RXPR',load,'RehberPower:TI_RXP0008A_TPS22992',
    {1:'PRE_3V8',2:'PRE_3V8',3:'LTE_PG',4:'GND',5:'LTE_QOD',6:'LTE_3V8',7:'LTE_CT',8:'LTE_CONNECT'},g,
    'VBIAS tied to PRE_3V8, NOT SYS: VIN must not exceed VBIAS. Standard TPS22992 has no S-variant short-circuit feature.',
    source='https://www.ti.com/lit/ds/symlink/tps22992.pdf')
cap('1uF 10V','PRE_3V8',g,'TI TPS22992 section11 recommends1uF in most cases; exact SKU/DC-bias and transient response must be qualified')
cap('4.7nF 50V C0G','LTE_CT',g,'CT can reach15V: rated>=30V required. Slew candidate; VBIAS5V formula cannot qualify3.8V timing')
passive('R','100R','LTE_QOD','LTE_3V8',g,'Controlled discharge resistor; verify pulse rating against total output capacitance')
passive('R','100k','LTE_CONNECT','GND',g,'Independent hardware load isolation during MCU reset')
passive('R','10k','LTE_PG','MCU_3V3',g,'PG is valid only while VBIAS is powered; firmware also requires valid ADC measurement')
for _ in range(3):
    cap('47uF 6.3V','LTE_3V8',g,'GRM188R60J476ME15 family candidate; effective transient storage must be measured',large=True)
cap('100nF 10V','LTE_3V8',g)

g='logic_and_sense'
add('U4','TPS62840DLCR',buck,'RehberPower:TI_DLC0008B_TPS62840',
    {1:'GND',2:'SYS',3:'GND',4:'SYS',5:'MCU_VSET',6:'GND',7:'MCU_SW',8:'MCU_3V3'},g,
    '750mA rail for MCU/GNSS/camera only; audio and motors must use separate SYS-fed rails',
    source='https://www.ti.com/lit/ds/symlink/tps62840.pdf')
add('L3','2.2uH DFE201612E-2R2M=P2','Device:L','RehberPower:Murata_DFE201612E',{1:'MCU_SW',2:'MCU_3V3'},g,
    'Manufacturer land; max2.2x1.8x1.2mm. Keep copper/vias out from under core except electrodes. Current/thermal/assembly qualification pending.',source='https://pim.murata.com/asset/pim4/inductor/J(E)TE243A-0006_PDF_INDUCTOR?lastModifiedDatetime=20250708072023')
passive('R','267k 1%','MCU_VSET','GND',g,'TPS62840 DLC table: 3.3V setting, not interchangeable with TPS62842')
cap('4.7uF 10V','SYS',g,'GRM155R61A475MEAAD reference candidate')
cap('22uF 6.3V','MCU_3V3',g,'Verify effective LC filter values per datasheet',large=True)
cap('100nF 10V','MCU_3V3',g)
passive('R','4.7k','PWR_SCL','MCU_3V3',g,'100kHz initial bus target; verify rise time before enabling faster bus. Panasonic ERJ2RKF4701X candidate;0402,1%,0.1W; land/assembly unqualified.')
passive('R','4.7k','PWR_SDA','MCU_3V3',g,'Panasonic ERJ2RKF4701X candidate;0402,1%,0.1W; land/assembly and bus rise time unqualified.')
for rail, sense in [('PRE_3V8','ADC_PRE'),('LTE_3V8','ADC_LTE'),('SYS','ADC_SYS')]:
    passive('R','47k 1%',rail,sense,g,'Divider 1:2; ADC calibration and pin allocation required')
    passive('R','47k 1%',sense,'GND',g)
    cap('100nF 10V',sense,g,'2.35ms nominal RC; sample only after settling, use fresh calibrated mV values')

# Keep all existing designators stable; near-pin PMID HF bypass is new C25.
add('C25','100nF 50V X7R','Device:C','Capacitor_SMD:C_0402_1005Metric',
    {1:'CHG_PMID',2:'GND'},'charger',
    'TDK C1005X7R1H104K050BB candidate;100nF +/-10%,50V,X7R,body1.00x0.50x0.50 +/-0.05mm. IPC0402 land vs TDK recommended land, DC-bias and assembly qualification pending',
    source='https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X7R1H104K050BB')

libs = {p['lib']:copy.deepcopy(custom.get(p['lib']) or symbol(p['lib'])) for p in parts}
libs['power:PWR_FLAG'] = symbol('power:PWR_FLAG')
rootid=uid('root');project='rehber-v10-power'
fx='(effects (font (size 1 1)))'
root=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A4") (lib_symbols)',
      '(title_block (title "REHBER v10 / 47 x 41 x 10.7 mm / power subsystem") (rev "0.10-power-draft"))']
groups=['charger','modem_rail','logic_and_sense']
warnings={
 'charger':f'{arm} ARM is DNP: charging remains disabled until pack and firmware profile are qualified.',
 'modem_rail':'Default OFF. Program 3.8V, verify registers + ADC, then close U3. Modem PWRKEY follows rail-ready.',
 'logic_and_sense':'3.3V / 750mA. Audio and haptics are NOT powered here. ADC calibration / MCU mapping pending.'}
for page,group in enumerate(groups,2):
    sid=uid('sheet-'+group);y=30+(page-2)*42
    root.append(f'(sheet (at 25 {y}) (size 95 28) (stroke (width .1524) (type default)) (fill (color 0 0 0 0)) (uuid {sid}) (property "Sheetname" {q(group)} (at 25 {y-1} 0) {fx}) (property "Sheetfile" {q(group+".kicad_sch")} (at 25 {y+29} 0) {fx}) (instances (project {q(project)} (path "/{rootid}" (page "{page}")))))')
    subset=[p for p in parts if p['group']==group]
    used={p['lib']:libs[p['lib']] for p in subset};used['power:PWR_FLAG']=libs['power:PWR_FLAG']
    sch=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {uid("screen-"+group)}) (paper "A3") (title_block (title {q("REHBER v10 / "+group+" / DRAFT")}) (rev "0.10-power"))',
         '(lib_symbols '+' '.join(emit(s) for s in used.values())+')']
    # Keep ICs in a wide left column; passives in three columns, 7 or8 rows.
    big=0;small=0
    for c in subset:
        is_big=c['ref'].startswith('U')
        if is_big:
            sx=63.5;sy=63.5+big*76.2;big+=1
        else:
            rows=8 if group=='charger' else 7
            col=small//rows;row=small%rows
            sx=160.02+col*83.82;sy=35.56+row*30.48;small+=1
        assert sx<390 and sy<255,(group,c['ref'],sx,sy)
        c['sch']=[sx,sy];sym=libs[c['lib']];ref=c['ref']
        ps=[pin for u in children(sym,'symbol') for pin in children(u,'pin')]
        top=max(float(child(pin,'at')[2]) for pin in ps)+7
        sch.append(f'(symbol (lib_id {q(c["lib"])}) (at {sx} {sy} 0) (unit 1) (in_bom yes) (on_board yes) (dnp {"yes" if c["dnp"] else "no"}) (uuid {uid(ref)})')
        for name,value,dy in [('Reference',ref,-top),('Value',c['value'],-top+2.54),('Footprint',c['footprint'],0),('Datasheet',c['source'],0)]:
            eff='(effects (font (size 1 1))'+(' (hide yes)' if name in ('Footprint','Datasheet') else '')+')'
            tx,ty=sx,sy+dy
            if ref[0] in 'RCL' and name in ('Reference','Value'):
                tx=sx-5.08;ty=sy+(-1.27 if name=='Reference' else 1.27)
                eff='(effects (font (size 1 1)) (justify right))'
            if ref[0]=='Q' and name in ('Reference','Value'):
                tx=sx+7.62;ty=sy+(-1.27 if name=='Reference' else 1.27)
                eff='(effects (font (size 1 1)) (justify left))'
            sch.append(f'(property {q(name)} {q(value)} (at {tx} {ty} 0) {eff})')
        sch.append(f'(instances (project {q(project)} (path "/{rootid}/{sid}" (reference {q(ref)}) (unit 1)))))')
        for pin in ps:
            n=child(pin,'number')[1];a=child(pin,'at');ang=int(a[3])
            px=round(sx+float(a[1]),5);py=round(sy-float(a[2]),5);net=c['pins'].get(n)
            if net is None:
                sch.append(f'(no_connect (at {px} {py}) (uuid {uid(ref+n+"nc")}))');continue
            dx,dy={0:(-3.81,0),180:(3.81,0),90:(0,3.81),270:(0,-3.81)}[ang]
            ex=round(px+dx,5);ey=round(py+dy,5)
            sch.append(f'(wire (pts (xy {px} {py}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {uid(ref+n+"w")}))')
            sch.append(f'(global_label {q(net)} (shape input) (at {ex} {ey} {180 if ang==0 else 0}) (effects (font (size .9 .9)) (justify {"right" if ang==0 else "left"})) (uuid {uid(ref+n+"l")}))')
    # External pack/adapter supply power; MCU_3V3 is driven through L3. No arbitrary flag on unpowered rail.
    flags=['CHARGE_5V','BAT_PACK','GND'] if group=='charger' else ['MCU_3V3'] if group=='logic_and_sense' else []
    for i,net in enumerate(flags):
        ref='#FLG'+group+str(i);x=25.4+30.48*i;y=243.84
        sch.append(f'(symbol (lib_id "power:PWR_FLAG") (at {x} {y} 0) (unit 1) (in_bom no) (on_board yes) (dnp no) (uuid {uid(ref)}) (property "Reference" {q(ref)} (at {x} {y-8} 0) {fx}) (property "Value" "PWR_FLAG" (at {x} {y-4} 0) {fx}) (instances (project {q(project)} (path "/{rootid}/{sid}" (reference {q(ref)}) (unit 1)))))')
        sch.append(f'(global_label {q(net)} (shape input) (at {x} {y} 0) (effects (font (size .9 .9)) (justify left)) (uuid {uid(ref+"l")}))')
    sch.append(f'(text {q(warnings[group])} (at 15 263 0) (effects (font (size 1 1)) (justify left)) (uuid {uid(group+"note")}))')
    sch.append('(embedded_fonts no))')
    (OUT/(group+'.kicad_sch')).write_text('\n'.join(sch)+'\n')
for idx,line in enumerate(['Power subsystem only: not a complete bracelet circuit or production PCB.',
    '47 x 41 x 10.7 mm goal; exact placement, RF, thermal and battery validation remain open.',
    'Interface: PWR_SDA/SCL; BB_EN; LTE_CONNECT; LTE_PG; ADC_PRE/LTE/SYS;',
    'CHARGE_ALLOW; CHG_STAT/INT. MCU GPIO assignment is not yet released.',
    'Do not connect a 4.35V cell directly to the 4.3V-max modem.',
    'No charger firmware profile is approved. ARM resistor is DNP.']):
    root.append(f'(text {q(line)} (at 20 {167+idx*5} 0) (effects (font (size 1 1)) (justify left)) (uuid {uid("note"+str(idx))}))')
root.append('(embedded_fonts no))')
(OUT/(project+'.kicad_sch')).write_text('\n'.join(root)+'\n')
(OUT/(project+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':project+'.kicad_pro','version':1}},indent=2)+'\n')
bylib={}
for libid,sym in libs.items():
    lib,name=libid.split(':');s=copy.deepcopy(sym);s[1]=name;bylib.setdefault(lib,[]).append(emit(s))
for lib,syms in bylib.items():
    (OUT/'libraries'/f'{lib}.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(syms)+')\n')
(OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) '+' '.join(f'(lib (name {q(lib)}) (type "KiCad") (uri "${{KIPRJMOD}}/libraries/{lib}.kicad_sym") (options "") (descr "Local copy"))' for lib in bylib)+')\n')
fplibs={'RehberPower'}
for c in parts:
    if not c['footprint']:continue
    lib,name=c['footprint'].split(':');fplibs.add(lib)
    if lib=='RehberPower':continue
    dest=OUT/'footprints'/(lib+'.pretty');dest.mkdir(exist_ok=True)
    shutil.copyfile(FP/(lib+'.pretty')/(name+'.kicad_mod'),dest/(name+'.kicad_mod'))
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) '+' '.join(f'(lib (name {q(lib)}) (type "KiCad") (uri "${{KIPRJMOD}}/'+('RehberPower.pretty' if lib=='RehberPower' else 'footprints/'+lib+'.pretty')+'") (options "") (descr "Local footprint"))' for lib in sorted(fplibs))+')\n')
(OUT/'design.json').write_text(json.dumps(parts,ensure_ascii=False,indent=2)+'\n')
with (OUT/'bom.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['Reference','Value','Footprint','DNP','Qualification notes','Source'])
    for c in parts:w.writerow([c[k] for k in ['ref','value','footprint','dnp','note','source']])
print(f'{len(parts)} real power-circuit components, 3 subsystem sheets; ARM resistor {arm} DNP')
