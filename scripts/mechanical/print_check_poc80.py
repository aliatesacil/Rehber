import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v80 PoC (lid lip, shelf pin holes changed from v79; adds a thin-feature scan): export every printed part in its PRINT orientation and check it can be printed without supports.
Per part: closed mesh, lowest point on the bed (z=0), fits a 220 x 220 x 250 mm bed, enough bed contact,
no down-facing surface steeper than 45 deg off the bed, and every flat down-facing area (a bridge) spans
<= 15 mm in its narrow direction. There is no slicer on this machine: this is a geometry check, not a slice.
Writes mechanical/v80-poc-baski-oncesi/print-check.json and the STLs in stl/."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,subprocess
import numpy as np,trimesh
from shapely.geometry import LineString
from shapely.ops import polygonize,unary_union
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v80-poc-baski-oncesi';scad=M/'poc80.scad';S=M/'stl';S.mkdir(exist_ok=True)
OPENSCAD=os.environ.get('OPENSCAD','/tmp/rehber-build-tools/kicad/usr/bin/openscad')
_K=Path(OPENSCAD).parents[1]
ENV={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':f"{_K}/lib:{_K}/lib/x86_64-linux-gnu:"+os.environ.get('LD_LIBRARY_PATH','')}
BED=(220,220,250);BRIDGE_MAX=15.0;CONTACT_MIN=40.0
PARTS={'base':(['-D','part="base"'],1),'lid-dev':(['-D','part="lid"','-D','lid_type="dev"'],1),
 'lid-closed':(['-D','part="lid"','-D','lid_type="closed"'],1),'hood':(['-D','part="hood"'],2),   # one hood per lid
 'drum':(['-D','part="drum"'],1),'caps':(['-D','part="caps"'],1),'shelf':(['-D','part="shelf"'],1),'deck':(['-D','part="deck"'],1),'keyplate':(['-D','part="keyplate"'],1)}
def export(name):
    f=S/f'poc80-{name}.stl';f.unlink(missing_ok=True)
    q=subprocess.run([OPENSCAD,'-o',str(f),*PARTS[name][0],str(scad)],capture_output=True,text=True,env=ENV,timeout=1800)
    assert q.returncode==0 and f.exists(),f'{name}: OpenSCAD failed: '+(q.stdout+q.stderr)[-800:]
    return name,f
THIN_R=0.21   # v80: a feature narrower than ~0.42 mm (one 0.4 mm nozzle line) vanishes under opening with this radius
def thin_scan(m):
    """slice every 0.2 mm layer; report regions that a 0.42 mm line cannot fill (slivers the slicer drops or prints badly)"""
    hits=[];seen=set()
    for z in np.arange(0.1,float(m.bounds[1][2]),0.2):
        segs=trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,z])
        if len(segs)==0:continue
        polys=list(polygonize(unary_union([LineString(s_[:,:2])for s_ in segs])))
        if not polys:continue
        P=polys[0]
        for q in polys[1:]:P=P.symmetric_difference(q)   # even-odd: holes stay holes
        P=P.buffer(0);t=P.difference(P.buffer(-THIN_R,join_style=2).buffer(THIN_R,join_style=2))
        for g in getattr(t,'geoms',[t]):
            if g.is_empty or g.area<0.03:continue    # sharp-corner residue of the opening is far below this
            b=[round(float(x),2)for x in g.bounds];k=(round(b[0]),round(b[1]))
            if k in seen:continue
            seen.add(k);hits.append({'z':round(float(z),1),'area_mm2':round(float(g.area),3),'bounds_xy':b})
    return hits
