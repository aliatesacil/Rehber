"""Printed parts (real meshes from poc82.scad) and recognisable module models placed by the CAD's own numbers.
The module models are drawings: each one stays inside its CAD envelope, details are representative."""
import os,re,json,numpy as np,trimesh
from pathlib import Path
from render import Item,unit
MESH=Path(os.environ.get('REHBER_GUIDE_CACHE','/tmp/rehber-guide-poc82'))/'mesh'
C={}
def load_constants(path):
    for m in re.finditer(r'ECHO: "C", "(\w+)", (.*)',Path(path).read_text()):
        try:C[m.group(1)]=json.loads(m.group(2))
        except Exception:pass
load_constants(MESH/'const.echo')
class K:pass
for k,v in C.items():setattr(K,k,np.array(v,float) if isinstance(v,list) and k not in('WIRES','WIRE_NAMES') else v)
_cache={}
def mesh(n):
    if n not in _cache:_cache[n]=trimesh.load(MESH/f'{n}.stl').triangles.astype(np.float32)
    return _cache[n]
# ---- colours ----
CASE=(.83,.86,.89);INNER=(.90,.90,.86);AMBER=(.97,.68,.24);LID=(.80,.84,.88)
PCB_BLUE=(.16,.38,.67);PCB_GRN=(.13,.45,.32);PCB_BLK=(.20,.21,.24);PCB_PUR=(.36,.27,.55);PCB_RED=(.70,.20,.20);METAL=(.80,.82,.84);GOLD=(.86,.71,.33);BLACK=(.17,.17,.19);WHITE=(.94,.94,.92);PERF=(.74,.58,.36);CHIP=(.22,.22,.25);TAN=(.83,.75,.60)
# ---- primitives: each returns (tri, colour) ----
def box(p,s,c):
    m=trimesh.creation.box(s);m.apply_translation(np.asarray(p,float)+np.asarray(s,float)/2);return(m.triangles,c)
def cyl(a,b,r,c,n=40):
    a,b=np.asarray(a,float),np.asarray(b,float);m=trimesh.creation.cylinder(r,segment=[a,b],sections=n);return(m.triangles,c)
def ring(a,b,ro,ri,c,n=40):
    m=trimesh.creation.annulus(ri,ro,np.linalg.norm(np.subtract(b,a)),sections=n);d=unit(np.subtract(b,a));m.apply_transform(trimesh.geometry.align_vectors([0,0,1],d));m.apply_translation((np.asarray(a)+np.asarray(b))/2);return(m.triangles,c)
def rbox(p,s,r,c,n=8):
    q=[]
    for cx,cy,a0 in((s[0]-r,r,-90),(s[0]-r,s[1]-r,0),(r,s[1]-r,90),(r,r,180)):
        for k in range(n+1):a=np.radians(a0+90*k/n);q.append([p[0]+cx+r*np.cos(a),p[1]+cy+r*np.sin(a)])
    return poly(q,p[2],s[2],c)
def poly(pts,z0,h,c):
    P=np.array(pts,float);area=sum(P[i-1][0]*P[i][1]-P[i][0]*P[i-1][1] for i in range(len(P)))   # convex outline, extruded
    if area<0:P=P[::-1]
    lo=np.c_[P,np.full(len(P),z0)];hi=np.c_[P,np.full(len(P),z0+h)];t=[]
    for k in range(1,len(P)-1):t+=[[hi[0],hi[k],hi[k+1]],[lo[0],lo[k+1],lo[k]]]
    for k in range(len(P)):
        j=(k+1)%len(P);t+=[[lo[k],lo[j],hi[j]],[lo[k],hi[j],hi[k]]]
    return(np.array(t),c)
def round_path(pts,rad=1.2,n=6):
    pts=[np.asarray(p,float) for p in pts];o=[pts[0]]
    for i in range(1,len(pts)-1):
        a,b,c=pts[i-1],pts[i],pts[i+1];d1,d2=np.linalg.norm(a-b),np.linalg.norm(c-b)
        if d1<1e-6 or d2<1e-6:continue
        k=min(rad,d1*.45,d2*.45);p,q=b+(a-b)/d1*k,b+(c-b)/d2*k
        for t in np.linspace(0,1,n):o.append((1-t)**2*p+2*t*(1-t)*b+t*t*q)
    o.append(pts[-1]);return np.array(o)
