#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze exact current variant evidence, retain every prior manifest hash."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'hardware/v10/research';OUT=BASE/'nrf9151-compact-io-escape'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=read(BASE/'nrf9151-compact-io/validation.json');names=old['prior_manifest_names']+['nrf9151-compact-io'];prior={}
for name in names:
 for rel,h in read(BASE/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(ROOT/rel)==h,rel
for rel in ['escape-check.json','group-check.json','integration-check.json','variant-check.json','rule-probes-check.json','reports/extend.json','reports/all.json']:
 for f,h in read(OUT/rel)['source_sha256'].items():assert sha(ROOT/f)==h,(rel,f)
checks=[read(OUT/n) for n in ['escape-check.json','group-check.json','integration-check.json','variant-check.json','rule-probes-check.json']]
e,g,i,v,pr=checks
assert e['DRC_violations']==g['DRC_violations']==i['native_subset_DRC']==v['back_DRC']==0
assert len(e['native_connectivity'])==len(v['back_escape_native_paths'])==21
assert all(c['native_pad_via_track_path'] and c['port_native_path'] for c in e['native_connectivity'])
assert len(pr['probes'])==5 and all(c['expected_rejection'] for c in pr['probes'])
assert i['full_parts']==238 and i['full_connected_pin_nets']==770 and i['full_ERC']==0
assert v['all_other_237_component_pin_maps_preserved'] and v['all_24_io_pads_semantically_checked']
model=read(OUT/'group-problem.json');assert len(model['entries'])==183 and sum(len(e['options'][0]['members']) for e in model['entries'])==236
whole=read(OUT/'reports/all.json');assert whole['entries']==183 and whole['status']=='UNKNOWN'
assert not i['firmware_compatible'] and not i['full_fit_proven'] and not i['IOX_microvias_added_to_full_board']
files=[f for f in OUT.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.kicad_prl','.lck']]
files += [Path(__file__)]+[ROOT/'scripts'/_script_path(n) for n in ['build_v11_compact_io_escape.py','build_v11_compact_io_group.py','solve_v11_compact_io_variant.py','integrate_v11_compact_io_group.py','check_v11_compact_io_variant.py','probe_v11_compact_io_escape_rules.py','preview_v11_compact_io_escape.py']]
files += [BASE/name/'validation.json' for name in names]
report=dict(status='CONDITIONAL_COMPACT_IO_PROGRESS_VALIDATED',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),
 body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,escape_pads=21,microvias=6,escape_DRC=0,escape_unconnected=2,
 back_layers=['In4.Cu','B.Cu'],negative_native_probes=5,retained_decouplers=2,group_envelope_um=g['first_orientation_envelope_um'],
 native_subset_parts=82,native_subset_DRC=0,native_subset_unconnected=212,full_parts=238,full_pin_nets=770,full_ERC=0,full_DRC=287,full_unconnected=499,
 full_DRC_added=30,full_DRC_removed=6,whole_search_entries=183,whole_search='UNKNOWN',
 older_working_candidate_and_firmware_preserved=True,firmware_compatible=False,full_fit_proven=False,complete_circuit_routed=False,
 fabricator_accepted=False,stackup_qualified=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
 source_sha256={str(f.relative_to(ROOT)):sha(f) for f in sorted(set(files))})
(OUT/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('Current conditional variant PASS;',len(prior),'previous unique hashes preserved;',len(report['source_sha256']),'new evidence files; goal incomplete.')
