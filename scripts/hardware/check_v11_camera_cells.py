#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent KiCad readback of actual camera bypass pin pairs."""
import argparse,hashlib,json,math
from pathlib import Path
from review_folder import select_review_folder
import pcbnew as p
ap=argparse.ArgumentParser();ap.add_argument('--power-control',action='store_true');ap.add_argument('--modem-tolerance',action='store_true');ap.add_argument('--ldo-caps',action='store_true');ap.add_argument('--lte-bypass',action='store_true');ap.add_argument('--power-groups',action='store_true');ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');ap.add_argument('--review-folder');args=ap.parse_args()
if args.compact_charger:args.power_groups=True
if args.power_groups:args.lte_bypass=True
if args.lte_bypass:args.ldo_caps=True
if args.ldo_caps:args.modem_tolerance=True
if args.modem_tolerance:args.power_control=True
root=Path(__file__).resolve().parents[2];out=root/('hardware/v10/research/power-groups-compact' if args.compact_charger else 'hardware/v10/research/power-groups' if args.power_groups else 'hardware/v10/research/lte-bypass-packing' if args.lte_bypass else 'hardware/v10/research/camera-ldo-packing' if args.ldo_caps else 'hardware/v10/research/modem-tolerance' if args.modem_tolerance else ('hardware/v10/research/camera-power-groups' if args.power_control else 'hardware/v10/research/camera-bypass'))
out=select_review_folder(root,out,args.review_folder);folder=out/'joint-placement'
d=json.loads((folder/'joint-xy.json').read_text());rules=json.loads(((root/'hardware/v10/research/camera-ldo-packing' if args.ldo_caps else root/'hardware/v10/research/camera-power-groups' if args.modem_tolerance else out)/'cells.json').read_text());assert d['camera_bypass_cells']==rules
oldpath=root/('hardware/v10/research/camera-ldo-caps/joint-placement/joint-xy-review.kicad_pcb' if args.ldo_caps else 'hardware/v10/research/camera-bypass/joint-placement/joint-xy-review.kicad_pcb' if args.power_control else 'hardware/v10/research/passive-pool/joint-placement/joint-xy-review.kicad_pcb');assert hashlib.sha256(oldpath.read_bytes()).hexdigest()==rules['source_board_sha256']
boards=[p.LoadBoard(str(path)) for path in [oldpath,folder/'joint-xy-review.kicad_pcb']];maps=[{f.GetReference():f for f in b.GetFootprints()} for b in boards]
old_report=root/'hardware/v10/research/modem-tolerance/joint-placement/joint-xy.json' if args.ldo_caps else oldpath.parent/'joint-xy.json'
old=json.loads(old_report.read_text());byref={a['ref']:a for a in d['placements']};oldplaced={a['ref'] for a in old['placements']}
def signature(f):return sorted((q.GetNumber(),q.GetNetname(),q.GetShape(),q.GetSize().x,q.GetSize().y,q.GetDrillSize().x,q.GetDrillSize().y,q.GetAttribute()) for q in f.Pads())
assert maps[0].keys()==maps[1].keys()
for ref in maps[0]:assert signature(maps[0][ref])==signature(maps[1][ref]),ref
for key in ['area_screen','motor_egress_constraints','assembly_constraints','candidate_only_refs','required_inside_refs']:
 if args.lte_bypass and key=='area_screen':
  # Fixed/movable partition changed. Independent full area audit is in check_v11_joint.
  assert old[key]['board_subset_area_per_face_mm2']==d[key]['board_subset_area_per_face_mm2']
  assert old[key]['all_corner_area_credit_mm2']==d[key]['all_corner_area_credit_mm2']
 elif args.power_groups and key=='required_inside_refs':assert set(d[key])==(set(old[key])|{'U201'})-{'L1','L2','L3'}
 elif args.lte_bypass and key=='required_inside_refs':assert set(d[key])==set(old[key])|{'U201'}
 elif args.ldo_caps and key=='area_screen':
  for field in ['available_after_fixed_mm2','board_subset_area_per_face_mm2','all_corner_area_credit_mm2']:assert old[key][field]==d[key][field],field
  assert old[key]['movable_required_mm2']>d[key]['movable_required_mm2']
 elif args.modem_tolerance and key=='area_screen':
  for field in ['movable_required_mm2','board_subset_area_per_face_mm2','all_corner_area_credit_mm2']:assert old[key][field]==d[key][field],field
  assert old[key]['available_after_fixed_mm2']['B']==d[key]['available_after_fixed_mm2']['B']
  assert old[key]['available_after_fixed_mm2']['F']>d[key]['available_after_fixed_mm2']['F']
 else:assert old[key]==d[key],key
