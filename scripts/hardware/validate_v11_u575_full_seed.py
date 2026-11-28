#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze all-parts search evidence; invalid hints are explicitly rejected."""
from pathlib import Path
import hashlib, json, math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit

R=Path(__file__).resolve().parents[2]; B=R/'hardware/v10/research'; O=B/'stm32u575-full-seed'
read=lambda f:json.loads(f.read_text()); sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
previous=read(B/'stm32u575-placement/validation.json')
names=previous['prior_manifest_names']+['stm32u575-placement']; prior={}
for name in names:
    for rel,h in read(B/name/'validation.json')['source_sha256'].items():
        if rel in prior: assert prior[rel]==h,rel
        prior[rel]=h
for rel,h in prior.items(): assert sha(R/rel)==h,rel
mf=B/'stm32u575-placement/full248-power-pattern-problem.json'; m=read(mf)
seed=read(O/'all248-seed.json'); hint=read(O/'best-full-hint.json'); full=read(O/'seeded-full-check.json')
assert len(m['entries'])==176 and sum(len(e['options'][0]['members']) for e in m['entries'])==246
assert len(m['functional_pairs'])==66 and len(m['functional_gaps'])==7
for record,count,score in [(seed,186,365.106274),(hint,28,46.112865)]:
    a=audit(m,record['placements']); e=edge_audit(m,record['placements'])
    assert len(a['violations'])==count and math.isclose(a['score'],score,abs_tol=1e-7)
    assert not e['violations'] and len(a['functional_pairs'])==66
    assert not record['full_fit_proven'] and not record['applied']
assert (seed['before_greedy_collision_count'],seed['independent_entries_reinserted'])==(987,120)
assert hint['status']=='INVALID_OVERLAP_HINT' and hint['incremental_cache_audits']==287
assert full['status']=='UNKNOWN' and full['subset'] is False and not full['frozen_refs']
assert full['entries']==176 and len(full['free_refs'])==176 and full['total_product_parts']==248
assert full['max_seconds']==180 and full['unrestricted_model_infeasibility_not_implied']
assert not full['full_fit_proven'] and not full['applied']
preview=read(O/'preview-check.json'); assert preview['overlaps_rendered']==28 and not preview['KiCad_placement']
inputs=set()
for f in O.rglob('*.json'):
    if f.name=='validation.json': continue
    for rel,h in read(f).get('source_sha256',{}).items():
        assert sha(R/rel)==h,(f,rel); inputs.add(R/rel)
files=inputs|{p for p in O.rglob('*') if p.is_file() and p.name!='validation.json' and p.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/hardware/check_v11_u575_full_seed_package.py'}|{B/name/'validation.json' for name in names}
record=dict(status='ALL248_SEARCH_HINT_AUDITED_BUT_OVERLAPS_REJECTED',prior_manifest_names=names,
    prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,
    full_parts=248,full_pin_nets=799,full_ERC=0,full_DRC=262,full_unconnected=499,
    entries=176,movable_physical_members=246,fixed_product_parts=2,functional_pairs_checked=66,electrical_gaps_checked=7,
    original_hint_collisions=987,greedy_hint_collisions=186,independent_entries_reinserted=120,
    best_hint_collisions=28,best_hint_score=46.112865,best_hint_seed=71,
    full_search_status=full['status'],full_search_seconds=180,all_entries_free=True,
    unrestricted193_model_infeasibility_not_implied=True,all_fixed_reservations_and_edge_rules_retained=True,
    applied_to_KiCad=False,prior248_native18_candidates_and_firmware_preserved=True,
    full_fit_proven=False,new_ARM_firmware=False,manufacturing_qualified=False,physical_test=False,
    measured_mass=None,measured_runtime=None,goal_complete=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(record,indent=2)+'\n')
print(len(prior),'prior hashes preserved;',len(files),'evidence files frozen;248 parts/28 overlaps rejected;goal incomplete.')
