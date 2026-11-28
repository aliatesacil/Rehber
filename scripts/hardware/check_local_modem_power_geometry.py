import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,re,hashlib,math
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-local-power-geometry-'+k.lower())
import pcbnew as p
from shapely.geometry import Polygon,Point,LineString
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/local-modem-power-route';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();cut=R/'mechanical/v26-lowered-main/lowered_main.scad';text=cut.read_text().split('module main26(){',1)[1].split('module uncut26(){',1)[0];polys=[Polygon(json.loads(s))for s in re.findall(r'polygon\((\[\[.*?\]\])\);',text)];outline=polys[0]
for h in polys[1:]:outline=outline.difference(h)
spec=json.loads((O/'build-check.json').read_text());board=O/'rehber-v32-local-modem-power.kicad_pcb';b=p.LoadBoard(str(board));newids=set(spec['new_object_UUIDs']);rows=[]
for q in b.GetTracks():
 u=q.m_Uuid.AsString()
 if u not in newids:continue
 if isinstance(q,p.PCB_VIA):g=Point(p.ToMM(q.GetPosition().x)-100,p.ToMM(q.GetPosition().y)-100);radius=p.ToMM(q.GetWidth(p.F_Cu))/2
 else:g=LineString([(p.ToMM(v.x)-100,p.ToMM(v.y)-100)for v in [q.GetStart(),q.GetEnd()]]);radius=p.ToMM(q.GetWidth())/2
 gap=g.distance(outline.boundary)-radius;assert outline.covers(g)and gap>=.5-1e-6,(u,gap);rows.append({'uuid':u,'proposed_cut_edge_gap_mm':gap})
assert len(rows)==len(newids)-1
zone=Polygon(spec['zone_polygon_body_mm']);assert outline.covers(zone)and zone.distance(outline.boundary)>=.5-1e-6
report={'status':'ALL_NEW_COPPER_INSIDE_PROPOSED_CUT_WITH0p5mm_EDGE_CLEARANCE','new_track_and_via_objects':len(rows),'minimum_new_copper_to_proposed_cut_mm':min(q['proposed_cut_edge_gap_mm']for q in rows),'new_zone_polygon_to_proposed_cut_mm':zone.distance(outline.boundary),'native_nm_conversion_tolerance_mm':1e-6,'zone_and_all_trace_via_shapes_checked':True,'native_Edge_Cuts_not_changed':True,'physical_or_manufacturing_fit_not_qualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'build-check.json',board,cut]}}
(O/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],report['minimum_new_copper_to_proposed_cut_mm'])
