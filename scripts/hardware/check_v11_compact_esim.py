#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent arithmetic and study consistency; no electrical/assembly approval."""
from pathlib import Path
from decimal import Decimal as D
import hashlib,json
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/compact-esim'
s=json.loads((out/'screen.json').read_text());j=json.loads((out/'joint-placement/joint-xy.json').read_text());c=json.loads((out/'joint-placement/readback-check.json').read_text())
old=json.loads((root/'hardware/v10/research/compact-interfaces/joint-placement/joint-xy.json').read_text())
active=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb';project=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pro'
assert hashlib.sha256(active.read_bytes()).hexdigest()==s['active_board_sha256']==j['board_sha256']
assert hashlib.sha256(project.read_bytes()).hexdigest()==s['project_sha256']
assert not s['electrical_substitution'] and not s['connected_footprint_created']
assert s['orderable_profiled_SKU'] is None and not s['source']['visual_pin_orientation_verified']
assert s['pin_functions']['D4']=='ISO2_CLK' and s['pin_functions']['D3']=='ISO2_RST' and s['pin_functions']['D1']=='ISO2_IO'
assert sorted(k for k,v in s['pin_functions'].items() if v=='VCC')==['A2','C3']
assert sum(v=='GND' for v in s['pin_functions'].values())==12
assert sum(v is None for v in s['proposed_logical_nets'].values())==7
assert len(s['pin_functions'])==24
row=next(v for v in j['placements'] if v['ref']=='U604');baseline=next(v for v in old['placements'] if v['ref']=='U604')
r=list(map(lambda v:D(str(v)),row['rect_mm']));o=list(map(lambda v:D(str(v)),baseline['rect_mm']))
assert row['fixed'] and row['side']==baseline['side']=='B'
assert r[0]+r[2]==o[0]+o[2] and r[1]+r[3]==o[1]+o[3]
assert r[2]-r[0]==D('3.164') and r[3]-r[1]==D('2.388')
reduction=(o[2]-o[0])*(o[3]-o[1])-(r[2]-r[0])*(r[3]-r[1])
assert reduction==D('32.516868')==D(str(s['local_model_area_reduction_mm2']))
assert abs(D(str(old['area_screen']['minimum_area_deficit_mm2']))-reduction-D(str(j['area_screen']['minimum_area_deficit_mm2'])))<D('.0001')
e=s['escape_screen'];assert D('.400')-D('.225')==D(str(e['adjacent_pad_edge_gap_mm']))
assert (D('.175')-D('.080'))/2==D(str(e['max_clearance_for_recommended_trace_mm']))==D('.0475')
assert not e['default_track_fits_between_pads'] and not e['default_microvia_fits_wholly_inside_pad']
assert 'U604' in c['candidate_only_refs'] and c['geometry_scope_passed'] and c['net_mapping_preserved']
assert c['placed_actual_footprints']+c['staged_actual_footprints']==253
report=dict(passed=True,scope='numeric envelope/area/escape arithmetic and independent KiCad readback only',
            local_area_reduction_mm2=float(reduction),minimum_model_deficit_mm2=j['area_screen']['minimum_area_deficit_mm2'],
            placed_actual_footprints=c['placed_actual_footprints'],staged_actual_footprints=c['staged_actual_footprints'],
            old_U604_electrical_footprint_staged=True,connected_WLCSP_footprint=False,default_escape_screen_passed=False,
            final_DRC_or_assembly_approved=False,source_pin_orientation_verified=False,full_fit_proven=False,active_board_unchanged=True)
(out/'check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
