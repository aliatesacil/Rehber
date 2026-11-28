#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check native connectivity, vendor-derived lands and conditional DC limits."""
from pathlib import Path
import hashlib,json,subprocess,xml.etree.ElementTree as E
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-radio'
NAME='nrf9151-radio-review'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def run(*args):
    q=subprocess.run(args,capture_output=True,text=True)
    assert q.returncode==0,(q.stdout,q.stderr)
run('kicad-cli','sch','erc','--format','json','-o',str(O/'reports/erc.json'),str(O/(NAME+'.kicad_sch')))
run('kicad-cli','pcb','drc','--format','json','-o',str(O/'reports/drc.json'),str(O/(NAME+'.kicad_pcb')))
run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(O/'reports/netlist.xml'),str(O/(NAME+'.kicad_sch')))
erc=json.loads((O/'reports/erc.json').read_text());drc=json.loads((O/'reports/drc.json').read_text())
assert not [v for s in erc['sheets'] for v in s['violations']]
assert not drc['violations'] and drc['unconnected_items']
parts={q['ref']:q for q in json.loads((O/'design.json').read_text())}
native={}
for n in E.parse(O/'reports/netlist.xml').getroot().findall('nets/net'):
    for q in n.findall('node'):native[q.get('ref'),q.get('pin')]=n.get('name')
b=p.LoadBoard(str(O/(NAME+'.kicad_pcb')));assert len(b.GetFootprints())==72 and not b.GetTracks()
fps={f.GetReference():f for f in b.GetFootprints()};matched=0;bygroup={}
for ref,f in fps.items():
    for q in f.Pads():
        if not q.GetNumber():continue
        net=parts[ref]['pins'][q.GetNumber()]
        if net:
            assert native[ref,q.GetNumber()]==q.GetNetname()==net;matched+=1
        else:assert not q.GetNetname()
    boxes=[z.GetBoundingBox() for z in f.GraphicalItems() if z.GetLayer()==p.F_CrtYd]
    assert boxes,ref
    x1=min(z.GetLeft() for z in boxes);x2=max(z.GetRight() for z in boxes)
    y1=min(z.GetTop() for z in boxes);y2=max(z.GetBottom() for z in boxes)
    area=p.ToMM(x2-x1)*p.ToMM(y2-y1)
    group=parts[ref]['sheet'];bygroup[group]=bygroup.get(group,0)+area
assert parts['U907']['pins']=={'1':'GND','2':'LNA_EN_1V8','3':'LNA_1V8','4':'GND','5':'GNSS_LNA_IN','6':'GND','7':'GNSS_FILTER_OUT','8':'GNSS_AMP_IN','9':'GND','10':'GNSS_LNA_OUT','11':'GND'}
assert parts['L901']['pins']=={'1':'GNSS_FILTER_OUT','2':'GNSS_AMP_IN'}
assert parts['C925']['pins']=={'1':'GNSS_LNA_OUT','2':'GPS_RF_50R'}
assert parts['U908']['pins']=={'1':'LNA_1V8','2':'GND','3':'NRF_GPIO_3V3','4':'NRF_GPIO_3V3','5':'GND'}
assert parts['U909']['pins']=={'1':None,'2':'GND','3':'NRF_GPIO_3V3','4':'GND','5':'LNA_EN_IN','6':'NRF_GPIO_3V3','7':'LNA_1V8','8':'LNA_EN_1V8'}
assert parts['U910']['pins']=={'1':'GND','2':None,'3':'ESIM_IO','4':None,'5':None,'6':'ESIM_CLK','7':'ESIM_RST','8':'SIM_1V8'}
assert parts['D901']['pins']=={'1':'GNSS_ANT','2':'GND'}
assert all(parts[z]['dnp'] for z in ['C926','C927','C928','C929'])
assert set(parts['#EXT901']['pins'].values())=={'GND','VDD_SOURCE','NRF_VDD','MCU_3V3','NRF_GPIO_REQ','NRF_GPIO_PG','NRF_UART_OE','NRF_FLOW_OE','NRF_RESET_CMD','HOST_TX','HOST_RX','HOST_RTS','HOST_CTS','NRF_SWDCLK','NRF_SWDIO'}
# No capacitor on COEX0; explicit100k default-low and100R series, not oldDK100nF.
assert not [q for q in parts.values() if q['ref'].startswith('C') and 'GNSS_LNA_EN' in q['pins'].values()]
assert parts['R915']['pins']=={'1':'GNSS_LNA_EN','2':'GND'}

