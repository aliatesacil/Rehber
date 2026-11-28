#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze full248 search evidence with independent supply-part poses."""
from pathlib import Path
import hashlib,json,math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-unrestricted'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
previous=read(B/'stm32u575-full-seed/validation.json');names=previous['prior_manifest_names']+['stm32u575-full-seed'];prior={}
for name in names:
    for rel,h in read(B/name/'validation.json')['source_sha256'].items():
        if rel in prior:assert prior[rel]==h,rel
        prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
mf=B/'stm32u575-placement/full248-problem.json';m=read(mf)
assert len(m['entries'])==193 and sum(len(e['options'][0]['members']) for e in m['entries'])==246
seed=read(O/'expanded-seed.json');hint=read(O/'best-full-hint.json')
assert len(seed['expanded_members'])==18 and seed['no_added_options_or_relaxed_rules']
assert seed['reset_angle_repair']['after']['ref']=='C211'
assert seed['reset_angle_repair']['before']!=seed['reset_angle_repair']['after']
old=read(B/'stm32u575-full-seed/best-full-hint.json');before={q['ref']:q for q in old['placements']};after={q['ref']:q for q in seed['placements']}
assert all(q==after[r] for r,q in before.items() if r!='U201')
for record,count,score in [(seed,30,48.085984),(read(O/'anneal-83-check.json'),27,27.674672),(hint,29,24.801512)]:
    a=audit(m,record['placements']);e=edge_audit(m,record['placements'])
    assert len(a['violations'])==count and math.isclose(a['score'],score,abs_tol=1e-7)
    assert not e['violations'] and len(a['functional_pairs'])==66 and a['minimum_separations_checked']==7
    assert not record['full_fit_proven'] and not record['applied']
assert hint['status']=='INVALID_OVERLAP_HINT' and hint['random_seed']==97 and hint['incremental_cache_audits']==270
searches={}
for n in ['expanded-full','anneal-full','bottom-full','conflict-closure']:
    d=read(O/(n+'-check.json'));searches[n]={k:d[k] for k in ['status','max_seconds','wall_seconds','total_product_parts','subset']}
    searches[n]['free_entries']=len(d['free_refs']);searches[n]['frozen_entries']=len(d['frozen_refs'])
    assert d['entries']==193 and d['total_product_parts']==248 and not d['rigid_power_pattern_branch']
    assert not d['applied'] and not d['full_fit_proven']
    if n=='conflict-closure':
        assert d['status']=='INFEASIBLE' and d['subset'] and len(d['free_refs'])==71 and len(d['frozen_refs'])==122
        assert all(set(v['entries'])<=set(d['free_refs']) for v in hint['full_audit']['violations'])
    else:
        assert d['subset'] is False and not d['frozen_refs'] and len(d['free_refs'])==193
        assert d['status'] in ['UNKNOWN','INFEASIBLE']
    source_model=d['problem']
    if n=='bottom-full':
        source_model=json.loads(json.dumps(source_model));entry=next(e for e in source_model['entries'] if e['ref']=='U201')
        assert entry['region']==[2000,31000,45000,39000];entry['region']=next(e for e in m['entries'] if e['ref']=='U201')['region']
    assert source_model==m,n
assert read(O/'preview-check.json')['overlaps_rendered']==29
inputs=set()
for f in O.rglob('*.json'):
    if f.name=='validation.json':continue
    for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);inputs.add(R/rel)
files=inputs|{p for p in O.rglob('*') if p.is_file() and p.name!='validation.json' and p.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/hardware/check_v11_u575_unrestricted_package.py'}|{B/name/'validation.json' for name in names}
record=dict(status='FULL248_INDEPENDENT_POWER_PART_SEARCH_AUDITED_INVALID_HINT_REJECTED',prior_manifest_names=names,
    prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,
    full_parts=248,full_pin_nets=799,full_ERC=0,full_DRC=262,full_unconnected=499,entries=193,movable_members=246,fixed_product_parts=2,
    power_parts_released=18,unchanged_other_entry_poses=175,functional_pairs_checked=66,electrical_gaps_checked=7,hard_nonoverlap_pairs_checked=3,
    expanded_seed_collisions=30,expanded_seed_score=48.085984,best_hint_collisions=29,best_hint_score=24.801512,
    rigid_parent_score=old['independent_collision_score'],best_hint_selection='lowest audited collision score, not minimum count',
    searches=searches,all248_parts_preserved=True,no_component_or_clearance_changes=True,applied_to_KiCad=False,
    frozen122_conflict_branch_infeasible=True,full_fit_proven=False,new_ARM_firmware=False,
    manufacturing_qualified=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(record,indent=2)+'\n')
print(len(prior),'prior hashes preserved;',len(files),'evidence files frozen;all248 retained;invalid hint rejected;goal incomplete.')
