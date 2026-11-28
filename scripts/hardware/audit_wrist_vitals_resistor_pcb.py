import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,subprocess,collections
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/resistor-footprints';name='rehber-v17-health-resistors'
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','XDG_CONFIG_HOME':'/tmp/rehber-health-compact-config','XDG_CACHE_HOME':'/tmp/rehber-health-compact-cache','XDG_DATA_HOME':'/tmp/rehber-health-compact-data'};cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for kind,args,suffix in [('erc',['sch','erc'],'.kicad_sch'),('drc',['pcb','drc','--schematic-parity'],'.kicad_pcb')]:
 x=subprocess.run([cli,*args,'--format','json','-o',str(O/(kind+'.json')),str(O/(name+suffix))],env=env,capture_output=True,text=True);(O/(kind+'.log')).write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
s=json.loads((O/'erc.json').read_text());erc=[v for sheet in s['sheets']for v in sheet.get('violations',[])];d=json.loads((O/'drc.json').read_text())
report=dict(status='PARTIAL_PCB_NOT_PRODUCTION_READY',ERC_total=len(erc),ERC_severities=dict(collections.Counter(v.get('severity')for v in erc)),DRC_violations=len(d.get('violations',[])),DRC_unconnected_items=len(d.get('unconnected_items',[])),schematic_parity_findings=len(d.get('schematic_parity',[])),DRC_violation_types=dict(collections.Counter(v.get('type')for v in d.get('violations',[]))),schematic_parity_types=dict(collections.Counter(v.get('type')for v in d.get('schematic_parity',[]))),missing_health_footprints=19,all_341_placed=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),O/'erc.json',O/'drc.json',O/(name+'.kicad_pcb'),*O.glob('*.kicad_sch'),O/'fp-lib-table',O/'sym-lib-table',O/(name+'.kicad_dru'),O/(name+'.kicad_pro')]})
(O/'rule-check-summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['ERC_total','DRC_violations','DRC_unconnected_items','schematic_parity_findings','schematic_parity_types']}))
