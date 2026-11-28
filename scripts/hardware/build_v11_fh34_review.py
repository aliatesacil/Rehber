#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Catalog-derived FH34SRJ lands, deliberately detached from J701 sensor nets."""
from pathlib import Path
import hashlib,json,csv,shutil
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/fh34-camera-interface'
for name in ['RehberCameraReview.pretty','reports','preview']:(O/name).mkdir(parents=True,exist_ok=True)
name='FH34SRJ_24_CATALOG_REVIEW';lib=O/'RehberCameraReview.pretty'
# Catalog page8 PCB mounting-pattern view: signal contact1 at right, tabs below.
# Signal copper top and paste top are aligned; the .65mm paste is not centred
# in the .8mm copper. Page9 exact24-contact row: B11.5/E13.1/F13.9/G12.5.
fp=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
'(descr "Hirose FH34 catalog content8/2023 footer8/2024 pp6/8/9 reference lands ONLY. Current customer drawing and camera mating not qualified. Copper signal1 at right in catalog mounting view. Unnumbered mechanical lands; no net assignment.")',
'(fp_rect (start -7.4 -1.0) (end 7.4 3.5) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
'(fp_text reference "REF**" (at 0 -1.7) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))',
'(fp_text value "CATALOG REVIEW ONLY" (at 0 4.2) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))',
'(fp_text user "1" (at 5.75 -.9) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))']
for i in range(1,25):
 x=5.75-(i-1)*.5
 fp.append(f'(pad "{i}" smd rect (at {x} 0) (size .3 .8) (layers "F.Cu" "F.Mask") (solder_mask_margin .025))')
 fp.append(f'(pad "" smd rect (at {x} -.075) (size .25 .65) (layers "F.Paste"))')
for x in [-6.75,6.75]:fp.append(f'(pad "" smd rect (at {x} 2.5) (size .4 .8) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))')
fp.append(')');(lib/(name+'.kicad_mod')).write_text('\n'.join(fp)+'\n')
b=p.BOARD();b.SetCopperLayerCount(2)
for ref,xy,bottom in [('J_REVIEW_F',(110,110),False),('J_REVIEW_B',(110,125),True)]:
 f=p.FootprintLoad(str(lib),name);b.Add(f);f.SetReference(ref);f.SetFPID(p.LIB_ID('RehberCameraReview',name));f.SetPosition(p.VECTOR2I(*(p.FromMM(v) for v in xy)))
 if bottom:f.Flip(f.GetPosition(),False)
t=p.PCB_TEXT(b);t.SetText('SOCKET CATALOG GEOMETRY ONLY / NO CAMERA NETS\nF AND B VIEWS OF SAME24-CONTACT SOCKET\nJ701 NOT REPLACED; MATING POLARITY AND FULL FLEX PATH UNRESOLVED');t.SetPosition(p.VECTOR2I(p.FromMM(110),p.FromMM(100)));t.SetLayer(p.Dwgs_User);t.SetTextSize(p.VECTOR2I(p.FromMM(.65),p.FromMM(.65)));b.Add(t)
p.SaveBoard(str(O/'fh34-gallery.kicad_pcb'),b)
proj=json.loads((R/'hardware/v10/research/battery-flex-2layer/battery-flex-study.kicad_pro').read_text());(O/'fh34-gallery.kicad_pro').write_text(json.dumps(proj,indent=2)+'\n')
(O/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "RehberCameraReview") (type "KiCad") (uri "${KIPRJMOD}/RehberCameraReview.pretty") (options "") (descr "Detached connector review")))\n')
source=dict(review_date='2026-10-04',part='FH34SRJ-24S-0.5SH(50)/(99)',catalog=dict(url='https://orwintech.com/static/pdf/FH34D-8S-0.5SH%2850%29.pdf',authored_by='Hirose Electric; hosted mirror',content_date='2023-08',copyright_footer='2024-08-01',sha256=hashlib.sha256((O/'sources/fh34-catalog.pdf').read_bytes()).hexdigest(),visually_reviewed_pages=[4,6,8,9],reference_values_not_current_customer_drawing=True),official_product_url='https://www.hirose.com/ja/product/p/CL0580-1255-6-99',official_product_observed_update='2026-09-09',manufacturer_reference_mm=dict(B=11.5,E=13.1,F=13.9,G=12.5,A=14,A_tolerance=.15,C=12.57,D=13.38,D_tolerance=.1,nominal_depth=3.8,nominal_height=1,signal_copper=[.3,.8],signal_paste=[.25,.65],tab_copper_and_paste=[.4,.8],pad_row_to_tab_center=2.5,signal_to_tab_total_Y_extent=3.3,stencil_thickness=.1,FPC_thickness=[.27,.33],FPC_width=[12.45,12.55],FPC_uncovered_length=[1.2,1.8],FPC_stiffener_length=[2.2,2.8],P_min=.5),project_assumptions=dict(mask_margin_mm=.025,courtyard_bounds_mm=[-7.4,-1,7.4,3.5],courtyard_includes_stroke=False,courtyard_includes_cable_or_tool_access=False,paste_signal_Y_offset_mm=-.075,mechanical_tabs_net=None),pin1_interpretation='Rightmost signal in catalog PCB mounting pattern; NOT proof of camera cable pin1 relation',current_customer_drawing_result='Exact(99)English2D document0000990903 URL returnedHTTP403; webcachemiss',IADIY_camera_PDF_result='Regionalca.iadiy.com PDF connection timed out after10seconds; web screenshot returned no inspectableimage',mating_qualified=False,full_fit_proven=False,active_J701_changed=False,manufacturing_ready=False)
(O/'source.json').write_text(json.dumps(source,indent=2)+'\n')
rows=json.loads((R/'hardware/v10/research/flex-lap-candidate/design.json').read_text());pins=next(v for v in rows if v['ref']=='J701')['pins']
with (O/'pin-order-hypotheses.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['camera_logical_pin','existing_signal','socket_pin_same_order','socket_pin_reversed_order','selected'])
 for i in range(1,25):w.writerow([i,pins[str(i)] or 'NC',i,25-i,'NO - cable orientation unverified'])
print('Detached24pin connector gallery generated; no J701 replacement or camera net assignment')
