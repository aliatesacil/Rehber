#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze native/full geometry evidence after all trials have completed."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-placement';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
previous=read(B/'stm32u575-3v3-candidate/validation.json');names=previous['prior_manifest_names']+['stm32u575-3v3-candidate'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
model=read(O/'model-native-check.json');core=read(O/'native-core-check.json');assoc=read(O/'association-check.json');full=read(O/'reports/full-all-free.json');pattern=read(O/'reports/full-native-power-pattern.json');rigid=read(O/'power-pattern-check.json')
assert (model['checked_options'],model['native_copper_pad_boxes_checked'],model['native_functional_anchor_checks'])==(140,968,212)
assert (core['parts'],core['DRC'],core['unconnected'],core['tracks_vias'])==(18,0,51,0)
assert core['native_pad_boxes_checked']==124 and len(core['native_power_reset_pairs'])==17
assert all(math.isclose(x,y,abs_tol=1e-9) for x,y in zip(core['nonoptimal_two_face_component_envelope_mm'],[8.514,8.071]))
assert (assoc['physical_parts'],len(assoc['changed_associations']),assoc['unchanged_geometry_values_pin_nets'],assoc['DRC'],assoc['unconnected'])==(248,17,248,262,499)
assert not any(s['violations'] for s in read(O/'full-linked-candidate/erc.json')['sheets'])
assert full['total_product_parts']==pattern['total_product_parts']==248
assert (full['entries'],full['physical_members'],full['subset'])==(193,246,False)
assert (pattern['entries'],pattern['physical_members'],pattern['subset'])==(176,246,False)
assert pattern['unrestricted_model_infeasibility_not_implied'] and rigid['internal_power_proximity_checks']==136
bad=read(O/'invalid-trials/reset-anchor-count-model.json');be={e['ref']:e for e in bad['entries']};assert len(be['C211']['options'])==4 and len(bad['functional_points']['C211:1']['options'])==8
for f in (O/'invalid-trials').glob('*free.json'):assert read(f)['accepted_as_placement_evidence'] is False
edge=read(O/'negative-probes/tight-edge-drc.json');assert len(edge['violations'])==3 and all(v['type']=='copper_edge_clearance' and '0.5000' in v['description'] for v in edge['violations'])
inputs=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);inputs.add(R/rel)
files=inputs|{p for p in O.rglob('*') if p.is_file() and p.name!='validation.json' and p.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/hardware/check_v11_u575_placement_package.py'}|{B/name/'validation.json' for name in names}
record=dict(status='FULL248_MODEL_NATIVE18_CELL_AND17_ASSOCIATION_FIXES_VALIDATED',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,
 full_parts=248,full_pin_nets=799,full_ERC=0,full_DRC=262,full_unconnected=499,full_schematic_associations_checked=248,missing_associations_fixed=17,
 complete_model_entries=193,movable_physical_members=246,native_options_checked=140,native_pad_boxes_checked=968,native_functional_anchors_checked=212,
 native_core_parts=18,native_core_DRC=0,native_core_unconnected=51,native_core_tracks_vias=0,native_core_pad_box_checks=124,native_core_pairs=17,
 core_search_window_mm=[10.5,10.5],core_component_envelope_mm=core['nonoptimal_two_face_component_envelope_mm'],minimum_envelope_proven=False,
 full_search_status=full['status'],full_search_seconds=full['max_seconds'],full_pattern_entries=176,full_pattern_status=pattern['status'],full_pattern_search_seconds=pattern['max_seconds'],
 invalid_anchor_trials_disqualified=True,tight_coupon_edge_negative_probe_violations=3,prior238_and248_candidates_and_firmware_preserved=True,
 whole_geometry_height_or_HDImicrovia_qualified=False,new_ARM_firmware=False,full_fit_proven=False,manufacturing_qualified=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(record,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'evidence files frozen; full',full['status'],'pattern',pattern['status'],'native18 DRC0/open51; goal incomplete.')
