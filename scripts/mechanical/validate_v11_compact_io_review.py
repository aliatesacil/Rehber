#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze this review and verify all earlier recorded evidence stayed intact."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'hardware/v10/research'
OUT=BASE/'nrf9151-compact-io'
read=lambda f:json.loads(f.read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=read(BASE/'nrf9151-whole-placement/validation.json')
names=old['prior_manifest_names']+['nrf9151-whole-placement']
prior={}
for name in names:
 for rel,h in read(BASE/name/'validation.json')['source_sha256'].items():
  if rel in prior: assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items(): assert sha(ROOT/rel)==h,rel
v=read(OUT/'review.json');drc=read(OUT/'drc.json')
assert v['DRC_violations']==len(drc['violations'])==0
assert v['unconnected']==len(drc['unconnected_items'])==5
assert len(v['pin_map'])==24 and len({r['pad'] for r in v['pin_map']})==24
assert not v['active_board_changed'] and not v['firmware_compatible_as_is']
assert not v['escape_routing_proven'] and not v['full_fit_proven']
source=ROOT/'hardware/v10/research/nrf9151-whole-placement/full-ground-board/rehber-v11-ground.kicad_pcb'
assert sha(source)==v['source_board_sha256']
envelope=ROOT/'mechanical/v11/reports/requested-envelope-check.json'
e=read(envelope);assert e['latest_body_mm']==[47,41,9.85] and not e['full_electronics_fit_proven']
for name,item in e['checked'].items():
 assert sha(ROOT/'mechanical/v11/edge-controls'/(name+'.stl'))==item['sha256']
files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='validation.json' and p.suffix not in ['.kicad_prl','.lck']]
files += [Path(__file__),envelope,source,source.with_suffix('.kicad_pro')]
files += [ROOT/'scripts'/_script_path(n) for n in ['build_v11_compact_io_review.py','preview_v11_compact_io_review.py','check_v11_requested_envelope.py']]
files += [ROOT/'mechanical/v11/edge-controls'/n for n in ['base.stl','lid.stl','caps.stl','board.stl','rehber_controls.scad','interface.json']]
files += [BASE/n/'validation.json' for n in names]
report=dict(status='ISOLATED_REVIEW_PASS',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),
 latest_body_mm=[47,41,9.85],mass_limit_g_including_strap_buckle=60,exterior_mesh_bounds_pass=True,
 candidate_pads=24,candidate_DRC=0,candidate_unconnected=5,courtyard_bbox_saving_mm2=v['courtyard_bbox_area_saved_mm2'],
 active_board_changed=False,firmware_changed=False,escape_routing_proven=False,full_fit_proven=False,
 complete_circuit_routed=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
 source_sha256={str(f.relative_to(ROOT)):sha(f) for f in sorted(set(files))})
(OUT/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('Review PASS;',len(prior),'prior unique hashes preserved;',len(report['source_sha256']),'current evidence hashes.')
