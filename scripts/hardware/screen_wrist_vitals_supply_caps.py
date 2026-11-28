import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conditional planning screen; reference curves/assumed aging are not guarantees."""
from pathlib import Path
import json,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/supply-capacitors';S=O.parent/'capacitor-footprints'
parts=json.loads((O/'parts.json').read_text())['parts'];old=json.loads((S/'parts.json').read_text())['parts'];nominal={r:p['nominal_uF']for r,p in parts.items()};nominal.update({r:p['nominal_F']*1e6 for r,p in old.items()})
r=E.parse(O/'netlist.xml').getroot();nets={(n.get('ref'),n.get('pin')):net.get('name')for net in r.findall('./nets/net')for n in net.findall('node')};byrail={}
for ref,cap in nominal.items():
 assert nets[ref,'2']=='GND';byrail.setdefault(nets[ref,'1'],{})[ref]=cap
railcaps=byrail['PPG_1V8'];total=sum(railcaps.values());assert abs(total-14.6)<1e-8
factor=.9*.85*.9 # tolerance,temperature,assumed extraaging;notmanufacturer joint guarantee
prior=json.loads((R/'hardware/v10/research/camera-ldo-caps/sources.json').read_text());point=next(v for v in prior['graph_readings']if v['V']==2.0);print(point)
values=point.get('approximate_uF');assert values==[1.2,1.5]
report={'status':'CONDITIONAL_PLANNING_ONLY','all_18_health_caps_nominal_rail_grouping_uF':byrail,'PPG_1V8_total_nominal_uF':total,'LDO_datasheet_effective_output_max_uF':200,'nominal_total_below_max_does_not_prove_dynamic_or_startup_behavior':True,'prior_2u2_16V_output_curve_source':'hardware/v10/research/camera-ldo-caps/sources.json','prior_output_reference_at2V_uF':values,'assumed_factors':{'tolerance':.9,'temperature':.85,'extra_aging_project_assumption':.9},'conditional_output_after_factors_uF':[v*factor for v in values],'output_effective_min_requirement_uF':.47,'project_screen_target_uF':.5,'input_new_nominal_uF':4.7,'input_old_nominal_uF':2.2,'required_input_bias_retention_fraction_for_0_47uF_under_assumptions':.47/(4.7*factor),'required_input_bias_retention_fraction_for_0_50uF_under_assumptions':.5/(4.7*factor),'new_input_actual_bias_retention_unmeasured':True,'manufacturer_joint_guarantee_available':False,'effective_C_ESR_loop_stability_input_inrush_loadsteps_startup_and_runtime_qualified':False,'physical_test':False,'goal_complete':False};(O/'supply-cap-screen.json').write_text(json.dumps(report,indent=2)+'\n');print('NominalPPG1V8total',total,'uF; conditionaloutput',report['conditional_output_after_factors_uF'],'uF; inputactualretentionunqualified.')
