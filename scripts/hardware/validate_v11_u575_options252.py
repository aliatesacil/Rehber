#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-options252';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(B/'stm32u575-packing252/validation.json');names=p['prior_manifest_names']+['stm32u575-packing252'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
c=read(O/'refinement-count-audit.json');v=read(O/'final-preview-check.json');assert c['full_parts']==252 and c['entries']==197
assert c['functional_pairs']==71 and c['electrical_gaps']==7 and c['hard_nonoverlap_pairs']==3 and c['all_reservations_retained']
assert c['native_options_varied_in_heuristics'] and c['native_options_fixed_in_refinement']
assert not c['applied'] and not c['full_fit_proven'] and c['selected_collisions']==v['overlaps_rendered']
files=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
files|={f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/release/package_v11_u575_options252.py',R/'scripts/firmware/check_v11_u575_options252_package.py'}|{B/name/'validation.json' for name in names}
d=dict(status='COMPLETE252_VARIABLE_NATIVE_OPTION_PROGRESS_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,parts=252,entries=197,movable_members=250,fixed_product_parts=2,native_options_varied_in_heuristics=True,native_options_fixed_in_refinement=True,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,refinement_status=c['refinement_status'],refinement_callbacks=c['refinement_callbacks'],selected_collisions=c['selected_collisions'],selected_score=c['selected_score'],parent_collisions=22,parent_score=82.498717,selected_source=c['selected_source'],all_reservations_retained=True,manufacturer_ground_review='manufacturer-ground-review.md',ground_shadow_project_conservative_not_manufacturer_mandate=True,ground_shadow_retained=True,hint_applied=False,physical_test=False,full_fit_proven=False,hardware_changed=False,hardware_ERC=0,hardware_DRC=262,hardware_unconnected=499,USB_route_upload=True,USB_private_test_VID_PID='1209:0001',product_distributable=False,complete_STM32_application=False,measured_mass=None,measured_runtime=None,manufacturing_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior unique hashes preserved;',len(files),'new frozen files;full252 progress,not fit.')
