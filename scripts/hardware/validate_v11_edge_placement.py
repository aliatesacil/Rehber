#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze source integrity and measured partial checks, not production approval."""
from pathlib import Path
import hashlib,json
import pcbnew as p
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-edge-placement';M=R/'mechanical/v11/edge-controls'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
names=read(B/'nrf9151-packing-extension/validation.json')['prior_manifest_names']+['nrf9151-packing-extension'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  assert sha(R/rel)==h,(name,rel);assert rel not in prior or prior[rel]==h;prior[rel]=h
files=set();checks=0
for root in [O,M]:
 for f in root.rglob('*.json'):
  if f==O/'validation.json':continue
  d=read(f)
  if not isinstance(d,dict):continue
  for key in ['source_sha256','output_sha256']:
   for rel,h in d.get(key,{}).items():
    q=R/rel;assert q.is_file() and sha(q)==h,(f,key,rel);files.add(q);checks+=1
model=read(O/'fixture2mm/problem.json');assert len(model['entries'])==185
for label,count in [('edge-fixture-33',33),('major-mcu4-esim5',78),('core-sw1-free-charger-mcu4-esim5',79)]:
 d=read(O/'reports'/(label+'.json'));q=project(model,{v['ref'] for v in d['solution']})
 assert d['status'] in ['OPTIMAL','FEASIBLE'] and d['problem']==q
 assert not audit(q,d['solution'])['violations'] and not edge_audit(q,d['solution'])['violations']
 assert sum(len(e['options'][0]['members']) for e in q['entries'])==count
native=read(O/'reports/native-core-check.json');assert native['footprints']==79 and native['numbered_copper_pad_net_checks']==414 and len(native['native_functional_pairs'])==36
baseline=read(O/'reports/native-core-baseline-drc.json');assert len(baseline['violations'])==65 and len(baseline['unconnected_items'])==207
assert all(v['type']=='clearance' for v in baseline['violations'])
for folder,name,count,opens in [('fine-pitch-candidate','rehber-major-fine-pitch',78,205),('core-fine-pitch-candidate','rehber-core-fine-pitch',79,207)]:
 d=read(O/folder/'validation.json');dr=read(O/folder/'drc.json');assert d['components']==count and not dr['violations'] and len(dr['unconnected_items'])==opens
 assert d['DRC_exclusions']==0 and not d['fabricator_accepted'] and not d['full_fit_proven']
 board=p.LoadBoard(str(O/folder/(name+'.kicad_pcb')));assert len(list(board.GetFootprints()))==count and not board.GetTracks()
probes=read(O/'reports/fine-pitch-probes.json');assert probes['status']=='PASS' and len(probes['cases'])==7
oracle=read(O/'reports/copper-edge-oracle.json');assert oracle['cases']==2743 and oracle['old_native_DRC_failures_rejected']==13
mechanical=read(O/'reports/controls-check.json');assert mechanical['case_body_mm']==[47,41,9.85] and len(mechanical['mesh'])==6 and len(mechanical['empty_CSG_queries'])==8
integrated=read(O/'full-core-board/integration-check.json');assert integrated['components']==238 and integrated['integrated_native_subset']==79 and integrated['unique_connected_pin_nets']==771 and integrated['ERC_violations']==0 and integrated['DRC_violations']==256 and integrated['unconnected']==499
full=p.LoadBoard(str(O/'full-core-board/rehber-v11-edge-core.kicad_pcb'));assert len(list(full.GetFootprints()))==238 and not full.GetTracks() and full.GetCopperLayerCount()==6 and full.GetDesignSettings().GetBoardThickness()==p.FromMM(.6)
assert read(O/'reports/mandatory-fixed79.json')['domain_empty_refs']==['U101','U501','U708']
assert read(O/'reports/mandatory-free-charger-mcu4-esim5.json')['status']=='UNKNOWN'
assert read(O/'reports/visual-review.json')['reviewed']
libraries=set()
for board in O.rglob('*.kicad_pcb'):
 table={child(l,'name')[1]:Path(child(l,'uri')[1].replace('${KIPRJMOD}',str(board.parent))).resolve() for l in children(parse((board.parent/'fp-lib-table').read_text()),'lib')}
 for fp in p.LoadBoard(str(board)).GetFootprints():
  fid=fp.GetFPID();f=table[str(fid.GetLibNickname())]/(str(fid.GetLibItemName())+'.kicad_mod');assert f.is_file();files.add(f);libraries.add(f)
for root in [O,M]:
 for f in root.rglob('*'):
  if f.is_file() and f!=O/'validation.json' and f.suffix not in ['.kicad_prl','.pyc','.lck'] and '__pycache__' not in f.parts:files.add(f)
files.update(R/'scripts'/_script_path(n) for n in ['validate_v11_edge_placement.py','check_v11_edge_package.py','restore_v11_cad_tools.py'])
files.update(R/'tests/placement'/n for n in ['copper_edge_oracle.py','fine_pitch_rules.py'])
out=dict(status='PASS',scope='Frozen evidence and partial native geometry/DRC checks; complete fit, routing and fabrication remain open.',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),source_hash_references_checked=checks,used_local_footprint_files=len(libraries),body_target_mm=[47,41,9.85],mass_target_including_strap_g=60,measured_mass=False,subset_components=79,subset_omitted_components=159,native_copper_pad_nets=414,native_pin_proximities=36,subset_DRC_violations=0,subset_unconnected=207,subset_baseline_DRC_without_local_rules=65,conditional_local_pad_clearance_mm=.15,default_clearance_mm=.2,copper_edge_clearance_mm=.5,native_rule_scope_tests=7,edge_oracle_cases=2743,full_components=238,full_ERC=0,full_DRC=256,full_unconnected=499,full_board_thickness_mm=.6,full_copper_layers=6,whole_mandatory_search='UNKNOWN',physical_test=False,full_fit_proven=False,complete_circuit_routed=False,stackup_qualified=False,fabricator_accepted=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print('PASS:',len(files),'new evidence files;',len(prior),'prior hashes preserved;',checks,'nested hash references. Full design remains incomplete.')
