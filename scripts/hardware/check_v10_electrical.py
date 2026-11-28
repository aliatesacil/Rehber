#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify the exported combined circuit and real board import; never a fit test."""
from pathlib import Path
from collections import Counter
import json,xml.etree.ElementTree as ET
import pcbnew
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/electrical'
xml=ET.parse(OUT/'reports/electrical.net.xml').getroot();parts=json.loads((OUT/'design.json').read_text())
actual={}
for net in xml.findall('./nets/net'):
 for node in net.findall('node'):
  k=(node.attrib['ref'],node.attrib['pin']);assert k not in actual;actual[k]=net.attrib['name']
assert len({p['ref'] for p in parts})==len(parts)==254
checked=0
for p in parts:
 for n,v in p['pins'].items():
  if v is not None:assert actual[p['ref'],n]==v,(p['ref'],n,v,actual.get((p['ref'],n)));checked+=1
  else:assert (p['ref'],n) not in actual or actual[p['ref'],n].startswith('unconnected-')
# Independent package-specific checks against Espressif tables2-3/2-4 and TI pin table.
for n,net in {1:'MCU_RF',2:'MCU_RF_3V3',3:'MCU_RF_3V3',4:'MCU_EN',20:'MCU_3V3',29:'MCU_VDD_SPI',36:'IOX_RESET_N',37:'LTE_PG',46:'MCU_3V3',47:'BB_EN',48:'LTE_CONNECT',49:'LTE_TX',50:'LTE_RX',51:'CHARGE_ALLOW',53:'XTAL_N',54:'XTAL_P',55:'MCU_3V3',56:'MCU_3V3',57:'GND'}.items():assert actual['U201',str(n)]==net
for n in (28,30,31,32,33,34,35):assert actual.get(('U201',str(n)),'unconnected-').startswith('unconnected-')
for n,net in {1:'MCU_EN',2:'GND',3:'MCU_MR_N',5:'MCU_3V3',6:'MCU_3V3'}.items():assert actual['U202',str(n)]==net
assert actual['U202','4'].startswith('unconnected-')
# These links cross formerly separate subsystems.
for net,ends in {'PWR_SCL':[('U201','11'),('U101','19'),('U1','13'),('U2','D1')],
 'PWR_SDA':[('U201','10'),('U101','20'),('U1','12'),('U2','E1')],
 'CHG_INT':[('U1','11'),('U101','14')], 'CHG_STAT':[('U1','10'),('U101','15')],
 'IOX_RESET_N':[('U201','36'),('U101','24')],
 'LTE_PG':[('U201','37'),('U3','3')], 'LTE_CONNECT':[('U201','48'),('U3','8')]}.items():
 for end in ends:assert actual[end]==net
fp=pcbnew.FootprintLoad(str(OUT/'RehberMCU.pretty'),'ESP32-S3FH4R2_QFN56_EP5p7_REVIEW');pads={p.GetNumber():p for p in fp.Pads() if p.GetNumber()}
assert set(pads)=={str(n) for n in range(1,58)}
mm=lambda v:round(pcbnew.ToMM(v),5)
assert mm(pads['57'].GetSize().x)==mm(pads['57'].GetSize().y)==5.7
for n,xy in {1:(-3.4,-2.6),14:(-3.4,2.6),15:(-2.6,3.4),28:(2.6,3.4),29:(3.4,2.6),42:(3.4,-2.6),43:(2.6,-3.4),56:(-2.6,-3.4)}.items():assert (mm(pads[str(n)].GetPosition().x),mm(pads[str(n)].GetPosition().y))==xy
board=pcbnew.LoadBoard(str(OUT/'rehber-v10-electrical.kicad_pcb'));fps={f.GetReference():f for f in board.GetFootprints()};assert len(fps)==252
checked_board=0
for p in parts:
 if not p['footprint']:assert p['ref'] not in fps;continue
 f=fps[p['ref']];assert f.GetFPID().GetLibItemName()==p['footprint'].split(':')[1]
 assert f.GetPath().AsString().count('/')==3
 for pad in f.Pads():
  key=(p['ref'],pad.GetNumber())
  if key in actual:assert pad.GetNetname()==actual[key];checked_board+=1
assert board.GetCopperLayerCount()==6 and mm(board.GetDesignSettings().GetBoardThickness())==.6
assert sum(not isinstance(t,pcbnew.PCB_VIA) for t in board.GetTracks())==488
assert sum(isinstance(t,pcbnew.PCB_VIA) for t in board.GetTracks())==137
assert fps['U201'].GetLayer()==pcbnew.B_Cu and fps['U101'].GetLayer()==pcbnew.B_Cu
v=[v for s in json.loads((OUT/'reports/erc.json').read_text())['sheets'] for v in s['violations']]
assert not v
drc=json.loads((OUT/'reports/drc.json').read_text());assert not drc['violations'];assert len(drc['unconnected_items'])==429
board.BuildConnectivity()
unrouted_count=board.GetConnectivity().GetUnconnectedCount(False)
assert unrouted_count==429  # actual ratsnest independently cross-checked with the DRC list
assert len(drc['schematic_parity'])==2 and all(v['type']=='missing_footprint' for v in drc['schematic_parity'])
result={'status':'PASS for exported connectivity and PCB import only; complete product NOT proven',
 'components':len(parts),'component_pin_connections_verified':checked,'board_pad_connections_verified':checked_board,
 'copper_track_segments':sum(not isinstance(t,pcbnew.PCB_VIA) for t in board.GetTracks()),'ground_vias':sum(isinstance(t,pcbnew.PCB_VIA) and t.GetNetname()=='GND' for t in board.GetTracks()),'signal_power_vias':69,'footprints':len(fps),'exported_nets_including_NC':len(xml.findall('./nets/net')),
 'erc_errors':0,'erc_warnings':len(v),'drc_unconnected_items':len(drc['unconnected_items']),
 'board_unconnected_ratsnest_count':unrouted_count,
 'drc_unconnected_list_is_incomplete':len(drc['unconnected_items'])<unrouted_count,
 'drc_missing_footprints':len(drc['schematic_parity']),'drc_other_violations':len(drc['violations']),
 'fine_pitch_clearance_candidate_mm':.15,'DQN_local_clearance_candidate_mm':.10,'manufacturer_process_approved':False,
 'full_mechanical_fit':False,'PCB_routed':False,
 'critical_correction':'GPIO48 is package pin36; GPIO47 is package pin37, per Espressif IO MUX table. Former pin-map.json physical numbers were reversed.'}
(OUT/'reports/connectivity.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