def outward(t):
    v=np.einsum('ij,ij->i',t[:,0]-t.reshape(-1,3).mean(0),np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).sum()
    return t if v>=0 else t[:,::-1]
def tube(pts,r,c,rad=1.2,n=12):
    P=round_path(pts,rad);tri=[];prev=None
    T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-12
    u=np.cross(T[0],[0,0,1.]);u=u if np.linalg.norm(u)>1e-3 else np.cross(T[0],[0,1.,0]);u=unit(u)
    for p,t in zip(P,T):
        u=unit(u-t*np.dot(u,t));v=np.cross(t,u);a=np.linspace(0,2*np.pi,n,endpoint=False)
        R=p+r*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*v)
        if prev is not None:
            for k in range(n):
                k2=(k+1)%n;tri.append([prev[k],R[k2],prev[k2]][::-1]);tri.append([prev[k],R[k],R[k2]][::-1])
        prev=R
        if len(tri)==0:first=R
    for k in range(1,n-1):tri.append([first[0],first[k+1],first[k]][::-1]);tri.append([prev[0],prev[k],prev[k+1]][::-1])
    return(outward(np.array(tri)),c)
def strip(pts,w,t,c,ax=(1,0,0)):
    """flat ribbon: pts centre line, width w along ax, thickness t"""
    P=np.array(pts,float);ax=unit(ax);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-12;N=np.cross(ax,T)
    L0,R0=P-ax*w/2+N*t/2,P+ax*w/2+N*t/2;L1,R1=P-ax*w/2-N*t/2,P+ax*w/2-N*t/2;q=[]
    def quad(a,b,c_,d):q.extend([[a,b,c_],[a,c_,d]])
    for i in range(len(P)-1):
        quad(L0[i],R0[i],R0[i+1],L0[i+1]);quad(L1[i+1],R1[i+1],R1[i],L1[i]);quad(L0[i+1],L1[i+1],L1[i],L0[i]);quad(R0[i],R1[i],R1[i+1],R0[i+1])
    quad(L0[0],L1[0],R1[0],R0[0]);quad(L0[-1],R0[-1],R1[-1],L1[-1]);return(outward(np.array(q)),c)
def pins(x0,y,z0,n,ax=0,p=2.54,h=2.0,c=GOLD):
    o=[]
    for k in range(n):
        q=np.array([x0,y],float);q[ax]+=k*p;o.append(box([q[0]-.32,q[1]-.32,z0],[.64,.64,h],c))
    return o
def holes(x0,y0,z,nx,ny,c=(.55,.40,.22),r=.5,p=2.54):
    return[cyl([x0+i*p,y0+j*p,z-.02],[x0+i*p,y0+j*p,z+.03],r,c,14) for i in range(nx) for j in range(ny)]
# ---- modules ----
def bat():
    p,s=K.BAT_P,K.BAT_S
    return[rbox([p[0],p[1],p[2]],[s[0],s[1],s[2]],1.6,(.78,.80,.84)),box([p[0]+.6,p[1]+.05,p[2]+.6],[s[0]-1.2,2.6,s[2]-.5],(.88,.66,.20)),
      box([p[0]+5,p[1]+10,p[2]+s[2]-.02],[15,16,.06],(.93,.94,.96)),
      tube([[p[0]+2.2,p[1]+.6,5.2],[p[0]+2.0,p[1]-.2,5.6],[40.6,21.2,6.0],[40.5,25,6.2],[40.5,32,6.4]],.55,(.82,.12,.12)),
      tube([[p[0]+3.8,p[1]+.6,4.0],[p[0]+3.0,p[1]-.2,4.0],[40.4,20.6,4.2],[40.4,25,4.4],[40.4,32,4.6]],.55,(.10,.10,.12))]
