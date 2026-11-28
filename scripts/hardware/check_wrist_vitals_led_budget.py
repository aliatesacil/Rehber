import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Screen candidate switched PRE rail; never infer total-load qualification."""
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/led-power-pin-draft'
def read(path):
 r=E.parse(path).getroot();values={c.get('ref'):c.findtext('value') for c in r.findall('./components/comp')};nodes={}
 for n in r.findall('./nets/net'):
  for p in n.findall('node'):nodes[p.get('ref'),p.get('pin')]=n.get('name')
 return values,nodes
values,nodes=read(O/'netlist.xml');base_values,base_nodes=read(R/'hardware/v10/research/servo-camera-circuit/full-candidate/netlist.xml')
def cap(value):
 import re
 m=re.match(r'([0-9.]+)([un])',value);assert m,value
 return float(m[1])*(1 if m[2]=='u' else .001)
pre={ref:cap(base_values[ref])for(ref,pin),net in base_nodes.items()if ref.startswith('C')and pin=='1'and net=='PRE_3V8'}
assert pre=={'C9':22,'C10':22,'C11':22,'C12':.1,'C13':1}
pre['C1522']=cap(values['C1522'])
out={ref:cap(values[ref])for(ref,pin),net in nodes.items()if ref.startswith('C')and pin=='1'and net=='PPG_VLED'}
assert out=={'C1504':10,'C1523':.1}
# Datasheet R_ON checkpoint is VIN3.6V,IOUT200mA,T<=85C; not arbitrary current/voltage guarantee.
point_in=3.6;point_i=.2;point_r=.120;point_out=point_in-point_i*point_r
assert point_out>=3.1 and point_in<=5.5
# Charge sharing only, intentionally assumes converter contributes no charge.
# It exposes why existing nominal bulk alone cannot certify inrush droop.
pre_min=sum(pre.values())*.8*.5;out_max=sum(out.values())*1.2
charge_sharing=3.8*pre_min/(pre_min+out_max)
assert charge_sharing<3.1
report=dict(status='CANDIDATE_ONLY_SHARED_RAIL_INRUSH_AND_CURRENT_UNQUALIFIED',sources=['https://www.ti.com/lit/ds/symlink/tps22916.pdf','https://www.ti.com/lit/ds/symlink/tps63810.pdf','https://www.analog.com/media/en/technical-documentation/data-sheets/MAX86140-MAX86141.pdf'],switch='TPS22916CYFPR',input='PRE_3V8/U2 before U3',main_converter_not_changed=True,additional_converter_or_inductor=False,GPIO_proposal='PE3/ballC15',GPIO_not_applied=True,enable_internal_pulldown_default_off=True,current_limit_present=False,matched_datasheet_static_checkpoint={'VIN_V':point_in,'current_A':point_i,'RON_max_ohm_at_Tmax85C':point_r,'calculated_VOUT_V':point_out,'calculated_switch_loss_W':point_i**2*point_r,'not_whole_design_qualification':True},input_caps_nominal_uF=pre,output_caps_nominal_uF=out,charge_sharing_stress_screen={'assumed_PRE_V':3.8,'assumed_cap_tolerance_fraction':.2,'assumed_input_bias_retention_fraction':.5,'PRE_effective_min_uF':pre_min,'output_cap_max_uF':out_max,'hypothetical_no_source_charge_result_V':charge_sharing,'below_AFE_VLED_minimum':True,'ignores_regulator_response_and_slow_ramp':True,'not_prediction_of_real_droop':True},switch_rise_time_and_QOD_typical_not_safe_fixed_delays=True,LED_VF_driver_compliance_and_algorithm_current_profile_unknown=True,simultaneous_LTE_LED_capacity_unqualified=True,shared_rail_owner_not_implemented=True,existing_modem_stop_can_remove_PRE=True,no_sensor_or_LED_enable_in_main_firmware=True,measured_current_thermal_transients_optics_runtime=False,goal_complete=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),O/'netlist.xml',R/'hardware/v10/research/servo-camera-circuit/full-candidate/netlist.xml',R/'firmware/esp32/RehberV10/ModemPower.h',R/'firmware/stm32u575/RehberU575PassiveHold/NrfBoardController.h']})
(O/'LED-power-screen.json').write_text(json.dumps(report,indent=2)+'\n')
print('Candidate screened:75 IC pins separately checked;PRE bank alone does not certify inrush;shared owner/current qualification required.')
