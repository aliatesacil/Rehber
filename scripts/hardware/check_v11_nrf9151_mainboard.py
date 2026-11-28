#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify full-circuit substitution and physical pin/net consistency."""
from pathlib import Path
from collections import Counter
import hashlib,json,re,subprocess,xml.etree.ElementTree as E
import pcbnew as p
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-mainboard'
BASE=R/'hardware/v10/research/resistor-array-candidate';RADIO=R/'hardware/v10/research/nrf9151-radio'
NAME='rehber-nrf9151-mainboard'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def run(*args):
    q=subprocess.run(args,capture_output=True,text=True);assert q.returncode==0,(q.stdout,q.stderr)
run('kicad-cli','sch','erc','--format','json','-o',str(O/'reports/erc.json'),str(O/(NAME+'.kicad_sch')))
run('kicad-cli','pcb','drc','--format','json','-o',str(O/'reports/drc.json'),str(O/(NAME+'.kicad_pcb')))
run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(O/'reports/netlist.xml'),str(O/(NAME+'.kicad_sch')))
report=read(O/'integration.json');before={q['ref']:q for q in read(BASE/'design.json')}
radio={q['ref']:q for q in read(RADIO/'design.json') if not q['ref'].startswith('#')}
after={q['ref']:q for q in read(O/'design.json')};removed=set(report['base_removed_refs'])
assert len(after)==238 and len(removed)==69
assert removed=={ref for ref,q in before.items() if q.get('group') in {'gnss_receiver','gnss_power_uart','lte_modem','lte_level_shift','lte_key_reset','lte_esim','lte_service'}}|{'R106','R113'}
assert set(after)==(set(before)-removed)|(set(radio)-{'R910','R911'})|{'TP'+str(i) for i in range(901,907)}
for ref in set(before)-removed:
    q=before[ref];expected={n:report['base_net_renames'].get(v,v) for n,v in q['pins'].items()}
    if ref=='U101':
        for n in ['10','12','16']:expected[n]=None
    if ref=='RN102':expected['4']=expected['5']='GND'
    if ref=='R19':expected['1']='NRF_VDD'
    assert after[ref]['pins']==expected,ref
    for k in ['value','lib','footprint']:assert after[ref][k]==q[k],(ref,k)
for ref in set(radio)-{'R910','R911'}:
    assert after[ref]['pins']=={n:report['radio_net_renames'].get(v,v) for n,v in radio[ref]['pins'].items()},ref
    for k in ['value','lib','footprint']:assert after[ref][k]==radio[ref][k],(ref,k)
# Explicit endpoint checks: port names alone must not hide TX/RX or RTS/CTS swaps.
paths=[(('U201','49'),('U905','5'),'HOST_TX'),(('U905','8'),('U901','57'),'NRF_RX_FROM_HOST'),
       (('U901','56'),('U905','1'),'NRF_TX_TO_HOST'),(('U905','4'),('U201','50'),'HOST_RX'),
       (('U201','42'),('U906','5'),'HOST_RTS'),(('U906','8'),('U901','59'),'NRF_CTS_FROM_HOST_RTS'),
       (('U901','58'),('U906','1'),'NRF_RTS_TO_HOST_CTS'),(('U906','4'),('U201','41'),'HOST_CTS'),
       (('U3','6'),('FB901','1'),'NRF_MAIN_3V8'),(('FB901','2'),('U901','14'),'NRF_VDD'),
       (('R19','1'),('U901','14'),'NRF_VDD'),(('R19','2'),('U201','7'),'ADC_NRF_VDD'),
       (('U101','6'),('U902','4'),'NRF_GPIO_REQ'),(('U101','8'),('U905','6'),'NRF_UART_OE'),
       (('U101','13'),('U906','6'),'NRF_FLOW_OE'),(('U101','17'),('U904','3'),'NRF_GPIO_PG'),
       (('U101','11'),('R908','1'),'NRF_RESET_CMD')]
