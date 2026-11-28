#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Unify the provisional OV3660 mechanical model with its core rail/profile.
This does not qualify the module, optics, connector or complete placement.
"""
from pathlib import Path
import csv,hashlib,json,os,re,shutil
import pcbnew as p
from kicad_sexpr import parse,emit,children
R=Path(__file__).resolve().parents[2]
S=R/'hardware/v10/research/tactile-evpbb-candidate'
O=R/'hardware/v10/research/camera3660-coherent-candidate'
for n in ['reports','whole-board-cp']:(O/n).mkdir(parents=True,exist_ok=True)
rows=json.loads((S/'design.json').read_text());parts={r['ref']:r for r in rows}
old='TPS7A2013DQNR';new='TPS7A2015PDQNR'
assert parts['U703']['value']==old
parts['U703'].update(value=new,source='https://www.ti.com/product/TPS7A20/part-details/TPS7A2015PDQNR',note='OV3660 experimental external DVDD=1.5V; active-discharge P variant; original DQN footprint/pins/caps/10k discharge retained. Requires camera3660 firmware and qualified external-DVDD module.')
for ref in ['U701','U702']:
    parts[ref]['note']='OV3660: 1.8V IO / 2.8V analog / 1.5V core; 300mA LDO. DQN mask-defined pads and local0.10mm copper clearance require fab review.'
parts['R701']['note']='External10k bleed retained beside U703 active discharge. 250ms software off dwell is an assumption, not a measured discharge bound.'
parts['J701']['note']+=' Retained connector placeholder only: OV3660 FPC pin1/contact side/thickness/mating are NOT qualified; do not manufacture from this interface.'
parts['J701']['value']='OV3660 interface / F32R UNQUALIFIED'
(O/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
changed=0
for src in S.glob('*.kicad_sch'):
    tree=parse(src.read_text());dirty=False
    for sym in children(tree,'symbol'):
        props={q[1]:q for q in children(sym,'property')}
        ref=props.get('Reference',[None,None,''])[2]
        if ref in ['U703','J701']:
            if ref=='U703':assert props['Value'][2]==old
            props['Value'][2]=parts[ref]['value']
            if 'Datasheet' in props:props['Datasheet'][2]=parts[ref]['source']
            dirty=True;changed+=1
    (O/src.name).write_text(emit(tree)+'\n' if dirty else src.read_text())
assert changed==2
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')
for name in ['fp-lib-table','sym-lib-table']:
    text=(S/name).read_text()
    for uri in re.findall(r'\(uri "([^"]+)"\)',text):
        if '${KIPRJMOD}' in uri:
            target=Path(uri.replace('${KIPRJMOD}',str(S))).resolve()
            text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(target,O))
    (O/name).write_text(text)
b=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'))
for f in b.GetFootprints():
    if f.GetReference() in ['U703','J701']:f.SetValue(parts[f.GetReference()]['value'])
for t in b.GetDrawings():
    if isinstance(t,p.PCB_TEXT):t.SetText('OV3660 EXTERNAL DVDD 1.5V / PICO1 / WLP AUDIO6\nEXPERIMENTAL CAMERA3660 FIRMWARE ONLY\nCONNECTOR / MODULE / FULL PLACEMENT NOT QUALIFIED')
p.SaveBoard(str(O/'rehber-pico1.kicad_pcb'),b)
with (O/'bom.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['ref','value','footprint','dnp','source','note']);w.writeheader()
    for row in rows:w.writerow({k:row.get(k,'') for k in w.fieldnames})
manifest=dict(components=241,connected_pin_nets=779,changed_native_values=['U703','J701'],old_part=old,new_part=new,
 old_camera_core_mV=1300,camera_core_mV=1500,camera_model=3660,external_DVDD_required=True,
 module_qualified=False,connector_qualified=False,full_fit_proven=False,physical_test=False,
 required_firmware_folder='release/firmware/pico1-wlp-ov3660-experimental',
 preserved_native_geometry=True,source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [S/'rehber-pico1.kicad_pcb',S/'design.json',S/'whole-board-cp/problem.json',Path(__file__)]})
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
d=json.loads((S/'whole-board-cp/problem.json').read_text());d.update(scope='241parts with OV3660 external1.5V core and matching experimental firmware; physical camera/connector still unqualified',native_candidate_folder=O.name,camera_model=3660,camera_core_mV=1500,required_firmware_folder=manifest['required_firmware_folder'],module_qualified=False,connector_qualified=False)
d['source_sha256'].update({str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [O/'rehber-pico1.kicad_pcb',O/'design.json',O/'manifest.json',Path(__file__)]})
(O/'whole-board-cp/problem.json').write_text(json.dumps(d,indent=2)+'\n')
h=json.loads((S/'whole-board-cp/insertion-essential-hint.json').read_text())
h.update(problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest(),transfer_from=str((S/'whole-board-cp/insertion-essential-hint.json').relative_to(R)),transfer_source_sha256=hashlib.sha256((S/'whole-board-cp/insertion-essential-hint.json').read_bytes()).hexdigest(),scope='Identical geometry transfer, still5overlaps and128requiredR/C absent; not a full placement',full_fit_proven=False,applied=False)
(O/'whole-board-cp/initial-hint.json').write_text(json.dumps(h,indent=2)+'\n')
print('241 parts retained; U703=1.5V; physical geometry unchanged; module/connector/fit NOT qualified.')
