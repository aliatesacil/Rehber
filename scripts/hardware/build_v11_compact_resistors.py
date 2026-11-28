#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Screen concrete ERJ1RH SKUs and build a manufacturer-dimensioned review footprint.
Does not change the active schematic/PCB. Use --page-dir to refresh source evidence.
"""
from pathlib import Path
import argparse,csv,hashlib,html,json,math,re
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/compact-passives';out.mkdir(exist_ok=True)
args=argparse.ArgumentParser();args.add_argument('--page-dir',type=Path);args=args.parse_args()
codes={'3.01k':'3011','5.23k':'5231','30.1k':'3012','100k':'1003','10k':'1002','267k':'2673','4.7k':'4701','47k':'4702','2k':'2001','20k':'2002'}
source_path=out/'sources.json'
if args.page_dir:
 records=[]
 for value,code in codes.items():
  mpn='ERJ1RHD'+code+'C';path=args.page_dir/(mpn+'.html');raw=path.read_bytes();s=' '.join(html.unescape(re.sub('<[^>]*>',' ',raw.decode())).split())
  expected=float(value[:-1])*1000
  assert mpn in s and 'Power Rating (W) 0.050' in s and 'Resistance Tolerance (%) 0.5' in s and '±50' in s
  observed=float(re.search(r'Resistance Values \(Ω\) ([0-9.]+)',s).group(1));assert expected==observed
  records.append(dict(mpn=mpn,ohm=observed,power_W=0.05,tolerance_percent=.5,TCR_ppm_K=50,body_mm=[.6,.3],typical_mass_mg=.15,url='https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/'+mpn,download_sha256=hashlib.sha256(raw).hexdigest()))
 source_path.write_text(json.dumps(dict(date='2026-10-03',parts=records,datasheets=[dict(url='https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf',date='2025-05-29',pages_reviewed=[1,2,3,4],sha256=hashlib.sha256(Path('/tmp/rehber-0201-resistors.pdf').read_bytes()).hexdigest()),dict(url='https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/DMM0000COL17.pdf',date='2025-12-24',pages_reviewed=[1],sha256=hashlib.sha256(Path('/tmp/rehber-0201-land.pdf').read_bytes()).hexdigest())]),indent=2)+'\n')
sources=json.loads(source_path.read_text());skus={a['mpn']:a for a in sources['parts']}
parts=json.loads((root/'hardware/v10/electrical/design.json').read_text());selected=[];excluded=[]
for a in parts:
 if not a['ref'].startswith('R'):continue
 value=a['value'].split()[0]
 if value not in codes:
  reason='zero-ohm/RF/service/current link requires separate current and RF review' if value.startswith('0R') else 'low resistance: pulse/discharge/edge-termination qualification retained'
  excluded.append(dict(ref=a['ref'],value=a['value'],reason=reason));continue
 mpn='ERJ1RHD'+codes[value]+'C';r=skus[mpn]['ohm']
 # Explicit screening assumptions, not measured node voltages or temperature.
 voltage=5.5;ambient=85.0;max_T_delta=105.0
 rmin=r*(1-.005)*(1-50e-6*max_T_delta)
 allowed=.05*(125-ambient)/(125-70);power=voltage**2/rmin
 working=min(15,math.sqrt(allowed*rmin))
 assert power<=allowed*.5 and voltage<=working
 selected.append(dict(ref=a['ref'],value=a['value'],mpn=mpn,original_footprint=a['footprint'],footprint='RehberCompact:Panasonic_ERJ1RH_0201',pins=a['pins'],nominal_ohm=r,voltage_screen_V=voltage,ambient_derating_screen_C=ambient,R_min_with_tolerance_and_TCR_ohm=round(rmin,6),worst_DC_power_mW=round(power*1000,6),derated_rating_mW=round(allowed*1000,6),working_voltage_limit_V=round(working,6),rated_power_used_fraction=round(power/allowed,6),DC_screen_passed=True,pulse_or_fault_qualification=False,assembly_qualified=False))
assert len(selected)==63 and len(excluded)==37
# a=0.35 gap, b=0.85 total copper span, c=0.30 pad width: all inside Panasonic ranges.
# 0.25mm assembly courtyard allowance; body max0.63x0.33x0.26.
fp='''(footprint "Panasonic_ERJ1RH_0201" (version 20241229) (generator "pcbnew") (layer "F.Cu")
 (descr "Panasonic DMM0000COL17 24-Dec-25 p1; a=.35 b=.85 c=.30; ERJ1RH 0201 review, assembly unqualified") (attr smd)
 (property "Reference" "REF**" (at 0 -.8) (layer "F.SilkS") (effects (font (size .5 .5) (thickness .08))))
 (property "Value" "ERJ1RHDxxxxC" (at 0 .8) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))
 (fp_rect (start -.3 -.15) (end .3 .15) (stroke (width .05) (type solid)) (fill none) (layer "F.Fab"))
 (fp_rect (start -.675 -.425) (end .675 .425) (stroke (width .05) (type solid)) (fill none) (layer "F.CrtYd"))
 (pad "1" smd rect (at -.3 0) (size .25 .30) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))
 (pad "2" smd rect (at .3 0) (size .25 .30) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))
)
'''
(out/'RehberCompact.pretty/Panasonic_ERJ1RH_0201.kicad_mod').write_text(fp)
manifest=dict(scope='63 concrete resistor SKU substitutions screened for stated DC bounds; not active production design',active_board_changed=False,source_board_sha256=hashlib.sha256((root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb').read_bytes()).hexdigest(),source_design_sha256=hashlib.sha256((root/'hardware/v10/electrical/design.json').read_bytes()).hexdigest(),manufacturer_land_mm=dict(inner_gap=.35,outer_span=.85,pad_width=.30,pad_length=.25,pad_center_x=[-.3,.3]),body_max_mm=[.63,.33,.26],courtyard_bbox_mm=[1.4,.9],selected=selected,excluded=excluded,capacitor_candidate=dict(base_part='GRM033R61A104KE15',nominal_nF=100,rated_voltage_V=10,status='research only: DC-bias/effective C and exact land not verified; no capacitor substituted',source='https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-s-mlcc-2506.ashx?cvid=20250805040438000000&la=ja-jp'),limits=['5.5V per-resistor DC bound is a screening assumption; complete fault/OVLO protection remains unresolved.','85C ambient electrical derating is not a wearable skin-temperature rating.','Not below1k: low-ohm pulse, RF and zero-ohm current links are preserved.','No availability/price or final assembly approval is inferred from manufacturer pages.','R/C network thresholds and transient behavior need system validation despite unchanged nominal resistance.'])
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
with (out/'resistor-options.csv').open('w') as f:
 fields=['ref','value','mpn','footprint','nominal_ohm','worst_DC_power_mW','derated_rating_mW','rated_power_used_fraction'];w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(selected)
print('63 concrete resistor options DC-screened;37 unchanged; capacitor substitution withheld')
