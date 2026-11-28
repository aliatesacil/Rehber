#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Nine unchanged 1mm electrical test pads with a specified smaller probe fixture.
Fixture alignment/support assumptions remain unqualified; no device functions removed.
"""
from pathlib import Path
import hashlib,json,math,os,re,shutil
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/bootstrap-shift-candidate';O=R/'hardware/v10/research/precision-probe-candidate'
for name in ['whole-board-cp','reports','RehberServicePads.pretty']:(O/name).mkdir(parents=True,exist_ok=True)
refs=['TP'+str(i) for i in range(601,610)];name='TestPad_D1mm_ProbeAccess_D1p5mm';lib='RehberServicePads';fid=lib+':'+name
footprint=f'''(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu")
 (descr "1mm test pad; 1.5mm probe access circle; F05021S050L200 reference fixture; total alignment<=0.20mm; backing support required; unqualified")
 (attr exclude_from_pos_files exclude_from_bom)
 (fp_text reference "REF**" (at 0 -1.2) (layer "F.Fab") hide (effects (font (size .6 .6) (thickness .1))))
 (fp_text value "TestPad" (at 0 1.2) (layer "F.Fab") hide (effects (font (size .6 .6) (thickness .1))))
 (fp_circle (center 0 0) (end .75 0) (stroke (width .05) (type solid)) (fill none) (layer "F.CrtYd"))
 (fp_circle (center 0 0) (end .5 0) (stroke (width .05) (type solid)) (fill none) (layer "F.Fab"))
 (pad "1" smd circle (at 0 0) (size 1 1) (layers "F.Cu" "F.Mask") (solder_mask_margin .05))
)'''
(O/'RehberServicePads.pretty'/(name+'.kicad_mod')).write_text(footprint+'\n')
rows=json.loads((S/'design.json').read_text());assert {r['ref'] for r in rows if r['footprint']=='TestPoint:TestPoint_Pad_D1.0mm'}==set(refs)
for row in rows:
    if row['ref'] in refs:
        row['footprint']=fid;row['note']+=' 1mm copper retained;1.5mm probe-access courtyard;new precision fixture/backing required,not qualified.'
(O/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
replacements=0
for source in S.glob('*.kicad_sch'):
    text=source.read_text();replacements+=text.count('TestPoint:TestPoint_Pad_D1.0mm')
    (O/source.name).write_text(text.replace('TestPoint:TestPoint_Pad_D1.0mm',fid))
assert replacements==9
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')
for table in ['fp-lib-table','sym-lib-table']:
    text=(S/table).read_text()
    for uri in re.findall(r'\(uri "([^"]+)"\)',text):
        if '${KIPRJMOD}' in uri:
            resolved=Path(uri.replace('${KIPRJMOD}',str(S))).resolve()
            text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(resolved,O))
    if table=='fp-lib-table':
        index=text.rfind(')');text=text[:index]+f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/RehberServicePads.pretty") (options "") (descr "Conditional precision-fixture service pads"))'+text[index:]
    (O/table).write_text(text)
b=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
for ref in refs:
    old=fps[ref];f=p.FootprintLoad(str(O/'RehberServicePads.pretty'),name);b.Add(f)
    f.SetReference(ref);f.SetValue(old.GetValue());f.SetFPID(p.LIB_ID(lib,name));f.SetPath(old.GetPath());f.SetSheetfile(old.GetSheetfile());f.SetSheetname(old.GetSheetname());f.SetPosition(old.GetPosition())
    if old.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
    f.SetOrientationDegrees(old.GetOrientationDegrees())
    net=next(q.GetNetname() for q in old.Pads() if q.GetNumber()=='1')
    for pad in f.Pads():pad.SetNet(b.FindNet(net))
    b.DeleteNative(old)
for item in b.GetDrawings():
    if isinstance(item,p.PCB_TEXT):item.SetText('241-PART SERVICE-PAD CANDIDATE\nNINE 1mm PADS; SMALLER ACCESS REQUIRES NEW TEST FIXTURE\nFULL PLACEMENT / ROUTING / FIXTURE NOT QUALIFIED')
p.SaveBoard(str(O/'rehber-pico1.kicad_pcb'),b)
d=json.loads((S/'whole-board-cp/problem.json').read_text());saved=0
for e in d['entries']:
    if e['ref'] not in refs:continue
    for o in e['options']:
        assert o['w']==o['h']==2054 and len(o['members'])==1 and not o['shadows']
        o['w']=o['h']=1554;o['members'][0]['rect']=[0,0,1554,1554]
        o['members'][0]['kind']='1.5mm probe access courtyard incl0.05mm stroke and2umguard;new fixture required'
    saved+=2054**2-1554**2
source=dict(url='https://www.feinmetall.com/en/products/product-finder/1000630',part='F05021S050L200',manufacturer='FEINMETALL',read_date='2026-10-04',manufacturer_tip_diameter_mm=.5,manufacturer_barrel_diameter_mm=.78,manufacturer_pitch_mm=1.27,manufacturer_pointing_accuracy_pm_mm=.05,manufacturer_nominal_force_N=2,manufacturer_nominal_travel_mm=4.3,manufacturer_protrusion_mm=8.1,manufacturer_continuous_current_A=3,manufacturer_contact_resistance_typ_mOhm=20,
 project_pad_diameter_mm=1,project_mask_margin_mm=.05,project_probe_access_diameter_mm=1.5,
 project_fixture_alignment_radial_budget_mm=.075,project_PCB_target_position_radial_budget_mm=.05,
 manufacturer_accuracy_interpretation='Conservatively treat +/-0.05mm as independent X/Y bounds; radial contribution sqrt(2)*0.05mm',
 allocated_worst_case_radial_alignment_mm=math.sqrt(2)*.05+.075+.05,project_total_radial_alignment_limit_mm=.2,
 radial_pad_tip_capture_margin_at_limit_mm=.05,barrel_envelope_at_alignment_limit_mm=1.18,
 probe_fixture_outside_product=True,fixture_used_before_enclosure_and_battery_installation=True,
 worst_nominal_force_nine_probes_N=18,project_support_design_load_N=27,project_support_load_factor=1.5,
 note='Manufacturer specifies probe dimensions, not this PCB footprint. Alignment budgets, mask and courtyard are project assumptions requiring fabricated fixture qualification. USB high-speed, probe wear, force distribution and backing placement not qualified.',fixture_qualified=False)
(O/'source.json').write_text(json.dumps(source,indent=2)+'\n')
manifest=dict(changed_refs=refs,unchanged_native_refs=232,components=241,connected_pin_nets=779,pad_copper_and_nets_preserved=True,solder_mask_margin_changed_to_mm=.05,silkscreen_ring_removed=True,old_reserve_side_um=2054,new_reserve_side_um=1554,reserved_area_saving_mm2=saved/1e6,required_firmware_folder='release/firmware/pico1-wlp-audio6',full_fit_proven=False,fixture_qualified=False,source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [S/'rehber-pico1.kicad_pcb',S/'design.json',S/'whole-board-cp/problem.json',O/'source.json',Path(__file__)]})
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
d.update(scope='Full241part circuit;9testpads keep1mm copper but use new1.5mm access courtyard requiring precision fixture',native_candidate_folder=O.name,full_fit_proven=False,service_fixture_qualified=False,base_problem_sha256=hashlib.sha256((S/'whole-board-cp/problem.json').read_bytes()).hexdigest())
d['source_sha256'].update({str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [O/'rehber-pico1.kicad_pcb',O/'design.json',O/'manifest.json',Path(__file__)]})
(O/'whole-board-cp/problem.json').write_text(json.dumps(d,indent=2)+'\n')
hint=json.loads((S/'whole-board-cp/insertion-essential-hint.json').read_text())
for v in hint['placements']:
    if v['ref'] in refs:v['x']+=250;v['y']+=250
hint=dict(problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest(),placements=hint['placements'],unplaced=hint['unplaced'],scope='Transferred partial hint with pad centres preserved;requires independent collision check',full_fit_proven=False)
(O/'whole-board-cp/initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
print('241parts,9unchanged1mm contacts; conditional new fixture access; saved',saved/1e6,'mm2. Fullfit NOT proven.')
