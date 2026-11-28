import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Static threshold/logic/courtyard screen; no transient, force or hardware acceptance."""
from pathlib import Path
from decimal import Decimal as D
import json,hashlib,itertools,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-voltage-interlock'
assert not(O/'review-manifest.json').exists(),'Frozen stage'
x=E.parse(O/'netlist.xml').getroot();nodes={(v.get('ref'),v.get('pin')):n.get('name')for n in x.findall('./nets/net')for v in n.findall('node')}
assert nodes['U1703','2']=='BRIDGE_3V3'and nodes['U1703','1']=='MCU_3V3'and nodes['U1703','6']=='BRIDGE_UV_OK'
assert nodes['U1704','1']==nodes['J1701','6']=='BRIDGE_IO_REQUEST'
assert nodes['U1704','2']==nodes['J1701','8']=='BRIDGE_UV_OK'
assert nodes['U1704','4']==nodes['U1702','6']=='BRIDGE_IO_EN'
# Fixed G33 threshold, FULL -40..125C max1.5%, not typical0.5%.
trip=D('3.07');accuracy=D('.015');hysteresis_max=D('.025')
low=trip*(1-accuracy);high=trip*(1+accuracy);release_high=high*(1+hysteresis_max)
assert low==D('3.02395')and high==D('3.11605')and release_high==D('3.19395125')
static_local_headroom=low-D(3)
# Dynamic delay is specified only TYP20us for1.05VIT ->.95VIT; no inventedmax.
remote_R_by_current={str(mA):float(static_local_headroom/(D(mA)/1000))for mA in [100,200,380,500,620]}
# Does not use buck no-load PWM accuracy as loadedboard guarantee.
assumed_regulated_floor=D('3.25');release_margin=assumed_regulated_floor-release_high
# PG pullup budget: max300nA supervisor leakage +5uA gate input;
# additional1uA host input is an EXPLICIT PROJECT allowance, not verifiedpin.
r_pullup_max=D(100000)*D('1.01');high_pin=D(3)-r_pullup_max*D('.0000063')
assert high_pin==D('2.3637')and high_pin>D(2)
truth=[{'request':a,'UV_OK':b,'OE':a and b}for a,b in itertools.product([False,True],repeat=2)]
assert all(not t['OE']for t in truth if not t['UV_OK'])
area=json.loads((O/'native-check.json').read_text());fixed=D(str(area['new22_fixed_parts_courtyard_sum_mm2']));margin=D('35.09372')-fixed
assert margin==D('-4.40018')
# Nominal window alternative from official TI product family; NOT an applied
# pin/footprint/threshold/latency-qualified circuit or selected replacement.
window={'candidate_not_selected':'TPS3703A5330DSER','primary_part_page':'https://www.ti.com/product/TPS3703/part-details/TPS3703A5330DSER','primary_datasheet':'https://www.ti.com/lit/ds/symlink/tps3703.pdf','nominal_monitored_V':3.3,'window_percent':5,'nominal_UV_V':3.135,'nominal_OV_V':3.465,'candidate_family_accuracy_percent_max':.7,'body_nominal_xy_mm':[1.5,1.5],'exact_delay_hysteresis_latch_pin_land_and_assembled_height_not_reviewed':True,'procurement_status_not_qualified':True,'native_applied':False,'functional_or_fit_or_dynamic_acceptance':False}
report={'status':'UV_ONLY_HARDWARE_UART_INTERLOCK_SCREENED_NOT_RELEASE_ACCEPTED','static_G33_trip_min_max_V':[float(low),float(high)],'fixed_hysteresis_typ_percent':1,'fixed_hysteresis_max_percent':2.5,'minimum_hysteresis_not_specified_not_assumed1percent':True,'static_release_max_V':float(release_high),'example_regulated_floor_V_project_assumption_not_loaded_U4_guarantee':float(assumed_regulated_floor),'conditional_static_release_margin_V':float(release_margin),'static_local_margin_to_bridge3Vmin_V':float(static_local_headroom),'max_total_power_return_wire_resistance_ohm_at_trip_min':remote_R_by_current,'wire_budget_ignores_transient_drop_and_monitor_latency':True,'PG_pin_voltage_min_under_explicit_static_leakage_budget_V':float(high_pin),'PG_leakage_extra_host_allowance_uA_unverified':1,'PG_total_capacitance_delay_board_verified':False,'truth_table_ideal_logic_valid_supply_domain_only':truth,'CT_open_reset_release_min_typ_max_ms':[12,20,28],'sense_to_reset_us_typ_only':20,'maximum_fault_detection_delay_not_guaranteed':True,'UV_monitor_does_not_detect_OV_or_remote_cable_disconnection_or_zero_volts':True,'latching_power_cut_not_implemented':True,'intermediate_brownout_gate_state_and_SENSE_backfeed_not_qualified':True,'source_voltage_and_current_profile_not_qualified':True,'prior_optimistic_fixed_board_margin_mm2':35.09372,'fixed22_project_courtyard_sum_mm2':float(fixed),'remaining_counterfactual_margin_mm2':float(margin),'prior_assumed_free_upper_bank_plus_camera_relocation_model_no_longer_closes_with_this_selected_interlock':True,'not_universal3D_impossibility':True,'new_bridge_moving_board_routing_interfaces_and_physical_costs_not_solved':True,'next_window_candidate':window,'hardware_enable_accepted':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),O/'native-check.json',O/'netlist.xml']}}
(O/'threshold-area-screen.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'trip_min_max_V':report['static_G33_trip_min_max_V'],'static_wire_drop_budget_mV':float(static_local_headroom*1000),'fixed_model_margin_mm2':float(margin),'UV_only_release_accepted':False}))
