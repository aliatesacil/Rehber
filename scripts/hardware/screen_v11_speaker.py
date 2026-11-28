#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Source-traced PUI speaker screen and independent readback. No audio approval."""
from pathlib import Path
import hashlib,json,math
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/compact-speaker'
board=out/'joint-placement/joint-xy-review.kicad_pcb'
d=json.loads((out/'joint-placement/joint-xy.json').read_text());baseline=json.loads((root/'hardware/v10/research/combined-compact/joint-placement/joint-xy.json').read_text())
b=p.LoadBoard(str(board));f=next(f for f in b.GetFootprints() if f.GetReference()=='LS401')
assert f.GetValue()=='AS01208MS-SC12-WP-R' and f.GetLayer()==p.F_Cu
padmap={q.GetNumber():q for q in f.Pads()};assert set(padmap)=={'1','2'}
for n,x,net in [('1',-5.275,'SPK_P'),('2',5.275,'SPK_N')]:
 q=padmap[n];assert q.GetNetname()==net and q.GetShape()==p.PAD_SHAPE_RECT
 assert abs(p.ToMM(q.GetPosition().x)-111.6-x)<1e-6 and abs(p.ToMM(q.GetPosition().y)-136)<1e-6
 assert abs(p.ToMM(q.GetSize().x)-1.5)<1e-6 and q.GetSize().x==q.GetSize().y
 assert not q.GetLayerSet().Contains(p.F_Paste) and not q.GetLayerSet().Contains(p.B_Paste)
row=next(x for x in d['placements'] if x['ref']=='LS401');assert row['rect_mm']==[5.1,31.0,18.1,39.0]
# Available-area comparison clips fixed speaker rectangles to the board model.
saved=d['area_screen']['available_after_fixed_mm2']['F']-baseline['area_screen']['available_after_fixed_mm2']['F']
assert abs(saved-31.95)<1e-7
assert abs(baseline['area_screen']['minimum_area_deficit_mm2']-d['area_screen']['minimum_area_deficit_mm2']-saved)<.00011
nominal_impedance=8;minimum_impedance=nominal_impedance*.85
levels=[]
for digital_peak in (.5,.4):
 # Full-scale reference is sine RMS; bounded non-sinusoidal PCM can have sqrt(2)
 # higher RMS for the same peak. DAC1% is an allowance, not a proven max spec.
 sine_v=10**((2.1+3.6+.2)/20)*1.01*digital_peak
 levels.append(dict(digital_peak_fraction=digital_peak,sine_rms_V=sine_v,sine_resistive_W=sine_v*sine_v/minimum_impedance,arbitrary_bounded_PCM_resistive_W=2*sine_v*sine_v/minimum_impedance))
source_hash='fc67015ed854dd2f9531b9404644244627944cec8dbb0edcf8b06b241bcfe431'
download=Path('/tmp/rehber-pui-as01208.pdf')
if download.exists():assert hashlib.sha256(download.read_bytes()).hexdigest()==source_hash
report=dict(part='AS01208MS-SC12-WP-R',status='conditional candidate; no active substitution',
 source=dict(url='https://api.puiaudio.com/file/3227349b-f609-45d7-8701-506dd10fd557.pdf',sha256=source_hash,PDF_creation_date='2022-10-17',visually_checked_pages=[2,3,4],visual_check_date='2026-10-03'),
 nominal_body_mm=[12,5.5,3],body_XY_max_mm=[12.1,5.6],unit_free_height_mm=[3.4,3.8],unit_working_height_mm=[3,3.2],
 provisional_height_allocation_mm=4.0,provisional_gasket_tab_extension_mm=2,provisional_courtyard_mm=[13,8],
 contact_land_size_mm=[1.5,1.5],contact_pitch_mm=10.55,body_relative_contact_datum_verified=False,polarity_verified=False,spring_preload_qualified=False,
 mass_nominal_g=.8,old_speaker_nominal_g=1.5,nominal_part_mass_difference_g=.7,measured_device_mass_g=None,
 impedance_ohm=8,impedance_tolerance_percent=15,rated_power_W=.3,max_power_W=.5,
 acoustic_test=dict(cavity_cm3=2,input_Vrms=1.55,distance_cm=10,SPL_2kHz_dB=87.5,tolerance_dB=3,frequency_range_Hz=[800,20000],response_limit_dB=-10),
 cavity_screen=dict(scope='gross upper bound for x2..23,y31..39,z3.2..8.85 left PCB arm, ignoring every wall/component',gross_left_arm_cm3=21*8*(8.85-3.2)/1000,required_to_repeat_catalog_test_cm3=2,local_arm_can_contain_test_volume=False,connected_acoustic_cavity_designed=False,other_cavity_performance_unknown=True),
 power_screen=dict(source='https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf',reference_dBV=2.1,max_gain_for_3dB_setting_dB=3.6,response_allowance_dB=.2,DAC_gain_allowance_fraction=.01,minimum_resistive_load_assumption_ohm=minimum_impedance,levels=levels,scope='resistive estimate; no impedance-vs-frequency,coil DC resistance,excursion,thermal or hardware guarantee',existing_firmware_peak_fraction=.5,proposed_candidate_peak_fraction=.4,firmware_changed=False),
 area_screen=dict(fixed_clipped_area_reduction_mm2=round(saved,6),remaining_model_deficit_mm2=d['area_screen']['minimum_area_deficit_mm2'],complete_acoustic_or_mounting_area_reserved=False),
 geometry_readback_pass=True,active_board_changed=False,physical_audio_test=False,full_fit_proven=False)
(out/'screen.json').write_text(json.dumps(report,indent=2)+'\n')
old=(root/'hardware/v10/research/combined-compact/joint-placement/fp-lib-table').read_text()
old=old.rsplit(')',1)[0]+' (lib (name "RehberSpeaker")(type "KiCad")(uri "${KIPRJMOD}/../RehberSpeaker.pretty")(options "")(descr "Conditional speaker candidate"))\n)\n'
(out/'joint-placement/fp-lib-table').write_text(old)
print(json.dumps(dict(area_reduction_mm2=saved,model_deficit_mm2=report['area_screen']['remaining_model_deficit_mm2'],power_estimates=levels,local_arm_volume_cm3=report['cavity_screen']['gross_left_arm_cm3']),indent=2))
