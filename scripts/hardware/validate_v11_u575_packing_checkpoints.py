#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze persisted full248 CP positions and retain every earlier artifact."""
from pathlib import Path
import hashlib,json,math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-packing-checkpoints'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(B/'stm32u575-nrf-host/validation.json');names=p['prior_manifest_names']+['stm32u575-nrf-host'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
m=read(B/'stm32u575-neighbor-release/full248-vdd11-problem.json');h=read(O/'best-full-hint.json');d=read(O/'fixed-options-check.json');c=read(O/'checkpoint-audit.json')
assert len(m['entries'])==193 and sum(len(e['options'][0]['members']) for e in m['entries'])+2==248
a=audit(m,h['placements']);e=edge_audit(m,h['placements']);assert not e['violations'] and len(a['functional_pairs'])==66 and a['minimum_separations_checked']==7 and a['hard_pairs_pass']
assert len(a['violations'])==h['independent_collisions']==16 and math.isclose(a['score'],45.699244,abs_tol=1e-7)
assert h['parent_collisions']==25 and h['parent_score']==22.399417 and h['collision_count_improved'] and h['collision_area_worsened'] and not h['applied'] and not h['full_fit_proven']
assert c['status']=='ALL_NINE_CHECKPOINTS_AND_FINAL_GEOMETRY_AUDITED' and len(c['reports'])==11 and c['selected_checkpoint']=='checkpoint-009.json'
assert d['status']=='FEASIBLE' and d['free_origins']==193 and d['frozen_origins']==0 and d['checkpoint_count']==9 and d['search_workers']==2 and d['wall_seconds']<160
assert read(O/'preview-check.json')['overlaps_rendered']==16
inputs=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,digest in read(f).get('source_sha256',{}).items():assert sha(R/rel)==digest,(f,rel);inputs.add(R/rel)
files=inputs|{f for f in O.rglob('*') if f.is_file() and f.name!='validation.json'}
files|={Path(__file__),R/'scripts/firmware/check_v11_u575_packing_checkpoints_package.py',B/'stm32u575-soft-packing/fixed-options.log',B/'stm32u575-soft-packing/README.md'}|{B/n/'validation.json' for n in names}
v=dict(status='FULL248_NINE_CHECKPOINTS_AND_FINAL_POSITIONS_INDEPENDENTLY_AUDITED',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,
 full_parts=248,full_pin_nets=799,full_ERC=0,full_DRC=262,full_unconnected=499,all248_parts_preserved=True,free_origins=193,native_options_fixed=True,checkpoints=9,final_solver_status='FEASIBLE',solver_seconds=d['wall_seconds'],
 selected_checkpoint='checkpoint-009.json',best_hint_collisions=16,best_hint_score=45.699244,parent_collisions=25,parent_score=22.399417,collision_count_improved=True,collision_area_worsened=True,
 functional_pairs_checked=66,electrical_gaps_checked=7,hard_nonoverlap_pairs_checked=3,old_session_97427_handle_missing=True,old_interim_16_not_verified=True,new_session_79728_terminal_exit=0,
 component_footprints_and_connections_unchanged=True,applied_to_KiCad=False,full_fit_proven=False,manufacturing_qualified=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'files frozen;16 overlaps,area worse;full fit incomplete.')
