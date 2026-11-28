#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent decimal bounds and analytic two-rectangle separation check."""
from pathlib import Path
from decimal import Decimal as D
import json,hashlib
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/raised-board'
r=json.loads((out/'screen.json').read_text());s=json.loads((out/'sources.json').read_text())
for path,expected in r['source_sha256'].items():assert hashlib.sha256((root/path).read_bytes()).hexdigest()==expected
cells={c['mpn']:c for c in s['cells']}
assert r['proposed_modem_reservation_mm']==[21.9,-.9,45.8,21.1]
assert {x['ref'] for x in r['existing_placement_assembly_conflicts']}=={'L3','R403','R404','R405'}
assert r['lte_maximum_body_mm']==[17.9,16.0,2.6]
assert r['lte_maximum_body_plus3mm_XY_mm']==[23.9,22.0]
assert all(abs(v-.15)<1e-10 for v in r['existing_courtyard_shortfall_full_extent_mm'])
for v in r['XY_screens']:
 c=cells[v['mpn']];dims=c['nominal_TWL_mm'][1:]
 extra=1 if v['cell_model']=='assumed_pack_XY_plus1mm' else 0
 assert v['cell_XY_mm']==[x+extra for x in dims]
 expected={'maximum_module_body':[17.9,16.0],'maximum_body_plus3mm':[23.9,22.0]}.get(v['modem_model'])
 if expected:assert v['modem_XY_mm']==expected

for v in r['Z_screens']:
 t=D(str(cells[v['mpn']]['nominal_TWL_mm'][0]));a=D(str(v['total_extra_pack_allowance_mm']));h=D(str(v['upper_component_allocation_mm']))
 # 9.85 total - floor1 - cover1 - PCB0.6 - three gaps0.2 each.
 available=D('9.85')-D('1')-D('1')-D('.6')-D('.6')-h
 margin=available-t-a
 assert D(str(v['maximum_pack_mm']))==available
 assert D(str(v['vertical_margin_mm']))==margin
 assert v['necessary_vertical_fit']==(margin>=0)
for v in r['XY_screens']:
 a,b=v['cell_XY_mm'],v['modem_XY_mm'];W,H=v['container_mm'];g=.2
 # For axis-aligned disjoint rectangles, X or Y projections must separate.
 possible=False
 for aw,ah in [a,a[::-1]]:
  for bw,bh in [b,b[::-1]]:
   possible|=((aw+bw+g<=W+1e-8 and max(ah,bh)<=H+1e-8) or (max(aw,bw)<=W+1e-8 and ah+bh+g<=H+1e-8))
 assert possible==v['necessary_pair_fit']
 for op in v['options']:
  dims=op['span_mm'];assert op['inside']==all(dims[k]<=v['container_mm'][k]+1e-8 for k in range(2))
for v in r['candidates']:
 c=cells[v['mpn']];A=D(str(c['capacity_mAh']))/1000*D(str(c['continuous_C']));Wh=D(str(c['capacity_mAh']))/1000*D(str(c['nominal_V']))
 assert abs(float(A)-v['catalog_current_A'])<1e-12 and abs(float(Wh)-v['nominal_energy_Wh'])<1e-12
 assert not v['approved']
assert hashlib.sha256((root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb').read_bytes()).hexdigest()=='fdd5f4afc81329ca4d9bbb750a959f8e02075012c02f7e700ddc1b595535e3fe'
report=dict(decimal_vertical_cases_checked=len(r['Z_screens']),analytic_XY_cases_checked=len(r['XY_screens']),orientation_bounds_checked=sum(len(x['options']) for x in r['XY_screens']),catalog_current_energy_rows_checked=len(r['candidates']),existing_assembly_overlap_refs=[x['ref'] for x in r['existing_placement_assembly_conflicts']],source_hashes_match=True,active_board_unchanged=True,complete_circuit_placement_checked=False,physical_validation=False,scope_passed=True)
(out/'check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
