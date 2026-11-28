#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Record a rejected blanket substitution, with an independently usable land study.

Manufacturer graph readings are visual estimates, not downloaded data, minimum
guarantees, or an electrical qualification. No active design is modified.
"""
from pathlib import Path
import csv
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/v10/research/compact-passives'
DESIGN = ROOT / 'hardware/v10/electrical/design.json'
PCB = ROOT / 'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
parts = json.loads(DESIGN.read_text())
by_ref = {a['ref']: a for a in parts}
url = 'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no='

# Transcribed from each rendered primary product page. The land diagram was
# separately viewed: PA is inner gap, PB each pad length, PC each pad width.
sources = {
    'observed_date': '2026-10-03',
    'retrieval': 'primary product pages via web and browser; graph visually read',
    'land_diagram_url': 'https://product.tdk.com/system/files/dam/img/product/capacitor/ceramic/mlcc/010101_mlcc-a_la0402.png',
    'land_definition': {'PA': 'inner copper gap', 'PB': 'each pad length', 'PC': 'each pad width'},
    'land_ranges_mm': {'PA': [.25, .35], 'PB': [.20, .30], 'PC': [.25, .35]},
    'parts': [
        dict(mpn='C0603X5R1A104K030BC', url=url+'C0603X5R1A104K030BC',
             nominal_nF=100, tolerance_percent=10, voltage_rating_V=10,
             dielectric='X5R', operating_C=[-55,85], size_max_mm=[.63,.33,.33],
             graph_readings=[dict(DC_V=2, approximate_nF_interval=[60,75]),
                             dict(DC_V=4, approximate_nF_interval=[35,45])]),
        dict(mpn='C0603X5R1E104K030BB', url=url+'C0603X5R1E104K030BB',
             nominal_nF=100, tolerance_percent=10, voltage_rating_V=25,
             dielectric='X5R', operating_C=[-55,85], size_max_mm=[.63,.33,.33],
             graph_readings=[dict(DC_V=5, approximate_nF_interval=[40,50]),
                             dict(DC_V=10, approximate_nF_interval=[15,25])]),
    ],
    'graph_limitations': [
        'Broad visually estimated intervals of the displayed typical/reference curve, not exported CSV.',
        'Intervals express reading uncertainty only; they are not a tolerance envelope for manufactured parts.',
        'Temperature, AC excitation, aging, lot spread and operating-frequency impedance are not qualified.',
        'A voltage rating does not guarantee nominal capacitance at that voltage.',
        'No scalar multiplication of nominal tolerance and X5R drift is presented as a guaranteed biased minimum.',
    ],
    'minimum_effective_capacitance_guaranteed_nF': None,
    'electrical_qualified': False,
    'Murata_status': 'GRM033R61A104KE15 remains unevaluated for DC bias. SimSurfing requires license acceptance; not accepted. Do not reuse either TDK curve for Murata.',
}
(OUT/'capacitor-sources.json').write_text(json.dumps(sources, indent=2)+'\n')

rows=[]
other=[]
for a in parts:
    if not a['ref'].startswith('C'):
        continue
    if a['value'].split()[0] != '100nF':
        other.append(dict(ref=a['ref'], value=a['value'], reason='Outside 100nF study; retain original package/value'))
        continue
    net=a['pins']['1']
    assert a['pins']['2']=='GND'
    if a['ref']=='C25':
        role='charger high-voltage bypass'
        reason='Original 50V X7R requirement is not met by either 10V/25V X5R candidate'
    elif net.startswith('ADC_'):
        role='ADC divider filter'
        reason='Bias-dependent pole and source impedance/noise rejection need validation; preserve current RC design'
    elif net.startswith('BUTTON_'):
        role='button input RC filter'
        reason='Capacitance depends on instantaneous button voltage; nominal RC/software-debounce assumptions need review'
    elif net=='LTE_SIM_VDD':
        role='eUICC local bypass'
        reason='Resolve modem/eUICC recommended bypass conflict and voltage modes before replacement'
    elif net=='MOTOR_3V0':
        role='motor cable bypass'
        reason='EMI spectrum and cable transient/voltage stress need qualification'
    else:
        role='supply bypass'
        reason='No guaranteed effective-C minimum or PDN impedance/placement validation for this application'
    rows.append(dict(ref=a['ref'], value=a['value'], net=net, pins=a['pins'],
                     original_footprint=a['footprint'], role=role,
                     decision='withhold_substitution', reason=reason,
                     minimum_effective_nF_required=None, selected_mpn=None,
                     electrical_qualified=False))

# Reconstruct ADC filters from the actual netlist, rather than the schematic note.
adc=[]
for c in (a for a in rows if a['role']=='ADC divider filter'):
    rs=[a for a in parts if a['ref'].startswith('R') and c['net'] in a['pins'].values()]
    assert len(rs)==2
    values=[]
    for r in rs:
        token=r['value'].split()[0]
        values.append(float(token[:-1])*1000 if token.endswith('k') else float(token))
    rth=1/sum(1/v for v in values)
    tau=rth*100e-9
    # Illustration at 2V cap bias from the 10V part's broad graph reading. It is
    # NOT a computed bias for every rail or a worst-case ADC performance bound.
    adc.append(dict(ref=c['ref'], net=c['net'], resistor_refs=[r['ref'] for r in rs],
                    thevenin_ohm=rth, nominal_tau_ms=tau*1000,
                    nominal_pole_Hz=1/(2*math.pi*tau),
                    illustrative_cap_bias_V=2,
                    illustrative_typical_C_interval_nF=[60,75],
                    illustrative_tau_ms=[rth*60e-6,rth*75e-6],
                    illustrative_pole_Hz=[1/(2*math.pi*rth*75e-9),1/(2*math.pi*rth*60e-9)],
                    actual_rail_or_temperature_bound=False))

report=dict(scope='Screening of ALL nominal 100nF capacitors; no blanket 0201 substitution approved',
            source_design_sha256=hashlib.sha256(DESIGN.read_bytes()).hexdigest(),
            source_board_sha256=hashlib.sha256(PCB.read_bytes()).hexdigest(),
            candidates=sources['parts'], applications=rows, other_capacitors=other,
            ADC_illustrations=adc, capacitor_substitutions=0,
            credited_area_saving_mm2=0, active_board_changed=False,
            electrical_qualified=False, full_fit_proven=False,
            next_action='Qualify higher nominal-C candidates by application, or reduce connector/test-interface area. Do not shrink supply caps by nominal value alone.')
(OUT/'capacitor-screen.json').write_text(json.dumps(report,indent=2)+'\n')
with (OUT/'capacitor-applications.csv').open('w',newline='') as f:
    keys=['ref','value','net','original_footprint','role','decision','reason']
    w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(rows)

# Candidate-only geometry shared by both observed TDK pages. Copper extent is
# .80mm; .25mm assembly margin plus .05mm courtyard stroke yields 1.35 x .90mm.
fp='''(footprint "TDK_C0603_0201_REVIEW" (version 20241229) (generator "pcbnew") (layer "F.Cu")
 (descr "TDK C0603X5R1A104K030BC / 1E104K030BB page land: PA=.30 PB=.25 PC=.30. Geometry review ONLY; effective capacitance NOT qualified") (attr smd)
 (property "Reference" "REF**" (at 0 -.8) (layer "F.SilkS") (effects (font (size .5 .5) (thickness .08))))
 (property "Value" "100nF_NOT_APPROVED" (at 0 .8) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))
 (fp_rect (start -.3 -.15) (end .3 .15) (stroke (width .05) (type solid)) (fill none) (layer "F.Fab"))
 (fp_rect (start -.65 -.425) (end .65 .425) (stroke (width .05) (type solid)) (fill none) (layer "F.CrtYd"))
 (pad "1" smd rect (at -.275 0) (size .25 .30) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))
 (pad "2" smd rect (at .275 0) (size .25 .30) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))
)
'''
(OUT/'RehberCompact.pretty/TDK_C0603_0201_REVIEW.kicad_mod').write_text(fp)
print(json.dumps(dict(nominal_100nF_reviewed=len(rows), other_capacitors_preserved=len(other),
                      selected=0, credited_area_saving_mm2=0, ADC_filters_reconstructed=len(adc))))
