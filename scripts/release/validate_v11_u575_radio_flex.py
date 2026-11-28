#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze full248 radio/GNSS flexible-group research; no narrowed fit claims."""
from pathlib import Path
import hashlib,json,math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-radio-flex'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(B/'stm32u575-neighbor-release/validation.json');names=p['prior_manifest_names']+['stm32u575-neighbor-release'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
m=read(B/'stm32u575-neighbor-release/full248-vdd11-problem.json');assert len(m['entries'])==193 and sum(len(e['options'][0]['members']) for e in m['entries'])+2==248
scope=read(O/'group-scope-check.json');assert len(scope['newly_eligible_group'])==33 and scope['previous_limit']==24 and scope['new_limit']==40
assert sum(map(len,scope['functional_groups']))==193 and 'U901' in scope['newly_eligible_group'] and 'U907' in scope['newly_eligible_group']
records=[]
for limit in [24,40]:
 d=read(O/f'limit-{limit}-check.json');a=audit(m,d['placements']);e=edge_audit(m,d['placements'])
 assert a['score']==d['independent_collision_score'] and len(a['violations'])==d['independent_collisions']
 assert not e['violations'] and len(a['functional_pairs'])==66 and a['minimum_separations_checked']==7
 c=d['instrumentation'];assert c['all_required_entries']==193 and c['flexible_max_members']==limit
 assert c['cache_audits']>0 and 0<=c['flex_accepted']<=c['flex_successes']<=c['flex_attempts']
 assert d['random_seed']==149 and d['runtime_seconds']==120 and not d['applied'] and not d['full_fit_proven'];records.append(d)
h=read(O/'best-full-hint.json');parent=read(B/'stm32u575-neighbor-release/best-full-hint.json')
assert h['independent_collision_score']==min(d['independent_collision_score'] for d in [parent,*records])
a=audit(m,h['placements']);assert len(a['violations'])==h['independent_collisions'] and not edge_audit(m,h['placements'])['violations']
assert read(O/'preview-check.json')['overlaps_rendered']==h['independent_collisions']
searches={}
for radius in [0,500]:
 d=read(O/f'neighbor-{radius}-check.json');assert d['problem']==m and d['total_product_parts']==248 and d['entries']==193
 assert len(d['free_refs'])+len(d['frozen_refs'])==193 and d['subset'] and not d['applied'] and not d['full_fit_proven']
 assert d['unrestricted_model_infeasibility_not_implied']
 if d.get('solution'):
  a=audit(m,d['solution']);e=edge_audit(m,d['solution']);assert not a['violations'] and not e['violations']
 searches[str(radius)]=dict(status=d['status'],free=len(d['free_refs']),frozen=len(d['frozen_refs']),geometric_neighbors_added=len(d['geometric_neighbors_added']),wall_seconds=d.get('wall_seconds'),max_seconds=d['max_seconds'])
inputs=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,hsh in read(f).get('source_sha256',{}).items():assert sha(R/rel)==hsh,(f,rel);inputs.add(R/rel)
files=inputs|{f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/check_v11_u575_radio_flex_package.py'}|{B/n/'validation.json' for n in names}
v=dict(status='FULL248_33_PART_RADIO_GROUP_ENABLED_AND_INDEPENDENTLY_AUDITED',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),
 body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,full_parts=248,full_pin_nets=799,full_ERC=0,full_DRC=262,full_unconnected=499,
 entries=193,movable_members=246,fixed_product_parts=2,functional_pairs_checked=66,electrical_gaps_checked=7,hard_nonoverlap_pairs_checked=3,
 newly_eligible_flexible_group_size=33,new_flexible_limit=40,limit_experiments=[dict(limit=d['instrumentation']['flexible_max_members'],collisions=d['independent_collisions'],score=d['independent_collision_score'],iterations=d['iterations'],counters=d['instrumentation']) for d in records],
 comparison_scope='Identical input and seed, concurrent wall-time budgets; differing iteration counts, no deterministic fixed-iteration causal claim.',
 best_hint_collisions=h['independent_collisions'],best_hint_score=h['independent_collision_score'],searches=searches,all248_parts_preserved=True,
 component_footprints_and_connections_unchanged=True,applied_to_KiCad=False,full_fit_proven=False,new_ARM_firmware=False,
 manufacturing_qualified=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'evidence files frozen;best',v['best_hint_collisions'],v['best_hint_score'],'goal incomplete.')
