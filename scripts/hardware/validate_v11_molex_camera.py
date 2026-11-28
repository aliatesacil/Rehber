#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze actual candidate evidence; distinguish subset SAT from whole fit."""
from pathlib import Path
import hashlib,json
import pcbnew as k
from refine_v11_nrf9151_placement import CORE,project
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'molex-camera-candidate'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
prior={}
for name in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard','nrf9151-placement','nrf9151-placement-refinement']:
    m=read(B/name/'validation.json')['source_sha256']
    for rel,h in m.items():assert sha(R/rel)==h,rel
    prior[name]=len(m)
p=read(O/'problem.json');old=read(B/'nrf9151-placement/relocated-stop/problem.json')
current={e['ref']:e for e in p['entries']};previous={e['ref']:e for e in old['entries']}
assert set(current)==set(previous) and len(current)==185
for ref in current:
    if ref!='J701':assert current[ref]==previous[ref],ref
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps','hard_nonoverlap_pairs','native_centered_refs']:
    assert p[key]==old[key],key
assert len(p['functional_pairs'])==50 and len(p['functional_gaps'])==7
assert not any(name.startswith('J701:') for name in p['functional_points'])
physical={m['ref'] for e in p['entries'] for o in e['options'] for m in o['members']}|{'J2','LS401'}
b=k.LoadBoard(str(O/'rehber-molex-camera.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()}
assert physical==set(fps) and len(physical)==238
f=fps['J701'].Duplicate();b.Add(f);assert f.GetLayer()==k.F_Cu
options=current['J701']['options'];assert len(options)==4
native_rotation_checks=[]
for i,o in enumerate(options):
    assert o['side']=='F' and len(o['members'])==len(o['shadows'])==1
    m=o['members'][0];assert m['absolute_angle']==i*90
    f.SetOrientation(k.EDA_ANGLE(i*90,k.DEGREES_T));f.SetPosition(k.VECTOR2I(0,0))
    boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==k.F_CrtYd]
    left=min(z.GetLeft() for z in boxes)//1000;top=min(z.GetTop() for z in boxes)//1000
    right=-(-max(z.GetRight() for z in boxes)//1000);bottom=-(-max(z.GetBottom() for z in boxes)//1000)
    l,t,r,d=m['rect'];assert [right-left,bottom-top]==[r-l-4,d-t-4]
    f.Move(k.VECTOR2I((l+2-left)*1000,(t+2-top)*1000))
    for a in f.Pads():
        z=a.GetBoundingBox();assert z.GetLeft()>=l*1000 and z.GetRight()<=r*1000
        assert z.GetTop()>=t*1000 and z.GetBottom()<=d*1000
    sl,st,sr,sd=o['shadows'][0]['rect']
    # The FPC entry is +Y at0degrees; KiCad positive rotation maps it toward+X.
    assert ([sl,st,sr,sd]==[[l,d,r,d+2500],[r,t,r+2500,d],
                           [l,t-2500,r,t],[l-2500,t,l,d]][i])
    assert min(l,sl)==min(t,st)==0 and max(r,sr)==o['w'] and max(d,sd)==o['h']
    assert o['shadows'][0]['side']=='F'
    native_rotation_checks.append(dict(degrees=i*90,courtyard_mm=[(right-left)/1000,(bottom-top)/1000],
        actual_pad_items_contained=len(list(f.Pads())),entry_strip_um=2500))
for name in ['camera-interface.json','problem.json','reports/search-core.json','reports/search-all.json','reports/native-core-check.json']:
    for rel,h in read(O/name)['source_sha256'].items():assert sha(R/rel)==h,rel
core=read(O/'reports/search-core.json');whole=read(O/'reports/search-all.json')
assert set(core['free_refs'])==CORE and core['status'] in ['OPTIMAL','FEASIBLE']
assert audit(project(p,CORE),core['solution'])==core['audit'] and not core['audit']['violations']
assert set(whole['free_refs'])==set(current) and not whole['frozen_refs']
assert whole['entries']==185 and whole['status']=='UNKNOWN' and 'solution' not in whole
check=read(O/'reports/check.json');assert check['ERC_violations']==0
assert check['components']==238 and check['unique_connected_pin_nets']==771 and check['numbered_connected_copper_pad_nets']==785
assert not [v for s in read(O/'reports/erc.json')['sheets'] for v in s['violations']]
drc=read(O/'reports/drc.json');assert len(drc['violations'])==check['staged_DRC_violations']==185
assert len(drc['unconnected_items'])==check['unconnected_items']==499 and not b.GetTracks()
native=read(O/'reports/native-core-check.json')
assert native['footprints']==7 and native['numbered_copper_pad_net_checks']==158 and native['native_pad_items_checked']==301
assert len(native['native_functional_pairs'])==5 and native['tracks']==0
v=read(O/'reports/visual-review.json');assert v['reviewed']
for rel,h in v['source_sha256'].items():assert sha(R/rel)==h,rel
sources=read(O/'sources/provenance.json')
for item in sources['local_sources']:
    assert sha(R/item['path'])==item['sha256']
assert not sources['commodity_camera_mating_verified'] and not p['full_fit_proven']
paths=[f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.kicad_prl','.pyc']]
paths += [R/'scripts'/_script_path(f) for f in ['build_v11_molex_camera.py','check_v11_molex_camera.py','prepare_v11_molex_placement.py',
    'solve_v11_molex_camera.py','build_v11_molex_core.py','preview_v11_molex_camera.py','validate_v11_molex_camera.py','check_v11_molex_package.py']]
result=dict(status='PASS',parts=238,placement_entries=185,unchanged_other_entries=184,
    native_connector_rotation_checks=native_rotation_checks,core_status=core['status'],full_search_status=whole['status'],
    circuit_check=check,native_subset_check=native,prior_manifest_entries_verified=prior,
    full_fit_proven=False,commodity_camera_mating_verified=False,production_ready=False,
    firmware_integrated=False,physical_test=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(set(paths))})
(O/'validation.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print('PASS:',sum(prior.values()),'prior manifest entries unchanged;184entries/rules preserved;4native socket rotations;7part witness only;full model UNKNOWN.')
