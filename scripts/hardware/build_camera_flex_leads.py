import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Prospective custom camera-tail geometry. No stock camera fit or copper routing."""
from pathlib import Path
import math,json,hashlib
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v24-flex-leads';O=R/'hardware/v10/research/camera-flex-leads';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
parent=R/'hardware/v10/research/dynamic-flex-spiral/screen.json';old=json.loads(parent.read_text());outputs=[]
def export(name,mesh):
 assert mesh.is_watertight and mesh.is_winding_consistent
 if mesh.volume<0:mesh.invert()
 assert mesh.volume>0 and(mesh.area_faces>1e-12).all()
 p=M/'stl'/(name+'.stl');mesh.export(p);outputs.append({'part':name,'path':str(p.relative_to(R)),'SHA256':sha(p),'bounds_mm':mesh.bounds.tolist(),'volume_mm3':float(mesh.volume)})
# Existing constant-length curve, rigidly rotated247.5deg about hinge X.
phase=math.radians(247.5);tf=trimesh.transformations.rotation_matrix(phase,[1,0,0],[0,25.1,6.35])
for row in old['meshes']:
 p=R/row['path'];assert sha(p)==row['SHA256'];m=trimesh.load_mesh(p);m.apply_transform(tf);export('dynamic_'+str(row['angle_deg']).replace('.','p'),m)

def ribbon(name,points,widths,thicknesses,widthVectors,endTangents):
 points=np.array(points);ww=np.array(widthVectors);t=np.gradient(points,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];t[0]=endTangents[0];t[-1]=endTangents[1]
 nn=np.cross(t,ww);nn/=np.linalg.norm(nn,axis=1)[:,None];vertices=[]
 for p,w,h,wv,nv in zip(points,widths,thicknesses,ww,nn):
  for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:vertices.append(p+a*w/2*wv+b*h/2*nv)
 faces=[]
 for i in range(len(points)-1):
  for j in range(4):
   a=4*i+j;b=4*i+(j+1)%4;faces.extend([[a,b,b+4],[a,b+4,a+4]])
 faces.extend([[0,2,1],[0,3,2]]);n=4*(len(points)-1);faces.extend([[n,n+1,n+2],[n,n+2,n+3]])
 mesh=trimesh.Trimesh(vertices=vertices,faces=faces,process=True);export(name,mesh)
 return float(np.linalg.norm(np.diff(points,axis=0),axis=1).sum())

# Moving lead, in the camera's closed local frame. Normal folds in YZ,
# followed by a planar curved L outline; the latter is manufactured in-plane.
P=[];W=[]
def add(point,width=[1,0,0]):
 if P and np.linalg.norm(np.array(P[-1])-point)<1e-8:return
 P.append(point);W.append(width)
for phi in np.linspace(math.radians(135),0,181):add([28.45,25.1+1.5*math.cos(phi),6.35+1.5*math.sin(phi)])
for z in np.linspace(6.35,5.85,33):add([28.45,26.6,z])
for phi in np.linspace(math.pi,1.5*math.pi,121):add([28.45,28.1+1.5*math.cos(phi),5.85+1.5*math.sin(phi)])
for y in np.linspace(28.1,28.65,33):add([28.45,y,4.35])
for phi in np.linspace(math.pi,math.pi/2,181):add([32.45+4*math.cos(phi),28.65+4*math.sin(phi),4.35],[-math.cos(phi),-math.sin(phi),0])
for x in np.linspace(32.45,36.7,65):add([x,32.65,4.35],[0,-1,0])
movelen=ribbon('moving_lead',P,[6.5]*len(P),[.1]*len(P),W,[[0,math.sqrt(.5),math.sqrt(.5)],[1,0,0]])
# Fixed lead: top-front outer anchor -> controlled downward fold -> flat tail.
P=[];W=[];psi0=math.radians(-112.5);startY=25.1+2.7*math.cos(math.radians(157.5));startZ=6.35+2.7*math.sin(math.radians(157.5));cy=startY-1.5*math.sin(psi0);cz=startZ+1.5*math.cos(psi0)
for psi in np.linspace(psi0,-math.pi/2,61):add([28.45,cy+1.5*math.sin(psi),cz-1.5*math.cos(psi)])
y0=P[-1][1]
for z in np.linspace(P[-1][2],4.75,65):add([28.45,y0,z])
for phi in np.linspace(math.pi,1.5*math.pi,121):add([28.45,y0+1.5+1.5*math.cos(phi),4.75+1.5*math.sin(phi)])
for y in np.linspace(P[-1][1],24.5,33):add([28.45,y,3.25])
widths=[6.5]*len(P);thicknesses=[.1]*len(P)
# Flat custom fanout; contact plane3.25 is a PROJECT datum, not Molex Z proof.
for u in np.linspace(0,1,81)[1:]:
 s=u*u*(3-2*u);P.append([28.45+(30.5-28.45)*s,24.5+2.5*u,3.25]);W.append([1,0,0]);widths.append(6.5+6*s);thicknesses.append(.1)
for y in np.linspace(27,29,65)[1:]:P.append([30.5,y,3.25]);W.append([1,0,0]);widths.append(12.5);thicknesses.append(.3)
fixedlen=ribbon('fixed_lead',P,widths,thicknesses,W,[[0,math.cos(psi0),math.sin(psi0)],[0,1,0]])
# Prospective rigid head and connector reserve; maximum assembled dimensions,
# slot/contacts, exact SKU and remaining camera electronics are NOT qualified.
head=trimesh.creation.box(extents=[8,8,5.3],transform=trimesh.transformations.translation_matrix([40.7,32.65,6.8]));export('head_nominal',head)
connector=trimesh.creation.box(extents=[14.554,4.904,1.1],transform=trimesh.transformations.translation_matrix([30.5,29.452,3.3]));export('connector_reserve',connector)
files=[Path(__file__),parent]+[R/r['path']for r in old['meshes']]
result={'status':'CUSTOM_CAMERA_FPC_LEADS_GEOMETRY_CANDIDATE','dynamic_neutral_length_mm':old['neutral_length_mm'],'phase_rotation_from_v23_deg':247.5,'moving_lead_polygon_length_mm':movelen,'fixed_lead_polygon_length_mm':fixedlen,'nominal_fixed_tail_contact_plane_Z_mm_PROJECT_NOT_VERIFIED':3.25,'nominal_rigid_head_mm':[8,8,5.3],'nominal_head_origin_mm':[36.7,28.65,4.15],'head_full_SKU_maximums_and_other_camera_components_qualified':False,'stock_camera_tail_reused':False,'custom_tail_supplier_accepted':False,'24_conductor_copper_return_paths_and_contacts_routed':False,'all_geometry_not_a_released_mating_interface':True,'area_credit_applied_mm2':0,'physical_test':False,'goal_complete':False,'parts':outputs,'source_sha256':{str(p.relative_to(R)):sha(p)for p in files}}
(O/'screen.json').write_text(json.dumps(result,indent=2)+'\n');print('Exported',len(outputs),'parts; moving/fixed lead lengths:',movelen,fixedlen)
