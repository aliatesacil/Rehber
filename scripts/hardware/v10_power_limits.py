#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Design arithmetic, explicitly not measurements or electrical qualification."""
from pathlib import Path
import json

root=Path(__file__).resolve().parents[2]
vin,vout,current,efficiency=3.3,3.8,2.0,.85
other_load_W=1.5
cell_current=(vout*current+other_load_W)/(vin*efficiency)
# Additional calculations are sensitivity cases, not guaranteed switching
# limits. Input current limit does not bound short transients or OTG operation.
charger_max_input=2750/(3010*.99)
charger_inductor_dc=5.25*charger_max_input/3.3  # ideal-conversion upper estimate
charger_ripple=5.25/(4*1.35e6*(1e-6*.8*.8))
logic_ripple=3.3*(1-3.3/5.5)/((2.2e-6*.8*.7)*1.44e6)
duty=1-vin/vout
# TI application equation uses 2MHz; use a slower assumed 1.6MHz sensitivity
# case as well. The mode-dependent typical frequencies are not guaranteed minima.
inductor=[]
for f_MHz,tolerance_factor,bias_factor in [(2,1,1),(1.6,.8,.8)]:
    L=.47e-6*tolerance_factor*bias_factor
    peak=current/(efficiency*(1-duty)) + duty*vin/(2*f_MHz*1e6*L)
    inductor.append(dict(frequency_MHz_assumed=f_MHz,inductance_uH=round(L*1e6,4),
                         peak_A=round(peak,3),minimum_Isat_with_20_percent_margin_A=round(peak*1.2,3),
                         within_TI_recommended_390_to_560_nH=(390e-9<=L<=560e-9)))
thermal=[]
for eta in [.85,.90,.95]:
    loss=vout*current*(1/eta-1)
    thermal.append(dict(efficiency_assumed=eta,loss_W=round(loss,3),
        rough_Tj_at_35C_using_TI_80p5_C_per_W=round(35+80.5*loss,1)))
report={
 'status':'Design sensitivity arithmetic only; NOT an approved operating envelope',
 'inputs':dict(Vin_min_assumed=vin,Vout_target=vout,modem_peak_A=current,efficiency_assumed=efficiency,other_load_W=other_load_W),
 'cell_current_estimate_A':round(cell_current,3),
 'cell_catalog_15C_270mAh_A':4.05,
 'BQ25628_recommended_continuous_battery_path_A':6,
 'charger_input_limit':{'resistor_ohm':3010,'tolerance':.01,'KILIM_min':2250,'KILIM_typ':2500,'KILIM_max':2750,
    'minimum_A':round(2250/(3010*1.01),3),'nominal_A':round(2500/3010,3),'maximum_A':round(2750/(3010*.99),3),
    'condition':'EN_EXTILIM must remain enabled; register IINDPM can further reduce current'},
 'inductor_sensitivity':inductor,
 'inductor_candidate_XFL4012_471':{'Isat_10pct_A':3.2,'Isat_20pct_A':5.5,'Isat_30pct_A':6.7,
    'decision':'Provisional only: saturation rating alone is insufficient; worst assumed effective L is below the converter recommended range'},
 'charger_inductor_XGL3512_102':{'L_uH':1,'tolerance_fraction':.2,'DCR_max_ohm_25C':.0322,
    'Isat_at_10_20_30pct_drop_A':[1.9,3.2,4.5],'Irms_at_20_40C_rise_A':[4.9,6.6],
    'sensitivity_assumptions':{'input_max_V':5.25,'SYS_min_V':3.3,'frequency_MHz':1.35,'L_bias_factor':.8,'L_tolerance_factor':.8,'OTG_enabled':False},
    'estimated_average_A':round(charger_inductor_dc,3),'estimated_peak_A':round(charger_inductor_dc+charger_ripple/2,3),
    'peak_with_20pct_margin_A':round((charger_inductor_dc+charger_ripple/2)*1.2,3),
    'qualification':'25C sensitivity only. Does not bound charger transients, OTG, frequency or hot-core behavior; R5 remains DNP'},
 'logic_inductor_DFE201612E_2R2':{'L_uH':2.2,'tolerance_fraction':.2,'DCR_max_ohm':.116,'Isat_30pct_drop_A':2.4,'Irms_40C_rise_A':1.8,
    'TPS62840_ILIMF_max_A':1.4,'sensitivity_assumptions':{'input_V':5.5,'output_V':3.3,'output_A':.75,'frequency_MHz':1.44,'L_bias_factor':.7,'L_tolerance_factor':.8},
    'estimated_static_peak_A':round(.75+logic_ripple/2,3),
    'qualification':'Catalog saturation threshold exceeds specified switch-current limit, but propagation overshoot, temperature and assembled converter remain unmeasured'},
 'thermal_sensitivity':thermal,
 'thermal_conclusion':'No continuous 2A rating for the bracelet. Junction-to-ambient number is a reference-board metric, not the wrist enclosure. Measure duty, efficiency and cell/board/skin temperatures.',
 'ADC_divider':{'top_ohm':47000,'bottom_ohm':47000,'filter_F':1e-7,'nominal_time_constant_ms':2.35,
    'SYS_divider_current_uA_at_3p8V':round(3.8/94000*1e6,2),'driver_initial_settle_ms':20},
 'capacitor_requirements':{'TPS63811_input_effective_uF_min':5,'TPS63811_output_effective_uF_design_min':16,
    'nominal_PRE_output_uF':67.1,'DC_bias_curves_verified':False,'modem_output_nominal_bulk_uF':141},
 'full_power_performance_verified':False,
 'next_actions':['Qualify effective inductance and select alternate if necessary',
                 'Select exact capacitor ordering codes and inspect bias/temperature curves',
                 'Add temperature policy and measured thermal envelope before wearable use',
                 'Qualify cell/PCM/NTC profile and charger watchdog recovery before fitting R5']
}
(root/'hardware/v10/power/reports/power-limits.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
