#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze verified vendor geometry evidence without changing wearable outputs."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-nrf-ground-reference';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
v=read(B/'stm32u575-conflict12/validation.json');names=v['prior_manifest_names']+['stm32u575-conflict12'];prior={}
for n in names:
 for rel,h in read(B/n/'validation.json')['source_sha256'].items():
  assert rel not in prior or prior[rel]==h,rel;prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
land=read(O/'full-copper-land-check.json');imp=read(O/'native-import-check.json');dl=read(O/'source-download.json');power=read(O/'power-ground-requirements.json');obs=read(O/'pre-release-observations.json')
assert sha(O/'nrf9151-dk-1_0_0.zip')==dl['sha256'] and (O/'nrf9151-dk-1_0_0.zip').stat().st_size==dl['archive_bytes']==18729618
with zipfile.ZipFile(O/'nrf9151-dk-1_0_0.zip') as z:
 assert z.testzip() is None
 for f in O.iterdir():
  if f.name.startswith('400797') or f.name in ['PCA10171_Schematic_And_PCB.pdf','Disclamer.pdf']:
   paths=[n for n in z.namelist() if Path(n).name==f.name];assert len(paths)==1 and z.read(paths[0])==f.read_bytes(),f
assert land['all113_mutually_contained'] and len(land['pads'])==113 and land['max_bbox_difference_nm']==370
assert land['pad1_false_positive_resolved'] and len(land['pad1_full_model_checks'])==4 and land['ground_shadow_retained']
assert not land['wearable_changed'] and not land['full_fit_proven'] and not land['RF_thermal_qualified']
assert imp['footprints']==334 and imp['vias']==2205 and imp['copper_layers']==4 and imp['native_module_113_pad_centers_sizes_nets_preserved_on_save_reload']
assert power['review_frequency_range_Hz']==[3750,50000] and power['VDD_impedance_target_ohm_max_exclusive']==.2 and not power['PDN_frequency_validation_pass']
assert obs['status']=='ALL_ATTEMPT_HANDLES_TERMINAL' and obs['initial_wrong_pad1_anchor_comparison_retracted']
files={f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.pyc','.kicad_prl']}
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
files|={Path(__file__),R/'scripts/release/package_v11_u575_nrf_reference.py',R/'scripts/release/check_v11_u575_nrf_reference_package.py'}|{B/n/'validation.json' for n in names}
d=dict(status='OFFICIAL_NRF9151_REFERENCE_AND113FULL_COPPER_GEOMETRY_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,parts=252,entries=197,selected_collisions=12,selected_score=60.812507,member_shadow_shapes=304,all_reservations_retained=True,ground_shadow_retained=True,full113_vendor_copper_comparison_pass=True,coordinate_tolerance_um=1,max_bbox_difference_nm=370,custom_pad1_anchor_false_positive_resolved=True,native_reference_board_parts=334,native_reference_vias=2205,native_reference_layers=4,reference_whole_import_fidelity_unverified=True,PDN_target_ohm_max_exclusive=.2,PDN_frequency_range_Hz=[3750,50000],PDN_qualified=False,hardware_changed=False,hardware_ERC=0,hardware_DRC=262,hardware_unconnected=499,flash_binary_bytes=98180,firmware_changed=False,hint_applied=False,full_fit_proven=False,physical_test=False,manufacturing_qualified=False,product_distributable=False,complete_STM32_application=False,measured_mass=None,measured_runtime=None,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes intact;',len(files),'frozen files;113vendor full copper shapes verified;wearable layout/ground reservation unchanged.')
