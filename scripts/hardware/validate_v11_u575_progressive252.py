#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-progressive252';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(B/'stm32u575-options252/validation.json');names=p['prior_manifest_names']+['stm32u575-options252'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
c=read(O/'checkpoint-audit.json');v=read(O/'preview-check.json')
assert c['full_parts']==252 and c['entries']==197 and c['member_shadow_shapes']==304 and c['corrected_all304_shapes_retained']
assert c['failed_models_excluded_from_selection'] and c['failed_model_omitted_route_shapes']==37
assert c['functional_pairs']==71 and c['electrical_gaps']==7 and c['hard_nonoverlap_pairs']==3 and c['all_reservations_retained']
assert not c['hint_applied'] and not c['full_fit_proven'] and c['selected_collisions']==v['overlaps_rendered']
files=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
files|={f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/release/package_v11_u575_progressive252.py',R/'scripts/firmware/check_v11_u575_progressive252_package.py'}|{B/name/'validation.json' for name in names}
d=dict(status='ALL304SHAPES_COMPLETE252_NATIVE_MODEL_PROGRESS_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,parts=252,entries=197,movable_members=250,member_shadow_shapes=304,failed_models_excluded_from_selection=True,model_encoding_defect_omitted37route_shapes_repaired=True,local_attempts=c['local_attempts'],group_attempts=c['group_attempts'],native_branches=c['native_branches'],selected_collisions=c['selected_collisions'],selected_score=c['selected_score'],parent_collisions=14,parent_score=62.677185,selected_source=c['selected_source'],functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,all_reservations_retained=True,hint_applied=False,full_fit_proven=False,physical_test=False,hardware_changed=False,hardware_ERC=0,hardware_DRC=262,hardware_unconnected=499,USB_route_upload=True,USB_private_test_VID_PID='1209:0001',product_distributable=False,complete_STM32_application=False,measured_mass=None,measured_runtime=None,manufacturing_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'previous unique hashes preserved;',len(files),'frozen files;complete native-model progress,not product fit.')
