#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Reproducible component screening, not a transient or hardware certification."""
from pathlib import Path
import itertools, json

root=Path(__file__).resolve().parents[2]
folder=root/'hardware/v10/research'
d=json.loads((folder/'modem-protection-inputs.json').read_text())
a=d['calculation_assumptions']; device=d['active_cutoff_candidate']
rt,rb=a['Rtop_ohm'],a['Rbottom_ohm']
leak=device['OVLO_input_leakage_abs_max_A']

def corners(thresholds,tolerance):
    # KCL at the OVLO node: Vin=Vth*(1+Rt/Rb)+Ileak*Rt.
    # Consider both leakage signs and independent resistor error signs.
    values=[v*(1+t/b)+i*t for t,b,v,i in itertools.product(
        [rt*(1-tolerance),rt*(1+tolerance)],
        [rb*(1-tolerance),rb*(1+tolerance)],
        [thresholds[0],thresholds[2]],[-leak,leak])]
    return {'min_V':min(values),'max_V':max(values),'corners_evaluated':len(values)}

screens=[]
for tcr in a['unselected_resistor_TCR_sweep_ppm_per_C']:
    tolerance=a['initial_resistor_tolerance_fraction']+tcr*1e-6*a['assumed_max_temperature_offset_C']
    rising=corners(device['OVLO_rising_min_typ_max_V'],tolerance)
    falling=corners(device['OVLO_falling_min_typ_max_V'],tolerance)
    margin=d['module']['operating_V'][2]-rising['max_V']
    screens.append(dict(assumed_TCR_ppm_per_C=tcr,total_resistor_error_fraction=tolerance,
                        rising=rising,falling=falling,operating_ceiling_headroom_V=margin,
                        sustained_threshold_below_operating_ceiling=margin>0,
                        guaranteed_recovery_at3p8V=a['nominal_supply_V']<falling['min_V']))

headroom=screens[0]['operating_ceiling_headroom_V']
timing=[dict(assumed_Ceffective_uF=c,assumed_net_charging_current_A=i,
             time_to_operating_ceiling_us=c*headroom/i,
             note='Ideal I=C*dV/dt only; omits source waveform, ESL, ESR and switch dynamics')
        for c,i in itertools.product(a['example_effective_output_capacitances_uF'],a['example_fault_charging_currents_A'])]
parts=json.loads((root/'hardware/v10/electrical/design.json').read_text())
assert not any(device['part'] in p['value'] or d['TVS_candidate']['part'] in p['value'] for p in parts)
assert not d['decision']['PCB_modified']
assert 4.0<screens[0]['rising']['min_V']<screens[0]['rising']['max_V']<4.3
assert device['OVLO_response_guaranteed_max_us'] is None
assert not device['OVLO_fault_latched']
result=dict(scope='Analytical screening with explicitly assumed resistor and fault parameters',
            input_file='modem-protection-inputs.json',nominal_trip_V=1.2*(1+rt/rb),
            nominal_divider_current_at3p8V_uA=3.8/(rt+rb)*1e6,
            resistor_and_leakage_corners=screens,ideal_transient_sensitivity=timing,
            estimated_eFuse_drop_at2A_V=2*device['on_resistance_max_ohm'],
            estimated_eFuse_loss_at2A_W=4*device['on_resistance_max_ohm'],
            estimates_use_Ron_specified_at3A=True,
            Iq_reference_only_24h_rail_charge_mAh={'enabled_typ':428*24/1000,'shutdown_typ':4.4*24/1000},
            battery_runtime_prediction=False,
            source_based_findings=['TVS typical clamps exceed module5V absolute maximum; no guaranteed VCL maximum is provided',
                                  'Initial resistor/leakage corners give static headroom, not guaranteed transient compliance',
                                  'Only typical OVLO response is specified; cannot prove a worst-case protection bound',
                                  'OVLO automatically recovers; L variant is not a latch for this fault',
                                  'Some ideal current/capacitance scenarios exhaust headroom before even the typical response'],
            PCB_modified=False,hardware_qualified=False,protection_approved=False,complete_product=False)
(folder/'modem-protection-screening.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