BODIES={'caps':2}   # v80: separate solids each part must have (two caps on one plate); everything else is one body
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
    thin=thin_scan(m)
    r={'part':name,'copies':PARTS[name][1],'watertight':bool(m.is_watertight),'volume_cm3':round(float(m.volume)/1000,2),'petg_g':round(float(m.volume)/1000*1.27,1),
     'size_mm':[round(float(x),1)for x in ext],'on_bed':abs(zmin)<1e-3,'fits_bed':all(ext[i]<=BED[i]for i in range(3)),
     'bed_contact_mm2':round(float(a[bed].sum()),1),'steep_overhang_mm2':round(float(a[steep].sum()),2),
     'bridges':len(bridges),'widest_bridge_mm':worst,'thin_features':thin,'bodies':bodies(m),'bodies_expected':BODIES.get(name,1)}
    r['ok']=(r['watertight']and r['on_bed']and r['fits_bed']and r['bed_contact_mm2']>=CONTACT_MIN
             and r['steep_overhang_mm2']<1.0 and worst<=BRIDGE_MAX and not thin and r['bodies']==r['bodies_expected'])
    return r
with ThreadPoolExecutor(max_workers=6)as ex:files=list(ex.map(export,PARTS))
res=[check(n,f)for n,f in files]
tot=round(sum(r['petg_g']*r['copies']for r in res),1)
out={'status':'V80_POC_PRINT_CHECK','all_ok':all(r['ok']for r in res),'parts':res,'petg_total_g':tot,
 'rules':{'thin_feature_mm':2*THIN_R,'bed_mm':BED,'max_bridge_mm':BRIDGE_MAX,'max_overhang_deg_from_vertical':45,'min_bed_contact_mm2':CONTACT_MIN},
 'note':'geometry check without a slicer; slice once and look at the preview before printing','physical_test':False}
# v79: the one-plate file. v76..v78 made it with an OpenSCAD union of the re-imported STLs, which silently dropped the base
# (CGAL rejects that mesh): their plate held 14 of 41 cm3. Here the part meshes are joined as they are and the result is checked.
PLATE={'base':[(13,8)],'lid-dev':[(100,8)],'lid-closed':[(8,82)],'hood':[(100,99.4),(100,125.4)],'drum':[(152,88)],'caps':[(138,82)],
 'shelf':[(165,130)],'deck':[(60,140)],'keyplate':[(87.8,101.8)]}
assert all(len(PLATE[n])==PARTS[n][1]for n in PARTS)
ms=[];bx=[]
for n,f in files:
    for x,y in PLATE[n]:
        m=trimesh.load(f);m.apply_translation([x,y,0]);ms.append(m);bx.append((n,m.bounds[0][:2],m.bounds[1][:2]))
plate=trimesh.util.concatenate(ms);_t=plate.export(file_type='stl_ascii');(S/'poc80-build-plate.stl').write_bytes(_t.encode()if isinstance(_t,str)else _t)
chk=trimesh.load(S/'poc80-build-plate.stl');want=sum(float(m.volume)for m in ms)
gapmin=min(max(max(a[1][i]-b[2][i],b[1][i]-a[2][i])for i in(0,1))for i_,a in enumerate(bx)for b in bx[i_+1:])
pl={'file':'poc80-build-plate.stl','parts':len(ms),'volume_cm3':round(float(chk.volume)/1000,2),'sum_of_parts_cm3':round(want/1000,2),
 'size_mm':[round(float(x),1)for x in chk.extents],'min_gap_between_parts_mm':round(float(gapmin),1)}
pl['ok']=abs(float(chk.volume)-want)<0.001*want and len(ms)==sum(c for _,c in PARTS.values())and gapmin>=2.0 and all(chk.bounds[0][i]>=-1e-3 and chk.bounds[1][i]<=BED[i]for i in range(3))
out['build_plate']=pl;out['all_ok']=out['all_ok']and pl['ok']
(M/'print-check.json').write_text(json.dumps(out,indent=1)+'\n')
print('OK ' if pl['ok']else 'BAD','build plate',pl)
for r in res:print('OK ' if r['ok']else 'BAD',f"{r['part']:11s} x{r['copies']} {r['size_mm']} {r['petg_g']} g contact {r['bed_contact_mm2']} steep {r['steep_overhang_mm2']} bridges {r['bridges']} widest {r['widest_bridge_mm']} thin {len(r['thin_features'])} bodies {r['bodies']}/{r['bodies_expected']} watertight {r['watertight']} on_bed {r['on_bed']}")
print('all_ok',out['all_ok'],'PETG total',tot,'g')
