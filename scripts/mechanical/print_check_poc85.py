import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v85 PoC microphone variant (7 Dec 2026): v82's print check on the v85 parts. Both lids now carry the mic rail pocket
(printed top down: rails standing on the lid, 0.9 mm lips at their tops) and the chamfered acoustic hole; the fit-test
plate gets sample K (the pocket and hole cut from the closed lid). Every other part is v82's.
v82 PoC (v81 + the fit-test plate, checked like every part but not on the build plate): a layer-by-layer scan of every printed part, close to what a slicer does (there is no slicer on this machine).
v80's thin-feature scan joined the cut segments end to end and lost whole loops where two ends missed by ~0.003 mm;
this one walks the mesh's own edges (one point per cut edge), checks every loop closes and that the layer areas add up
to the volume. Per 0.2 mm layer: (1) nothing narrower than two 0.4 mm lines (0.84 mm); (2) every new area rests on the
layer below: no island in mid-air, no cantilever over 1 mm, bridges anchored at both ends and <= 15 mm; (3) no two
separate features closer than 0.5 mm for >= 4 layers (the slicer fuses or strings them).
v80: export every printed part in its PRINT orientation and check it can be printed without supports.
Per part: closed mesh, lowest point on the bed (z=0), fits a 220 x 220 x 250 mm bed, enough bed contact,
no down-facing surface steeper than 45 deg off the bed, and every flat down-facing area (a bridge) spans
<= 15 mm in its narrow direction. There is no slicer on this machine: this is a geometry check, not a slice.
Writes mechanical/v85-poc-ses/print-check.json and the STLs in stl/."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,subprocess,sys
import numpy as np,trimesh
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union,nearest_points
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v85-poc-ses';scad=M/'poc85.scad';S=M/'stl';S.mkdir(exist_ok=True)
OPENSCAD=os.environ.get('OPENSCAD','/tmp/rehber-build-tools/kicad/usr/bin/openscad')
_K=Path(OPENSCAD).parents[1]
ENV={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':f"{_K}/lib:{_K}/lib/x86_64-linux-gnu:"+os.environ.get('LD_LIBRARY_PATH','')}
BED=(220,220,250);BRIDGE_MAX=15.0;CONTACT_MIN=40.0
PARTS={'base':(['-D','part="base"'],1),'lid-dev':(['-D','part="lid"','-D','lid_type="dev"'],1),
 'lid-closed':(['-D','part="lid"','-D','lid_type="closed"'],1),'hood':(['-D','part="hood"'],2),   # one hood per lid
 'drum':(['-D','part="drum"'],1),'caps':(['-D','part="caps"'],1),'shelf':(['-D','part="shelf"'],1),'deck':(['-D','part="deck"'],1),'adasup':(['-D','part="adasup"'],1),'batret':(['-D','part="batret"'],1),'keyplate':(['-D','part="keyplate"'],1),
 'fit-test':(['-D','part="fit_test"'],1)}   # v82: samples to try every fit first (not on the build plate)
def export(name):
    f=S/f'poc85-{name}.stl';f.unlink(missing_ok=True)
    q=subprocess.run([OPENSCAD,'-o',str(f),*PARTS[name][0],str(scad)],capture_output=True,text=True,env=ENV,timeout=1800)
    assert q.returncode==0 and f.exists(),f'{name}: OpenSCAD failed: '+(q.stdout+q.stderr)[-800:]
    return name,f
LH=0.2;THIN_R=0.42   # v81: two nozzle lines (v80 used one line, 0.42 mm)
def loops(m,z):
    """one point per mesh edge the plane cuts; loops walked face to face, so they close exactly (bad = edges not in 2 faces)"""
    v=m.vertices;d=v[:,2]-z
    if(np.abs(d)<1e-7).any():d=v[:,2]-(z+2e-6)
    E=m.edges_unique;cross=(d[E[:,0]]>0)!=(d[E[:,1]]>0)
    if not cross.any():return[],0
    left,right=E[cross].T
    t=d[left]/(d[left]-d[right])
    P=np.empty((len(E),3))
    P[cross]=v[left]+(v[right]-v[left])*t[:,None]
    fe=m.faces_unique_edges;fc=cross[fe];nb={}
    for f in np.where(fc.sum(1)==2)[0]:
        a_,b_=fe[f][fc[f]];nb.setdefault(a_,[]).append(b_);nb.setdefault(b_,[]).append(a_)
    bad=sum(1 for x in nb.values()if len(x)!=2);seen=set();out=[]
    for s0 in nb:
        if s0 in seen:continue
        lp=[s0];seen.add(s0);prev=None;cur=s0
        while True:
            nx=[n for n in nb[cur]if n!=prev]
            if not nx or nx[0]==s0 or nx[0]in seen:break
            lp.append(nx[0]);seen.add(nx[0]);prev,cur=cur,nx[0]
        if len(lp)>=3:out.append(P[lp][:,:2])
    return out,bad
def layer(m,z):
    L_,bad=loops(m,z);R_=None
    for c in L_:
        q=Polygon(c).buffer(0)
        if not q.is_empty:R_=q if R_ is None else R_.symmetric_difference(q)   # even-odd: holes stay holes
    return(None if R_ is None else R_.buffer(0)),bad
def polys(g):return[x for x in getattr(g,'geoms',[g])if not x.is_empty and x.geom_type=='Polygon']
SUP=0.25;CANT=1.0;GAP=0.5;PERSIST=4
def scan(m):
    """the layer scan: thin features, support of every new area, near-fusing features; and the slice self-check"""
    thin=[];sup=[];gp={};open_layers=0;area=0.0;seen=set();prev=None
    for z in np.arange(LH/2,float(m.bounds[1][2]),LH):
        cur,bad=layer(m,z);open_layers+=bool(bad)
        if cur is None:prev=None;continue
        area+=cur.area*LH
        t=cur.difference(cur.buffer(-THIN_R,join_style=2).buffer(THIN_R,join_style=2))
        for g in polys(t):
            if g.area<0.03:continue   # sharp-corner residue of the opening is far below this
            b=[round(float(x),2)for x in g.bounds];k=(round(b[0]),round(b[1]))
            if k in seen:continue
            seen.add(k);thin.append({'z':round(float(z),1),'area_mm2':round(float(g.area),3),'bounds_xy':b})
        if prev is not None:
            for g in polys(cur.difference(prev.buffer(SUP))):
                if g.area<0.05:continue
                anc=polys(g.buffer(0.3).intersection(prev))
                b=[round(float(x),1)for x in g.bounds]
                if not anc:sup.append({'z':round(float(z),1),'kind':'island','area_mm2':round(g.area,2),'bounds_xy':b,'bad':True});continue
                A=unary_union(anc);x0,y0,x1,y1=g.bounds
                pts=[Point(c)for c in g.exterior.coords]+[Point(x,y)for x in np.linspace(x0,x1,25)for y in np.linspace(y0,y1,25)if g.contains(Point(x,y))]
                reach=max(A.distance(q)for q in pts)
                kind='bridge'if len(anc)>=2 or A.length>0.6*g.exterior.length else'cantilever'
                bad_=(kind=='cantilever'and reach>CANT)or(kind=='bridge'and 2*reach>BRIDGE_MAX)
                if bad_ or reach>0.6:sup.append({'z':round(float(z),1),'kind':kind,'reach_mm':round(reach,2),'area_mm2':round(g.area,2),'bounds_xy':b,'bad':bad_})
        G_=polys(cur)
        for i in range(len(G_)):
            for j in range(i+1,len(G_)):
                if G_[i].bounds[0]-GAP>G_[j].bounds[2]or G_[j].bounds[0]-GAP>G_[i].bounds[2]:continue
                d_=G_[i].distance(G_[j])
                if 0.01<d_<GAP:
                    a_,b_=nearest_points(G_[i],G_[j]);k=(round((a_.x+b_.x)/2),round((a_.y+b_.y)/2))
                    h=gp.setdefault(k,{'xy':[round((a_.x+b_.x)/2,2),round((a_.y+b_.y)/2,2)],'gap_mm':round(d_,3),'z':[]});h['z'].append(round(float(z),1));h['gap_mm']=min(h['gap_mm'],round(d_,3))
        prev=cur
    gaps=[dict(h,z=[min(h['z']),max(h['z'])],layers=len(h['z']))for h in gp.values()if len(h['z'])>=PERSIST]
    return{'thin':thin,'support':sup,'gaps':gaps,'open_layers':open_layers,'layer_volume_cm3':round(area/1000,3),'_area':area}
BODIES={'caps':2,'fit-test':12}   # v85: fit test = 9 samples (K: mic pocket) + 2 caps + key plate; v82: 11   # v80: separate solids each part must have (two caps on one plate); everything else is one body
def bodies(m):
    par=np.arange(len(m.faces))
    def find(i):
        while par[i]!=i:par[i]=par[par[i]];i=par[i]
        return i
    for a_,b_ in m.face_adjacency:
        ra,rb=find(a_),find(b_)
        if ra!=rb:par[ra]=rb
    return len({find(i)for i in range(len(m.faces))})
def check(name,f):
    m=trimesh.load(f);b=m.bounds;zmin=float(b[0][2]);ext=m.extents
    n=m.face_normals;c=m.triangles_center;a=m.area_faces
    bed=(n[:,2]<-0.99)&(c[:,2]<zmin+0.05)
    above=c[:,2]>zmin+0.05
    steep=above&(n[:,2]<-0.7080)&(n[:,2]>=-0.99)          # sloped overhang worse than 45 deg (45.0 itself is fine)
    flat=np.where(above&(n[:,2]<-0.99))[0]                 # flat ceilings: bridges
    bridges=[]
    if len(flat):
        fs=set(flat.tolist());par={i:i for i in fs}
        def find(i):
            while par[i]!=i:par[i]=par[par[i]];i=par[i]
            return i
        for e0,e1 in m.face_adjacency:                     # union-find over adjacent flat ceilings
            if e0 in fs and e1 in fs:par[find(e0)]=find(e1)
        groups={}
        for i in fs:groups.setdefault(find(i),[]).append(i)
        for comp in groups.values():
            comp=np.array(comp)
            v=m.vertices[m.faces[comp].ravel()];span=v.max(0)-v.min(0)
            bridges.append({'z':round(float(v[:,2].mean()),2),'span_mm':round(float(min(span[0],span[1])),2),'area_mm2':round(float(a[comp].sum()),2)})
    worst=max([x['span_mm']for x in bridges],default=0.0)
    sc=scan(m);thin=sc['thin']
    r={'part':name,'copies':PARTS[name][1],'watertight':bool(m.is_watertight),'volume_cm3':round(float(m.volume)/1000,2),'petg_g':round(float(m.volume)/1000*1.27,1),
     'size_mm':[round(float(x),1)for x in ext],'on_bed':abs(zmin)<1e-3,'fits_bed':all(ext[i]<=BED[i]for i in range(3)),
     'bed_contact_mm2':round(float(a[bed].sum()),1),'steep_overhang_mm2':round(float(a[steep].sum()),2),
     'bridges':len(bridges),'widest_bridge_mm':worst,'thin_features':thin,'bodies':bodies(m),'bodies_expected':BODIES.get(name,1),
     'layer_support':sc['support'],'near_features':sc['gaps'],'open_layers':sc['open_layers'],'layer_volume_cm3':sc['layer_volume_cm3']}
    r['slices_ok']=sc['open_layers']==0 and abs(sc['_area']-float(m.volume))<0.03*float(m.volume)   # the scan saw the whole part (mid-layer sampling: domes, slopes ~2 %)
    r['ok']=(r['watertight']and r['on_bed']and r['fits_bed']and r['bed_contact_mm2']>=CONTACT_MIN
             and r['steep_overhang_mm2']<1.0 and worst<=BRIDGE_MAX and not thin and r['bodies']==r['bodies_expected']
             and r['slices_ok']and not any(x['bad']for x in sc['support'])and not sc['gaps'])
    return r
with ThreadPoolExecutor(max_workers=6)as ex:files=list(ex.map(export,PARTS))
res=[check(n,f)for n,f in files]
tot=round(sum(r['petg_g']*r['copies']for r in res if r['part']!='fit-test'),1)
out={'status':'V85_POC_VOICE_PRINT_CHECK','all_ok':all(r['ok']for r in res),'parts':res,'petg_total_g':tot,
 'rules':{'thin_feature_mm':2*THIN_R,'max_cantilever_mm':CANT,'min_gap_between_features_mm':GAP,'bed_mm':BED,'max_bridge_mm':BRIDGE_MAX,'max_overhang_deg_from_vertical':45,'min_bed_contact_mm2':CONTACT_MIN},
 'note':'geometry check without a slicer; slice once and look at the preview before printing','physical_test':False}
# v79: the one-plate file. v76..v78 made it with an OpenSCAD union of the re-imported STLs, which silently dropped the base
# (CGAL rejects that mesh): their plate held 14 of 41 cm3. Here the part meshes are joined as they are and the result is checked.
PLATE={'base':[(0,0)],'lid-dev':[(88,0)],'lid-closed':[(0,70)],'shelf':[(77,70)],'deck':[(121,70)],
 'hood':[(77,114),(117,114)],'caps':[(0,140)],'keyplate':[(24,140)],'adasup':[(45,140)],'drum':[(60,140)],'batret':[(86,140)]}   # rev8: batret sits right of drum without growing plate
PLATE_PARTS=[n for n in PARTS if n!='fit-test']
assert all(len(PLATE[n])==PARTS[n][1]for n in PLATE_PARTS)
EXPECTED_DECK_LEGS=[(12.0,20.9),(21.7,52.5),(38.3,55.5)]
def check_deck_chirality(pts,origin_xy=(0.0,0.0)):
    """Invert proper SO(3) flip rotate([180,0,0]) to confirm 3D handedness matches assembled deck()."""
    pts=pts-np.array([origin_xy[0],origin_xy[1],0.0])
    # In poc85.scad: part=="deck" applies rotate([180,0,0]) then translate([0,76.3,17.2]) -> x_s=x_a, y_s=76.3-y_a, z_s=17.2-z_a
    leg_pts=pts[pts[:,2]>6.5]
    clusters=[]
    for p in leg_pts:
        for c in clusters:
            if np.hypot(p[0]-c[0][0],p[1]-c[0][1])<3.0:c.append(p);break
        else:clusters.append([p])
    assert len(clusters)==3,f'expected 3 deck leg clusters, got {len(clusters)}'
    recovered=sorted((round(float(np.mean([q[0]for q in c])),2),round(76.3-float(np.mean([q[1]for q in c])),2))for c in clusters)
    err=float(max(np.hypot(recovered[i][0]-EXPECTED_DECK_LEGS[i][0],recovered[i][1]-EXPECTED_DECK_LEGS[i][1])for i in range(3)))
    return bool(err<0.05),recovered,round(err,4)
ms=[];bx=[];deck_origin=None
for n,f in files:
    if n not in PLATE:continue
    for x,y in PLATE[n]:
        m=trimesh.load(f);tx=x-float(m.bounds[0][0]);ty=y-float(m.bounds[0][1]);m.apply_translation([tx,ty,0])
        if n=='deck':deck_origin=(tx,ty)
        ms.append(m);bx.append((n,m.bounds[0][:2],m.bounds[1][:2]))
plate=trimesh.util.concatenate(ms);_t=plate.export(file_type='stl_ascii');(S/'poc85-build-plate.stl').write_bytes(_t.encode()if isinstance(_t,str)else _t)
chk=trimesh.load(S/'poc85-build-plate.stl');want=sum(float(m.volume)for m in ms)
gapmin=min(max(max(a[1][i]-b[2][i],b[1][i]-a[2][i])for i in(0,1))for i_,a in enumerate(bx)for b in bx[i_+1:])
deck_m=trimesh.load(S/'poc85-deck.stl')
chir_single,rec_single,err_single=check_deck_chirality(deck_m.vertices)
# Extract deck region from concatenated build plate
dx0,dy0=PLATE['deck'][0];bp_v=chk.vertices
bp_deck_v=bp_v[(bp_v[:,0]>=dx0-0.1)&(bp_v[:,0]<=dx0+37.3)&(bp_v[:,1]>=dy0-0.1)&(bp_v[:,1]<=dy0+37.1)]
chir_plate,rec_plate,err_plate=check_deck_chirality(bp_deck_v,deck_origin)
deck_chirality_ok=chir_single and chir_plate
pl={'file':'poc85-build-plate.stl','parts':len(ms),'volume_cm3':round(float(chk.volume)/1000,2),'sum_of_parts_cm3':round(want/1000,2),
 'size_mm':[round(float(x),1)for x in chk.extents],'min_gap_between_parts_mm':round(float(gapmin),1),
 'deck_chirality_ok':deck_chirality_ok,'deck_single_err_mm':err_single,'deck_plate_err_mm':err_plate}
pl['ok']=abs(float(chk.volume)-want)<0.001*want and len(ms)==sum(PARTS[n][1]for n in PLATE_PARTS)and gapmin>=2.0 and deck_chirality_ok and all(chk.bounds[0][i]>=-1e-3 and chk.bounds[1][i]<=BED[i]for i in range(3))
out['build_plate']=pl;out['all_ok']=out['all_ok']and pl['ok']
(M/'print-check.json').write_text(json.dumps(out,indent=1)+'\n')
print('OK ' if pl['ok']else 'BAD','build plate',pl)
for r in res:print('OK ' if r['ok']else 'BAD',f"{r['part']:11s} x{r['copies']} {r['size_mm']} {r['petg_g']} g contact {r['bed_contact_mm2']} steep {r['steep_overhang_mm2']} bridges {r['bridges']} widest {r['widest_bridge_mm']} thin {len(r['thin_features'])} support-bad {sum(x['bad']for x in r['layer_support'])} near {len(r['near_features'])} slices {r['slices_ok']} bodies {r['bodies']}/{r['bodies_expected']} watertight {r['watertight']} on_bed {r['on_bed']}")
print('all_ok',out['all_ok'],'PETG total',tot,'g')
sys.exit(0 if out['all_ok'] else 1)
