#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Explicit, conditional process profile for intra-package pads only."""
from pathlib import Path
import hashlib,json,os,subprocess
from kicad_sexpr import parse,children,child,emit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-edge-placement';O=B/'fine-pitch-candidate';O.mkdir(exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
name='rehber-major-fine-pitch';sources=[Path(__file__),R/'scripts/common/kicad_sexpr.py',B/'major-radio-diagnostic.kicad_pcb',B/'major-radio-diagnostic.kicad_pro',B/'reports/native-major-check.json',B/'fp-lib-table']
for suffix in ['.kicad_pcb','.kicad_pro']:(O/(name+suffix)).write_bytes((B/('major-radio-diagnostic'+suffix)).read_bytes())
project=read(O/(name+'.kicad_pro'));assert project['board']['design_settings']['rules']['min_copper_edge_clearance']==.5
assert next(c for c in project['net_settings']['classes'] if c['name']=='Default')['clearance']==.2
rules='''(version 1)
# Conditional 1oz outer-copper process target; no manufacturer acceptance claimed.
# Only two pads within the named component may use0.15mm. Tracks, other parts
# and the existing0.5mm board-edge clearance retain their original rules.
(rule "U201 internal SiP pads - conditional0.15mm process"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U201') && B.memberOfFootprint('U201')")
 (constraint clearance (min 0.15mm)))
(rule "U2 internal YFF pads - conditional0.15mm process"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U2') && B.memberOfFootprint('U2')")
 (constraint clearance (min 0.15mm)))
''';(O/(name+'.kicad_dru')).write_text(rules)
t=parse((B/'fp-lib-table').read_text())
for lib in children(t,'lib'):
 u=child(lib,'uri');target=Path(u[1].replace('${KIPRJMOD}',str(B))).resolve();u[1]='${KIPRJMOD}/'+os.path.relpath(target,O)
(O/'fp-lib-table').write_text(emit(t)+'\n')
report=O/'drc.json';q=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(report),str(O/(name+'.kicad_pcb'))],capture_output=True,text=True);assert q.returncode==0,q.stderr
d=read(report);assert not d['violations'] and len(d['unconnected_items'])==205
out=dict(status='CONDITIONAL_PROCESS_PROFILE_DRC_PASS_NOT_ROUTED',components=78,DRC_violations=0,unconnected=205,default_clearance_mm=.2,edge_clearance_mm=.5,local_pad_clearance_mm=.15,local_refs=['U201','U2'],rule_severity_ignored=False,DRC_exclusions=0,board_and_project_bytes_unchanged=True,intended_outer_copper='1oz nominal35um; final fabricator stackup/acceptance required',fabricator_accepted=False,manufacturer_land_pattern_approval_claimed=False,full_fit_proven=False,physical_test=False,sources=[dict(url='https://www.pcbway.com/pcb_prototype/PCB_Manufacturing_tolerances.html',basis='Published0.1mm spacing capability and0.15mm-or-greater cost guidance; 1oz outer copper. This is a process target, not approval of this0.6mm six-layer design.'),dict(url='https://www.ti.com/lit/ds/symlink/tps63811.pdf',basis='YFF0015 board-layout example:0.4mm pitch,0.23mm exposed-metal diameter; nominal0.17mm gap, matching existingU2 geometry.'),dict(url='https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#custom_design_rules',basis='memberOfFootprint targets pad children; no severity-ignore/exclusion used.'),dict(url='https://www.espressif.com/sites/default/files/documentation/esp32-s3-pico-1_datasheet_en.pdf',basis='Device reference; existingU201 native pad gap measured0.15mm. This change does not establish supplier approval of the existing custom land pattern.')],source_sha256={str(f.relative_to(R)):sha(f) for f in sources},output_sha256={str(f.relative_to(R)):sha(f) for f in O.iterdir() if f.is_file() and f.name!='validation.json' and f.suffix!='.kicad_prl'})
(O/'validation.json').write_text(json.dumps(out,indent=2)+'\n');print('78parts: DRC0 /205unconnected with two explicit intra-package pad rules; fabrication acceptance still open.')
