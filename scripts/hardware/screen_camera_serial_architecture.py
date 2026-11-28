import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native camera partition/net cut and conservative area-relaxation counterfactual."""
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-serial-architecture';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
xmlpath=R/'hardware/v10/research/slider-feedback-circuit/netlist.xml';nl=E.parse(xmlpath).getroot();comps={c.get('ref'):c for c in nl.findall('./components/comp')};assert len(comps)==358
camera={r for r,c in comps.items()if c.find('sheetpath')is not None and'camera'in c.find('sheetpath').get('names','').lower()};assert len(camera)==46
boundary=[]
for net in nl.findall('./nets/net'):
 nodes=[{'ref':n.get('ref'),'pin':n.get('pin')}for n in net.findall('node')];moving=[n for n in nodes if n['ref']in camera];fixed=[n for n in nodes if n['ref']not in camera]
 if moving and fixed:boundary.append({'net':net.get('name'),'moving':moving,'fixed':fixed})
# Exact clipped union of axis-aligned rectangles, separate F/B accounting.
def union_area(rects,w,h):
 rr=[(max(0,a),max(0,b),min(w,c),min(h,d))for a,b,c,d in rects];rr=[r for r in rr if r[0]<r[2]and r[1]<r[3]];xs=sorted({r[i]for r in rr for i in [0,2]});total=0
 for a,b in zip(xs,xs[1:]):
  ys=sorted((r[1],r[3])for r in rr if r[0]<b and r[2]>a);length=0;end=None
  for lo,hi in ys:
   if end is None or lo>end:length+=hi-lo;end=hi
   elif hi>end:length+=hi-end;end=hi
  total+=(b-a)*length
 return total
modelpath=R/'hardware/v10/research/body-full354/all354-area-relaxation.json';model=json.loads(modelpath.read_text());cutpath=R/'hardware/v10/research/body-full354/upper-resistor-netlist-cut.json';upper=set(json.loads(cutpath.read_text())['candidate_refs'])
incpath=R/'hardware/v10/research/slider-feedback-circuit/body-area-increment.json';inc=json.loads(incpath.read_text());increment=round(inc['added_courtyard_area_mm2']*1e6)
def minimum(removed):
 total=increment
 for entry in model['entries']:
  values=[]
  for opt in entry['options']:
   members=[m for m in opt['members']if m['ref']not in removed]
   shadows=[m for m in opt['shadows']if not(m['ref']=='J701_FPC_ENTRY'and'J701'in removed)]
   values.append(sum(union_area([m['rect']for m in members+shadows if m['side']==side],opt['w'],opt['h'])for side in ['F','B']))
  total+=min(values)
 return total
base=minimum(set());baseline=R/'hardware/v10/research/body-full354/screen.json';old=json.loads(baseline.read_text());assert base==round(old['minimum_required_member_shadow_area_mm2']*1e6)+increment
capacity=round(sum(old['available_inherited_lower_board_mm2'].values())*1e6)+round(old['conditional_retained_nrf_shadow_credit_mm2']*1e6)
assert base-capacity==round(inc['new_deficit_mm2']*1e6)
moved_camera=minimum(camera);moved_both=minimum(camera|upper);overlap=sorted(camera&upper)
# No camera/flex fixed reservations are removed; no new bridge cost is included.
report={'status':'SERIAL_CAMERA_ON_MOVING_BOARD_ARCHITECTURE_SCREEN_NOT_IMPLEMENTED','current_native_refs':358,'camera_refs':sorted(camera),'camera_ref_count':len(camera),'camera_components':[{'ref':r,'value':comps[r].findtext('value')}for r in sorted(camera)],'passive_partition_boundary_net_count':len(boundary),'passive_partition_requires_all_these_nets_without_active_bridge':boundary,'camera_refs_overlapping_old100_upper_resistors':overlap,'old100_other_upper_refs_count':len(upper-camera),'baseline_required_area_mm2':base/1e6,'unchanged_capacity_and_shadow_credit_mm2':capacity/1e6,'required_area_if_camera46_on_moving_board_bridge_cost_omitted_mm2':moved_camera/1e6,'remaining_deficit_after_camera46_relocated_mm2':(moved_camera-capacity)/1e6,'required_area_after_disjoint_union_camera_and_old100_relocated_mm2':moved_both/1e6,'remaining_deficit_after_union_no_double_credit_mm2':(moved_both-capacity)/1e6,'all_new_bridge_parts_power_regulator_switches_moving_PCB_and_wire_return_costs_omitted':True,'old_camera_fixed_reservations_retained':True,'whole3D_fit_or_rearchitecture_electrical_suitability_proven':False,'proposed_active_serial_bridge_link':['switched power','GND','UART TX','UART RX'],'4wire_is_functional_proposal_not_current_pin_graph_or_qualified_physical_wire_count':True,'extra_ground_returns_or_protection_may_add_conductors':True,'existing_camera_DVP_pins_do_not_become_UART_passively':True,'candidate_compute_part_not_selected':'ESP32-S3-PICO-1-N8R2 (existing reviewed source in repo; requires fresh camera-only integration)','modem_GNSS_and_main_servo_safety_controller_stay_fixed':True,'firmware_KiCad_or_parent_mechanics_changed':False,'mass_or_runtime_saving_claimed':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),xmlpath,modelpath,cutpath,incpath,baseline]}}
(O/'screen.json').write_text(json.dumps(report,indent=2)+'\n');print('Camera46 refs; passive nets=',len(boundary),'upper overlap=',len(overlap),'camera residual=',report['remaining_deficit_after_camera46_relocated_mm2'],'union residual=',report['remaining_deficit_after_union_no_double_credit_mm2'])
