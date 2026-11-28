#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Rename dynamic internal core net; preserve the complete circuit and PCB."""
from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-neighbor-release';F=O/'full-candidate';S=B/'stm32u575-placement/full-linked-candidate'
F.mkdir(exist_ok=True);old='MCU_CORE_1V1';new='MCU_VDD11';name='rehber-v11-u575-3v3'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();copied=[];changed=[]
for src in sorted(S.iterdir()):
    if src.suffix not in ['.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_dru','.csv'] and src.name not in ['fp-lib-table','sym-lib-table']:continue
    text=src.read_text();dst=F/src.name;dst.write_text(text.replace(old,new));copied.append(src)
    assert dst.read_text().replace(new,old)==text,src
    if old in text:changed.append(dict(file=src.name,replacements=text.count(old)))
assert {d['file'] for d in changed}=={'mcu_core.kicad_sch',name+'.kicad_pcb'}
for args in [['sch','export','netlist','--format','kicadxml','-o',str(F/'netlist.xml'),str(F/(name+'.kicad_sch'))],
             ['sch','erc','--format','json','-o',str(F/'erc.json'),str(F/(name+'.kicad_sch'))],
             ['pcb','drc','--format','json','-o',str(F/'drc.json'),str(F/(name+'.kicad_pcb'))]]:
    r=subprocess.run(['kicad-cli',*args],capture_output=True,text=True);assert r.returncode==0,(r.stdout,r.stderr)
mf=B/'stm32u575-placement/full248-problem.json';text=mf.read_text();model=json.loads(text.replace(old,new))
model['native_candidate_folder']=str(F.relative_to(R))
model['u575_variant']['full_candidate_check']=str((O/'vdd11-native-check.json').relative_to(R))
model['functional_sources']=model['functional_sources']+['https://www.st.com/resource/en/datasheet/stm32u575oi.pdf']
model['parent_problem_sha256']=sha(mf)
model['core_voltage_revision']=dict(net=new,dynamic_VCORE_V=[.9,1.0,1.1,1.2],nominal_VCORE_at160MHz=1.2,clock_implemented=False)
for f in [mf,Path(__file__),F/(name+'.kicad_pcb'),F/'mcu_core.kicad_sch']:
    model['source_sha256'][str(f.relative_to(R))]=sha(f)
(O/'full248-vdd11-problem.json').write_text(json.dumps(model,indent=2)+'\n')
sources=[Path(__file__),mf,*copied]
(O/'vdd11-build-check.json').write_text(json.dumps(dict(status='FULL248_DYNAMIC_CORE_NET_NAME_REVISED',old_net=old,new_net=new,
    changed_files=changed,model_metadata_fields_revised=['native_candidate_folder','u575_variant','functional_sources','parent_problem_sha256','core_voltage_revision','source_sha256'],
    physical_circuit_changed=False,placement_changed=False,internal_voltage_depends_on_VOS=True,
    voltage_frequency_nominal=[dict(VCORE_V=1.2,max_MHz=160),dict(VCORE_V=1.1,max_MHz=110),dict(VCORE_V=1.0,max_MHz=55),dict(VCORE_V=0.9,max_MHz=25)],
    authoritative_ST_URL='https://www.st.com/resource/en/datasheet/stm32u575oi.pdf',ST_revision='DS13737 Rev10',ST_printed_page=38,
    clock_tree_implemented=False,new_ARM_firmware=False,full_fit_proven=False,goal_complete=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sources}),indent=2)+'\n')
print('Full248 candidate core net renamed to MCU_VDD11; geometry/circuit unchanged; clock and ARM not implemented.')
