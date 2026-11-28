import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conditional component-value screening, not hardware qualification."""
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/power-pin-draft'
r=E.parse(O/'netlist.xml').getroot();components={c.get('ref'):c.findtext('value') for c in r.findall('./components/comp')}
nets={}
for n in r.findall('./nets/net'):
 for p in n.findall('node'):nets[p.get('ref'),p.get('pin')]=n.get('name')
def microfarads(ref):
 token=components[ref].split()[0]
 return float(token[:-1])*{'u':1,'n':.001}[token[-1]]
rail_caps={ref:microfarads(ref) for ref,pin in nets if pin=='1' and ref.startswith('C') and nets[ref,pin]=='PPG_1V8'}
assert set(rail_caps)=={'C1501','C1502','C1503','C1511','C1512','C1515','C1517','C1521'}
assert microfarads('C1520')==microfarads('C1521')==2.2
# Illustrative tolerance/DC-bias screen. Exact MLCC SKUs may not satisfy this bound.
tolerance=.20;minimum_bias_factor=.50
cin_low=microfarads('C1520')*(1-tolerance)*minimum_bias_factor
cout_local_low=microfarads('C1521')*(1-tolerance)*minimum_bias_factor
cout_total_low=sum(rail_caps.values())*(1-tolerance)*minimum_bias_factor
cout_total_high=sum(rail_caps.values())*(1+tolerance)
assert cin_low>=.47 and cout_local_low>=.47 and cout_total_high<=200
# RevH p6 DQN <1.85V: absolute +/-30mV, only stated input/load conditions.
voltage=[1.8-.030,1.8+.030]
load_intervals={'MAX86141_VDD':[1.7,2.0],'MAX32664_VDD':[1.71,3.63],'TCA9406_VCCA':[1.65,3.6],'TXS0102_VCCA':[1.65,3.6]}
for lo,hi in load_intervals.values():assert lo<=voltage[0] and voltage[1]<=hi
report=dict(status='PASS_CONDITIONAL_VALUE_SCREEN_NOT_PHYSICAL_QUALIFICATION',sources=['https://www.ti.com/lit/ds/symlink/tps7a20.pdf','https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf','https://www.analog.com/media/en/technical-documentation/data-sheets/MAX86140-MAX86141.pdf','https://www.ti.com/lit/ds/symlink/tca9406.pdf','https://www.ti.com/lit/gpn/TXS0102'],LDO='TPS7A2018PDQNR',pin_table_printed_page=4,LDO_output_accuracy_printed_page=6,output_accuracy_condition={'input_V':[2.3,6.0],'load_mA':[1,300],'temperature_C':[-40,125]},below_1mA_output_tolerance_not_proven_by_this_spec=True,output_V=voltage,load_operating_intervals_V=load_intervals,nominal_output_caps_uF=rail_caps,nominal_output_cap_sum_uF=sum(rail_caps.values()),capacitor_screen_assumptions={'tolerance_fraction':tolerance,'minimum_DC_bias_retention_fraction':minimum_bias_factor,'actual_SKUs_unselected':True},conditional_input_cap_min_uF=cin_low,conditional_local_output_cap_min_uF=cout_local_low,conditional_total_output_cap_range_uF=[cout_total_low,cout_total_high],exact_cap_ESR_bias_voltage_temperature_and_layout_unqualified=True,input_rail_capacity_transients_thermal_and_measurement_unqualified=True,LED_supply_unpowered=True,current_load_budget_not_established=True,battery_runtime_not_established=True,goal_complete=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),O/'netlist.xml']})
(O/'conditional-power-screen.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS conditional screen:1.77..1.83V;caps nominal',sum(rail_caps.values()),'uF;actual parts/load/rails not qualified.')
