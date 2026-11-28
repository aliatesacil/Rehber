#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze whole-search and partial physical-copper evidence, preserving predecessors."""
from pathlib import Path
import hashlib,json
import pcbnew as p
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-whole-placement';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
names=read(B/'nrf9151-edge-placement/validation.json')['prior_manifest_names']+['nrf9151-edge-placement'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():assert sha(R/rel)==h,(name,rel);assert rel not in prior or prior[rel]==h;prior[rel]=h
files=set();checks=0
for f in O.rglob('*.json'):
 if f==O/'validation.json':continue
 d=read(f)
 if not isinstance(d,dict):continue
 for k in ['source_sha256','output_sha256']:
  for rel,h in d.get(k,{}).items():q=R/rel;assert q.is_file() and sha(q)==h,(f,k,rel);files.add(q);checks+=1
sym=read(O/'reports/symmetry-oracle.json');assert sym['status']=='PASS' and sym['actual_DVP_group_permutations']==240 and sym['exhaustive_feasible_toy_placements']==336
area=read(O/'reports/area-oracle.json');assert area['status']=='PASS' and area['native_option_face_checks']==2356 and area['exhaustive_feasible_toy_placements']==720
for label,entries in [('whole185-free-geometry',185),('mandatory88-fixed33-geometry',88),('whole185-fixed33-capacity',185)]:
 d=read(O/'reports'/(label+'.json'));assert d['status']=='UNKNOWN' and d['entries']==entries and d['model_unchanged']
 if entries==185:assert d['physical_members']==236 and d['all_185_entries']
screen=read(O/'reports/area-all-fixed33.json');assert screen['status']=='OPTIMAL' and not screen['full_fit_proven']
g=read(O/'ground-network/validation.json');dr=read(O/'ground-network/drc.json');assert g['components']==79 and g['through_vias']==36 and not dr['violations'] and len(dr['unconnected_items'])==199
conn=read(O/'ground-network/connectivity-check.json');assert conn['status']=='PASS' and len(conn['ground_pad_adjacency'])==9 and len(conn['filled_zone_adjacency'])==2
full=read(O/'full-ground-board/integration-check.json');assert full['components']==238 and full['unique_connected_pin_nets']==771 and full['ERC_violations']==0 and full['DRC_violations']==263 and full['unconnected']==499 and full['tracks']==36
assert read(O/'full-ground-board/ground-transfer-check.json')['status']=='PASS'
delta=read(O/'reports/full-DRC-delta.json');assert len(delta['new_findings'])==7 and not delta['removed_findings']
libraries=set()
for board in O.rglob('*.kicad_pcb'):
 b=p.LoadBoard(str(board));assert b.GetDesignSettings().GetBoardThickness()==p.FromMM(.6) and b.GetCopperLayerCount()==6 and len(list(b.GetTracks()))==36
 table={child(l,'name')[1]:Path(child(l,'uri')[1].replace('${KIPRJMOD}',str(board.parent))).resolve() for l in children(parse((board.parent/'fp-lib-table').read_text()),'lib')}
 for fp in b.GetFootprints():
  fid=fp.GetFPID();q=table[str(fid.GetLibNickname())]/(str(fid.GetLibItemName())+'.kicad_mod');assert q.is_file();files.add(q);libraries.add(q)
assert read(O/'reports/visual-review.json')['reviewed']
for f in O.rglob('*'):
 if f.is_file() and f!=O/'validation.json' and f.suffix not in ['.kicad_prl','.pyc','.lck'] and '__pycache__' not in f.parts:files.add(f)
files.update(R/'scripts'/_script_path(n) for n in ['validate_v11_whole_placement.py','check_v11_whole_package.py','preview_v11_ground_network.py'])
files.update(R/'tests/placement'/n for n in ['geometry_symmetry_oracle.py','area_constraints_oracle.py'])
d=dict(status='PASS',scope='Evidence integrity, search soundness checks and partial native copper routing only. Complete device remains unproven.',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),source_hash_references_checked=checks,used_local_footprint_files=len(libraries),body_target_mm=[47,41,9.85],mass_including_strap_target_g=60,subset_components=79,subset_DRC=0,subset_unconnected=199,central_GND_pads=9,through_GND_vias=36,inner_GND_fills=2,full_components=238,full_pin_nets=771,full_ERC=0,full_DRC=263,full_unconnected=499,whole_model_entries=185,whole_search_result='UNKNOWN',native_ground_connectivity_proven=True,filled_capped_via_process_accepted=False,full_fit_proven=False,complete_circuit_routed=False,measured_mass=False,measured_runtime=False,physical_test=False,thermal_test=False,RF_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n');print('PASS:',len(files),'new evidence files;',len(prior),'prior unique hashes;',checks,'nested references. Full goal remains incomplete.')
