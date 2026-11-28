#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Numeric WLCSP/eSIM envelope and escape screen; never substitutes electrical pads."""
from pathlib import Path
from decimal import Decimal as D
import hashlib,json
root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/research/compact-esim';out.mkdir(parents=True,exist_ok=True)
project=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pro'
settings=json.loads(project.read_text());netclass=settings['net_settings']['classes'][0]
active=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
source='https://www.st.com/resource/en/data_brief/st4sim-300m.pdf'
# DB5207 Rev5, Tables8/9/13. Numeric text verified; image download unavailable.
function={'B4':'unused','D4':'ISO2_CLK','D3':'ISO2_RST','C4':'unused','E3':'unused',
          'A3':'I2C_SCL','B3':'I2C_SDA','E4':'unused','C1':'unused','D1':'ISO2_IO',
          'A2':'VCC','C3':'VCC','B1':'GND','F3':'GND'}
pins={f'{row}{col}':function.get(f'{row}{col}','GND') for row in 'ABCDEF' for col in range(1,5)}
net={'VCC':'LTE_SIM_VDD','GND':'GND','ISO2_CLK':'ESIM_CLK','ISO2_RST':'ESIM_RST','ISO2_IO':'ESIM_IO'}
# Geometry only: rotate freely, max body + our0.25mm margin +0.05mm courtyard stroke.
# Outward1um rounding about old U604 centre makes2.387 ->2.388.
size=[3.164,2.388];pitch=D('.400');pad=D('.225');track=D('.080')
gap=pitch-pad;clear=(gap-track)/2
current_needed=D(str(netclass['track_width']))+2*D(str(netclass['clearance']))
legacy=json.loads((root/'hardware/v10/research/compact-interfaces/joint-placement/joint-xy.json').read_text())
r=next(v for v in legacy['placements'] if v['ref']=='U604')['rect_mm']
old=(D(str(r[2]))-D(str(r[0])))*(D(str(r[3]))-D(str(r[1])))
new=D(str(size[0]))*D(str(size[1]))
report=dict(date='2026-10-03',family='ST4SIM-300M',package='WLCSP24',orderable_profiled_SKU=None,
 source=dict(url=source,revision='DB5207 Rev5 January2026',pages_1based=[17,18,19,23],read_method='web PDF text',visual_pin_orientation_verified=False,pdf_download_succeeded=False),
 product_url='https://www.st.com/en/secure-mcus/st4sim-300m.html',
 public_order_code_observed='ST4SI3M004600HFW',public_order_code_package='VFDFPN8/MFF2, NOT the WLCSP candidate',
 package_max_mm=[1.837,2.614,.330],pitch_mm=float(pitch),pad_diameter_mm=float(pad),mask_opening_mm=.275,
 recommended_trace_width_mm=float(track),pin_functions=pins,proposed_logical_nets={k:net.get(v) for k,v in pins.items()},
 unconnected_pin_scope='Five listed unused IO and two I2C pins withheld pending exact SKU configuration/unused-pin advice; never silently grounded. No physical pin coordinates or connected footprint generated.',
 candidate_envelope_mm=size,assembly_margin_per_edge_mm=.25,courtyard_stroke_mm=.05,
 envelope_scope='Max-body envelope + own margin, rounded outward. Does not include additional escape/via/fanout, supply/filter and service areas.',
 baseline_U604_courtyard_mm=r,baseline_U604_area_mm2=float(old),candidate_envelope_area_mm2=float(new),
 local_model_area_reduction_mm2=float(old-new),
 escape_screen=dict(adjacent_pad_edge_gap_mm=float(gap),max_clearance_for_recommended_trace_mm=float(clear),
                    project_default_track_width_mm=netclass['track_width'],project_default_clearance_mm=netclass['clearance'],
                    project_default_track_corridor_mm=float(current_needed),default_track_fits_between_pads=current_needed<=gap,
                    project_default_microvia_diameter_mm=netclass['microvia_diameter'],project_min_microvia_diameter_mm=settings['board']['design_settings']['rules']['min_microvia_diameter'],
                    default_microvia_fits_wholly_inside_pad=D(str(netclass['microvia_diameter']))<=pad,
                    scope='Two adjacent unlike-net pads and centred trace/contained via only; not a full escape route proof or impossibility claim'),
 active_board_sha256=hashlib.sha256(active.read_bytes()).hexdigest(),project_sha256=hashlib.sha256(project.read_bytes()).hexdigest(),
 electrical_substitution=False,connected_footprint_created=False,profile_or_operator_qualified=False,Turkey_IMEI_qualified=False,
 requirements=['Exact WLCSP SKU and SGP32 bootstrap/eIM/IPA provisioning; no assumption of consumer QR support.',
               'Confirm pin orientation from a rendered manufacturer drawing and unused/I2C pin handling before mapping a physical footprint.',
               'Qualify fine-line/filled-microvia fanout and assembly with chosen fabricator; default board rules do not pass the straight-between-pad screen.',
               'Resolve existing ST100nF+1uF versus modem SIM-load recommendation; existing680nF deviation remains unapproved.',
               'Confirm actual modem/SIM voltage modes, timing, current, RF and Turkey operator/IMEI requirements; no live registration was performed.'])
(out/'screen.json').write_text(json.dumps(report,indent=2)+'\n')
(out/'joint-placement').mkdir(exist_ok=True)
(out/'joint-placement/fp-lib-table').write_text('''(fp_lib_table (version 7)
(lib (name "RehberCompactRF") (type "KiCad") (uri "${KIPRJMOD}/../../compact-interfaces/RehberCompactRF.pretty") (options "") (descr "MHF4 review"))
(lib (name "RehberCompact") (type "KiCad") (uri "${KIPRJMOD}/../../compact-passives/RehberCompact.pretty") (options "") (descr "Resistor review")))
''')
print(f'eSIM numeric envelope: {old-new} mm2 local reduction; no electrical substitution; default escape corridor fails')