MB_PIN_Y=[K.BRD_P[1]+K.BRD_S[1]-5-k*2.54 for k in range(8)]   # 5V/3V3 end at the back
MB_XL,MB_XR=K.BRD_P[0]+K.BRD_S[0]/2-11.43,K.BRD_P[0]+K.BRD_S[0]/2+11.43
def mb(joints=True):
    p,s=K.BRD_P,K.BRD_S;z=p[2];o=[rbox([p[0],p[1],z],[s[0],s[1],1.6],1.0,PCB_BLK)]
    for x in(MB_XL,MB_XR):
        o.append(box([x-1.25,MB_PIN_Y[-1]-1.27,z+1.6],[2.5,8*2.54,8.5],(.14,.14,.16)))
        for y in MB_PIN_Y:
            o.append(box([x-.45,y-.45,z+10.08],[.9,.9,.04],GOLD))
            if joints:m=trimesh.creation.cone(.95,1.4,sections=14);m.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0]));m.apply_translation([x,y,z]);o.append((m.triangles,METAL))
    ux=K.USB_X;yb=p[1]+s[1]
    o+=[box([ux-3.8,yb-5.4,z+1.6],[7.6,5.6,2.6],METAL),box([ux-3.1,yb+.15,z+1.95],[6.2,.12,1.8],BLACK),
        box([ux-2,p[1]+18,z+1.6],[4,10,1.5],CHIP),box([ux-11.5+3.2,yb-5.2,z+1.6],[3,4,1.8],METAL),box([ux+5.2,yb-5.2,z+1.6],[3,4,1.8],METAL),box([ux-3.2,p[1]+9,z+1.6],[6.4,3.6,1.6],CHIP)]
    return o
def esp():
    p,s=K.BRD_P,K.BRD_S;z0=p[2]+K.MB_H;zt=24.0;o=[rbox([p[0],p[1],zt-1.0],[s[0],s[1],1.0],1.0,(.15,.16,.19))]
    for x in(MB_XL,MB_XR):
        o.append(box([x-1.25,MB_PIN_Y[-1]-1.27,z0+.02],[2.5,8*2.54,2.36],(.14,.14,.16)));o+=[box([x-.32,y-.32,z0-5.5],[.64,.64,9.6],GOLD) for y in MB_PIN_Y]
    cx=p[0]+s[0]/2
    o+=[box([cx-8,p[1]+14.5,zt-4.2],[16,18,3.2],METAL),box([cx-9,p[1]+32.5,zt-2.0],[18,7.4,1.0],(.12,.13,.15))]   # ESP32-S below
    o+=[box([cx-7,p[1]+.1,zt],[14,14.6,1.9],METAL),box([cx-6,p[1]-.05,zt+.35],[12,.2,1.0],BLACK)]   # microSD at the front
    ym=K.SOCK[1]
    o+=[box([cx-8.6,ym-.2,zt],[17.2,4.6,1.5],(.88,.87,.80)),box([cx-7.8,ym-1.4,zt+.9],[15.6,1.6,1.0],(.16,.16,.18)),box([cx-8.6,ym+4.4,zt],[17.2,.9,1.8],(.70,.69,.63))]   # camera socket, mouth to the front
    o+=[box([p[0]+2.0,p[1]+2.2,zt],[3.4,3.4,.9],(.95,.92,.62)),box([cx-6.5,ym+7.5,zt],[7,5,1.2],CHIP),box([cx+3.5,ym+7.5,zt],[4.5,4.5,1.4],CHIP)]
    return o
def erm():
    c=K.ERM_C;z=K.FLOOR
    return[cyl([*c,z],[*c,z+K.ERM_H],K.ERM_D/2,(.75,.77,.80)),cyl([*c,z+K.ERM_H],[*c,z+K.ERM_H+.06],3.4,(.62,.64,.68)),
      tube([[c[0]+.8,c[1]+4.6,z+1.4],[c[0]+.8,c[1]+6.0,z+1.4],[c[0]+.4,c[1]+7.6,z+1.2]],.4,(.82,.12,.12)),tube([[c[0]-.8,c[1]+4.6,z+1.4],[c[0]-.8,c[1]+6.0,z+1.4],[c[0]-1.2,c[1]+7.6,z+1.2]],.4,(.12,.22,.65))]
def ppg():
    p,s=K.PPG_P,K.PPG_S;cx,cy=p[0]+s[0]/2,p[1]+s[1]/2
    o=[box([p[0],p[1],3.1],[s[0],s[1],1.6],(.16,.34,.66)),box([cx-2.8,cy-1.65,1.65],[5.6,3.3,1.45],(.12,.12,.14)),box([cx-1.9,cy-.9,1.6],[1.3,1.8,.06],(.75,.1,.1)),box([cx+.5,cy-.9,1.6],[1.3,1.8,.06],(.3,.3,.34)),box([cx-8.5,cy-2,4.7],[4,3,.9],CHIP),box([cx+4,cy-4,4.7],[3,2.4,.8],CHIP)]
    o+=[cyl([cx-3.81+k*2.54,p[1]+s[1]-1.4,4.7],[cx-3.81+k*2.54,p[1]+s[1]-1.4,4.76],.8,GOLD,18) for k in range(4)]
    return o
