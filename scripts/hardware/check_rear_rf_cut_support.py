import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,re,hashlib
from shapely.geometry import Polygon,box
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/rear-rf-main';assert not(O/'review-manifest.json').exists();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();native=O/'native-check.json';cut=R/'mechanical/v26-lowered-main/lowered_main.scad';text=cut.read_text().split('module main26(){',1)[1].split('module uncut26(){',1)[0];polygons=[Polygon(json.loads(s))for s in re.findall(r'polygon\((\[\[.*?\]\])\);',text)];assert polygons;support=polygons[0]
for p in polygons[1:]:support=support.difference(p)
rows=[]
for q in json.loads(native.read_text())['current_changed12_geometry']:
 r=box(*q['courtyard_body_XY_mm']);assert support.buffer(-.6+1e-6).covers(r),q['ref'];rows.append({'ref':q['ref'],'face':q['face'],'courtyard_inside_proposed_cut_outline_with0p6mm_inset':True,'distance_to_proposed_cut_edge_mm':r.distance(support.boundary)})
report={'status':'CHANGED12_SUPPORTED_BY_PROPOSED_CUT_MCAD_OUTLINE_WITH0p6mm_INSET','rows':rows,'native_Edge_Cuts_NOT_modified':True,'remaining283_placement_or_mounting_strength_not_proven':True,'dense_cut_contour_manufacturing_radii_webs_and_traces_not_qualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),native,cut]}}
(O/'cut-support-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
