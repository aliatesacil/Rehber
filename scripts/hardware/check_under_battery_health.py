import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,math,xml.etree.ElementTree as E
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-health-check-'+k.lower())
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/split-camera-main';O=R/'hardware/v10/research/under-battery-health';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def graph(path):
 x=E.parse(path).getroot();return {c.get('ref'):c for c in x.findall('./components/comp')},{(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'),v.get('pintype')) for n in x.findall('./nets/net') for v in n.findall('node')}
old,on=graph(S/'netlist.xml');cs,n=graph(O/'netlist.xml');selected={r for r,c in old.items() if 'health' in c.find('sheetpath').get('names').lower()};assert len(selected)==44 and set(cs)==selected|{'J1902'}
assert {k:v for k,v in n.items() if k[0] in selected}=={k:v for k,v in on.items() if k[0] in selected}
for ref in selected:
 for tag in ['value','footprint','fields','datasheet']:
  a=cs[ref].find(tag);b=old[ref].find(tag);assert (E.tostring(a) if a is not None else None)==(E.tostring(b) if b is not None else None),(ref,tag)
boundary={v[0] for k,v in on.items() if k[0] in selected}&{v[0] for k,v in on.items() if k[0] not in selected};port={key[1]:v[0] for key,v in n.items() if key[0]=='J1902'};assert len(boundary)==12 and set(port.values())==boundary and len(port)==16
board=p.LoadBoard(str(O/'rehber-under-battery-health.kicad_pcb'));fps={f.GetReference():f for f in board.GetFootprints()};assert set(fps)==set(cs) and board.GetDesignSettings().GetBoardThickness()==300000
rects=[]
for ref,f in sorted(fps.items()):
 assert f.GetLayer()==p.B_Cu
 for pad in f.Pads():
  if pad.GetNumber():assert (pad.GetNetname().replace('{slash}','/'),pad.GetPinFunction(),pad.GetPinType())==tuple(v or '' for v in n[ref,pad.GetNumber()])
 bb=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==p.B_CrtYd];r=[min(v.GetLeft() for v in bb)/1e6,min(v.GetTop() for v in bb)/1e6,max(v.GetRight() for v in bb)/1e6,max(v.GetBottom() for v in bb)/1e6];assert r[0]>=.349 and r[1]>=.349 and r[2]<=16.651 and r[3]<=24.651,(ref,r)
 rects.append({'ref':ref,'rect_mm':r,'native_anchor_mm':[p.ToMM(f.GetPosition().x),p.ToMM(f.GetPosition().y)],'rotation_deg':f.GetOrientationDegrees()})
 if ref not in ['J1902','D1551','D1552','D1553']:assert r[1]>=8.999
 for x,y in [(0,0),(15.7,0),(0,23.7),(15.7,23.7)]:assert min(r[2],x+1.3)-max(r[0],x)<=1e-6 or min(r[3],y+1.3)-max(r[1],y)<=1e-6,(ref,'supportkeepout')
for i,q in enumerate(rects):
 for z in rects[i+1:]:
  a,b,c,d=q['rect_mm'];u,v,w,y=z['rect_mm'];assert min(c,w)-max(a,u)<=1e-6 or min(d,y)-max(b,v)<=1e-6,(q,z)
dr=json.loads((O/'drc.json').read_text());er=json.loads((O/'erc.json').read_text());viol=[v for s in er['sheets'] for v in s.get('violations',[])];assert not viol;assert len(dr['violations'])==8 and all(v['type']=='clearance' and all('U1561' in item['description'] for item in v['items']) for v in dr['violations']);assert not dr['schematic_parity'];assert not list(board.GetTracks())
out=p.SHAPE_POLY_SET();assert board.GetBoardPolygonOutlines(out) and out.OutlineCount()==1;contour=out.Outline(0);points={(round(p.ToMM(contour.CPoint(i).x),4),round(p.ToMM(contour.CPoint(i).y),4)) for i in range(contour.PointCount())};assert points=={(0.,0.),(17.,0.),(17.,25.),(0.,25.)}
board.BuildConnectivity();board.GetConnectivity().RecalculateRatsnest();unrouted=board.GetConnectivity().GetUnconnectedCount(False)
place=json.loads((O/'placement.json').read_text());byref={q['ref']:q for q in rects};proximity=[]
for ref,caps in place['proximity_pairs'].items():
 a,b,c,d=byref[ref]['rect_mm'];cx,cy=(a+c)/2,(b+d)/2
 for cap in caps:
  l,t,r,bo=byref[cap]['rect_mm'];distance=abs(cx-(l+r)/2)+abs(cy-(t+bo)/2);assert distance<=4.005
  proximity.append({'ref':ref,'neighbor':cap,'center_L1_mm':distance,'not_trace_or_PI_qualification':True})
sources=[Path(__file__),R/'scripts/hardware/prepare_under_battery_health.py',R/'scripts/hardware/place_under_battery_health.py',R/'scripts/hardware/apply_under_battery_health.py',S/'netlist.xml',O/'placement.json',O/'geometry.json']
report={'status':'PASS_NATIVE45_HEALTH_AUX_XY_GRAPH_NOT_ASSEMBLY_OR_MEASUREMENT_QUALIFICATION','refs':45,'health_refs_retained':sorted(selected),'health_pin_net_function_type_nodes_retained':len([k for k in n if k[0] in selected]),'board_mm':[17,25,.3],'all_parts_face':'B','same_face_courtyard_box_overlaps':0,'external_boundary_nets':sorted(boundary),'port16_nets_by_pin':port,'host_port_and_dynamic_static_flex_not_implemented':True,'main338_not_modified_or_health44_removed_yet':True,'ERC_errors':0,'ERC_warnings':len(viol),'DRC_violations':len(dr['violations']),'schematic_parity_violations':0,'unrouted_edges':unrouted,'tracks_vias':0,'native_rectangles':rects,'center_proximity':proximity,'optics_positions_not_algorithm_or_optical_qualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sources}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','ERC_warnings','DRC_violations','unrouted_edges']}))