def lying_cap(a,b,r,c=(.16,.22,.42)):
    a,b=np.asarray(a,float),np.asarray(b,float);d=unit(b-a);return[cyl(a,b,r,c),cyl(b,b+d*.06,r*.85,METAL),cyl(a+d*.2,a+d*.9,r*1.005,(.80,.82,.86)),cyl(a-d*2.0+np.array([0,0,1.2]),a+np.array([0,0,1.2]),.28,METAL,12),cyl(a-d*2.0-np.array([0,0,1.2]),a-np.array([0,0,1.2]),.28,METAL,12)]
def reg():
    p,s=K.REG_P,K.REG_S;cp,cs=K.REG_CAP_P,K.REG_CAP_S;z=p[2]
    o=[box(p,[s[0],s[1],1.6],PERF)]+holes(p[0]+1.4,p[1]+1.7,z+1.6,7,5)
    o+=[box([p[0]+.9,p[1]+1.0,z+3.2],[8.6,10.8,1.0],PCB_GRN),box([p[0]+2.9,p[1]+4.2,z+4.2],[3.9,4.9,1.5],CHIP)]+[box([p[0]+1.2+dx,p[1]+1.6+k*2.54,z+1.6],[.7,.7,1.7],GOLD) for dx in(0,7.2) for k in range(4)]
    o+=[cyl([cp[0]+3.95,cp[1]+.9,z+1.6+3.95+.3],[cp[0]+3.95,cp[1]+12.4,z+1.6+3.95+.3],3.9,(.16,.22,.42)),cyl([cp[0]+3.95,cp[1]+12.4,z+5.85],[cp[0]+3.95,cp[1]+12.46,z+5.85],3.3,METAL),cyl([cp[0]+3.95,cp[1]+1.3,z+5.85],[cp[0]+3.95,cp[1]+2.0,z+5.85],3.93,(.80,.82,.86))]
    return o
def bst():
    p,s=K.BST_P,K.BST_S;z=p[2]
    return[box([p[0],p[1],z+.1],[s[0],s[1],1.4],(.13,.15,.19)),cyl([p[0]+5.2,p[1]+7.4,z+1.5],[p[0]+5.2,p[1]+7.4,z+5.4],3.1,(.28,.28,.31)),cyl([p[0]+5.2,p[1]+7.4,z+5.4],[p[0]+5.2,p[1]+7.4,z+5.5],2.0,(.45,.45,.48)),box([p[0]+1.0,p[1]+2.6,z+1.5],[2.4,1.6,1.1],CHIP),box([p[0]+6.0,p[1]+2.4,z+1.5],[3.2,1.9,1.4],(.80,.62,.25))]+[cyl([p[0]+2.7+k*2.54,p[1]+1.1,z+1.5],[p[0]+2.7+k*2.54,p[1]+1.1,z+1.56],.75,GOLD,16) for k in range(3)]
def sw(lever=0.0):
    p,s=K.SW_P,K.SW_S;o=[box(p,[5.6,s[1],s[2]],(.16,.17,.19)),box([p[0]+5.6,p[1]+.2,p[2]+.2],[.8,s[1]-.4,s[2]-.4],METAL)]
    o.append(box([p[0]+6.3,p[1]+s[1]/2-1.3,p[2]+s[2]/2-1.75+lever],[4.6,2.6,3.5],(.92,.92,.90)))
    for k in(-2.6,0,2.6):o+=[box([p[0]-1.0,p[1]+2.4,p[2]+s[2]/2+k-.35],[1.05,s[1]-2.4+2.6,.7],METAL)]
    return o
def drv():
    p,s=K.DRV_P,K.DRV_S
    return[rbox([p[0]+.3,p[1]+.9,p[2]+.6],[4.8,6.6,14.2],1.6,(.12,.12,.14)),tube([[p[0]+2.7,p[1]+5.5,p[2]+1],[p[0]+2.7,p[1]+7.2,p[2]],[p[0]+3.4,p[1]+9.6,p[2]-1.2]],.4,(.15,.5,.25))]
