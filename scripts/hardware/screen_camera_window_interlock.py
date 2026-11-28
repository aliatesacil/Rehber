import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conservative static window/MR/area constraints, not operating acceptance."""
from pathlib import Path
from decimal import Decimal as D
import json,hashlib,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-window-interlock'
assert not(O/'review-manifest.json').exists(),'Frozen stage'
x=E.parse(O/'netlist.xml').getroot();nodes={(v.get('ref'),v.get('pin')):n.get('name')for n in x.findall('./nets/net')for v in n.findall('node')}
assert nodes['U1703','6']==nodes['J1701','6']=='BRIDGE_IO_REQUEST'
assert nodes['U1703','4']==nodes['U1702','6']==nodes['J1701','8']=='BRIDGE_IO_READY'
nominal=D('3.3');window=D('.05');accuracy=D('.007');hysteresis=D('.008')
uv=nominal*(1-window);ov=nominal*(1+window)
# Deliberately use .7% of the LARGER nominal threshold as an absolute envelope
# for BOTH edges, covering nominal-rail or individual-edge accuracy bases.
error=ov*accuracy;uv_lo=uv-error;uv_hi=uv+error;ov_lo=ov-error;ov_hi=ov+error
recover_lo=uv_hi*(1+hysteresis);recover_hi=ov_lo*(1-hysteresis)
assert uv_lo==D('3.110745')and ov_hi==D('3.489255')
assert recover_lo<D('3.25')<nominal<D('3.35')<recover_hi
local_drop=uv_lo-D(3);ov_margin=D('3.6')-ov_hi
assert local_drop==ov_margin==D('.110745')
# RMR100k is TYP ONLY, no minimum in Table7.5; do NOT declare a1k PD proven.
r_pd_max=D(1000)*D('1.01');supply_max=D('3.6');mr_low_max=D('.3');host_leak=D('.000001')
required_RMR=(supply_max-mr_low_max)/(mr_low_max/r_pd_max-host_leak)
mr_typ_node=supply_max*D(1000)/(D(100000)+D(1000))
request_high_max_current=supply_max/(D(1000)*D('.99'))
assert D(11000)<required_RMR<D(12000)and mr_typ_node<mr_low_max
n=json.loads((O/'native-check.json').read_text());area=D(str(n['new19_fixed_parts_courtyard_sum_mm2']));margin=D('35.09372')-area
assert area==D('32.6217')and margin==D('2.47202')
rows=[{'request':request,'sense':state,'eligible_to_release_after_delay':bool(request and state=='in_window')}for request in [False,True]for state in ['under','in_window','over']]
# Assert no hidden alias: only the supervisor open drain plus pullup and ports
# share OE; no contradictory100k OE pulldown, no centralEP alias.
assert {r for(r,p),net in nodes.items()if net=='BRIDGE_IO_READY'}=={'U1702','U1703','R1711','J1701'}
assert {p for(r,p)in nodes if r=='U1703'}==set('123456')
report={'status':'WINDOW_MR_INTERLOCK_STATIC_SCREEN_ONLY_NOT_RELEASE_ACCEPTED','exact_SKU':'TPS3703A5330DSER','source_document':'TI SBVS249B,pp4,6,7,16,28,29,37-39','nominal_UV_OV_V':[float(uv),float(ov)],'absolute_accuracy_envelope_V':float(error),'accuracy_envelope_basis':'0.7percent of larger3.465V edge,conservative envelope for both edges;not a new vendor limit','conservative_UV_range_V':[float(uv_lo),float(uv_hi)],'conservative_OV_range_V':[float(ov_lo),float(ov_hi)],'hysteresis_percent_min_typ_max':[.3,.55,.8],'conditional_recovery_window_V':[float(recover_lo),float(recover_hi)],'regulated_floor_ceiling_V_example_not_loaded_source_guarantee':[3.25,3.35],'local_static_drop_budget_V':float(local_drop),'local_static_OV_headroom_to3p6V_V':float(ov_margin),'power_and_return_Rmax_ohm_static_only':{str(i):float(local_drop/(D(i)/1000))for i in [100,200,380,500,620]},'CT_open_delay_min_typ_max_ms':[7,10,13],'detect_delay_us_typ_max':[15,30],'detect_delay_conditions':'5percent overdrive,RESETpullup10k,load10pF;actual100k+GPIO+OEload notqualified','source_5percent_UV_overdrive_at_low_edge_V':float(uv_lo*D('.95')),'source_5percent_OV_overdrive_at_high_edge_V':float(ov_hi*D('1.05')),'cannot_guarantee_bridge_stays3to3p6V_through_detection':True,'truth_table_eligible_not_instantaneous_output':rows,'MR_threshold_low_high_V':[.3,1.4],'MR_internal_pullup_typ_ohm':100000,'MR_internal_pullup_min_not_specified':True,'external_MR_PD_ohm':1000,'external_MR_PD_tolerance_percent':1,'additional_highZ_host_leak_budget_uA_project_not_verified':1,'required_internal_pullup_min_ohm_for_passive_default_under_explicit_budget':float(required_RMR),'typical_MR_default_voltage_at3p6V_not_guarantee':float(mr_typ_node),'maximum_GPIO_PD_current_at3p6V_1percent_R_A':float(request_high_max_current),'GPIO_binding_and_loaded_high_at_least1p4V_proven':False,'passive_default_MR_qualified':False,'host_must_drive_MR_LOW_before_power_request':True,'IO_READY_low_not_zero_voltage_or_pure_PG':True,'latched_output_mode_NOT_selected_CT_not_grounded':True,'independent_latched_power_cut_NOT_implemented':True,'supply_regulation_current_thermal_off_backfeed_remote_rail_or_force_qualified':False,'old24ref_fixed_courtyard_mm2':39.4939,'new21ref_fixed19courtyard_mm2':float(area),'fixed_area_saved_mm2':float(D('39.4939')-area),'prior_optimistic_area_margin_after_fixed_parts_mm2':float(margin),'positive_margin_omits_bridge_moving_board_interfaces_and_routes_not_full_fit':True,'hardware_enable_accepted':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),O/'native-check.json',O/'netlist.xml']}}
(O/'threshold-area-screen.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'UV_V':report['conservative_UV_range_V'],'OV_V':report['conservative_OV_range_V'],'fixed_area_saved_mm2':report['fixed_area_saved_mm2'],'remaining_optimistic_margin_mm2':float(margin),'passive_default_qualified':False,'release_accepted':False}))
