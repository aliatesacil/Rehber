#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-packing252';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(B/'stm32u575-usb-cdc/validation.json');names=p['prior_manifest_names']+['stm32u575-usb-cdc'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
c=read(O/'checkpoint-audit.json');v=read(O/'preview-check.json')
assert c['full_parts']==252 and c['entries']==197 and c['all_origins_free'] and c['all71_pairs_retained'] and c['all7_gaps_retained'] and c['all3_hard_pairs_retained']
assert not c['hint_applied'] and not c['full_fit_proven'] and c['selected_collisions']==v['overlaps_rendered']
files=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
files|={f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/release/package_v11_u575_packing252.py',R/'scripts/firmware/check_v11_u575_packing252_package.py'}|{B/name/'validation.json' for name in names}
d=dict(status='COMPLETE252_RESTRICTED_LAYOUT_PROGRESS_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,parts=252,entries=197,all_origins_free=True,native_options_fixed_for_this_run=True,new32_native_options_checked_in_seed_search=True,old193fixed_seed_INFEASIBLE=True,dock_origin_release_seed_feasible=True,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,solver_status=c['solver_status'],callbacks=c['callbacks'],selected_collisions=c['selected_collisions'],selected_score=c['selected_score'],hint_applied=False,physical_test=False,full_fit_proven=False,hardware_changed=False,hardware_ERC=0,hardware_DRC=262,hardware_unconnected=499,USB_route_upload=True,USB_private_test_VID_PID='1209:0001',product_distributable=False,complete_STM32_application=False,measured_mass=None,measured_runtime=None,manufacturing_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior unique hashes preserved;',len(files),'new frozen files;full252 restricted-layout progress,not fit.')