def chg():
    p,s=K.CHG_P,K.CHG_S;z=p[2]+1.9
    return[box([p[0],p[1],z],[s[0],s[1],1.0],PCB_BLUE),box([p[0]+s[0]/2-4.5,p[1]+s[1]-6.6,z+1.0],[9,7.0-.3,3.0],METAL),box([p[0]+6,p[1]+12,z+1.0],[4,5,1.6],CHIP),box([p[0]+2,p[1]+6,z+1.0],[3,3,1.2],CHIP),box([p[0]+10,p[1]+6,z+1.0],[4.5,3,1.2],CHIP),box([p[0]+12.4,p[1]+13,z+1.0],[1.3,2.1,.55],(.10,.10,.11))]+[cyl([p[0]+1.7+k*4.5,p[1]+1.6,z+1.0],[p[0]+1.7+k*4.5,p[1]+1.6,z+1.06],1.0,GOLD,18) for k in range(4)]+[cyl([p[0]+x,p[1]+s[1]-1.8,z+1.0],[p[0]+x,p[1]+s[1]-1.8,z+1.06],.9,GOLD,18) for x in(1.7,s[0]-1.7)]
def acc():
    p,s=K.ACC_P,K.ACC_S;z=p[2]+2.2
    return[box([p[0],p[1],z],[s[0],s[1],1.4],(.12,.30,.60)),box([p[0]+7.2,p[1]+8.5,z+1.4],[4,4,.95],CHIP),box([p[0]+11.5,p[1]+14,z+1.4],[1.6,2.9,1.1],CHIP),box([p[0]+6.4,p[1]+15,z+1.4],[2.2,1.4,.8],(.80,.62,.25))]+[cyl([p[0]+1.5,p[1]+1.7+k*2.54,z+1.4],[p[0]+1.5,p[1]+1.7+k*2.54,z+1.46],.8,GOLD,16) for k in range(8)]+[cyl([p[0]+14.4,p[1]+2.2+k*16.6,z+1.39],[p[0]+14.4,p[1]+2.2+k*16.6,z+1.45],1.4,(.9,.9,.9),20) for k in range(2)]
def to92(x,y,z,c=CHIP):return[box([x,y,z],[4.4,4.6,3.6],c)]
def perf():
    p,s=K.PERF_P,K.PERF_S;z=p[2]+1.8
    o=[box([p[0],p[1],z],[s[0],s[1],1.6],PERF)]+holes(p[0]+1.65,p[1]+1.4,z+1.6,6,5,p=2.54)
    o+=to92(p[0]+1.0,p[1]+7.6,z+1.6)+to92(p[0]+6.4,p[1]+7.6,z+1.6)
    for k,(y,cc) in enumerate(((1.9,TAN),(4.4,(.40,.62,.80)))):
        o+=[cyl([p[0]+2.6,p[1]+y,z+2.7],[p[0]+8.2,p[1]+y,z+2.7],1.05,cc,18),cyl([p[0]+1.2,p[1]+y,z+2.7],[p[0]+10,p[1]+y,z+2.7],.25,METAL,10)]
    o+=[box([p[0]+11.6,p[1]+2,z+1.6],[2.6,3.2,2.6],(.85,.55,.20)),box([p[0]+12.0,p[1]+8.4,z+1.6],[2.6,1.6,1.1],CHIP)]
    return o
def ads():
    p,s=K.ADS_P,K.ADS_S;z=p[2]+1.6
    return[box([p[0],p[1],z],[s[0],s[1],1.4],(.20,.24,.50)),box([p[0]+8.4,p[1]+11,z+1.4],[3,3,.9],CHIP),box([p[0]+6,p[1]+20,z+1.4],[2,1.2,.6],(.80,.62,.25)),box([p[0]+12,p[1]+18,z+1.4],[2,1.2,.6],(.80,.62,.25))]+[cyl([p[0]+1.7,p[1]+2.6+k*2.54,z+1.4],[p[0]+1.7,p[1]+2.6+k*2.54,z+1.46],.85,GOLD,16) for k in range(10)]
