#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze full248 neighbor search, native VDD11 rename and primary CSV evidence."""
from pathlib import Path
import hashlib,json,math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-neighbor-release'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
previous=read(B/'stm32u575-unrestricted/validation.json');names=previous['prior_manifest_names']+['stm32u575-unrestricted'];prior={}
for name in names:
    for rel,h in read(B/name/'validation.json')['source_sha256'].items():
        if rel in prior:assert prior[rel]==h,rel
        prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
m=read(B/'stm32u575-placement/full248-problem.json')
assert len(m['entries'])==193 and sum(len(e['options'][0]['members']) for e in m['entries'])==246
inp=read(O/'input-check.json')
assert inp['entries']==193 and inp['total_parts']==248 and inp['hard_nonoverlap_pairs']==3
for seed,count,score,cache,heat in [(109,26,24.637675,198,1),(127,29,24.801512,232,8)]:
    d=read(O/f'anneal-{seed}-check.json');a=audit(m,d['placements']);e=edge_audit(m,d['placements'])
    assert len(a['violations'])==count and math.isclose(a['score'],score,abs_tol=1e-7)
    assert not e['violations'] and len(a['functional_pairs'])==66 and a['minimum_separations_checked']==7
    assert d['incremental_cache_audits']==cache and d['heat_scale']==heat and not d['applied'] and not d['full_fit_proven']
hint=read(O/'best-full-hint.json');selected=read(O/'anneal-109-check.json')
assert {k:v for k,v in hint.items() if k!='source_sha256'}=={k:v for k,v in selected.items() if k!='source_sha256'}
assert hint['status']=='INVALID_OVERLAP_HINT' and read(O/'preview-check.json')['overlaps_rendered']==26
d=read(O/'neighbor-500-check.json')
assert d['problem']==m and d['status']=='UNKNOWN' and d['max_seconds']==120
assert d['subset'] and d['neighbor_radius_um']==500 and len(d['geometric_neighbors_added'])==66
assert len(d['free_refs'])==109 and len(d['frozen_refs'])==84 and d['total_product_parts']==248
assert not d['applied'] and not d['full_fit_proven'] and d['unrestricted_model_infeasibility_not_implied']
native=read(O/'vdd11-native-check.json');build=read(O/'vdd11-build-check.json');cap=read(O/'capacitor-data-check.json')
assert build['new_net']=='MCU_VDD11' and not build['physical_circuit_changed'] and not build['placement_changed']
for k,v in {'physical_parts':248,'connected_pin_nets':799,'exported_pin_nets_including_NC':911,'NC_pin_nets_preserved':112,'native_numbered_copper_pad_net_checks':811,'schematic_sheets':26,'ERC':0,'DRC':262,'unconnected':499,'tracks_vias_preserved':60,'zones_preserved':4}.items():assert native[k]==v,k
assert len(native['changed_named_pin_nets'])==6 and native['all248_values_geometries_and_net_connections_unchanged']
assert native['all193_model_geometry_and_rules_unchanged'] and not native['new_ARM_firmware']
assert cap['nominal_VCORE_for160MHz']==1.2 and cap['core_ESR_reference_screen_pass']
assert not cap['conservative_capacitance_screen']['passes'] and not cap['MPN_substitution_applied']
assert not cap['core_ESR_at3MHz_reference_estimate']['guaranteed']
inputs=set()
for f in O.rglob('*.json'):
    if f.name=='validation.json':continue
    for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);inputs.add(R/rel)
files=inputs|{p for p in O.rglob('*') if p.is_file() and p.name!='validation.json' and p.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/release/check_v11_u575_neighbor_package.py'}|{B/name/'validation.json' for name in names}
record=dict(status='FULL248_NEIGHBOR_SEARCH_AND_NATIVE_DYNAMIC_CORE_NAME_AUDITED_INVALID_HINT_REJECTED',
    prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,
    full_parts=248,full_pin_nets=799,full_ERC=0,full_DRC=262,full_unconnected=499,entries=193,movable_members=246,fixed_product_parts=2,
    functional_pairs_checked=66,electrical_gaps_checked=7,hard_nonoverlap_pairs_checked=3,
    parent_hint_collisions=29,parent_hint_score=24.801512,best_hint_collisions=26,best_hint_score=24.637675,
    best_hint_selection='lowest independently audited collision score',geometric_neighbor_radius_um=500,neighbor_free_entries=109,neighbor_frozen_entries=84,neighbor_status='UNKNOWN',neighbor_seconds=d['wall_seconds'],
    all248_parts_preserved=True,component_footprints_and_connections_unchanged=True,only_core_net_name_revised=True,
    capacitor_data='three original primary manufacturer CSV files;reference curves, not guaranteed limits',capacitor_MPN_substitution_applied=False,
    applied_to_KiCad=False,full_fit_proven=False,new_ARM_firmware=False,clock_tree_implemented=False,
    manufacturing_qualified=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(record,indent=2)+'\n')
print(len(prior),'prior hashes preserved;',len(files),'evidence files frozen;26 overlaps remain;native rename only;goal incomplete.')
