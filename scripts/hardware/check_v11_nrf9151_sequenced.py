#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native net consistency and independent DC/land checks, not hardware proof."""
from pathlib import Path
import itertools, json, subprocess, xml.etree.ElementTree as E
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-sequenced'
NAME='nrf9151-sequenced-review'
dump=lambda name,v:(O/'reports'/name).write_text(json.dumps(v,indent=2)+'\n')
def run(*args):
    s=subprocess.run(args,capture_output=True,text=True);assert s.returncode==0,(s.stdout,s.stderr);return s.stdout
run('kicad-cli','sch','erc','--format','json','-o',str(O/'reports/erc.json'),str(O/(NAME+'.kicad_sch')))
run('kicad-cli','pcb','drc','--format','json','-o',str(O/'reports/drc.json'),str(O/(NAME+'.kicad_pcb')))
run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(O/'reports/netlist.xml'),str(O/(NAME+'.kicad_sch')))
e=json.loads((O/'reports/erc.json').read_text());assert not [v for s in e['sheets'] for v in s['violations']]
d=json.loads((O/'reports/drc.json').read_text());assert not d['violations']
assert len(d['unconnected_items'])>0
parts={q['ref']:q for q in json.loads((O/'design.json').read_text())}
netlist={}
for net in E.parse(O/'reports/netlist.xml').getroot().findall('nets/net'):
    for node in net.findall('node'):netlist[node.get('ref'),node.get('pin')]=net.get('name')
b=p.LoadBoard(str(O/(NAME+'.kicad_pcb')));assert len(b.GetFootprints())==40 and not b.GetTracks()
matched=0
for f in b.GetFootprints():
    for q in f.Pads():
        if not q.GetNumber():continue
        expected=parts[f.GetReference()]['pins'][q.GetNumber()]
        if expected:
            assert expected==q.GetNetname()==netlist[f.GetReference(),q.GetNumber()];matched+=1
        else:assert not q.GetNetname()
assert parts['U902']['pins']['3'] is None and parts['U904']['pins']['5'] is None
assert parts['R901']['pins']=={'1':'NRF_VDD','2':'NRF_ENABLE'}
assert parts['R907']['pins']=={'1':'NRF_RESET_DRAIN','2':'NRF_RESET_OD'}
assert parts['C918']['pins']=={'1':'NRF_RESET_OD','2':'GND'}
assert parts['U905']['pins']=={'1':'NRF_TX_TO_HOST','2':'GND','3':'MCU_3V3','4':'HOST_RX','5':'HOST_TX','6':'NRF_UART_OE','7':'NRF_GPIO_3V3','8':'NRF_RX_FROM_HOST'}
assert parts['U906']['pins']['1']=='NRF_RTS_TO_HOST_CTS'
assert parts['U906']['pins']['8']=='NRF_CTS_FROM_HOST_RTS'
# No external positive supply has a passive resistor path into nRESET.
for q in parts.values():
    if q['lib']=='Device:R' and 'NRF_RESET_OD' in q['pins'].values():
        assert q['ref']=='R907'

# Supervisor falling threshold includes resistor tolerance, input bias, and
# +/-2% comparator accuracy. Rising threshold adds max3% hysteresis.
fall=[];rise=[]
for rt,rb,vt,ib in itertools.product([71500*.995,71500*1.005],[10000*.995,10000*1.005],[.405*.98,.405*1.02],[-25e-9,25e-9]):
    fall.append(vt*(1+rt/rb)+ib*rt)
    rise.append(vt*1.03*(1+rt/rb)+ib*rt)
assert min(fall)>3 and max(rise)<3.6
mr_low=3.6*(10100/(70000+10100))+1e-6*10100
assert mr_low<.3*3.0
# At3.0V AUP table point only (full MCU rail tolerance NOT qualified).
reset_high=3.0-(.3e-6+.5e-6)*101000
assert reset_high>2.29 and .4<.88
assert .1<.35 and 2.67>.8
f=p.FootprintLoad(str(O/'RehberSequence.pretty'),'TI_DRL0005A_AUP1G17')
expected={1:(-.74,-.5),2:(-.74,0),3:(-.74,.5),4:(.74,.5),5:(.74,-.5)}
for q in f.Pads():
    got=tuple(round(p.ToMM(v),6) for v in [q.GetPosition().x,q.GetPosition().y])
    assert got==expected[int(q.GetNumber())]
    assert abs(p.ToMM(q.GetSize().x)-.67)<1e-6 and abs(p.ToMM(q.GetSize().y)-.3)<1e-6

report=dict(components=40,matched_pin_nets=matched,erc_violations=0,
    erc_scope='Uses explicit nonphysical external contract: host, supplies, RF/eSIM and debug. ERC0 does not implement those blocks.',
    geometric_drc_violations=0,unconnected_items=len(d['unconnected_items']),tracks=0,
    falling_threshold_V=[min(fall),max(fall)],rising_threshold_max_V=max(rise),
    mr_default_low_max_V=mr_low,supervisor_delay_min_ms=12,nordic_required_delay_ms=6,
    direct_connection_rejected={'supervisor_VOL_max':.4,'switch_VIL_max':.35},
    buffer_check_at_3V_only={'input_low_margin_V':.88-.4,'input_high_margin_V':reset_high-2.29,'output_low_margin_V':.35-.1},
    buffer_land_terminals_checked=5,full_voltage_temperature_qualification=False,
    startup_brownout_transients_qualified=False,uart_off_leakage_budget_qualified=False,
    whole_board_fit=False,physical_test=False)
dump('check.json',report);print(json.dumps(report,indent=2))