def amp():
    p,s=K.AMP_P,K.AMP_S;z=p[2]+1.2
    return[box([p[0],p[1],z],[s[0],s[1],1.4],(.12,.42,.30)),box([p[0]+6.6,p[1]+7.6,z+1.4],[4.2,9.6,1.6],CHIP),cyl([p[0]+3.6,p[1]+5.2,z+1.4],[p[0]+3.6,p[1]+5.2,z+2.4],1.3,(.80,.62,.25)),box([p[0]+13.2,p[1]+9,z+1.4],[2.4,1.4,1.2],(.80,.62,.25))]+[cyl([p[0]+2.2+k*2.54,p[1]+1.4,z+1.4],[p[0]+2.2+k*2.54,p[1]+1.4,z+1.46],.8,GOLD,16) for k in range(6)]+[cyl([p[0]+2.2+k*2.54,p[1]+s[1]-1.4,z+1.4],[p[0]+2.2+k*2.54,p[1]+s[1]-1.4,z+1.46],.8,GOLD,16) for k in range(6)]
def spk():
    p,s=K.SPK_P,K.SPK_S
    return[box([p[0],p[1]+.9,p[2]],[s[0],s[1]-.9,s[2]],(.16,.16,.18)),box([p[0]+2,p[1]+.2,p[2]+2],[s[0]-4,.72,s[2]-4],(.45,.46,.50)),
      cyl([p[0]+5.2,p[1]+.1,p[2]+s[2]-1.1],[p[0]+5.2,p[1]+.9,p[2]+s[2]-1.1],.7,GOLD,16),cyl([p[0]+14.8,p[1]+.1,p[2]+s[2]-1.1],[p[0]+14.8,p[1]+.9,p[2]+s[2]-1.1],.7,GOLD,16)]
def gpsm():
    p,s=K.GPSM_P,K.GPSM_S;z=p[2]+.8
    return[box([p[0],p[1],z],[s[0],s[1],1.4],(.14,.36,.66)),box([p[0]+6,p[1]+11,z+1.4],[12.2,16,2.4],METAL),box([p[0]+3,p[1]+29.5,z+1.4],[4,3,1.4],CHIP),box([p[0]+19.5,p[1]+12,z+1.4],[3,3,1.2],(.80,.62,.25))]+[cyl([p[0]+s[0]-1.6,p[1]+21+k*2.54,z+1.4],[p[0]+s[0]-1.6,p[1]+21+k*2.54,z+1.46],.85,GOLD,16) for k in range(5)]
def gpsa():
    p,s=K.GPSA_P,K.GPSA_S;z=p[2]+.4
    return[box([p[0],p[1],z],[s[0],s[1],1.0],(.25,.45,.35)),box([p[0]+.2,p[1]+.2,z+1.0],[s[0]-.4,s[1]-.4,4.0],(.80,.72,.58)),box([p[0]+3,p[1]+3,z+5.0],[s[0]-6,s[1]-6,.06],(.88,.89,.90)),cyl([p[0]+s[0]/2+1.5,p[1]+s[1]/2,z+5.0],[p[0]+s[0]/2+1.5,p[1]+s[1]/2,z+5.35],.9,METAL,20)]
def bst_cap():
    p,s=K.BST_CAP_P,K.BST_CAP_S;y,z=p[1]+4,p[2]+4
    return[cyl([p[0]+.2,y,z],[p[0]+11.9,y,z],3.95,(.16,.22,.42)),cyl([p[0]+11.9,y,z],[p[0]+11.97,y,z],3.3,METAL),cyl([p[0]+.6,y,z],[p[0]+1.4,y,z],3.98,(.80,.82,.86)),
      tube([[p[0]+.2,y-1.2,z],[p[0]-1.2,y-1.2,z],[p[0]-2.0,y-2.4,z-1.0],[p[0]-2.4,18.4,z-2.2]],.35,(.82,.12,.12)),tube([[p[0]+.2,y+1.2,z],[p[0]-1.6,y+1.2,z],[p[0]-2.6,y-1.0,z-1.0],[p[0]-3.2,18.4,z-2.2]],.35,(.35,.22,.14))]
