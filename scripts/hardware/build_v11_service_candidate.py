#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full 242-part circuit with compact custom fixture pads, unchanged service nets."""
from pathlib import Path
import copy,hashlib,json,os,re,shutil
import pcbnew as p
from kicad_sexpr import parse,emit,children,child
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/pico1-candidate';OUT=ROOT/'hardware/v10/research/service-pad-candidate';OUT.mkdir(exist_ok=True)
for name in ['RehberService.pretty','reports','preview']:(OUT/name).mkdir(exist_ok=True)
libname='Fixture_2x3_P1p27_D0p9_REVIEW';lib='RehberService';value='6 service pads / custom fixture REVIEW'
fp=[f'(footprint "{libname}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr exclude_from_pos_files exclude_from_bom)',
 '(descr "Custom6pad service array;1.27pitch,0.9pad,no paste/no drill. Requires keyed fixture and opposite-side insulating support over full courtyard. Not Tag-Connect compatible; probe fixture not fitted to wearable.")',
 '(fp_rect (start -2.02 -1.385) (end 2.02 1.385) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_text reference "REF**" (at 0 -1.85) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))',
 '(fp_text value "CUSTOM SERVICE" (at 0 1.85) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))']
positions={'1':[-1.27,-.635],'2':[-1.27,.635],'3':[0,-.635],'4':[0,.635],'5':[1.27,-.635],'6':[1.27,.635]}
for pin,(x,y) in positions.items():fp.append(f'(pad "{pin}" smd {"rect" if pin=="1" else "circle"} (at {x} {y}) (size .9 .9) (layers "F.Cu" "F.Mask") (solder_mask_margin .025))')
fp.append(')');(OUT/'RehberService.pretty'/(libname+'.kicad_mod')).write_text('\n'.join(fp)+'\n')
rows=json.loads((SRC/'design.json').read_text());j=next(v for v in rows if v['ref']=='J201');j.update(value=value,footprint=lib+':'+libname,source='https://ingun.com/en/products/GKS-050-series/GKS-050-0012',note='Custom PCB contacts only; six original USB/sense/BOOT/reset nets retained. Not compatible with Tag-Connect.1.27mm pitch;no solder/no drilling;keyed external fixture and full opposite-face support required. Pin2 high-impedance target-voltage sense ONLY; no external power injection. USB12Mbps,finish,alignment andfixture load remain unqualified.')
(OUT/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
for f in SRC.glob('*.kicad_sch'):
 s=f.read_text()
 if f.name=='service_and_rf.kicad_sch':
  data=parse(s)
  for obj in children(data,'symbol'):
   props={v[1]:v for v in children(obj,'property')}
   if props.get('Reference',[None,None,None])[2]=='J201':props['Value'][2]=value;props['Footprint'][2]=j['footprint']
  s=emit(data)+'\n'
 (OUT/f.name).write_text(s)
shutil.copyfile(SRC/'rehber-pico1.kicad_pro',OUT/'rehber-pico1.kicad_pro')
for table in ['fp-lib-table','sym-lib-table']:
 s=(SRC/table).read_text()
 for uri in re.findall(r'\(uri "([^"]+)"\)',s):
  if '${KIPRJMOD}' in uri:
   absolute=Path(uri.replace('${KIPRJMOD}',str(SRC))).resolve();s=s.replace(uri,'${KIPRJMOD}/'+os.path.relpath(absolute,OUT))
 if table=='fp-lib-table':
  i=s.rfind(')');s=s[:i]+f' (lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/RehberService.pretty") (options "") (descr "Custom fixture contacts; not qualified"))'+s[i:]
 (OUT/table).write_text(s)
bp=SRC/'rehber-pico1.kicad_pcb';b=p.LoadBoard(str(bp));old=next(f for f in b.GetFootprints() if f.GetReference()=='J201');f=p.FootprintLoad(str(OUT/'RehberService.pretty'),libname);b.Add(f)
f.SetReference('J201');f.SetValue(value);f.SetFPID(p.LIB_ID(lib,libname));f.SetPath(old.GetPath());f.SetSheetfile(old.GetSheetfile());f.SetSheetname(old.GetSheetname());f.SetPosition(p.VECTOR2I(p.FromMM(205),p.FromMM(160)))
for q in f.Pads():q.SetNet(b.FindNet(j['pins'][q.GetNumber()]))
b.DeleteNative(old)
for item in list(b.GetDrawings()):
 if isinstance(item,p.PCB_TEXT):b.DeleteNative(item)
t=p.PCB_TEXT(b);t.SetText('242-PART PICO1 / CUSTOM SERVICE PAD CANDIDATE\nJ201 REQUIRES KEYED FIXTURE + OPPOSITE-FACE SUPPORT\nPLACEMENT INCOMPLETE; NOT FOR MANUFACTURE');t.SetPosition(p.VECTOR2I(p.FromMM(102),p.FromMM(94)));t.SetTextSize(p.VECTOR2I(p.FromMM(.7),p.FromMM(.7)));t.SetLayer(p.Dwgs_User);b.Add(t)
p.SaveBoard(str(OUT/'rehber-pico1.kicad_pcb'),b)
source=dict(date='2026-10-04',fixture_probe_candidate='INGUN GKS-050 291 050 A 1000 / GKS-050-0012',manufacturer_url=j['source'],read_method='Manufacturer indexed product technical data; not a visually qualified controlled drawing',manufacturer_values=dict(grid_mm=1.27,tip_diameter_mm=.5,barrel_diameter_mm=.78,working_stroke_mm=4.3,maximum_stroke_mm=6.35,force_per_probe_at_working_stroke_N=1,total_probe_length_mm=43.2,compatible_receptacle_family='KS-050'),project_assumptions=dict(pad_diameter_mm=.9,pad_mask_expansion_mm=.025,nominal_pitch_mm=1.27,total_radial_alignment_error_limit_mm=.15,pad_to_tip_radial_margin_mm=.05,courtyard_mm=[4.09,2.82],opposite_face_support_courtyard_required=True,insulating_backer=True,keyed_fixture_required=True,firmware_or_pinout_changed=False),nominal_six_probe_force_N=6,probe_installed_in_wearable=False,pins=j['pins'],pad_positions_mm=positions,qualified=False,physical_test=False,full_fit_proven=False)
(OUT/'source.json').write_text(json.dumps(source,indent=2)+'\n')
manifest=dict(scope='Full circuit service-pad substitution; not solved placement or qualified fixture',components=242,changed_native_refs=['J201'],unchanged_native_refs=241,electrical_pin_nets_changed=False,source_sha256={str(v.relative_to(ROOT)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [bp,SRC/'design.json',SRC/'service_and_rf.kicad_sch',Path(__file__)]},full_fit_proven=False,physical_test=False)
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('242-part schematic/PCB candidate generated; J201 six service nets retained; no fixture qualified')
