import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v78 PoC (printed parts as v77): export every printed part in its PRINT orientation and check it can be printed without supports.
Per part: closed mesh, lowest point on the bed (z=0), fits a 220 x 220 x 250 mm bed, enough bed contact,
no down-facing surface steeper than 45 deg off the bed, and every flat down-facing area (a bridge) spans
<= 15 mm in its narrow direction. There is no slicer on this machine: this is a geometry check, not a slice.
Writes mechanical/v78-poc-kablo-yollari/print-check.json and the STLs in stl/."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,subprocess
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v78-poc-kablo-yollari';scad=M/'poc78.scad';S=M/'stl';S.mkdir(exist_ok=True)
OPENSCAD=os.environ.get('OPENSCAD','/tmp/rehber-build-tools/kicad/usr/bin/openscad')
_K=Path(OPENSCAD).parents[1]
ENV={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':f"{_K}/lib:{_K}/lib/x86_64-linux-gnu:"+os.environ.get('LD_LIBRARY_PATH','')}
BED=(220,220,250);BRIDGE_MAX=15.0;CONTACT_MIN=40.0
PARTS={'base':(['-D','part="base"'],1),'lid-dev':(['-D','part="lid"','-D','lid_type="dev"'],1),
 'lid-closed':(['-D','part="lid"','-D','lid_type="closed"'],1),'hood':(['-D','part="hood"'],2),   # one hood per lid
 'drum':(['-D','part="drum"'],1),'caps':(['-D','part="caps"'],1),'shelf':(['-D','part="shelf"'],1),'deck':(['-D','part="deck"'],1),'keyplate':(['-D','part="keyplate"'],1)}
def export(name):
    f=S/f'poc78-{name}.stl';f.unlink(missing_ok=True)
    q=subprocess.run([OPENSCAD,'-o',str(f),*PARTS[name][0],str(scad)],capture_output=True,text=True,env=ENV,timeout=1800)
    assert q.returncode==0 and f.exists(),f'{name}: OpenSCAD failed: '+(q.stdout+q.stderr)[-800:]
    return name,f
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
    r={'part':name,'copies':PARTS[name][1],'watertight':bool(m.is_watertight),'volume_cm3':round(float(m.volume)/1000,2),'petg_g':round(float(m.volume)/1000*1.27,1),
     'size_mm':[round(float(x),1)for x in ext],'on_bed':abs(zmin)<1e-3,'fits_bed':all(ext[i]<=BED[i]for i in range(3)),
     'bed_contact_mm2':round(float(a[bed].sum()),1),'steep_overhang_mm2':round(float(a[steep].sum()),2),
     'bridges':len(bridges),'widest_bridge_mm':worst}
    r['ok']=(r['watertight']and r['on_bed']and r['fits_bed']and r['bed_contact_mm2']>=CONTACT_MIN
             and r['steep_overhang_mm2']<1.0 and worst<=BRIDGE_MAX)
    return r
with ThreadPoolExecutor(max_workers=6)as ex:files=list(ex.map(export,PARTS))
res=[check(n,f)for n,f in files]
tot=round(sum(r['petg_g']*r['copies']for r in res),1)
out={'status':'V78_POC_PRINT_CHECK','all_ok':all(r['ok']for r in res),'parts':res,'petg_total_g':tot,
 'rules':{'bed_mm':BED,'max_bridge_mm':BRIDGE_MAX,'max_overhang_deg_from_vertical':45,'min_bed_contact_mm2':CONTACT_MIN},
 'note':'geometry check without a slicer; slice once and look at the preview before printing','physical_test':False}
(M/'print-check.json').write_text(json.dumps(out,indent=1)+'\n')
for r in res:print('OK ' if r['ok']else 'BAD',f"{r['part']:11s} x{r['copies']} {r['size_mm']} {r['petg_g']} g contact {r['bed_contact_mm2']} steep {r['steep_overhang_mm2']} bridges {r['bridges']} widest {r['widest_bridge_mm']} watertight {r['watertight']} on_bed {r['on_bed']}")
print('all_ok',out['all_ok'],'PETG total',tot,'g')