def servo(cable=True,ears=False):
    p,s=K.SERVO_P,K.SERVO_S;BL=(.20,.42,.80);xb=p[0]+K.SG_H;zs=K.AX[2];y=K.AX[1]
    o=[box(p,[K.SG_H,s[1],s[2]],BL),cyl([xb-.01,y,zs],[xb+K.SG_TOWER,y,zs],5.8,BL),cyl([xb-.01,y,zs-6.2],[xb+K.SG_TOWER,y,zs-6.2],2.6,BL),cyl([xb+K.SG_TOWER-.1,y,zs],[xb+K.SG_TOWER+3.1,y,zs],2.35,WHITE),
      box([p[0]+6,p[1]-.02,p[2]+5],[11,.04,12],(.93,.93,.95))]
    if ears:
        for z0 in(p[2]-4.6,p[2]+s[2]-.1):o.append(box([p[0]+15.6,p[1],z0],[2.4,s[1],4.7],BL))
    if cable:
        zt=p[2]+s[2]
        for k,(c,dx) in enumerate((((.90,.45,.05),-1.1),((.80,.10,.10),0),((.35,.20,.10),1.1))):
            x=8.4+dx
            o.append(tube([[x+.0,9.0,zt-.6],[x,9.4,zt+1.5],[x,15.0,zt+1.6],[x,17.4,zt-.6],[x,17.6,24],[x,17.8,16],[x,17.8,11.2-dx*.6],[14,18.0+dx*.35,10.4],[30,18.0+dx*.35,10.4]],.5,c,rad=2.0))
    return o
def horn():
    xb=K.SERVO_P[0]+K.SG_H+K.SG_TOWER;y,z=K.AX[1],K.AX[2]
    return[ring([xb+.3,y,z],[K.DX[0]-.02,y,z],K.HORN_R,2.45,WHITE),cyl([xb+3.0,y,z],[xb+4.1,y,z],1.9,METAL,24)]
def rot(tri,a):
    a=np.radians(a);R=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]);c=np.array([0,K.AX[1],K.AX[2]]);return(np.asarray(tri)-c)@R.T+c
def camera(a=0,tail=True,flat=False):
    cs=K.CAM;x=K.CAM_X;z0=K.AX[2]+K.DR-K.DWALL-cs[2]+.6;y=K.AX[1]
    o=[box([x-cs[0]/2,y-cs[1]/2,z0],[cs[0],cs[1],2.8],(.15,.15,.17)),cyl([x,y,z0+2.8],[x,y,z0+cs[2]-.4],3.6,(.19,.19,.21)),ring([x,y,z0+cs[2]-.4],[x,y,z0+cs[2]],3.5,2.4,(.30,.30,.33)),cyl([x,y,z0+cs[2]-.4],[x,y,z0+cs[2]-.3],2.4,(.12,.20,.42))]
    o=[(rot(t,a),c) for t,c in o]
    return o
KAP=(.83,.55,.16)
def tail(a=0):
    """short OV2640 ribbon: drum's back slot -> 4524"""
    x=K.CAM_X;z=K.FPC_EXIT_Z+.15;p0=rot([[[x,K.AX[1]+K.CAM[1]/2-.2,z],[x,K.AX[1]+K.DR+.5,z],[0,0,0]]],a)[0];d=unit(p0[1]-p0[0])
    p1=np.array([x,K.ADA_Y0+.3,K.FPC_Z1]);tt=np.linspace(0,1,40)[:,None];F=12.5;s=p0[1]+d*.5;yl,yr=s[1]+.35,p1[1]-.7   # F: free ribbon length drawn
    if np.hypot(p1[1]-s[1],p1[2]-s[2])<5.5:   # slack hangs as a U
        r=max(.6,(yr-yl)/2);leg=max(1.0,(F-np.pi*r-2)/2);zb=min(s[2],p1[2])-leg;an=np.linspace(np.pi,2*np.pi,16)
        P=[s,[x,yl,s[2]-.9],[x,yl,zb]]+[[x,(yl+yr)/2+r*np.cos(q),zb+r*np.sin(q)] for q in an[1:-1]]+[[x,yr,zb],[x,yr,p1[2]-.9],p1];best=round_path(P,.8)
    else:
        for dep in np.linspace(0,14,57):
            c1=s+d*(1.0+dep*.25)+np.array([0,0,-dep*.75]);c2=p1+np.array([0,-1.2-dep*.12,-dep*.75])
            best=(1-tt)**3*s+3*(1-tt)**2*tt*c1+3*(1-tt)*tt*tt*c2+tt**3*p1
            if np.linalg.norm(np.diff(best,axis=0),axis=1).sum()>=F:break
    return[strip(np.vstack([p0[0],best]),K.FPC_W,.2,KAP)]
