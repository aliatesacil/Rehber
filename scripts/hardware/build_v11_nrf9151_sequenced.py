#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Extend the preserved nRF9151 core with sequencer, isolation and reset.

This is a native electrical review assembly, not the complete wearable layout.
"""
from pathlib import Path
import copy, csv, hashlib, json, shutil
import pcbnew as p
from kicad_sheet_writer import box_symbol, write_sheet, ident
from kicad_sexpr import parse, children, emit

R = Path(__file__).resolve().parents[2]
O = R/'hardware/v10/research/nrf9151-sequenced'
CORE = R/'hardware/v10/research/nrf9151-core'
BASE = R/'hardware/v10/research/resistor-array-candidate'
LIB = O/'RehberSequence.pretty'
PROJECT = 'nrf9151-sequenced-review'
PREFIX = 'RehberSequence:'
for d in [O, LIB, O/'reports', O/'preview', O/'sources']: d.mkdir(parents=True, exist_ok=True)
dump = lambda path, v: path.write_text(json.dumps(v, indent=2, ensure_ascii=False)+'\n')
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
mm = p.FromMM
pt = lambda x, y: p.VECTOR2I(mm(x), mm(y))
b = p.BOARD(); b.SetCopperLayerCount(4)
plugin = p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP)
custom = {}
for path in [*CORE.glob('*.kicad_sch'), *BASE.glob('*.kicad_sch')]:
    for libs in children(parse(path.read_text()), 'lib_symbols'):
        for s in children(libs, 'symbol'): custom[s[1]] = s

# Reuse audited terminal geometry; references have their own project-local lib.
sources = {f.stem:f for f in (CORE/'RehberNordic.pretty').glob('*.kicad_mod')}
sources.update({
 'Supervisor_DRV':R/'hardware/v10/research/supervisor-drv-candidate/RehberSupervisor.pretty/TI_DRV0006_TPS3808_REVIEW.kicad_mod',
 'Switch_RXP':R/'hardware/v10/power/RehberPower.pretty/TI_RXP0008A_TPS22992.kicad_mod',
 'Translator_DTT':R/'hardware/v10/electrical/footprints/RehberGNSS.pretty/TI_DTT0008A_TXU0202.kicad_mod',
 'SOT23':R/'hardware/v10/electrical/footprints/Package_TO_SOT_SMD.pretty/SOT-23.kicad_mod',
})
for name, src in sources.items():
    f = p.FootprintLoad(str(src.parent), src.stem); assert f, src
    f.SetFPID(p.LIB_ID('RehberSequence', name)); f.Models().clear()
    plugin.FootprintSave(str(LIB), f)

# TI DRL0005A example, drawing4220753/E: top view, 0.67x0.30 lands,
# 1.48 mm row separation, 0.5 mm pitch; pin1 upper left. Not mirrored.
f = p.FOOTPRINT(b); f.SetFPID(p.LIB_ID('RehberSequence', 'TI_DRL0005A_AUP1G17'))
f.SetAttributes(p.FP_SMD); f.SetReference('U'); f.SetValue('SN74AUP1G17DRLR')
for n, x, y in [(1,-.74,-.5),(2,-.74,0),(3,-.74,.5),(4,.74,.5),(5,.74,-.5)]:
    q=p.PAD(f); q.SetNumber(str(n)); q.SetAttribute(p.PAD_ATTRIB_SMD)
    q.SetShape(p.PAD_SHAPE_ROUNDRECT); q.SetRoundRectRadiusRatio(.05/.3)
    q.SetSize(pt(.67,.3)); q.SetPosition(pt(x,y))
    ls=p.LSET()
    for layer in [p.F_Cu,p.F_Paste,p.F_Mask]:ls.AddLayer(layer)
    q.SetLayerSet(ls); q.SetLocalSolderMaskMargin(mm(.05)); f.Add(q)
for layer, w, h in [(p.F_Fab,1.2,1.6),(p.F_CrtYd,2.7,2.15)]:
    s=p.PCB_SHAPE(); s.SetShape(p.SHAPE_T_RECT); s.SetLayer(layer)
    s.SetStart(pt(-w/2,-h/2)); s.SetEnd(pt(w/2,h/2)); s.SetWidth(mm(.05)); f.Add(s)
plugin.FootprintSave(str(LIB),f)

groups={k:[] for k in ['module','sequencer','uart','reset','boundary']}
for part in json.loads((CORE/'design.json').read_text()):
    if part['ref'].startswith('#'): continue
    part['footprint']=PREFIX+part['footprint'].split(':')[1]
    part['pins']={n:('NRF_ENABLE' if net=='NRF_ENABLE_OD' else net) for n,net in part['pins'].items()}
    groups['module'].append(part)

def ic(group,ref,name,mpn,fp,defs,pins,xy,url):
    lib=PREFIX+name; custom[lib]=box_symbol(lib,defs)
    groups[group].append(dict(ref=ref,value=mpn,lib=lib,footprint=PREFIX+fp,
        pins={str(k):v for k,v in pins.items()},xy=xy,mpn=mpn,source=url))
def passive(group,ref,value,net1,net2,xy,mpn='',fp='DK_0201'):
    groups[group].append(dict(ref=ref,value=value,lib='Device:C' if ref[0]=='C' else 'Device:R',
        footprint=PREFIX+fp,pins={'1':net1,'2':net2},xy=xy,mpn=mpn,
        source='https://www.ti.com/lit/ds/symlink/tps3808.pdf' if group=='sequencer' else ''))
TI='https://www.ti.com/lit/ds/symlink/'
ic('sequencer','U902','TPS3808G01_DRV','TPS3808G01DRVR','Supervisor_DRV',
    [(1,'VDD','power_in'),(2,'SENSE','input'),(3,'CT','passive'),(4,'MR_N','input'),(5,'GND','power_in'),(6,'RESET_N','open_collector'),(7,'EP','power_in')],
    {1:'MCU_3V3',2:'NRF_VDD_SENSE',3:None,4:'NRF_GPIO_REQ',5:'GND',6:'NRF_DELAY_OK_N',7:'GND'},[76.2,66.04],TI+'tps3808.pdf')
ic('sequencer','U903','SN74AUP1G17_DRL','SN74AUP1G17DRLR','TI_DRL0005A_AUP1G17',
    [(1,'NC','no_connect'),(2,'A','input'),(3,'GND','power_in'),(4,'Y','output'),(5,'VCC','power_in')],
    {1:None,2:'NRF_DELAY_OK_N',3:'GND',4:'NRF_GPIO_SWITCH_ON',5:'MCU_3V3'},[190.5,66.04],TI+'sn74aup1g17.pdf')
ic('sequencer','U904','TPS22992_RXP','TPS22992RXPR','Switch_RXP',
    [(1,'VBIAS','power_in'),(2,'VIN','power_in'),(3,'PG','open_collector'),(4,'GND','power_in'),(5,'QOD','passive'),(6,'VOUT','power_out'),(7,'CT','passive'),(8,'ON','input')],
    {1:'MCU_3V3',2:'MCU_3V3',3:'NRF_GPIO_PG',4:'GND',5:None,6:'NRF_GPIO_3V3',7:'NRF_GPIO_CT',8:'NRF_GPIO_SWITCH_ON'},[309.88,66.04],TI+'tps22992.pdf')
for row in [
 ('R902','71.5k 0.5%','NRF_VDD','NRF_VDD_SENSE',[63.5,119.38],'RC0201DR-0771K5L'),
 ('R903','10k 0.5%','NRF_VDD_SENSE','GND',[114.3,119.38],'RC0201DR-0710KL'),
 ('R904','10k 1%','NRF_GPIO_REQ','GND',[165.1,119.38],'RC0201FR-0710KL'),
 ('R905','100k 1%','MCU_3V3','NRF_DELAY_OK_N',[215.9,119.38],'RC0201FR-07100KL'),
 ('R906','100k 1%','NRF_GPIO_SWITCH_ON','GND',[266.7,119.38],'RC0201FR-07100KL'),
 ('R914','100k 1%','MCU_3V3','NRF_GPIO_PG',[317.5,119.38],'RC0201FR-07100KL'),
 ('C909','100nF 6.3V','MCU_3V3','GND',[63.5,170.18],'GRM033R60J104ME19'),
 ('C910','1nF C0G 50V','NRF_VDD_SENSE','GND',[114.3,170.18],'C0201C102J5GACTU'),
 ('C911','100nF 6.3V','MCU_3V3','GND',[165.1,170.18],'GRM033R60J104ME19'),
 ('C912','1uF 10V','MCU_3V3','GND',[215.9,170.18],'GRM033R61A105ME15'),
 ('C913','2.2nF C0G 50V','NRF_GPIO_CT','GND',[266.7,170.18],'GRM1555C1H222JA01'),
]:passive('sequencer',*row,fp='C_0402_1005Metric' if row[0]=='C913' else 'DK_0201')
for ref,inputs,xy in [
 ('U905',('NRF_TX_TO_HOST','HOST_RX','HOST_TX','NRF_RX_FROM_HOST','NRF_UART_OE'),[88.9,63.5]),
 ('U906',('NRF_RTS_TO_HOST_CTS','HOST_CTS','HOST_RTS','NRF_CTS_FROM_HOST_RTS','NRF_FLOW_OE'),[281.94,63.5])]:
    b2,a2,a1,b1,oe=inputs
    ic('uart',ref,'TXU0202_DTT','TXU0202DTTR','Translator_DTT',
      [(1,'B2','input'),(2,'GND','power_in'),(3,'VCCA','power_in'),(4,'A2Y','output'),(5,'A1','input'),(6,'OE','input'),(7,'VCCB','power_in'),(8,'B1Y','output')],
      {1:b2,2:'GND',3:'MCU_3V3',4:a2,5:a1,6:oe,7:'NRF_GPIO_3V3',8:b1},xy,TI+'txu0202.pdf')
for i,(ref,net) in enumerate([('R910','NRF_UART_OE'),('R911','NRF_FLOW_OE'),('R912','NRF_RX_FROM_HOST'),('R913','NRF_CTS_FROM_HOST_RTS')]):
    passive('uart',ref,'100k 1%',net,'GND',[63.5+i*76.2,121.92],'RC0201FR-07100KL')
for i,(ref,net) in enumerate([('C914','MCU_3V3'),('C915','NRF_GPIO_3V3'),('C916','MCU_3V3'),('C917','NRF_GPIO_3V3')]):
    passive('uart',ref,'100nF 6.3V',net,'GND',[63.5+i*76.2,177.8],'GRM033R60J104ME19')
ic('reset','Q901','PMV20XNER','PMV20XNER','SOT23',[(1,'G','input'),(2,'S','passive'),(3,'D','open_collector')],
   {1:'NRF_RESET_GATE',2:'GND',3:'NRF_RESET_DRAIN'},[101.6,71.12], 'https://assets.nexperia.com/documents/data-sheet/PMV20XNE.pdf')
for row in [
 ('R907','1k 1%','NRF_RESET_DRAIN','NRF_RESET_OD',[190.5,71.12],'RC0201FR-071KL'),
 ('R908','330R 1%','NRF_RESET_CMD','NRF_RESET_GATE',[63.5,137.16],'RC0201FR-07330RL'),
 ('R909','30.1k 0.5%','NRF_RESET_GATE','GND',[127,137.16],'RC0201DR-0730K1L'),
 ('C918','100nF 6.3V','NRF_RESET_OD','GND',[254,71.12],'GRM033R60J104ME19'),
]:passive('reset',*row)

# Explicit logical boundary only. No hidden driver suppression or dummy PCB
# parts: the named external host/supply/RF/eSIM circuitry remains unimplemented.
defs=[]; pins={}
for net,kind in [
 ('GND','power_out'),('VDD_SOURCE','power_out'),('NRF_VDD','power_out'),('MCU_3V3','power_out'),
 ('NRF_GPIO_REQ','output'),('NRF_GPIO_PG','input'),('NRF_UART_OE','output'),('NRF_FLOW_OE','output'),
 ('NRF_RESET_CMD','output'),('HOST_TX','output'),('HOST_RX','input'),('HOST_RTS','output'),('HOST_CTS','input'),
 ('NRF_SWDCLK','output'),('NRF_SWDIO','bidirectional'),('SIM_RST_1V8','passive'),('SIM_IO_1V8','passive'),
 ('SIM_CLK_1V8','passive'),('SIM_1V8','passive'),('LTE_RF_50R','passive'),('GPS_RF_50R','passive'),('GNSS_LNA_EN','passive')]:
    n=len(defs)+1; defs.append((n,net,kind)); pins[str(n)]=net
lib=PREFIX+'External_contract'; custom[lib]=box_symbol(lib,defs)
groups['boundary']=[dict(ref='#EXT901',value='EXTERNAL CONTRACT ONLY / NOT PHYSICAL CIRCUIT',lib=lib,footprint='',pins=pins,xy=[170.18,101.6])]

notes={
 'module':['nRF9151 core inherited from113-terminal source review. ENABLE follows VDD through10k.',
 'C908 is SIM bypass; C918 on reset sheet is the Nordic nRESET bypass.',
 'VDD must remain3.0..5.5V including transients. Preserve external3.8V converter initially.',
 'RF matching, GNSS LNA/filter, eSIM, debug fixture and Nordic application are external.'],
 'sequencer':['CT on U902 OPEN:12..28ms delay after SENSE+MR valid; exceeds Nordic6ms minimum.',
 'QOD deliberately NC: VDD_GPIO is floated when disabled. PG indicates switch gate, NOT measured output voltage.',
 'MR request needs10k pulldown because supervisor has70k minimum internal pullup.',
 'AUP buffer separates supervisor VOL0.4V from load-switch VIL0.35V.',
 'DC check at buffer3.0V table point only; startup ramps/brownout/full3.3V tolerance need bench qualification.'],
 'uart':['VCCA=host3.3V, VCCB=switched nRF GPIO rail. DTT pinout differs from DTM.',
 'Host TX/RTS LOW before OE LOW, GPIO request LOW, then external main VDD OFF.',
 '100k pulldowns assume nRF firmware disables UART input pullups. Off-state leakage budget remains open.',
 'Two separate OE nets map to existing IOX bits7/11; do not short independent IOX outputs.'],
 'reset':['No external pullup on nRESET; internal13k to2.2V only. Open-drain MOSFET +1k+100nF.',
 'RC changes reset pulse duration.5ms prototype pulse is a firmware assumption, not qualified min at pin9.',
 'Holding nRESET LOW during power-up does NOT prevent code execution: it is not a boot interlock.'],
 'boundary':['Logical interface contract, not populated hardware. External3.8V regulator/switch must sequence main VDD.',
 'NRF_VDD power flag describes the same external supply after FB901, not a second source.',
 'Host mapping: GPIO_REQ<-IOX5; UART_OE<-IOX7; FLOW_OE<-IOX11; RESET_CMD<-IOX9; PG->IOX15.',
 'HOST_TX/RX use existing modem UART; HOST_RTS/CTS reuse old GNSS UART pins; firmware remap NOT integrated.',
 'No statement of completed47x41x9.85mm/60g wristband, antenna, operator profile, or firmware bridge.'],
}
rootid=ident(PROJECT); allparts=[]; sheetids={}
root=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A4") (lib_symbols)',
 f'(text "nRF9151 / sequenced electrical REVIEW / NOT full wearable" (at 20 20 0) (effects (font (size 1.8 1.8)) (justify left)) (uuid {ident(PROJECT+"title")}))']
for i,(name,parts) in enumerate(groups.items()):
    sid=ident(PROJECT+'/'+name); sheetids[name]=sid
    write_sheet(O/(name+'.kicad_sch'),PROJECT,rootid,sid,parts,custom,notes[name])
    sheet=O/(name+'.kicad_sch')
    sheet.write_text(sheet.read_text().replace('0.10-electrical','0.11-study'))
    y=38+i*29
    root.append(f'''(sheet (at 40 {y}) (size 150 18) (stroke (width 0) (type default)) (fill (color 0 0 0 0)) (uuid {sid})
      (property "Sheetname" "{name}" (at 40 {y-1.27} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
      (property "Sheetfile" "{name}.kicad_sch" (at 40 {y+19.27} 0) (effects (font (size 1.27 1.27)) (justify left top)))
      (instances (project "{PROJECT}" (path "/{rootid}" (page "{i+2}")))))''')
    for part in parts:part['sheet']=name
    allparts+=parts
root.append('(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
(O/(PROJECT+'.kicad_sch')).write_text('\n'.join(root)+'\n')
for libname in ['RehberSequence','RehberNordic','Device']:
    symbols=[]
    for key in sorted({part['lib'] for part in allparts if part['lib'].startswith(libname+':')}):
        s=copy.deepcopy(custom[key]);s[1]=key.split(':')[1];symbols.append(emit(s))
    (O/(libname+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(symbols)+')\n')
(O/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "RehberSequence") (type "KiCad") (uri "${KIPRJMOD}/RehberSequence.pretty") (options "") (descr "Review only")))\n')
(O/'sym-lib-table').write_text('(sym_lib_table (version 7) '+ ' '.join(f'(lib (name "{n}") (type "KiCad") (uri "${{KIPRJMOD}}/{n}.kicad_sym") (options "") (descr "Local symbols"))' for n in ['RehberSequence','RehberNordic','Device'])+')\n')

for net in sorted({n for part in allparts for n in part['pins'].values() if n}):b.Add(p.NETINFO_ITEM(b,net))
poses={'U901':(12,11),'C901':(2,20),'C902':(4,20),'C903':(3,16),'C904':(3,12),
       'C905':(10,2),'C906':(13,2),'C907':(7,20),'C908':(2,18),'FB901':(3,8),'R901':(3,4),
       'U902':(22,4),'U903':(27,4),'U904':(32,4),'U905':(22,18),'U906':(29,18),'Q901':(11,25)}
# Review placement deliberately separates groups. No mainboard packing claim.
for group,origin,cols in [('sequencer',(20,8),5),('uart',(20,22),4),('reset',(3,28),4)]:
    remain=[q for q in groups[group] if q['ref'] not in poses]
    for i,q in enumerate(remain):poses[q['ref']]=(origin[0]+(i%cols)*3,origin[1]+(i//cols)*3)
for part in allparts:
    if part['ref'].startswith('#'):continue
    f=p.FootprintLoad(str(LIB),part['footprint'].split(':')[1]);assert f
    f.SetReference(part['ref']);f.SetValue(part['value']);f.Reference().SetVisible(False);f.Value().SetVisible(False)
    f.SetPosition(pt(*poses[part['ref']])); f.SetPath(p.KIID_PATH('/'+rootid+'/'+sheetids[part['sheet']]+'/'+ident(part['ref'])))
    for q in f.Pads():
        if q.GetNumber():
            net=part['pins'][q.GetNumber()]
            if net:q.SetNet(b.FindNet(net))
    b.Add(f)
s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_RECT);s.SetStart(pt(0,0));s.SetEnd(pt(35,30));s.SetLayer(p.Edge_Cuts);s.SetWidth(mm(.05));b.Add(s)
p.SaveBoard(str(O/(PROJECT+'.kicad_pcb')),b)
project=json.loads((CORE/'nrf9151-core-review.kicad_pro').read_text());project['board']['design_settings']['drc_exclusions']=[]
dump(O/(PROJECT+'.kicad_pro'),project);dump(O/'design.json',allparts)
with (O/'bom.csv').open('w',newline='') as stream:
    fields=['ref','value','mpn','footprint','source'];w=csv.DictWriter(stream,fieldnames=fields);w.writeheader()
    w.writerows({k:q.get(k,'') for k in fields} for q in allparts if not q['ref'].startswith('#'))
dump(O/'build.json',dict(parts=len(poses),tracks=0,review_board_mm=[35,30],
    target_body_mm=[47,41,9.85],target_mass_including_strap_g=60,full_fit_proven=False,
    source_footprints_sha256={str(v.relative_to(R)):sha(v) for v in sources.values()},
    physical_test=False,mainboard_changed=False))
print(f'Created {len(poses)}-part native sequenced reference. No routes or full-product fit claim.')
