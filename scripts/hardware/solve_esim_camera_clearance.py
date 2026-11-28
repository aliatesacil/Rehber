import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Joint native courtyard relocation around the retained MFF2 package; no SKU substitution."""
from pathlib import Path
import os,json,math,hashlib
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/esim-cp-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from ortools.sat.python import cp_model
from shapely.geometry import box,shape
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/main-camera-reservation';O=R/'hardware/v10/research/esim-camera-clearance';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
source=S/'rehber-v39-camera-motion-reservation.kicad_pcb';b=p.LoadBoard(str(source));by={f.GetReference():f for f in b.GetFootprints()};free=['U910','C933','C930','C931','C932','R923','C908','R920','R921','R922','C16','R107','R111','R8','C15'];spec=json.loads((S/'build-check.json').read_text());main=shape(spec['native_main_outline_XY_mm']);reserved=shape(spec['native_reservation_XY_mm'])
def bounds(f):
 gs=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==p.B_CrtYd]
 if not gs:gs=[f.GetBoundingBox(False,False)]
 return [math.floor(min(p.ToMM(q.GetLeft())-100 for q in gs)*1000+1e-6),math.floor(min(p.ToMM(q.GetTop())-100 for q in gs)*1000+1e-6),math.ceil(max(p.ToMM(q.GetRight())-100 for q in gs)*1000-1e-6),math.ceil(max(p.ToMM(q.GetBottom())-100 for q in gs)*1000-1e-6)]
# A union of inscribed corridors. Restricting domains is not an impossibility proof.
regions=[[23250,4250,44850,23800],[23250,2250,42750,4250],[4250,31250,22750,38750],[2250,31250,4250,36750]]
assert all(main.covers(box(*(v/1000 for v in r)))and not reserved.intersects(box(*(v/1000 for v in r)))for r in regions)
options={}
for ref in free:
 work=p.LoadBoard(str(source));f=next(f for f in work.GetFootprints()if f.GetReference()==ref)
 if f.GetLayer()!=p.B_Cu:f.Flip(f.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
 options[ref]=[]
 for angle in [0,90,180,270]:
  f.SetOrientationDegrees(angle);bb=bounds(f);pos=f.GetPosition();anchor=[p.ToMM(pos.x)*1000-100000-bb[0]+50,p.ToMM(pos.y)*1000-100000-bb[1]+50]
  padrects={a.GetNumber():[p.ToMM(v)*1000-100000-bb[axis%2]+50 for axis,v in enumerate([a.GetBoundingBox().GetLeft(),a.GetBoundingBox().GetTop(),a.GetBoundingBox().GetRight(),a.GetBoundingBox().GetBottom()])]for a in f.Pads()if a.GetNumber()}
  pads={a.GetNumber():[p.ToMM(a.GetPosition().x)*1000-100000-bb[0]+50,p.ToMM(a.GetPosition().y)*1000-100000-bb[1]+50]for a in f.Pads()if a.GetNumber()}
  options[ref].append({'angle_deg':angle,'padded_size_um':[bb[2]-bb[0]+100,bb[3]-bb[1]+100],'anchor_from_padded_origin_um':anchor,'pads_from_padded_origin_um':pads,'pad_rectangles_from_padded_origin_um':padrects})

fixed=[]
for ref,f in by.items():
 if ref not in free and f.GetLayer()==p.B_Cu:
  bb=bounds(f);q=[bb[0]-50,bb[1]-50,bb[2]+50,bb[3]+50]
  if any(box(*q).intersects(box(*r))for r in regions):fixed.append({'kind':'native_courtyard','ref':ref,'rect_um':q})
# Through vias and existing B copper are obstacles, irrespective of net. No old
# track is removed to manufacture room for the relocated circuit.
for t in b.GetTracks():
 if not t.IsOnLayer(p.B_Cu):continue
 bb=t.GetBoundingBox();q=[math.floor(p.ToMM(bb.GetLeft())*1000-100000)-100,math.floor(p.ToMM(bb.GetTop())*1000-100000)-100,math.ceil(p.ToMM(bb.GetRight())*1000-100000)+100,math.ceil(p.ToMM(bb.GetBottom())*1000-100000)+100]
 if any(box(*q).intersects(box(*r))for r in regions):fixed.append({'kind':'old_copper_bbox','uuid':t.m_Uuid.AsString(),'rect_um':q})
for z in b.Zones():
 if z.GetIsRuleArea()and z.IsOnLayer(p.B_Cu)and z.GetDoNotAllowFootprints():
  bb=z.GetBoundingBox();q=[math.floor(p.ToMM(bb.GetLeft())*1000-100000),math.floor(p.ToMM(bb.GetTop())*1000-100000),math.ceil(p.ToMM(bb.GetRight())*1000-100000),math.ceil(p.ToMM(bb.GetBottom())*1000-100000)]
  # Motion area already excluded exactly by all placement corridors.
  if z.m_Uuid.AsString()!=spec['new_rule_area_uuid']and any(box(*q).intersects(box(*r))for r in regions):fixed.append({'kind':'rule_bbox','uuid':z.m_Uuid.AsString(),'rect_um':q})
embedded=[]
for ref,f in by.items():
 if ref in free:continue
 for z in f.Zones():
  if z.GetIsRuleArea()and z.IsOnLayer(p.B_Cu)and z.GetDoNotAllowPads():
   bb=z.GetBoundingBox();embedded.append({'owner':ref,'rect_um':[math.floor(p.ToMM(bb.GetLeft())*1000-100000)-25,math.floor(p.ToMM(bb.GetTop())*1000-100000)-25,math.ceil(p.ToMM(bb.GetRight())*1000-100000)+25,math.ceil(p.ToMM(bb.GetBottom())*1000-100000)+25]})
model=cp_model.CpModel();xs={};ys={};rots={};ws={};hs={};xintervals=[];yintervals=[];objectives=[]
for ref in free:
 xq=model.new_int_var(0,1000,ref+'_x50');yq=model.new_int_var(0,800,ref+'_y50');x=model.new_int_var(0,50000,ref+'_x');y=model.new_int_var(0,40000,ref+'_y');model.add(x==50*xq);model.add(y==50*yq);rot=model.new_int_var(0,3,ref+'_rot');w=model.new_int_var(1,12000,ref+'_w');h=model.new_int_var(1,12000,ref+'_h');model.add_element(rot,[q['padded_size_um'][0]for q in options[ref]],w);model.add_element(rot,[q['padded_size_um'][1]for q in options[ref]],h)
 X=model.new_int_var(0,50000,ref+'_right');Y=model.new_int_var(0,40000,ref+'_bottom');model.add(X==x+w);model.add(Y==y+h);xintervals.append(model.new_interval_var(x,w,X,ref+'_ix'));yintervals.append(model.new_interval_var(y,h,Y,ref+'_iy'))
 choices=[]
 for i,r in enumerate(regions):
  choice=model.new_bool_var(ref+'_region'+str(i));choices.append(choice)
  for c in [x>=r[0],y>=r[1],X<=r[2],Y<=r[3]]:model.add(c).only_enforce_if(choice)
 model.add_exactly_one(choices)
 if ref=='U910':
  model.add(x>=38800);model.add(X<=44850);model.add(y>=5050);model.add(Y<=14000)
 xs[ref],ys[ref],rots[ref],ws[ref],hs[ref]=x,y,rot,w,h
for i,q in enumerate(fixed):
 x,y,X,Y=q['rect_um'];xintervals.append(model.new_fixed_size_interval_var(x,X-x,'fixedx'+str(i)));yintervals.append(model.new_fixed_size_interval_var(y,Y-y,'fixedy'+str(i)))
# Fixed-fixed collisions are retained as evidence, so optional pair no-overlap
# compares moved vs all old obstacles without imposing validity on the old board.
# Add one moved set no-overlap, and individual disjunctions for every old object.
model.add_no_overlap_2d(xintervals[:len(free)],yintervals[:len(free)])
for ref in free:
 for i,q in enumerate(fixed):
  x,y,X,Y=q['rect_um'];flags=[model.new_bool_var(f'{ref}_sep{i}_{n}')for n in range(4)];model.add_bool_or(flags)
  for c,flag in zip([xs[ref]+ws[ref]<=x,xs[ref]>=X,ys[ref]+hs[ref]<=y,ys[ref]>=Y],flags):model.add(c).only_enforce_if(flag)
# Opposite-face RF connector keepouts allow footprints, yet prohibit pads.
# Compare each transformed pad bbox with those exact embedded rule bounds.
for ref in free:
 for num in options[ref][0]['pad_rectangles_from_padded_origin_um']:
  coords=[]
  for axis in range(4):
   d=model.new_int_var(-10000,15000,f'{ref}_pb{num}_{axis}');model.add_element(rots[ref],[round(q['pad_rectangles_from_padded_origin_um'][num][axis])for q in options[ref]],d);coords.append((xs[ref]if axis%2==0 else ys[ref])+d)
  for i,z in enumerate(embedded):
   x,y,X,Y=z['rect_um'];flags=[model.new_bool_var(f'{ref}_pad{num}_zone{i}_{n}')for n in range(4)];model.add_bool_or(flags)
   for c,flag in zip([coords[2]<=x,coords[0]>=X,coords[3]<=y,coords[1]>=Y],flags):model.add(c).only_enforce_if(flag)
def pad(ref,num):
 if ref not in xs:
  a=next(a for a in by[ref].Pads()if a.GetNumber()==num);return [round(p.ToMM(a.GetPosition().x)*1000-100000),round(p.ToMM(a.GetPosition().y)*1000-100000)]
 out=[]
 for axis,origin in enumerate([xs[ref],ys[ref]]):
  d=model.new_int_var(-10000,15000,ref+'_p'+num+'d'+str(axis));model.add_element(rots[ref],[round(q['pads_from_padded_origin_um'][num][axis])for q in options[ref]],d);out.append(origin+d)
 return out
pairs=[('C933','1','U910','8',5,5000),('C908','1','U910','8',5,5000),('R923','2','U910','3',2,9000),('C930','1','U910','7',2,9000),('C931','1','U910','3',2,9000),('C932','1','U910','6',2,9000),('R920','1','U901','16',2,7000),('R921','1','U901','17',2,7000),('R922','1','U901','18',2,7000),('C16','1','U901','14',1,13000)]
for i,(a,ap,b0,bp,weight,limit)in enumerate(pairs):
 A=pad(a,ap);B=pad(b0,bp);ds=[]
 for axis in range(2):
  d=model.new_int_var(0,100000,'d'+str(i)+'_'+str(axis));model.add_abs_equality(d,A[axis]-B[axis]);ds.append(d)
 model.add(sum(ds)<=limit);objectives.append(weight*sum(ds))
model.minimize(sum(objectives));solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=120;solver.parameters.num_search_workers=4;solver.parameters.random_seed=7
state=solver.solve(model);rows=[]
if state in [cp_model.OPTIMAL,cp_model.FEASIBLE]:
 for ref in free:
  oi=solver.value(rots[ref]);q=options[ref][oi];x=solver.value(xs[ref]);y=solver.value(ys[ref]);rows.append({'ref':ref,'face':'B','angle_deg':q['angle_deg'],'padded_rect_um':[x,y,x+q['padded_size_um'][0],y+q['padded_size_um'][1]],'anchor_body_mm':[(x+q['anchor_from_padded_origin_um'][0])/1000,(y+q['anchor_from_padded_origin_um'][1])/1000]})
report={'status':solver.status_name(state),'scope':'15 native footprints jointly moved; all other footprint/copper obstacles fixed. Selected conditional corridors only; not whole-board packing or an impossibility proof.','free_refs':free,'placement_grid_um':50,'pair_courtyard_gap_um':100,'regions_um':regions,'fixed_obstacles':fixed,'embedded_pad_keepouts':embedded,'options':options,'functional_pairs_project_limits_NOT_vendor_qualified':pairs,'placements':rows,'objective':solver.objective_value if rows else None,'best_bound':solver.best_objective_bound,'wall_time_seconds_NOT_replay_invariant':solver.wall_time,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),source,S/'build-check.json']}}
(O/'placement.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'placements':rows,'objective':report['objective']}),flush=True)