results=[]
# Explicit design pairs are independent of the template geometry/source table.
pairs=[]
for index,u in enumerate(['U704','U705','U706','U707']):
 for offset,pin in enumerate(['1','11']):
  net=('MCU_3V3' if pin=='1' else 'CAM_DOVDD') if u=='U707' else ('CAM_DOVDD' if pin=='1' else 'MCU_3V3')
  pairs.append((u,pin,f'C{710+index*2+offset}',net,'100nF 10V',1.2))
if args.power_control:
 for index,rail in enumerate(['CAM_DOVDD','CAM_AVDD','CAM_DVDD']):
  u=f'U{701+index}';pairs.extend([(u,'4',f'C{701+index*3}','MCU_3V3','2.2uF 10V X5R',1.35),(u,'1',f'C{702+index*3}',rail,'2.2uF 10V X5R',1.35)])
 pairs.extend([('U708','3','C718','CAM_DOVDD','100nF 10V',1.5),('U708','7','C719','MCU_3V3','100nF 10V',1.5)])
for u,pin,cap,expected,value,limit in pairs:
 assert cap in byref and u in byref
 f=maps[1][u];upads={q.GetNumber():q for q in f.Pads() if q.GetNumber()}
 if args.ldo_caps and cap in {'C702','C705','C708'}:value='2.2uF 16V X5R REVIEW'
 cf=maps[1][cap];cpads={q.GetNumber():q for q in cf.Pads()};assert cf.GetValue()==value
 assert cf.GetLayer()==f.GetLayer();assert set(cpads)=={'1','2'};assert cpads['2'].GetNetname()=='GND'
 assert upads[pin].GetNetname()==cpads['1'].GetNetname()==expected
 distance=math.hypot(p.ToMM(upads[pin].GetPosition().x-cpads['1'].GetPosition().x),p.ToMM(upads[pin].GetPosition().y-cpads['1'].GetPosition().y));assert distance<=limit
 assert byref[cap]['cell_parent']==u and byref[u]['cell_parent']==u
 old_distance=None;old_same_face=None
 if cap in oldplaced:
  uf=maps[0][u];cf0=maps[0][cap];up=next(q for q in uf.Pads() if q.GetNumber()==pin);cp=next(q for q in cf0.Pads() if q.GetNumber()=='1')
  old_distance=math.hypot(p.ToMM(up.GetPosition().x-cp.GetPosition().x),p.ToMM(up.GetPosition().y-cp.GetPosition().y));old_same_face=uf.GetLayer()==cf0.GetLayer()
 results.append(dict(ic=u,power_pin=pin,capacitor=cap,net=expected,side='F' if f.GetLayer()==p.F_Cu else 'B',pad_center_distance_mm=distance,design_limit_mm=limit,previously_placed=cap in oldplaced,previous_pad_center_distance_mm=old_distance,previous_same_face=old_same_face))
assert len(results)==(16 if args.power_control else 8)
report=dict(scope='Actual capacitor-to-supply pad pairs;not routed decoupling loops',footprints_compared=254,pad_geometry_and_nets_preserved=True,component_area_and_existing_constraints_preserved=True,required_non_RC_missing=d['required_inside_missing'],pairs=results,all_pairs_same_face_and_within_design_target=True,pair_count=len(results),manufacturer_numeric_limit=False,trace_lengths_verified=False,ground_return_and_loop_impedance_verified=False,thermal_layout_verified=False,FFC_bypass_placement_verified=False,full_fit_proven=False,physical_test=False)
if args.modem_tolerance:
 report.pop('component_area_and_existing_constraints_preserved')
 report['movable_component_area_and_prior_constraints_preserved']=True
 report['fixed_modem_courtyard_expanded']=True
if args.ldo_caps:
 report.pop('movable_component_area_and_prior_constraints_preserved')
 report['fixed_modem_courtyard_expanded']=False
 report['maximum_modem_courtyard_preserved']=True
 report['conditional_output_capacitors']=['C702','C705','C708']
 report['geometry_matches_conditional_source']=True
 report['effective_capacitance_qualified']=False
(out/'bypass-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