for (a,pa),(b,pb),net in paths:assert after[a]['pins'][pa]==after[b]['pins'][pb]==net
rn=after['RN102']['pins'];assert rn['2']=='NRF_UART_OE' and rn['7']=='GND' and rn['3']=='NRF_FLOW_OE' and rn['6']=='GND'
assert rn['4']==rn['5']=='GND' and '100k' in after['RN102']['value']
assert not {'R910','R911','R106','R113'}&set(after)
allnets={n for q in after.values() for n in q['pins'].values() if n}
assert not {'GNSS_3V3','GNSS_RX','GNSS_TX','MODEM_KEY_CMD','MODEM_STATUS_3V3','LTE_RI_3V3','LTE_PWRKEY_N','LTE_SIM_VDD','LTE_VDD_EXT_1V8','GNSS_EN','GNSS_PG'}&allnets
assert all(not q['ref'].startswith('#') for q in after.values())
for sheet in O.glob('*.kicad_sch'):
    for s in children(parse(sheet.read_text()),'symbol'):
        ref=next(q[2] for q in children(s,'property') if q[1]=='Reference')
        assert not ref.startswith('#EXT'),(sheet,ref)
        if ref.startswith('#'):assert child(s,'lib_id')[1]=='power:PWR_FLAG',(sheet,ref)

xml=E.parse(O/'reports/netlist.xml').getroot();comps={q.get('ref'):q for q in xml.findall('components/comp')}
assert set(comps)==set(after)
native={}
for net in xml.findall('nets/net'):
    for q in net.findall('node'):native[q.get('ref'),q.get('pin')]=net.get('name')
b=p.LoadBoard(str(O/(NAME+'.kicad_pcb')));fps={f.GetReference():f for f in b.GetFootprints()}
assert set(fps)==set(after) and not b.GetTracks()
matched=0;matched_keys=set()
for ref,f in fps.items():
    q=after[ref];assert f.GetValue()==q['value']
    fid=f.GetFPID();assert str(fid.GetLibNickname())+':'+str(fid.GetLibItemName())==q['footprint']
    assert comps[ref].findtext('value')==q['value'] and comps[ref].findtext('footprint')==q['footprint']
    for pad in f.Pads():
        pin=pad.GetNumber()
        if not pin:continue
        net=q['pins'][pin]
        if net:
            assert native[ref,pin]==pad.GetNetname()==net,(ref,pin,native[ref,pin],pad.GetNetname(),net)
            matched+=1;matched_keys.add((ref,pin))
        else:assert not pad.GetNetname()
# Compare all retained native pad centers, dimensions and face, even when the
# baseline placement is invalid. A back-side reconstruction bug would fail.
old=p.LoadBoard(str(BASE/'rehber-pico1.kicad_pcb'))
def courtyard_areas(board):
    areas={}
    for f in board.GetFootprints():
        boxes=[z.GetBoundingBox() for z in f.GraphicalItems() if z.GetLayer() in [p.F_CrtYd,p.B_CrtYd]]
        assert boxes,f.GetReference()
        x1=min(z.GetLeft() for z in boxes);x2=max(z.GetRight() for z in boxes)
        y1=min(z.GetTop() for z in boxes);y2=max(z.GetBottom() for z in boxes)
        areas[f.GetReference()]=p.ToMM(x2-x1)*p.ToMM(y2-y1)
    return areas
oldarea=courtyard_areas(old);newarea=courtyard_areas(b)
areport=dict(previous_parts=len(oldarea),candidate_parts=len(newarea),
    old_sum_mm2=round(sum(oldarea.values()),6),new_sum_mm2=round(sum(newarea.values()),6),
    difference_mm2=round(sum(newarea.values())-sum(oldarea.values()),6),
    removed_sum_mm2=round(sum(oldarea[r] for r in removed),6),
    added_sum_mm2=round(sum(newarea[r] for r in set(after)-set(before)),6),
    candidate_by_ref_mm2={r:round(a,6) for r,a in sorted(newarea.items())},
    scope='Sum of per-footprint courtyard bounding boxes, including strokes and DNP. Not packed area; no route/via, battery, cable, antenna or mechanical reservation. Motor footprints represent lead contacts, not motor bodies. No full-fit claim.')