def coupler(open_=False):
    x,y,z=K.CAM_X,K.ADA_Y0,K.BTOP+.1;W,L,H=K.ADA_W,K.ADA_L,K.ADA_H
    o=[box([x-W/2+1.6,y+.4,z],[W-3.2,L-.8,.8],(.16,.30,.58))]
    for s in(0,1):
        yy=y if s==0 else y+L;d=1 if s==0 else -1
        a,b=sorted((yy+d*.9,yy+d*4.4));o.append(box([x-W/2+.9,a,z+.5],[W-1.8,b-a,H-.5],(.90,.89,.82)))
        a,b=sorted((yy-d*(1.3 if open_ else 0),yy+d*1.0));o.append(box([x-W/2,a,z+.6],[W,b-a,1.1],(.17,.17,.19)))
    return o
FFC_C=(.93,.94,.97);FFC_B=(.30,.52,.86)
def ffc():
    """70 mm A-type FFC as modelled in fpc_board(): flat out, loop back over the 4524, loop forward, two 45 deg folds, socket"""
    x,w,t=K.CAM_X,K.FPC_W,K.FPC_T;y0=K.ADA_Y0+K.ADA_L;z1,z2,z3=K.FPC_Z1+t/2,K.FPC_Z2+t/2,K.FPC_Z3+t/2;o=[]
    stiff=K.FPC_STIFF-K.FPC_INS_4524
    o.append(strip([[x,y0-K.FPC_INS_4524,z1],[x,y0+stiff,z1]],w,.3,FFC_B))
    th=np.linspace(-np.pi/2,np.pi/2,14);r=(z2-z1)/2
    P=[[x,y0+stiff,z1]]+[[x,K.FPC_YB1+r*np.cos(a),z1+r+r*np.sin(a)] for a in th]
    r2=(z3-z2)/2;P+=[[x,K.FPC_YB2-r2*np.cos(a),z2+r2+r2*np.sin(a)] for a in th]
    P+=[[x,K.FB_Y0,z3]];o.append(strip(P,w,t*1.6,FFC_C))
    xs=K.SOCK[0];a,b=K.FB_Y0,K.FB_Y1;h=w/2;L3=z3
    # square 1 -> 45 deg fold -> band in +x -> 45 deg fold -> +y
    o.append(poly([[x-h,a],[x+h,a],[x-h,b]],L3-.08,.16,FFC_C))                                   # incoming triangle (below the first fold)
    o.append(poly([[x-h,b],[x+h,a],[xs+h,a],[xs-h,b]] if False else [[x+h,a],[xs+h,a],[xs-h,b],[x-h,b]],L3+.12,.16,(.87,.90,.96)))   # band, turned over
    o.append(poly([[xs+h,a],[xs+h,b],[xs-h,b]],L3+.32,.16,FFC_C))
    S0=K.FPC_SOCK_S0;zs=K.SOCK[2]+.15
    tt=np.linspace(0,1,10);ease=tt*tt*(3-2*tt);o.append(strip([[xs,b+(S0-b)*k,L3+.4+(zs-L3-.4)*e] for k,e in zip(tt,ease)],w,t*1.6,FFC_C))
    o.append(strip([[xs,S0,zs],[xs,S0+K.FPC_STIFF,zs]],w,.3,FFC_B));return o
def tact(k):
    z=K.KPCB_P[2]+K.KPCB_S[2];x,y=k;o=[box([x-3,y-3,z],[6,6,3.5],(.16,.16,.18)),box([x-2.8,y-2.8,z+3.5],[5.6,5.6,.25],METAL),cyl([x,y,z+3.7],[x,y,z+5],1.75,(.14,.14,.16),24)]
    for sx in(-1,1):
        for sy in(-1,1):o.append(box([x+sx*K.KLEG[0]-.35,y+sy*K.KLEG[1]-.15,K.KPCB_P[2]-1.4],[.7,.3,3.6],METAL))
    return o
def tacts():return tact(K.KEYS[0])+tact(K.KEYS[1])
def screw(x,y,ztop,L=8.0):
    m=[cyl([x,y,ztop-L],[x,y,ztop+.01],1.0,(.70,.72,.75),20),cyl([x,y,ztop],[x,y,ztop+1.3],1.9,(.66,.68,.72),32),box([x-1.1,y-.2,ztop+1.28],[2.2,.4,.06],(.2,.2,.22)),box([x-.2,y-1.1,ztop+1.28],[.4,2.2,.06],(.2,.2,.22))]
    for k in range(12):m.append(ring([x,y,ztop-L+.4+k*.6],[x,y,ztop-L+.65+k*.6],1.06,.98,(.55,.57,.6),20))
    return m
