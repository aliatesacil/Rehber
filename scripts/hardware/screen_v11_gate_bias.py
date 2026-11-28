#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Comparative two-node DC network screen, not a hardware qualification."""
from pathlib import Path
from itertools import product
import hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bias-consolidation'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
parts=json.loads((R/'hardware/v10/research/compact-passives/sources.json').read_text())
spec=next(p for p in parts['parts'] if p['mpn']=='ERJ1RHD3012C')
assert spec['ohm']==30100 and spec['tolerance_percent']==.5 and spec['TCR_ppm_K']==50
# Include -40..85C excursions from 25C in this resistor-only comparison.
# A deliberately wider +/-5% bound on series330R is a design assumption;
# it must be checked against its final MPN, not treated as a supplier fact.
lo=(1-.005)*(1-65*50e-6);hi=(1+.005)*(1+65*50e-6)
rn=(30100*lo,30100*hi);rs=(330*.95,330*1.05)
old=[]
for ru,rp,r in product((100000*lo,100000*hi),(47000*lo,47000*hi),rs):
    # Vcontroller=Zuu*Icontroller+Zug*Igate; Vgate=Zug*Icontroller+Zgg*Igate.
    old.append(dict(Zuu=ru*(rp+r)/(ru+rp+r),Zug=ru*rp/(ru+rp+r),Zgg=rp*(ru+r)/(ru+rp+r)))
oldmin={key:min(row[key] for row in old) for key in old[0]}
newmax=dict(Zuu=rn[1]+rs[1],Zug=rn[1],Zgg=rn[1])
assert all(newmax[k]<oldmin[k] for k in oldmin)
old_rth=47000*(100000+330)/(47000+100000+330)
nom_old_i=3.3/100000+3.3/(47000+330)
nom_new_i=3.3/(30100+330)
screen=dict(scope='Linear DC network comparison and conditional25C leakage example; not qualification',
    retained_gate_bias_ohm=30100,removed_upstream_ohm=100000,retained_series_ohm=330,
    resistor_only_temperature_range_C=[-40,85],series_tolerance_assumption_percent=5,
    old_min_transfer_impedance_ohm=oldmin,new_max_transfer_impedance_ohm=newmax,
    all_four_positive_injection_coefficients_lower=True,
    old_nominal_gate_Thevenin_ohm=old_rth,new_nominal_gate_Thevenin_ohm=30100,
    old_nominal_high_current_uA=nom_old_i*1e6,new_nominal_high_current_uA=nom_new_i*1e6,
    added_current_per_asserted_command_uA=(nom_new_i-nom_old_i)*1e6,
    all_four_asserted_extra_uA=4*(nom_new_i-nom_old_i)*1e6,
    conditional_gate_voltage_example_V=(10+1)*1e-6*rn[1],
    conditional_MCU_gate_voltage_example_V=(10+.05)*1e-6*rn[1],
    FET_VGSth_min25C_V=.4,FET_threshold_test_ID_uA=250,
    example_is_a_full_temperature_or_off_state_guarantee=False,
    worst_divider_factor=rn[0]/(rn[0]+rs[1]),
    TCA_VOH2p6_divided_example_V=2.6*rn[0]/(rn[0]+rs[1]),
    nominal_discharge_tau_ratio=30100/old_rth,
    gate_drain_transient_qualified=False,physical_test=False,
    limitations=['Gate-leakage10uA is specified at +/-8V, VDS0,25C, not a source-current bound across all off-state corners.',
      'VGSth at250uA does not prove an acceptable modem RESET/PWRKEY release voltage or a motor off-current.',
      'TCA port +/-1uA is specified with VCC1.65..5.5V and input at rails; unpowered/ramping ports need measurement or additional guarantee.',
      'S3PICO leakage50nA and voltage thresholds are stated at3.3V/25C; loaded VOH and all temperature corners need confirmation.',
      'No RC time guarantee inferred from typical capacitances. New ideal discharge resistance is lower.',
      'Firmware must avoid gpio_reset_pin pull-up on haptic outputs; supply ramps, bootloader, brownout, EMC and drain coupling still require bench tests.'],
    sources=[dict(url='https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf',revision='v1.2',pages=[11,18],facts='GPIO7/8 pins12/13;50nA input current;VIH0.75VDD;VOH high-impedance load'),
      dict(url='https://documentation.espressif.com/esp32-s3_datasheet_en.pdf',revision='v2.2',pages=[16,18],facts='GPIO7/8 have no reset weak pull-up; definitions of pin settings'),
      dict(url='https://www.ti.com/lit/ds/symlink/tca9539.pdf',revision='SCPS202C',pages=[6,18,22],facts='Port leakage +/-1uA at rails; inputs high-Z on reset; VOH2.6V atVCC3V/-8mA'),
      dict(url='https://assets.nexperia.com/documents/data-sheet/PMV20XNE.pdf',revision='2014-11-10',pages=[6],facts='VGSth min0.4V at250uA25C;IGSS +/-10uA at +/-8V25C;RDS30mohm max at2.5V25C'),
      spec,
      dict(url='https://raw.githubusercontent.com/espressif/esp-idf/07e9bf49/components/esp_driver_gpio/src/gpio.c',facts='gpio_reset_pin enables pull-up; gpio_config can configure explicit disabled pulls')],
    source_erratum=dict(previous='hardware/v10/research/neighborhood-repair/architecture-leads.json',
      correction='The earlier MCU source URL names classicESP32-PICO. ActualU201 isESP32-S3-PICO-1-N8R2. UseS3PICOv1.2p18. VIH0.75VDD and2.475Vnominal remain numerically unchanged; camera level shifters remain required under that screen.'),
    electrical_qualified=False,full_fit_proven=False,
    source_sha256={str(p.relative_to(R)):sha(p) for p in [Path(__file__),R/'hardware/v10/research/compact-passives/sources.json',O/'design.json',R/'firmware/esp32/RehberV10/Esp32Haptic.h']})
(O/'electrical-screen.json').write_text(json.dumps(screen,indent=2)+'\n')
print(json.dumps({k:screen[k] for k in ['old_nominal_gate_Thevenin_ohm','new_nominal_gate_Thevenin_ohm','added_current_per_asserted_command_uA','conditional_gate_voltage_example_V','TCA_VOH2p6_divided_example_V']},indent=2))
