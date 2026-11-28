import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native rail trace and conditional budget; unknown load/transient terms never set to zero."""
from pathlib import Path
from decimal import Decimal as D
import json,xml.etree.ElementTree as E,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-protected-power'
assert not(O/'review-manifest.json').exists(),'Frozen stage'
p=R/'hardware/v10/research/slider-feedback-circuit/netlist.xml';x=E.parse(p).getroot();comps={c.get('ref'):c for c in x.findall('./components/comp')}
nodes={(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'))for n in x.findall('./nets/net')for v in n.findall('node')}
assert comps['U4'].findtext('value')=='TPS62840DLCR'
assert {pin:v[0]for(ref,pin),v in nodes.items()if ref=='U4'}=={'1':'GND','3':'GND','6':'GND','8':'MCU_3V3','7':'MCU_SW','5':'MCU_VSET','2':'SYS','4':'SYS'}
assert nodes['L3','1'][0]=='MCU_SW'and nodes['L3','2'][0]=='MCU_3V3'
assert comps['R14'].findtext('value')=='267k 1%'and nodes['R14','1'][0]=='MCU_VSET'and nodes['R14','2'][0]=='GND'
loads=[]
for ref,c in sorted(comps.items()):
 pins=[pin for(r,pin),v in nodes.items()if r==ref and v[0]=='MCU_3V3']
 if not pins or not ref.startswith('U')or ref=='U4':continue
 loads.append({'ref':ref,'value':c.findtext('value'),'MCU_3V3_terminals':pins,'camera_partition_to_relocate': 'camera' in c.find('sheetpath').get('names').lower(),'worst_current_mA':None,'current_unknown_not_zero':True})
old=set(c.get('ref')for c in x.findall('./components/comp'));new=E.parse(O/'netlist.xml').getroot();assert not old&{c.get('ref')for c in new.findall('./components/comp')}
# Source capability recommendation != measured bridge current. This arithmetic
# shows remaining allocations only; nominal750mA is not validated board capacity.
source=D(750);bridge_recommend=D(500);row_min=D(380);row_max=D(620)
illustrations=[]
for background in map(D,[50,100,130,150,200,250]):
 total=background+row_max
 illustrations.append({'hypothetical_other_load_mA':int(background),'limiter_table_max_plus_other_mA':int(total),'relative_to_nominal750mA_mA':int(source-total),'feasible_arithmetic_only':total<=source,'physical_acceptance':False})
# Nominal R tolerance propagation is illustrative, not an invented guaranteed
# extension of the vendor table to every resistor/temperature/voltage condition.
def equation(kohm):return 1.18*kohm**(-1.072)
nominal=equation(2.21);resistor_range=[equation(2.21*1.01),equation(2.21*.99)]
assert .49<nominal<.51 and resistor_range[0]<nominal<resistor_range[1]
assert source-bridge_recommend==250 and source-row_max==130 and row_min<bridge_recommend
sources={'regulator':{'url':'https://www.ti.com/lit/ds/symlink/tps62840.pdf','document':'SLVSEC6D RevD','facts':'750mA device rating;Table8-2 RSET267k=3.3V(DLC/YBG);8.4.3 buck dropout VINmin=VOUT+IOUT*(RDSmax+RL)','not_board_capacity_or_complete_temperature_guarantee':True},'bridge':{'url':'https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf','document':'v1.2,p17','recommendation_source_mA':500,'operating_supply_V':[3,3.6],'not_measured_or_mandatory_constant_load':True,'RF_off_typical_table_not_max_capture_load':True},'limiter':{'url':'https://www.ti.com/lit/ds/symlink/tps22950.pdf','document':'SLVSFJ2B RevB pp6,14,15','row_resistor_kohm':2.21,'row_min_typ_max_mA':[380,500,620],'row_test':'VIN-VOUT=0.5V,-40..125C; external resistor tolerance not separately bound','Table9_1_current_limited_short_FLT':'Hi-Z','FLT_not_power_good':True,'tLIM_us_typ_not_max':5,'base_part_auto_retry_not_latchoff':True,'TPS22950L_has_no_RCB_not_substitute':True}}
report={'status':'SHARED_RAIL_AND_500mA_PROVISIONAL_LIMIT_NOT_QUALIFIED','native_source_U4':'TPS62840DLCR','source_input':'SYS','source_setpoint_nominal_V':3.3,'source_nominal_device_output_rating_mA':750,'source_is_buck_not_buck_boost':True,'source_nominal_rating_not_board_guarantee':True,'bridge_recommended_source_capability_mA':500,'not_a_measured_current':True,'native_connected_IC_load_groups':loads,'camera_LDO_and_interface_existing_loads_not_double_counted_as_new':True,'moved_camera_loads_still_need_power':True,'remaining_nominal_current_allocation_after500mA_mA':250,'remaining_after_limiter_nominal_test_row_max620mA_mA':130,'limiter_test_row_min380mA_below500mA_source_recommendation':True,'camera_LDO_load_inrush_PSRAM_U5_other_loads_worst_mA':None,'limiter_resistor_nominal_ohm':2210,'limiter_resistor_tolerance_percent':1,'typ_equation_at2210ohm_mA':1000*nominal,'illustrative_typ_equation_with_1percent_R_mA':[1000*v for v in resistor_range],'illustrative_typ_equation_not_guaranteed_limits':True,'conditional_budget_rows':illustrations,'dropout_design_gate':'VSYS_min - I_total*(R_HS_max + R_L3_max) - I_bridge*R_switch_max - wire_drop >=3.0V; each tolerance/transient/condition must be qualified; buck cannot boost low SYS','needed_terms_unknown_not_zero':['worst-case simultaneous noncamera MCU3V3 load','RF-off camera capture/PSRAM/JPEG/UART transient and startup profile','effective capacitance and ESR','L3DCR and inductor saturation at actual temperature','SYS minimum under servo/LTE/health and battery resistance','regulator/cable/switch dropout and dynamic response','actual RILIM tolerance/temperature limit bounds','fault transient before current limit and thermal cycling at wrist','actual ADC/PG/voltage monitor and independent cutoff binding'],'hardware_enable_accepted':False,'physical_test':False,'goal_complete':False,'primary_sources':sources,'source_sha256':{str(q.relative_to(R)):hashlib.sha256(q.read_bytes()).hexdigest()for q in [Path(__file__),p,O/'netlist.xml']}}
(O/'power-budget-screen.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'native_IC_groups':len(loads),'nominal500mA_remainder_mA':250,'limiter_row_max_remainder_mA':130,'shared_supply_qualified':False,'current_limit_setting_qualified':False}))
