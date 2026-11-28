#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze measured CAD checks and explicit open findings, not a manufacture approval."""
from pathlib import Path
import hashlib,json
import pcbnew as p
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
from extend_v11_pair_preflight import screen
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-packing-extension'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
names=read(B/'nrf9151-full-packing/validation.json')['prior_manifest_names']+['nrf9151-full-packing']
prior={}
for n in names:
 for f,h in read(B/n/'validation.json')['source_sha256'].items():
  assert sha(R/f)==h,(n,f)
  assert f not in prior or prior[f]==h
  prior[f]=h
files=set();hash_checks=0
for f in O.rglob('*.json'):
 if f==O/'validation.json':continue
 d=read(f)
 if not isinstance(d,dict):continue
 for key,base in [('source_sha256',R),('native_artifact_sha256',O/'spacing-candidate')]:
  hashes=d.get(key,{})
  if not isinstance(hashes,dict):continue
  for name,h in hashes.items():
   q=base/name;assert q.is_file() and sha(q)==h,(f,key,name);files.add(q);hash_checks+=1
original=read(B/'molex-camera-candidate/problem.json');rev=read(O/'spacing-candidate/problem.json');inline=read(O/'inline-candidate/problem.json')
old=screen(original);new=screen(rev);assert len(old['contradictions'])==3 and not new['contradictions']
assert old['checked_rules']==new['checked_rules']==47
assert len(rev['entries'])==len(inline['entries'])==185
for model,label,count in [(rev,'revised-radio27-constructive.json',27),(inline,'revised-inline-28.json',33)]:
 d=read(O/'reports'/label);q=project(model,{v['ref'] for v in d['solution']})
 assert q==d['problem'] and not audit(q,d['solution'])['violations']
 assert sum(len(e['options'][0]['members']) for e in q['entries'])==count
nc=read(O/'reports/native-inline-check.json');assert nc['footprints']==33 and nc['numbered_copper_pad_net_checks']==210 and len(nc['native_functional_pairs'])==23
assert read(O/'inline-candidate/validation.json')['native_contact_courtyard_and_pad_net_checks']==24
rot=read(O/'rotation-candidate/validation.json');assert rot['new_native_member_courtyard_checks']==84 and rot['new_native_pad_item_rotation_and_net_checks']==652
native=read(O/'spacing-candidate/reports/native-candidate-check.json')
assert native['components']==238 and native['unique_connected_pin_nets']==771 and native['numbered_connected_copper_pad_nets']==785
assert native['ERC_violations']==0 and native['staged_DRC_violations']==185 and native['unconnected_items']==499
full=p.LoadBoard(str(O/'spacing-candidate/rehber-v11-spacing.kicad_pcb'))
assert len(list(full.GetFootprints()))==238 and not full.GetTracks()
assert full.GetDesignSettings().GetBoardThickness()==p.FromMM(.6) and full.GetCopperLayerCount()==6
assert read(O/'reports/inline-mandatory-fixed28.json')['status']=='UNKNOWN'
coupon=read(O/'rf-coupon/check.json');assert coupon['components']==5 and coupon['tracks']==12 and coupon['through_vias']==9
assert coupon['DRC_violations']==coupon['DRC_unconnected']==coupon['DRC_exclusions']==0
cr=read(O/'rf-coupon/drc.json');assert not cr['violations'] and not cr['unconnected_items']
dr=read(O/'reports/inline-native-drc.json');assert len(dr['violations'])==13 and len(dr['unconnected_items'])==91
assert all(v['type']=='copper_edge_clearance' for v in dr['violations'])
assert read(O/'reports/pair-lower-bound-oracle.json')['cases']==405
libraries=set()
for boardname in ['spacing-candidate/rehber-v11-spacing.kicad_pcb','revised-radio-diagnostic.kicad_pcb','inline-radio-diagnostic.kicad_pcb','rf-coupon/rf-spacing-coupon.kicad_pcb']:
 board=O/boardname
 table={child(l,'name')[1]:Path(child(l,'uri')[1].replace('${KIPRJMOD}',str(board.parent))).resolve() for l in children(parse((board.parent/'fp-lib-table').read_text()),'lib')}
 for f in p.LoadBoard(str(board)).GetFootprints():
  fid=f.GetFPID();q=table[str(fid.GetLibNickname())]/(str(fid.GetLibItemName())+'.kicad_mod')
  assert q.is_file();files.add(q);libraries.add(q)
for f in O.rglob('*'):
 if f.is_file() and f!=O/'validation.json' and f.suffix not in ['.kicad_prl','.pyc','.lck'] and '__pycache__' not in f.parts:files.add(f)
files.update(R/'scripts'/_script_path(n) for n in ['validate_v11_packing_extension.py','check_v11_packing_extension_package.py'])
files.update((R/'scripts').rglob('extend_v11_*.py'));files.add(R/'tests/placement/pair_lower_bound_oracle.py')
visual=read(O/'reports/visual-review.json');assert visual['reviewed']
for f,h in visual['source_sha256'].items():assert sha(R/f)==h
out=dict(status='PASS',scope='Evidence integrity/native geometry checks only; design remains incomplete and has explicitly retained DRC findings.',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),source_hash_references_checked=hash_checks,used_local_footprint_files=len(libraries),original_pair_contradictions=3,revised_subset_parts=33,revised_subset_omitted_parts=205,native_subset_copper_pad_nets=210,native_subset_pin_proximities=23,subset_DRC_violations=13,subset_unconnected=91,full_native_parts=238,full_native_thickness_mm=.6,full_ERC=0,full_DRC=185,full_unconnected=499,full_copper_layers=6,full_stackup_qualified=False,local_coupon_parts=5,local_coupon_DRC=0,local_coupon_unconnected=0,pair_oracle_cases=405,complete_circuit_routed=False,full_fit_proven=False,RF_ESD_validated=False,physical_test=False,complete_firmware=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print('PASS:',len(files),'new evidence files frozen;',len(prior),'prior unique hashes preserved;',hash_checks,'source hash references. Full design NOT complete.')
