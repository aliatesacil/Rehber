#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Combine the entire wearable circuit with nRF9151; staged PCB, not fit proof."""
from pathlib import Path
import copy,csv,hashlib,json,os,re
import pcbnew as p
from kicad_sexpr import parse,children,child,emit
from kicad_sheet_writer import write_sheet,ident
R=Path(__file__).resolve().parents[2]
BASE=R/'hardware/v10/research/resistor-array-candidate'
RADIO=R/'hardware/v10/research/nrf9151-radio'
O=R/'hardware/v10/research/nrf9151-mainboard'
NAME='rehber-nrf9151-mainboard'
for d in [O,O/'reports',O/'preview',O/'sources']:d.mkdir(parents=True,exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
dump=lambda f,j:f.write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
BASE_DROP_GROUPS={'gnss_receiver','gnss_power_uart','lte_modem','lte_level_shift','lte_key_reset','lte_esim','lte_service'}
BASE_DROP_EXTRA={'R106','R113'}
RADIO_DROP={'R910','R911'}
MAP={'GNSS_EN':'NRF_GPIO_REQ','GNSS_PG':'NRF_GPIO_PG','MODEM_IO_EN':'NRF_UART_OE',
 'GNSS_IO_EN':'NRF_FLOW_OE','MODEM_RESET_CMD':'NRF_RESET_CMD',
 'LTE_TX':'HOST_TX','LTE_RX':'HOST_RX','GNSS_RX':'HOST_CTS','GNSS_TX':'HOST_RTS',
 'LTE_3V8':'NRF_MAIN_3V8','LTE_CONNECT':'NRF_MAIN_REQ','LTE_PG':'NRF_MAIN_PG',
 'LTE_QOD':'NRF_MAIN_QOD','LTE_CT':'NRF_MAIN_CT','ADC_LTE':'ADC_NRF_VDD'}
RM={'VDD_SOURCE':'NRF_MAIN_3V8'}
base=json.loads((BASE/'design.json').read_text());radio=json.loads((RADIO/'design.json').read_text())
dropped={q['ref'] for q in base if q.get('group') in BASE_DROP_GROUPS}|BASE_DROP_EXTRA
custom={};groups={};notes={};symbols={};source_sheets={}

def load_symbols(folder):
    for path in folder.glob('*.kicad_sch'):
        t=parse(path.read_text())
        for libs in children(t,'lib_symbols'):
            for s in children(libs,'symbol'):custom[s[1]]=s
        for s in children(t,'symbol'):
            ref=next(a[2] for a in children(s,'property') if a[1]=='Reference')
            symbols[folder.name,ref]=(path.stem,s,t)
load_symbols(BASE);load_symbols(RADIO)

def flag_net(s,t):
    # Power flag pin1 has its anchor at the symbol origin in these source sheets.
    origin=tuple(round(float(x),5) for x in child(s,'at')[1:3]);seen={origin}
    for _ in range(5):
        for w in children(t,'wire'):
            points={tuple(round(float(x),5) for x in a[1:3]) for a in children(child(w,'pts'),'xy')}
            if points&seen:seen|=points
    labels=[q[1] for q in children(t,'global_label') if tuple(round(float(x),5) for x in child(q,'at')[1:3]) in seen]
    assert len(set(labels))==1,(origin,labels)
    return labels[0]

parts=[];origins={}
for src,rows,netmap in [(BASE,base,MAP),(RADIO,radio,RM)]:
    for original in rows:
        ref=original['ref']
        if ref.startswith('#') or (src==BASE and ref in dropped) or (src==RADIO and ref in RADIO_DROP):continue
        row=copy.deepcopy(original);stem,s,t=symbols[src.name,ref]
        sheet=('nrf_'+stem) if src==RADIO else stem
        row['pins']={k:netmap.get(v,v) for k,v in row['pins'].items()}
        row['xy']=[float(v) for v in child(s,'at')[1:3]];assert child(s,'at')[3]=='0'
        # Free space below U1; keep 30.48mm vertical pitch so global-label
        # stubs cannot touch adjacent capacitors/resistors or the notes block.
        if ref=='C7':row['xy']=[63.5,187.96]
        if ref=='R7':row['xy']=[63.5,218.44]
        row['sheet']=sheet
        if ref=='U101':
            for pin in ['10','12','16']:row['pins'][pin]=None
            row['note']='nRF control on existing IOX bits5/7/9/11/15; unused bits8/10/14 physically NC, configure outputLOW in new firmware.'
        if ref=='RN102':
            row['pins']['4']=row['pins']['5']='GND'
            row['note']='Pairs2-7/3-6 supply UART/FLOW OE100k pulldowns, replacing R910/R911. Pair4-5 unused and both ends GND. Pair1-8 camera IO unchanged.'
        if ref=='R19':
            row['pins']['1']='NRF_VDD'
            row['note']='ADC now senses after FB901; U901 supply, not pre-bead switched main rail.'
        groups.setdefault(sheet,[]).append(row);parts.append(row);origins[ref]=src.name
        if sheet not in notes:
            lines=[q[1] for q in children(t,'text')]
            for a,z in netmap.items():lines=[line.replace(a,z) for line in lines]
            notes[sheet]=lines[:5]
        source_sheets[sheet]=src/stem

# Carry real supply flags through passive inductors/ferrites, not the previous
# standalone module's fictitious external host/power/debug driver contract.
for (folder,ref),(stem,s,t) in symbols.items():
    if folder!=BASE.name or not ref.startswith('#') or stem not in groups:continue
    props={a[1]:a[2] for a in children(s,'property')};net=flag_net(s,t)
    groups[stem].append(dict(ref=ref,value=props['Value'],lib=child(s,'lib_id')[1],footprint='',
        pins={'1':MAP.get(net,net)},xy=[float(v) for v in child(s,'at')[1:3]],sheet=stem))
groups['nrf_module'].append(dict(ref='#FLGNRF901',value='PWR_FLAG',lib='power:PWR_FLAG',footprint='',
    pins={'1':'NRF_VDD'},xy=[317.5,203.2],sheet='nrf_module'))

template=next(q for q in base if q['ref']=='TP606')
groups['nrf_debug']=[]
for i,net in enumerate(['NRF_SWDCLK','NRF_SWDIO','NRF_RESET_OD','NRF_GPIO_3V3','GND','NRF_VDD']):
    row=copy.deepcopy(template);row.update(ref='TP'+str(901+i),value=net,pins={'1':net},
       xy=[76.2+(i%3)*101.6,66.04+(i//3)*76.2],group='nrf_debug',sheet='nrf_debug',
       note='1mm probe contact; fixture alignment/access unqualified. GPIO rail contact is debugger voltage SENSE ONLY, never a supply input.',
       source='https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_054/swd_if.html')
    groups['nrf_debug'].append(row);parts.append(row);origins[row['ref']]='debug'
notes['control_rehber-v10-control']=[
 'TCA9539 address0x74: bits5GPIO_REQ,7UART_OE,9RESET_CMD,11FLOW_OE,15GPIO_PG.',
 'Old GPS request pulldown R106 and PG-to-request resistor R113 removed. New R904/R914 provide required bias.',
 'Unused bits8/10/14 are NC; new firmware must set them OUTPUT LOW, not poll old status/RI.',
 'Old EG800Q/MIA firmware is NOT compatible with this hardware. Host driver migration remains open.']
notes['isolated-bias-arrays']=[
 'RN101 unchanged. RN102 pairs1-8 cameraIO,2-7 UART_OE,3-6 FLOW_OE; pair4-5 GND/GND unused.',
 'R910/R911 standalone100k removed; same100k nominal now supplied by existing array,5% tolerance.',
 'Resistors are isolated; do not use a common-bus array. OE cold/hot/startup/leakage qualification remains open.']
notes['nrf_uart']=[
 'TXU0202 VCCA=MCU3V3,VCCB=switchedNRF_GPIO3V3; separate IOX bits7/11 enable data and RTS/CTS.',
 'HOST_TX GPIO43 -> nRF RX pin57; nRF TX pin56 -> HOST_RX GPIO44.',
 'HOST_RTS GPIO37 -> nRF CTS pin59; nRF RTS pin58 -> HOST_CTS GPIO36.',
 'OE pulldowns are RN102 pairs2-7 and3-6; standalone R910/R911 were removed. nRF RX/CTS pullups must be disabled.',
 'Host TX/RTS LOW,then OE LOW,GPIO request LOW,then main power OFF; firmware migration not complete.']
notes['nrf_module']=[
 'Full circuit candidate: upstream TPS63811+TPS22992 and actual ESP32/IOX are on other sheets; no #EXT contract.',
 'FB901 input NRF_MAIN_3V8; output NRF_VDD also feeds R19 ADC divider and supervisor SENSE.',
 'C908 SIM bypass is on nrf_esim. Preserve reserved pads and NC pins; no NTN switching or modem-trace pins assigned.',
 'New SWD contacts are on nrf_debug. RF, SIM load, assembly and Nordic application remain unqualified.']
notes['nrf_debug']=[
 'SWDCLK pin3/SWDIO pin4 reference VDD_GPIO, not VDD. TP904 is voltage SENSE ONLY; debugger must not back-power target.',
 'Program using a host-controlled debug-power mode with normal main-then-GPIO sequencing; that firmware mode is not implemented.',
 'Reset at TP903 is open-drain only, internal2.2V pullup; never drive it from3.3V or add a pullup.',
 'Fixture must disconnect drive before GPIO/main shutdown. Contact orientation, cable and alignment are not qualified.',
 'Modem trace UART remains unassigned; SWD/debug pads do not create a trace interface.']

rootid=ident(NAME);sids={};root=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A3") (lib_symbols)',
 f'(text "REHBER / complete circuit candidate / nRF9151 / UNROUTED" (at 15 15 0) (effects (font (size 1.7 1.7)) (justify left)) (uuid {ident(NAME+"title")}))']
allrows=[]
for i,(name,rows) in enumerate(groups.items()):
    sid=ident(NAME+'/'+name);sids[name]=sid
    write_sheet(O/(name+'.kicad_sch'),NAME,rootid,sid,rows,custom,notes.get(name,[]))
    path=O/(name+'.kicad_sch');path.write_text(path.read_text().replace('0.10-electrical','0.11-nRF'))
    x=15+(i//7)*98;y=31+(i%7)*33
    root.append(f'''(sheet (at {x} {y}) (size 91 20) (stroke (width 0) (type default)) (fill (color 0 0 0 0)) (uuid {sid})
      (property "Sheetname" "{name}" (at {x} {y-1.27} 0) (effects (font (size 1 1)) (justify left bottom)))
      (property "Sheetfile" "{name}.kicad_sch" (at {x} {y+21.27} 0) (effects (font (size 1 1)) (justify left top)))
      (instances (project "{NAME}" (path "/{rootid}" (page "{i+2}")))))''')
    allrows+=rows
root.append('(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
(O/(NAME+'.kicad_sch')).write_text('\n'.join(root)+'\n')

# Local symbols and project-relative footprint paths make the whole candidate
# reviewable from the release archive without system library installation.
libnames=sorted({q['lib'].split(':')[0] for q in allrows})
for name in libnames:
    syms=[]
    for key in sorted({q['lib'] for q in allrows if q['lib'].startswith(name+':')}):
        s=copy.deepcopy(custom[key]);s[1]=key.split(':')[1];syms.append(emit(s))
    (O/(name+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(syms)+')\n')
(O/'sym-lib-table').write_text('(sym_lib_table (version 7) '+' '.join(f'(lib (name "{n}") (type "KiCad") (uri "${{KIPRJMOD}}/{n}.kicad_sym") (options "") (descr "Local candidate symbols"))' for n in libnames)+')\n')
libs={}
for src in [BASE,RADIO]:
    for q in children(parse((src/'fp-lib-table').read_text()),'lib'):
        name=child(q,'name')[1];uri=child(q,'uri')[1]
        target=Path(uri.replace('${KIPRJMOD}',str(src))).resolve();assert target.exists()
        libs[name]=target
# Copy the inherited Wi-Fi MHF4 land locally to record its intentional shared
# mask aperture in BOTH the library and board. No source evidence is modified.
local_rf=O/'RehberCompactRF.pretty';local_rf.mkdir(exist_ok=True)
for fp in libs['RehberCompactRF'].glob('*.kicad_mod'):
    s=fp.read_text();assert '(attr smd)' in s
    (local_rf/fp.name).write_text(s.replace('(attr smd)','(attr smd allow_soldermask_bridges)'))
libs['RehberCompactRF']=local_rf
(O/'fp-lib-table').write_text('(fp_lib_table (version 7) '+' '.join(f'(lib (name "{n}") (type "KiCad") (uri "${{KIPRJMOD}}/{os.path.relpath(t,O)}") (options "") (descr "Reviewed source candidate"))' for n,t in sorted(libs.items()))+')\n')

# Keep existing staged board geometry, but rebuild nets coherently. New radio
# parts are staged above its outline; NO packing result is silently applied.
oldboard=p.LoadBoard(str(BASE/'rehber-pico1.kicad_pcb'))
radio_board=p.LoadBoard(str(RADIO/'nrf9151-radio-review.kicad_pcb'))
boards={BASE.name:oldboard,RADIO.name:radio_board}
b=p.BOARD();b.SetCopperLayerCount(6)
for net in sorted({n for q in allrows for n in q['pins'].values() if n}):b.Add(p.NETINFO_ITEM(b,net))
for z in oldboard.GetDrawings():
    if z.GetLayer()==p.Edge_Cuts:b.Add(z.Duplicate())
for q in parts:
    ref=q['ref'];lib,fp=q['footprint'].split(':');f=p.FootprintLoad(str(libs[lib]),fp);assert f,ref
    f.SetFPID(p.LIB_ID(lib,fp))
    f.SetReference(ref);f.SetValue(q['value']);f.Reference().SetVisible(False);f.Value().SetVisible(False)
    origin=origins[ref]
    if origin=='debug':
        pos=p.VECTOR2I(p.FromMM(91+(int(ref[2:])-901)*2.5),p.FromMM(90));angle=0;back=False
    else:
        src=next(z for z in boards[origin].GetFootprints() if z.GetReference()==ref)
        pos=src.GetPosition();angle=src.GetOrientation().AsDegrees();back=src.GetLayer()==p.B_Cu
        if origin==RADIO.name:pos=pos+p.VECTOR2I(p.FromMM(88),p.FromMM(48))
    b.Add(f)
    if back:f.Flip(f.GetPosition(),False)
    f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T));f.SetPosition(pos)
    f.SetPath(p.KIID_PATH('/'+rootid+'/'+sids[q['sheet']]+'/'+ident(ref)))
    if q.get('dnp'):f.SetAttributes(f.GetAttributes()|p.FP_DNP)
    for z in f.Pads():
        if z.GetNumber():
            net=q['pins'][z.GetNumber()]
            if net:z.SetNet(b.FindNet(net))
p.SaveBoard(str(O/(NAME+'.kicad_pcb')),b)
project=json.loads((BASE/'rehber-pico1.kicad_pro').read_text())
project['board']['design_settings']['drc_exclusions']=[]
dump(O/(NAME+'.kicad_pro'),project)
dump(O/'design.json',parts)
with (O/'bom.csv').open('w',newline='') as stream:
    fields=['ref','value','footprint','source','note','dnp'];w=csv.DictWriter(stream,fieldnames=fields);w.writeheader()
    w.writerows({k:q.get(k,'') for k in fields} for q in parts)
dump(O/'integration.json',dict(components=len(parts),source_base_components=len(base),radio_source_components=72,
    base_removed_refs=sorted(dropped),radio_omitted_refs=sorted(RADIO_DROP),added_debug_refs=['TP'+str(n) for n in range(901,907)],
    base_net_renames=MAP,radio_net_renames=RM,adc_after_ferrite=True,
    iox_nc_pins=['10','12','16'],unused_iox_bits_require_output_low=[8,10,14],
    array_reuse={'R910':['RN102','2','7'],'R911':['RN102','3','6']},
    source_component_origin=origins,schematic_sheets=len(groups),
    target_body_mm=[47,41,9.85],comparison_body_mm=[47,41,10.7],target_mass_including_strap_g=60,
    full_fit_proven=False,all_tracks=0,old_firmware_compatible=False,firmware_application_integrated=False,
    debug_power_mode_implemented=False,physical_test=False,
    input_sha256={str(f.relative_to(R)):sha(f) for f in [BASE/'design.json',BASE/'rehber-pico1.kicad_pcb',RADIO/'design.json',RADIO/'nrf9151-radio-review.kicad_pcb']}))
print('Complete circuit candidate:',len(parts),'physical footprints;',len(groups),'sheets. Staged/unrouted; no fit or firmware compatibility claim.')
