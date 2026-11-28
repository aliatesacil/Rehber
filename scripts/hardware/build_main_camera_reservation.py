import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Continuous conservative camera reservation, added natively without altering old copper."""
from pathlib import Path
import os,json,math,re,hashlib,shutil,tempfile,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/main-camera-reserve-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import numpy as np,trimesh,pcbnew as pcb
from shapely.geometry import Polygon,MultiPoint,box,mapping
from shapely.ops import unary_union
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wider-modem-power';O=R/'hardware/v10/research/main-camera-reservation';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists()
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();old='rehber-v38-wider-modem-power';name='rehber-v39-camera-motion-reservation'
source=R/'mechanical/v36-clearance-moving/clearance_moving.scad';s=source.read_text();prisms=[]
for i,(a,b) in enumerate(re.findall(r'translate\(\[([^]]+)\]\)cube\(\[([^]]+)\]\)',s[s.index('module bodies35'):s.index('module moving35')])):
 lo=np.array(json.loads('['+a+']'));hi=lo+np.array(json.loads('['+b+']'));lo[1]-=.65;hi[1]-=.65;prisms.append({'label':f'native_component_height_reservation_{i+1}','lo':lo.tolist(),'hi':hi.tolist()})
assert len(prisms)==65
prisms += [{'label':'moving_PCB_chamfer_overbounded_by_box','lo':[23.25,23.95,2.85],'hi':[44.95,39.15,3.25]}, {'label':'full_camera_upper_profile_box','lo':[23.4375,25.2625,4.15],'hi':[44.7625,37.8375,8.75]}]
carrier=R/'hardware/v10/research/guard-fit-mount/native-probes/carrier.stl';bounds=trimesh.load_mesh(carrier,process=True).bounds
prisms.append({'label':'complete_composite_carrier_bounding_box','lo':bounds[0].tolist(),'hi':bounds[1].tolist()})
b=pcb.LoadBoard(str(S/(old+'.kicad_pcb')))
# Read actual native outline, not an obsolete mechanical candidate.
edges=[q for q in b.GetDrawings()if q.GetLayer()==pcb.Edge_Cuts];pts=[]
for q in edges:
 assert q.GetShape()==pcb.SHAPE_T_SEGMENT
 pts.append([(pcb.ToMM(v.x)-100,pcb.ToMM(v.y)-100)for v in [q.GetStart(),q.GetEnd()]])
from shapely.ops import polygonize
from shapely.geometry import LineString
main_polys=list(polygonize([LineString(p)for p in pts]));assert len(main_polys)==1;main=main_polys[0]
cut=[];zlo,zhi=1.96,2.54;gap=.2
for q in prisms:
 x,y,z=q['lo'];X,Y,Z=q['hi'];yz=np.array([[y,z],[y,Z],[Y,z],[Y,Z]])
 rho=float(np.linalg.norm(yz-[25.1,6.35],axis=1).max());sag=rho*(1-math.cos(math.radians(.5)))+1e-8
 for a in range(45):
  points=[]
  for t in [a,a+1]:
   c=math.cos(math.radians(t));v=math.sin(math.radians(t));rot=(yz-[25.1,6.35])@np.array([[c,v],[-v,c]])+[25.1,6.35]
   points += [(float(p[0])+dy,float(p[1])+dz)for p in rot for dy in [-gap-sag,gap+sag]for dz in [-gap-sag,gap+sag]]
  hull=MultiPoint(points).convex_hull;slab=hull.intersection(box(-100,zlo,100,zhi))
  if not slab.is_empty and slab.area>1e-12:
   low,_,high,_=slab.bounds;cut.append(box(x-gap,low,X+gap,high))
continuous=unary_union(cut).intersection(main);assert continuous.geom_type=='Polygon'
# Small internal safe islands cannot support this board: reserve them too. Extra
# 2um is serialization padding only, never a manufacturing tolerance claim.
parts0=main.difference(continuous);largest0=max(getattr(parts0,'geoms',[parts0]),key=lambda q:q.area)
filled=main.difference(largest0);assert filled.geom_type=='Polygon'
padded=filled.buffer(.002,join_style=2)
coords=[[round(x,3),round(y,3)]for x,y in padded.exterior.coords[:-1]];reservation=Polygon(coords)
assert reservation.is_valid and reservation.covers(continuous)
remaining=main.difference(reservation);components=list(getattr(remaining,'geoms',[remaining]));assert len(components)==1 and not remaining.interiors
# New rule only. Keep original PCB bytes and existing filled zones unchanged.
new_rule_uuid="acb012f1-4314-5a7d-a285-f764b7be1390"
assert all(q.m_Uuid.AsString()!=new_rule_uuid for q in b.Zones())
zone=pcb.ZONE(b);zone.SetIsRuleArea(True);zone.SetZoneName('CAMERA_MOTION_MAIN_SLAB_1p96_2p54_NOT_A_PHYSICAL_CUT');zone.SetLayerSet(pcb.LSET.AllCuMask(4))
for method in ['SetDoNotAllowTracks','SetDoNotAllowVias','SetDoNotAllowPads','SetDoNotAllowFootprints','SetDoNotAllowCopperPour']:getattr(zone,method)(True)
chain=pcb.SHAPE_LINE_CHAIN()
for x,y in coords:chain.Append(round((x+100)*1000000),round((y+100)*1000000))
chain.SetClosed(True);zone.AddPolygon(chain);b.Add(zone)
for f in S.iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
def topblocks(raw):
 depth=0;quote=False;escape=False;start=0
 for i,ch in enumerate(raw):
  if quote:
   if escape:escape=False
   elif ch=='\\':escape=True
   elif ch=='"':quote=False
  elif ch=='"':quote=True
  elif ch=='(':
   depth+=1
   if depth==2:start=i
  elif ch==')':
   if depth==2:yield raw[start:i+1]
   depth-=1
with tempfile.TemporaryDirectory(prefix='native-camera-zone-')as tmp:
 p=Path(tmp)/'native.kicad_pcb';pcb.SaveBoard(str(p),b)
 area=next(t for t in topblocks(p.read_text())if t.startswith('(zone')and child(parse(t),'uuid')[1]==zone.m_Uuid.AsString())
area=area.replace(zone.m_Uuid.AsString(),new_rule_uuid)
raw=(S/(old+'.kicad_pcb')).read_text();target=O/(name+'.kicad_pcb');target.write_text(raw.rstrip()[:-1]+'\n\t'+area+'\n)\n')
# Exact persistent parent objects, including net IDs, caches, copper and outline.
a=parse(raw);new=parse(target.read_text());newzones=children(new,'zone');added=[v for v in newzones if child(v,'uuid')[1]==new_rule_uuid];assert len(added)==1
assert [v for v in new if v is not added[0]]==a
for label,args in [('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)])]:
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli',*args],capture_output=True,text=True,timeout=300);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(label,q.stdout,q.stderr)
sources={Path(__file__),R/'scripts/common/kicad_sexpr.py',source,carrier,S/(old+'.kicad_pcb'),S/'drc.json',S/'netlist.xml',S/'erc.json'}
# Original footprint/symbol libraries and all schematic dependencies are inputs.
for folder in S.iterdir():
 if folder.is_dir()and(folder.name.endswith('.pretty')or folder.name=='project-libraries'):sources.update(f for f in folder.rglob('*')if f.is_file())
for f in S.rglob('*'):
 if f.is_file()and(f.suffix in ['.kicad_sch','.kicad_sym','.kicad_mod','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']):sources.add(f)
report={'status':'NATIVE_MAIN_CAMERA_RULE_AREA_ADDED_EXISTING_LAYOUT_CONFLICTS_EXPECTED_NOT_BODY_FIT','project':str((O/(name+'.kicad_pro')).relative_to(R)),'new_rule_area_uuid':new_rule_uuid,'prisms':prisms,'native_main_outline_XY_mm':mapping(main),'continuous_reservation_XY_mm':mapping(continuous),'native_reservation_XY_mm':mapping(reservation),'remaining_candidate_XY_mm':mapping(remaining),'main_area_mm2':main.area,'continuous_window_area_mm2':continuous.area,'native_reserved_area_mm2':reservation.intersection(main).area,'native_rule_polygon_total_area_mm2':reservation.area,'remaining_connected_area_mm2':remaining.area,'discarded_safe_islands_and_serialization_padding_mm2':reservation.intersection(main).area-continuous.area,'native_rule_layers':['F.Cu','In1.Cu','In2.Cu','B.Cu'],'project_slab_envelope_Z_mm':[zlo,zhi],'project_motion_clearance_mm':gap,'method':'0..45deg; 1deg endpoint convex hull plus square dilation by rho*(1-cos(0.5deg))+0.2mm; all 65 component height reservations plus board, complete camera/carrier bounds. Slice entire main Z envelope. Fill small internal islands; 2um serialization pad then round to1um; assert native polygon covers continuous envelope.','all_original_PCB_objects_preserved_exact_parsed_structure':True,'native_EdgeCuts_NOT_changed_physical_cut_NOT_made':True,'zone_fills_NOT_regenerated_all_old_copper_preserved_as_conflict_evidence':True,'actual_height_tolerance_or_material_motion_NOT_qualified':True,'guard_and_cable_not_in_this_sweep':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','continuous_window_area_mm2','native_reserved_area_mm2','remaining_connected_area_mm2']}))
