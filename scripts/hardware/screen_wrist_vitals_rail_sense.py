import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conditional divider/RC arithmetic; deliberately not an ADC qualification."""
from pathlib import Path
import json,math,itertools,hashlib,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/rail-sense';r=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in r.findall('./components/comp')}
for ref in ['R1571','R1572','R1573','R1574']:assert cs[ref].findtext('value').startswith('10k /')
for ref in ['C1571','C1572']:assert cs[ref].findtext('value').startswith('100n /')
# Conditional worst-direction arithmetic over-approximates independent parts.
# 1% initialR,100ppm/K and max65K from25C across[-40,85].
rr=[10000*.99*(1-.0065),10000*1.01*(1+.0065)]
ratios=[];rth=[];examples=[]
for upper,lower in itertools.product(rr,repeat=2):
 ratios.append(lower/(upper+lower));rth.append(upper*lower/(upper+lower))
 for rail in [1.8,1.83,3.8,3.95]:
  for leakage in [-1e-6,1e-6]:
   node=rail*lower/(upper+lower)+leakage*upper*lower/(upper+lower)
   examples.append({'upper_ohms':upper,'lower_ohms':lower,'rail_V':rail,'assumed_signed_leakage_A':leakage,'ADC_node_V':node,'estimated_rail_error_mV_with_nominal_gain2':(2*node-rail)*1000})
cap_upper=100e-9*1.1*1.15;tau=max(rth)*cap_upper
out={'status':'CONDITIONAL_DIVIDER_ARITHMETIC_ONLY_NOT_READY_THRESHOLDS',
 'nominal_divider_gain':2,'nominal_Thevenin_ohms':5000,'nominal_filter_tau_ms':.5,'nominal_filter_corner_Hz':1/(2*math.pi*.0005),
 'nominal_load_uA_at_1_8V':90,'nominal_load_uA_at_3_8V':190,'nominal_two_rail_dissipation_mW':.884,
 'resistor_assumptions':{'initial_tolerance_fraction':.01,'TCR_ppm_per_K':100,'reference_temperature_C':25,'screen_temperature_C':[-40,85],'conditional_individual_R_ohms':rr,'conditional_division_ratio_range':[min(ratios),max(ratios)]},
 'leakage_example_bound_uA':1,'leakage_bound_is_project_assumption_not_verified_ADC_limit':True,'resistor_and_assumed_leakage_examples':examples,
 'capacitor_upper_assumption_F':cap_upper,'capacitor_upper_assumes_bias_does_not_increase_C':True,'conditional_max_tau_ms':tau*1000,'conditional_10ms_step_residual_fraction':math.exp(-.01/tau),
 'settling_is_not_a_rail_measurement':True,'total_ADC_reference_noise_temperature_leakage_error_budget_mV':None,'ready_threshold_qualified':False,
 'direct_PPGlowvoltage_bulk_cap_uF_unchanged':24.8,'ADC_caps_are_behind_10k_upper_not_direct_LDO_bypass':True,
 'conditional_off_MCU_pin_zero_clamp_upper_current_uA':{'logic_1_83V':1.83/min(rr)*1e6,'LED_3_95V':3.95/min(rr)*1e6},
 'zero_clamp_current_is_not_off_state_approval':True,'fast_transients_overcurrent_and_LED_current_not_measured':True,
 'single_open_short_faults_not_safely_covered':True,'ADC_node_functional_range_and_unpowered_injection_not_qualified':True,
 'firmware_ADC_and_power_sequence_implemented':False,'physical_test':False,'full_fit_mass_runtime_proven':False,'goal_complete':False,
 'sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),O/'netlist.xml']}}
(O/'conditional-sense-screen.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:out[k]for k in ['status','nominal_load_uA_at_1_8V','nominal_load_uA_at_3_8V','conditional_max_tau_ms','ready_threshold_qualified']}))