(O/'reports/courtyard-area.json').write_text(json.dumps(areport,indent=2)+'\n')
def pad_geometry(f):
    return sorted((q.GetNumber(),q.GetPosition().x,q.GetPosition().y,q.GetSize().x,q.GetSize().y,
        round(q.GetOrientation().AsDegrees(),6),str(q.GetLayerSet().FmtHex())) for q in f.Pads())
for f in old.GetFootprints():
    if f.GetReference() not in removed:assert pad_geometry(f)==pad_geometry(fps[f.GetReference()]),f.GetReference()

# Firmware allocation is independently checked against the actual embedded
# ESP32 symbol GPIO names, not generated from the same pin-table constants.
tree=parse((O/'mcu_core.kicad_sch').read_text())
symbol=next(s for ls in children(tree,'lib_symbols') for s in children(ls,'symbol') if s[1]==after['U201']['lib'])
gpio={child(pin,'number')[1]:child(pin,'name')[1] for u in children(symbol,'symbol') for pin in children(u,'pin')}
header=(R/'firmware/esp32/RehberV11/NrfBoardPins.h').read_text()
decls={name:int(value) for name,value in re.findall(r'constexpr uint8_t (\w+) = (\d+);',header)}
pin_contract={'NRF_UART_TX':'49','NRF_UART_RX':'50','NRF_UART_RTS':'42','NRF_UART_CTS':'41',
 'NRF_BUCK_EN':'47','NRF_MAIN_REQ':'48','NRF_MAIN_PG':'37','ADC_NRF_VDD':'7','IOX_RESET_N':'36','PWR_SDA':'10','PWR_SCL':'11'}
for name,pin in pin_contract.items():
    match=re.search(r'(?:GPIO|IO)(\d+)',gpio[pin]);assert match,(pin,gpio[pin])
    assert int(match.group(1))==decls[name],(name,pin,gpio[pin])
assert len({decls[n] for n in pin_contract})==len(pin_contract)

erc=read(O/'reports/erc.json');assert not [v for s in erc['sheets'] for v in s['violations']]
drc=read(O/'reports/drc.json')
assert not [v for v in drc['violations'] if v['type']=='lib_footprint_mismatch']
assert not read(O/(NAME+'.kicad_pro'))['board']['design_settings']['drc_exclusions']
assert fps['J202'].GetAttributes()&p.FP_ALLOW_SOLDERMASK_BRIDGES
local=(O/'RehberCompactRF.pretty/IPEX_20449_MHF4_Mated_REVIEW.kicad_mod').read_text()
original=(R/'hardware/v10/research/compact-interfaces/RehberCompactRF.pretty/IPEX_20449_MHF4_Mated_REVIEW.kicad_mod').read_text()
assert local==original.replace('(attr smd)','(attr smd allow_soldermask_bridges)')
preserved={}
for folder in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio']:
    j=read(R/'hardware/v10/research'/folder/'validation.json')
    for rel,h in j['source_sha256'].items():assert sha(R/rel)==h,rel
    preserved[folder]=len(j['source_sha256'])
unaffected=[ref for ref,q in before.items() if q.get('group','').startswith(('camera_','audio_','haptic_'))]
assert all(after[ref]['pins']==before[ref]['pins'] for ref in unaffected)
result=dict(components=238,schematic_sheets=25,matched_pin_nets=len(matched_keys),matched_copper_pad_nets=matched,removed_old_parts=69,
    nrf_parts_included=70,debug_contacts=6,actual_cross_block_paths_checked=len(paths),
    retained_native_parts_geometry_checked=len(before)-69,camera_audio_haptic_parts_unchanged=len(unaffected),
    erc_violations=0,external_driver_contracts=0,power_flag_scope='Actual supply inputs and passive-fed rails only; no dummy host/SWD drivers.',
    tracks=0,staged_pcb_drc_violations=len(drc['violations']),
    staged_pcb_drc_types=dict(Counter(v['type'] for v in drc['violations'])),
    unconnected_items=len(drc['unconnected_items']),whole_board_fit=False,physical_test=False,
    pin_header_gpio_checks=len(pin_contract),firmware_application_integrated=False,old_firmware_compatible=False,
    prior_source_hashes_verified=preserved)
(O/'reports/check.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