# Read back lands independently of the builder (top view, all units millimeters).
f=p.FootprintLoad(str(O/'RehberRadio.pretty'),'SKY65943_11_REVIEW')
expected={1:(-1.1875,-1.1435),2:(-1.1875,-.5),3:(-1.1875,0),4:(-1.1875,.5),5:(-1.1875,1.1435),
          6:(1.1875,1.1435),7:(1.1875,.5),8:(1.1875,0),9:(1.1875,-.5),10:(1.1875,-1.1435),11:(0,0)}
for q in f.Pads():
    if not q.GetNumber():continue
    n=int(q.GetNumber());xy=tuple(round(p.ToMM(z),6) for z in [q.GetPosition().x,q.GetPosition().y])
    assert xy==expected[n]
    size=(round(p.ToMM(q.GetSize().x),6),round(p.ToMM(q.GetSize().y),6))
    assert size==((1.45,2.802) if n==11 else (.425,.515 if n in [1,5,6,10] else .275))
assert len([q for q in f.Pads() if q.IsOnLayer(p.F_Paste)])==13
assert len([q for q in f.Pads() if q.IsOnLayer(p.F_Mask)])==11
f=p.FootprintLoad(str(O/'RehberRadio.pretty'),'TI_DPY0002A_TPD1E01B04')
assert len([q for q in f.Pads() if q.IsOnLayer(p.F_Cu)])==2
for q in f.Pads():
    if q.IsOnLayer(p.F_Cu):
        assert abs(p.ToMM(q.GetSize().x)-.44)<1e-6 and abs(p.ToMM(q.GetSize().y)-.64)<1e-6
    else:assert abs(p.ToMM(q.GetSize().x)-.3)<1e-6 and abs(p.ToMM(q.GetSize().y)-.5)<1e-6
assert {ref for ref,f in fps.items() if f.GetAttributes()&p.FP_ALLOW_SOLDERMASK_BRIDGES}=={'J901','J902'}
# Scope comparison: old40part circuit pin assignment is unchanged. C908 moved
# sheets/placement only. No host firmware or complete mainboard substitution.
old=json.loads((R/'hardware/v10/research/nrf9151-sequenced/design.json').read_text())
for q in old:
    if not q['ref'].startswith('#'):assert q['pins']==parts[q['ref']]['pins']
preserved={}
for folder in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced']:
    j=json.loads((R/'hardware/v10/research'/folder/'validation.json').read_text())
    for rel,h in j['source_sha256'].items():assert sha(R/rel)==h,rel
    preserved[folder]=len(j['source_sha256'])

# Conservative arithmetic with TPS7A02 nominal/accuracy plus listed maximum
# line/load deviations at<=85C. Not a dynamic/thermal qualification.
vmin=1.8*.985-.005-.038;vmax=1.8*1.015+.005+.038
assert vmin>1.62 and vmax<3.3
# TXU output guarantee at<=100uA: VOH>=VCCB-.1, VOL<=.1. SKY VEN
# input leakage/current limit not given in public sheet: load premise OPEN.
known_pull_down_uA=vmax/(100000*.99)*1e6
assert known_pull_down_uA<100
report=dict(components=72,populated_candidates=68,dnp_match_footprints=4,matched_pin_nets=matched,
    erc_violations=0,erc_scope='Explicit nonphysical host/power/debug contract; no RF/eSIM surrogate.',
    geometric_drc_violations=0,tracks=0,unconnected_items=len(drc['unconnected_items']),
    drc_rules='0.15mm general copper;0.10mm only within U908; shared mask allowed only J901/J902 per I-PEX no-resist polygon.',
    courtyard_bbox_area_by_group_mm2={k:round(v,6) for k,v in bygroup.items()},
    courtyard_bbox_area_sum_mm2=round(sum(bygroup.values()),6),
    area_scope='Sum of individual courtyard bounding boxes including strokes and DNP. Not packed/route/via/antenna/opposite-face area or full-board fit.',
    sky_lands_checked=11,dpy_lands_checked=2,
    conditional_ldo_range_V=[vmin,vmax],ven_high_margin_at_load_le100uA_V=.2,
    ven_low_margin_at_load_le100uA_V=.2,known_ven_pulldown_load_max_uA=known_pull_down_uA,
    sky_ven_load_limit_verified=False,ldo_effective_output_capacitance_verified=False,
    coex_total_50pF_verified=False,sim_supply_load_qualified=False,rf_esd_system_qualified=False,
    previous_hashes_verified=preserved,whole_board_fit=False,physical_test=False,application_integrated=False)
(O/'reports/check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
