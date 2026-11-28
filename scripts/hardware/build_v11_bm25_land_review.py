#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Unconnected catalog51 geometry only. No inferred53 equivalence or terminal map."""
from pathlib import Path
import json,hashlib
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bm25-battery-interface/land-review';L=O/'RehberBM25Geometry.pretty';L.mkdir(exist_ok=True)
def save(name,pads,body,reserve):
 lines=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(descr "UNCONNECTED GEOMETRY ONLY: Hirose catalog51 page3. No manufacturer terminal numbers,53 equivalence,stencil or mask-process qualification. NOT FOR MANUFACTURE.")']
 for layer,size in [('F.Fab',body),('F.CrtYd',reserve)]:
  x,y=[v/2 for v in size];lines.append(f'(fp_rect (start {-x} {-y}) (end {x} {y}) (stroke (width .02) (type default)) (fill none) (layer "{layer}"))')
 for x,y,w,h,role in pads:
  # Empty number and no paste layer deliberately prevent this geometry gallery
  # from masquerading as a connected manufacturer-qualified footprint.
  lines.append(f'(pad "" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Mask") (solder_mask_margin 0))')
 lines.append(')');(L/(name+'.kicad_mod')).write_text('\n'.join(lines)+'\n')
r=[];h=[]
for sx in [-1,1]:
 for sy in [-1,1]:
  r.extend([(sx*.2,sy*1.185,.23,.53,'signal'),(sx*.85,sy*1.185,.56,.53,'power-inner'),(sx*1.88,sy*1.185,1.16,.53,'power-outer'),(sx*2.315,sy*.395,.29,.58,'power-side')])
  h.extend([(sx*.2,sy*1.035,.23,.83,'signal'),(sx*.85,sy*1.035,.64,.83,'power-inner')])
 h.append((sx*1.735,0,.38,.5,'power-side'))
items=[('RCP','BM25_4S_2_V51_GEOMETRY_ONLY',r,[5,2.6],[5.7,3.4],100),('HDR','BM25_4P_2_V51_GEOMETRY_ONLY',h,[3.93,2.6],[4.63,3.4],110)]
b=p.BOARD();records=[]
for ref,name,pads,body,reserve,x in items:
 save(name,pads,body,reserve);f=p.FootprintLoad(str(L),name);b.Add(f);f.SetReference(ref);f.SetValue(name);f.SetFPID(p.LIB_ID('RehberBM25Geometry',name));f.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(100)))
 records.append(dict(ref=ref,name=name,copper_lands=[dict(center_mm=[a,c],size_mm=[w,z],catalog_role=role) for a,c,w,z,role in pads],nominal_body_mm=body,nominal_reserve_centerline_mm=reserve))
for y,text in [(94,'BM25 CATALOG51 LAND GEOMETRY / NOT FOR MANUFACTURE'),(105,'NO PIN NUMBERS OR NETS. NO53 EQUIVALENCE ASSUMED.'),(107,'MAIN PCB AND BATTERY FLEX NOT MODIFIED. NO PASTE LAYER.')]:
 t=p.PCB_TEXT(b);t.SetText(text);t.SetLayer(p.Dwgs_User);t.SetPosition(p.VECTOR2I(p.FromMM(95),p.FromMM(y)));t.SetTextSize(p.VECTOR2I(p.FromMM(.5),p.FromMM(.5)));b.Add(t)
p.SaveBoard(str(O/'bm25-land-review.kicad_pcb'),b)
(O/'bm25-land-review.kicad_pro').write_text('{"meta":{"filename":"bm25-land-review.kicad_pro","version":1}}\n')
(O/'fp-lib-table').write_text('(fp_lib_table (lib (name "RehberBM25Geometry") (type "KiCad") (uri "${KIPRJMOD}/RehberBM25Geometry.pretty") (options "") (descr "Unconnected catalog51 geometry")))\n')
source=O/'sources/hirose-bm25-catalog-2025.pdf'
manifest=dict(source_url='https://static.chipdip.ru/lib/253/DOC060253785.pdf',manufacturer='Hirose Electric',catalog_page=3,catalog_visual_checked=True,listed_parts=['BM25-4S/2-V(51)','BM25-4P/2-V(51)'],source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),items=records,mask_margin_mm=0,mask_margin_note='Visualization only, solder-mask manufacturing specification not established',stencil_generated=False,manufacturer_pin_numbers_assigned=False,nets_assigned=False,variant53_equivalence_verified=False,physical_test=False,full_fit_proven=False)
(O/'land-geometry.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Built unconnected16+10-land catalog51 KiCad gallery')
