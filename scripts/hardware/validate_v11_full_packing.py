#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze honest subset evidence and verify all previously frozen CAD/firmware."""
from pathlib import Path
import hashlib,json
import pcbnew as k
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-full-packing'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
names=['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard',
 'nrf9151-placement','nrf9151-placement-refinement','molex-camera-candidate','nrf9151-host-firmware',
 'nrf9151-application','nrf9151-navigation','nrf9151-peripherals','nrf9151-cellular','nrf9151-read','nrf9151-idle']
prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  assert sha(R/rel)==h,rel
  assert rel not in prior or prior[rel]==h
  prior[rel]=h
files=set();reports={}
for f in (O/'reports').glob('*.json'):
 q=read(f);reports[f.name]=q.get('status',q.get('certificate_status','record'))
 for rel,h in q.get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
full=read(B/'molex-camera-candidate/problem.json');sat=read(O/'reports/investigate-radio-module1-camera1.json')
subset=project(full,{q['ref'] for q in sat['solution']})
assert sat['status'] in ['OPTIMAL','FEASIBLE'] and subset==sat['problem']
assert not audit(subset,sat['solution'])['violations'] and len(subset['entries'])==12
native=read(O/'reports/native-diagnostic-check.json')
assert native['status']=='PASS' and native['footprints']==12 and native['omitted_physical_parts']==226
assert native['numbered_copper_pad_net_checks']==170 and len(native['native_functional_pairs'])==8
assert native['tracks']==0 and not native['complete_circuit'] and not native['full_fit_proven']
for name in ['investigate-radio-side-proof.json','investigate-radio-full26-side-proof.json']:
 assert read(O/'reports'/name)['certificate_status']=='PASS'
grid=read(O/'reports/grid-oracle.json');assert grid['passed'] and grid['cases']==144
area=read(O/'reports/area-screen.json')
assert area['mandatory_entries']==88 and area['independent_RC_entries']==97
assert area['entries']==185 and area['physical_parts']==238
assert abs(area['min_combined_utilization_fraction']-.9073539390620999)<1e-12
for name in ['constrained-bulk-seed.json','constrained-bulk-implied.json','investigate-radio-full26.json']:
 q=read(O/'reports'/name);assert q['status']=='UNKNOWN' and 'solution' not in q and not q['full_fit_proven']
contract=read(O/'camera-contract.json')
old=read(B/'molex-camera-candidate/camera-interface.json')
pin=contract['pin_contract'];assert sha(R/pin['source_file'])==pin['source_sha256']
board=k.LoadBoard(str(B/'molex-camera-candidate/rehber-molex-camera.kicad_pcb'))
socket=next(f for f in board.GetFootprints() if f.GetReference()=='J701')
pads={p.GetNumber():p.GetNetname() for p in socket.Pads() if p.GetNumber()}
assert len(contract['logical_camera_pins'])==24
for n in range(1,25):
 assert int(contract['camera_to_socket'][str(n)])==25-n
 assert pads[str(25-n)]==(contract['logical_camera_pins'][str(n)] or '')
for key in ['manufacturer_request_accepted','physical_test','full_fit_proven','manufacturing_ready','supplier_contact_sent']:
 assert not contract[key]
assert not contract['requested_FPC']['route_qualified']
leads=read(O/'component-leads.json');assert not leads['C903']['hardware_changed']
diag=k.LoadBoard(str(O/'radio-bulk-diagnostic.kicad_pcb'))
libs={child(t,'name')[1]:Path(child(t,'uri')[1].replace('${KIPRJMOD}',str(O))).resolve()
      for t in children(parse((O/'fp-lib-table').read_text()),'lib')}
for f in diag.GetFootprints():
 fid=f.GetFPID();path=libs[str(fid.GetLibNickname())]/(str(fid.GetLibItemName())+'.kicad_mod')
 assert path.is_file();files.add(path)
assert len(list(diag.GetFootprints()))==12 and not diag.GetTracks()
assert any('226 parts omitted' in d.GetText() for d in diag.GetDrawings() if isinstance(d,k.PCB_TEXT))
for f in O.rglob('*'):
 if f.is_file() and f.name!='validation.json' and f.suffix not in ['.kicad_prl','.pyc'] and '__pycache__' not in f.parts:files.add(f)
for name in ['build_v11_packing_diagnostic.py','preview_v11_packing.py','validate_v11_full_packing.py','check_v11_full_packing_package.py']:
 files.add(R/'scripts'/_script_path(name))
files.add(R/'tests/placement/grid_constraints_oracle.py')
visual=read(O/'reports/visual-review.json');assert visual['reviewed']
for rel,h in visual['source_sha256'].items():assert sha(R/rel)==h
result=dict(status='PASS',scope='Original12part subset SAT/native readback and research evidence only; full238part design remains unplaced/unrouted',
 native_subset=native,prior_unique_hashed_files_preserved=len(prior),prior_manifest_names=names,
 grid_oracle_cases=144,search_statuses=reports,area_screen=area,
 camera_contract_pin_mappings_checked=24,complete_circuit=False,full_fit_proven=False,
 complete_firmware=False,physical_test=False,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print('PASS:',len(files),'new evidence files frozen;',len(prior),'prior unique hashes preserved;12parts/170copper pad-nets/8native distances only.')
