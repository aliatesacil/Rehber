import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent geometry union and native partition verification."""
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as E
from shapely.geometry import box
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-serial-architecture';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();p=O/'screen.json';d=json.loads(p.read_text())
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
model=json.loads((R/'hardware/v10/research/body-full354/all354-area-relaxation.json').read_text());inc=json.loads((R/'hardware/v10/research/slider-feedback-circuit/body-area-increment.json').read_text());upper=set(json.loads((R/'hardware/v10/research/body-full354/upper-resistor-netlist-cut.json').read_text())['candidate_refs']);camera=set(d['camera_refs'])
results=[]
for refs,expected in [(set(),d['baseline_required_area_mm2']),(camera,d['required_area_if_camera46_on_moving_board_bridge_cost_omitted_mm2']),(camera|upper,d['required_area_after_disjoint_union_camera_and_old100_relocated_mm2'])]:
 total=round(inc['added_courtyard_area_mm2']*1e6)
 for e in model['entries']:
  values=[]
  for opt in e['options']:
   bySide=[]
   for side in ['F','B']:
    rr=[m['rect']for m in opt['members']if m['ref']not in refs and m['side']==side]+[m['rect']for m in opt['shadows']if m['side']==side and not(m['ref']=='J701_FPC_ENTRY'and'J701'in refs)]
    bySide.append(round(unary_union([box(*r)for r in rr]).intersection(box(0,0,opt['w'],opt['h'])).area)if rr else 0)
   values.append(sum(bySide))
  total+=min(values)
 assert total==round(expected*1e6)
 results.append(total/1e6)
root=E.parse(R/'hardware/v10/research/slider-feedback-circuit/netlist.xml').getroot();cut={}
for n in root.findall('./nets/net'):
 nodes={(v.get('ref'),v.get('pin'))for v in n.findall('node')};moving={q for q in nodes if q[0]in camera};fixed=nodes-moving
 if moving and fixed:cut[n.get('name')]=(moving,fixed)
assert len(cut)==21
for n in d['passive_partition_requires_all_these_nets_without_active_bridge']:
 assert cut[n['net']]==({(q['ref'],q['pin'])for q in n['moving']},{(q['ref'],q['pin'])for q in n['fixed']})
assert len(camera&upper)==18 and len(upper-camera)==82
proposal=json.loads((O/'interface-proposal.json').read_text());assert proposal['UART_proposal']['ideal_payload_transfer_min_s']==524288*10/2000000
pins={v.get('pin'):v.get('pinfunction')for n in root.findall('./nets/net')for v in n.findall('node')if v.get('ref')=='U201'}
assert pins['A13']=='PB6'and pins['B12']=='PB7'
files=[Path(__file__),p,O/'interface-proposal.json']
r={'status':'PASS_INDEPENDENT_PARTITION_AND_AREA_COUNTERFACTUAL_ONLY','Shapely_required_area_cases_mm2':results,'native_partition_nets_checked':21,'overlapping_upper_refs_not_double_counted':18,'proposed_UART_ball_functions_match_current_native_GPIOs':True,'USART1_AF7_primary_source_review_not_current_configuration':True,'UART_ideal_payload_seconds':2.62144,'all_actual_new_bridge_fixed_and_moving_board_costs_omitted':True,'physical_implementation_or_fit_or_runtime_proven':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in files}}
(O/'independent-check.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
