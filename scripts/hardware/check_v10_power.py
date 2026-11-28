#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit actual Eeschema-exported connections and local footprint pin identifiers.

Golden IC terminal assignments below were transcribed from TI pin-function
tables; this script does not import the schematic generator's parts list.
It cannot prove analog stability, battery safety, placement, RF or hardware fit.
"""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
import pcbnew

root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/power'
tree=ET.parse(out/'reports/power.net.xml').getroot()
nets={}
for net in tree.findall('./nets/net'):
    for node in net.findall('node'):
        key=(node.attrib['ref'],node.attrib['pin'])
        assert key not in nets,key
        nets[key]=net.attrib['name']
golden={
 'U1':{1:'CHG_BTST',2:'CHG_REGN',4:'CHG_ILIM',5:'TS_BIAS',6:'BAT_NTC',7:'CHG_QON',8:'BAT_PACK',9:'SYS',10:'CHG_STAT',11:'CHG_INT',12:'PWR_SDA',13:'PWR_SCL',14:'CHG_CE_N',15:'GND',16:'CHG_SW',17:'CHG_PMID',18:'CHARGE_5V'},
 'U2':{'A1':'BB_EN','A2':'SYS','A3':'SYS','B1':'GND','B2':'BB_LX1','B3':'BB_LX1','C1':'GND','C2':'GND','C3':'GND','D1':'PWR_SCL','D2':'BB_LX2','D3':'BB_LX2','E1':'PWR_SDA','E2':'PRE_3V8','E3':'PRE_3V8'},
 'U3':{1:'PRE_3V8',2:'PRE_3V8',3:'LTE_PG',4:'GND',5:'LTE_QOD',6:'LTE_3V8',7:'LTE_CT',8:'LTE_CONNECT'},
 'U4':{1:'GND',2:'SYS',3:'GND',4:'SYS',5:'MCU_VSET',6:'GND',7:'MCU_SW',8:'MCU_3V3'},
 'Q1':{1:'CHG_GATE',2:'GND',3:'CHG_ARM_DRAIN'},
 'C1':{1:'CHG_BTST',2:'CHG_SW'},'C25':{1:'CHG_PMID',2:'GND'},
 'L1':{1:'CHG_SW',2:'SYS'},'L2':{1:'BB_LX1',2:'BB_LX2'},'L3':{1:'MCU_SW',2:'MCU_3V3'},
 'J1':{1:'CHARGE_5V',2:'GND'},'J2':{1:'BAT_PACK',2:'GND',3:'BAT_NTC'}
}
for ref,mapping in golden.items():
    for pin,net in mapping.items():assert nets[(ref,str(pin))]==net,(ref,pin,nets.get((ref,str(pin))),net)
assert nets.get(('U1','3'),'unconnected').startswith('unconnected')
comps={c.attrib['ref']:c for c in tree.findall('./components/comp')}
assert len(comps)==58
assert comps['C13'].findtext('value')=='1uF 10V'
assert comps['R1'].findtext('value')=='3.01k 1%'
assert comps['R14'].findtext('value')=='267k 1%'
assert 'dnp' in {p.attrib['name'] for p in comps['R5'].findall('property')}
assert {nets[('R5','1')],nets[('R5','2')]}=={'CHG_ARM_DRAIN','CHG_CE_N'}
# A bus pullup is never also a modem-rail pullup; VBIAS must follow boosted input.
assert nets[('U3','1')]==nets[('U3','2')]=='PRE_3V8'
assert nets[('U2','B1')]=='GND'
fps={
 'TI_RYK0018A_BQ25628_REVIEW':(set(map(str,range(1,19))),22),
 'TI_YFF0015_TPS63811':({r+str(n) for r in 'ABCDE' for n in range(1,4)},15),
 'TI_RXP0008A_TPS22992':(set(map(str,range(1,9))),8),
 'TI_DLC0008B_TPS62840':(set(map(str,range(1,9))),8)
}
fp_report={}
for name,(expected,count) in fps.items():
    fp=pcbnew.FootprintLoad(str(out/'RehberPower.pretty'),name);assert fp,name
    pads=list(fp.Pads());assert len(pads)==count and {p.GetNumber() for p in pads}==expected,name
    courtyard=next(g for g in fp.GraphicalItems() if g.GetLayer()==pcbnew.F_CrtYd).GetBoundingBox()
    assert all(courtyard.Contains(p.GetBoundingBox()) for p in pads),name
    fp_report[name]={'distinct_pins':len(expected),'copper_shapes':count,'parse_pass':True}
erc=json.loads((out/'reports/erc.json').read_text())
violations=[v for s in erc['sheets'] for v in s.get('violations',[])]
errors=[v for v in violations if v['severity']=='error']
assert not errors,errors
assert len(violations)==1 and violations[0]['type']=='global_label_dangling'
assert 'CHARGE_ALLOW' in violations[0]['items'][0]['description']
report={
 'component_count':len(comps),'checked_critical_terminal_connections':sum(map(len,golden.values())),
 'exported_net_count':len(tree.findall('./nets/net')),'erc_errors':0,'erc_warnings':1,
 'open_erc_warning':'CHARGE_ALLOW interface has no MCU endpoint yet; warning retained, not waived',
 'pin_connectivity_audit_pass':True,'footprints':fp_report,
 'missing_physical_footprints':[r for r,c in comps.items() if not c.findtext('footprint')],
 'charger_arm_DNP':True,'complete_bracelet_schematic':False,'routed_PCB':False,
 'electrical_performance_verified':False,'hardware_qualified':False
}
(out/'reports/connectivity.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
