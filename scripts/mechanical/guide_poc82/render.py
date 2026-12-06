"""Orthographic technical-illustration renderer (numpy + raster.c)."""
import ctypes,hashlib,os,subprocess,tempfile
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
def _lib():
    src=HERE/'raster.c';tag=hashlib.sha1(src.read_bytes()).hexdigest()[:10]
    so=Path(tempfile.gettempdir())/f'rehber_raster_{os.getuid()}_{tag}.so'
    if not so.exists():
        tmp=so.with_suffix(f'.{os.getpid()}.so');subprocess.run(['gcc','-O3','-march=native','-ffast-math','-fno-finite-math-only','-shared','-fPIC','-o',str(tmp),str(src),'-lm'],check=True);os.replace(tmp,so)
    L=ctypes.CDLL(str(so));fp=ctypes.POINTER(ctypes.c_float);ip=ctypes.POINTER(ctypes.c_int);cp=ctypes.POINTER(ctypes.c_ubyte)
    L.raster.argtypes=[ctypes.c_int,fp,fp,ctypes.c_int,ctypes.c_int,fp,ip,fp,cp,ctypes.c_int,ctypes.c_int,fp];return L
LIB=_lib()
_f=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
def unit(v):v=np.asarray(v,float);return v/np.linalg.norm(v)
def view(az,el):
    """az: degrees from the front (0 = looking from the front to the back, + = from the right), el: degrees above the horizon."""
    a,e=np.radians(az),np.radians(el);f=np.array([-np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),-np.sin(e)])
    r=np.array([np.cos(a),np.sin(a),0.]);u=np.cross(r,f);return r,u,f
class Buf:
    def __init__(s,w,h):
        s.w,s.h=w,h;s.z=np.full((h,w),1e30,np.float32);s.i=np.full((h,w),-1,np.int32);s.n=np.zeros((h,w,3),np.float32);s.c=np.zeros((h,w),np.uint8)
    def draw(s,tri,cam,id,planes):
        pl=np.asarray(planes,np.float32).reshape(-1,4) if len(planes) else np.zeros((1,4),np.float32)
        t=np.ascontiguousarray(tri,np.float32)
        LIB.raster(len(t),_f(t),_f(cam),s.w,s.h,_f(s.z),s.i.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),_f(s.n),s.c.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)),id,len(planes),_f(pl))
def box_blur(a,r):
    for ax in(0,1):
        p=[(0,0)]*a.ndim;p[ax]=(r+1,r);c=np.cumsum(np.pad(a,p,mode='edge'),axis=ax,dtype=np.float64)
        n=a.shape[ax];hi=np.take(c,np.arange(2*r+1,2*r+1+n),axis=ax);lo=np.take(c,np.arange(0,n),axis=ax);a=((hi-lo)/(2*r+1)).astype(np.float32)
    return a
def dilate(m,r):
    o=m.copy()
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):
            if dx*dx+dy*dy<=r*r+.5 and(dx or dy):
                o|=np.roll(np.roll(m,dy,0),dx,1)
    return o
class Item:
    """tri (n,3,3), colour (r,g,b), hi: highlight group, alpha<1: ghost layer, clip: list of planes (a,b,c,d keep <= d), part: edge group name"""
    def __init__(s,tri,col,part='',hi=False,alpha=1.,clip=(),matte=1.,line=1.,sub=0):
        s.sub=sub
        s.tri=np.asarray(tri,np.float32);s.col=np.asarray(col,float);s.part=part;s.hi=hi;s.alpha=alpha;s.clip=list(clip);s.matte=matte;s.line=line
    def moved(s,d):
        o=Item(s.tri+np.asarray(d,np.float32),s.col,s.part,s.hi,s.alpha,s.clip,s.matte,s.line,s.sub);return o
LIGHT=unit([-.45,-.55,1.25])
def shade(b,items,cam,r,u,f,w,h,sc,sx,sy,smap,ss):
    m=b.i>=0;H,W=b.z.shape
    cols=np.array([i.col for i in items]+[[1,1,1]]);ids=np.where(m,b.i,len(items))
    n=b.n;nl=np.clip(n@LIGHT.astype(np.float32),0,1);hemi=.5+.5*n[...,2]
    # ambient + key, shadow from the light's depth map
    lit=np.ones((H,W),np.float32)
    if smap is not None:
        (zb,lc,res)=smap
        ys,xs=np.mgrid[0:H,0:W].astype(np.float32);a=(xs+.5-W/2)/sc+sx;bb=(H/2-ys-.5)/sc+sy
        d=np.where(m,b.z,0)
        P=[a*r[k]+bb*u[k]+d*f[k]+n[...,k]*.25 for k in range(3)]
        lx=(P[0]*lc[0]+P[1]*lc[1]+P[2]*lc[2]-lc[9])*lc[11]+res/2;ly=res/2-(P[0]*lc[3]+P[1]*lc[4]+P[2]*lc[5]-lc[10])*lc[11];ld=P[0]*lc[6]+P[1]*lc[7]+P[2]*lc[8]
        acc=np.zeros((H,W),np.float32);k=0;st=max(2,int(round(.55*lc[11])))
        for dx,dy in((0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
            X=np.clip((lx+dx*st).astype(np.int32),0,res-1);Y=np.clip((ly+dy*st).astype(np.int32),0,res-1);acc+=(zb[Y,X]>ld-.25);k+=1
        lit=acc/k
    L=.58+.15*hemi+.34*nl*(.40+.60*lit)
    cap=b.c>0;L=np.where(cap,.97,L)
    # depth darkening (unsharp mask of the depth buffer)
    zmin=b.z[m].min() if m.any() else 0;zf=np.where(m,b.z,(b.z[m].max() if m.any() else 0)+3).astype(np.float32)
    rr=max(3,int(1.6*sc));dz=zf-box_blur(box_blur(zf,rr),rr);ao=np.clip(dz/5.,0,1);L=L*(1-.30*ao)
    rgb=cols[ids]*L[...,None]
    rgb=np.clip(rgb,0,1)
    return rgb,m,ids
def edges(b,f,sc,m):
    z=np.where(m,b.z,1e4);i=b.i;H,W=z.shape
    part=b.part
    sil=np.zeros((H,W),bool);cre=np.zeros((H,W),bool)
    for ax in(0,1):
        a=[slice(None)]*2;c=[slice(None)]*2;a[ax]=slice(0,-1);c[ax]=slice(1,None);a=tuple(a);c=tuple(c)
        za,zc=z[a],z[c];diff=(i[a]!=i[c])&(b.col[a]!=b.col[c]);pd=part[a]!=part[c]
        near=za<=zc
        e=pd|(np.abs(za-zc)>1.6);sub=np.zeros((H,W),bool);sub[a]|=e&near;sub[c]|=e&~near;sil|=sub
        nd=((b.n[a]*b.n[c]).sum(-1)<.86)&m[a]&m[c]
        e2=(diff|nd)&~e;cre_=np.zeros((H,W),bool);cre_[a]|=e2&near;cre_[c]|=e2&~near;cre|=cre_
    return sil,cre
class Scene:
    def __init__(s,items,az=-28,el=48,size=(1800,1350),center=None,width=None,ss=2,margin=1.06,fit=None,shadow=True,bg=(1,1,1)):
        s.items=items;s.w,s.h=size;s.ss=ss;s.r,s.u,s.f=view(az,el);s.shadow=shadow;s.bg=bg
        pts=np.concatenate([(i.tri.reshape(-1,3)) for i in(fit or items)])
        a=pts@s.r;b=pts@s.u
        if center is None:s.sx,s.sy=(a.min()+a.max())/2,(b.min()+b.max())/2
        else:s.sx,s.sy=np.dot(center,s.r),np.dot(center,s.u)
        if width is None:width=max((a.max()-a.min())*margin,(b.max()-b.min())*margin*s.w/s.h)
        s.sc=s.w/width   # final px per mm
    def P(s,p):
        p=np.asarray(p,float);return((p@s.r-s.sx)*s.sc+s.w/2,s.h/2-(p@s.u-s.sy)*s.sc)
    def render(s):
        ss=s.ss;w,h=s.w*ss,s.h*ss;sc=s.sc*ss
        cam=np.array([*s.r,*s.u,*s.f,s.sx,s.sy,sc],np.float32)
        smap=None
        if s.shadow:
            res=2048;lf=-LIGHT;lr=unit(np.cross(lf,[0,1,0]));lu=np.cross(lr,lf)
            pts=np.concatenate([i.tri.reshape(-1,3) for i in s.items if i.alpha>=1]);a=pts@lr;bb=pts@lu
            lsc=res/(1.04*max(np.ptp(a),np.ptp(bb)));lc=np.array([*lr,*lu,*lf,(a.min()+a.max())/2,(bb.min()+bb.max())/2,lsc],np.float32)
            lb=Buf(res,res)
            for i in s.items:
                if i.alpha>=1:lb.draw(i.tri,lc,0,i.clip)
            smap=(lb.z,lc,res)
        parts={};gid=lambda p:parts.setdefault(p,len(parts))
        def layer(sel,base=None):
            b=Buf(w,h)
            if base is not None:b.z[:]=base.z
            for k,i in enumerate(s.items):
                if sel(i):b.draw(i.tri,cam,k,i.clip)
            g=np.array([gid(i.part) for i in s.items]+[-1],np.int32);b.part=np.where(b.i>=0,g[b.i],-1);k=np.array([hash((i.part,tuple(np.round(i.col,4)),i.sub))&0x7fffffff for i in s.items]+[0],np.int64);b.col=k[b.i];return b
        b=layer(lambda i:i.alpha>=1)
        rgb,m,ids=shade(b,s.items,cam,s.r,s.u,s.f,w,h,sc,s.sx,s.sy,smap,ss)
        out=np.where(m[...,None],rgb,np.asarray(s.bg)[None,None])
        sil,cre=edges(b,s.f,sc,m);sil=dilate(sil,max(1,ss//2));
        lw=np.array([i.line for i in s.items]+[1.]);lf_=lw[ids]
        dark=out*.18
        out=np.where(cre[...,None],out*(1-.62*lf_[...,None])+dark*(.62*lf_[...,None]),out)
        out=np.where(sil[...,None],np.array([.13,.15,.19])*1.,out)
        # cut faces get a light hatch
        if (b.c>0).any():
            ys,xs=np.mgrid[0:h,0:w];ht=((xs+ys)//max(1,int(1.1*ss))%int(9))<1
            cap=(b.c>0)&~sil;out=np.where((cap&ht)[...,None],out*.72,out)
        hi=np.array([i.hi for i in s.items]+[False])[ids]&m
        for lay in sorted({i.alpha for i in s.items if i.alpha<1}):
            g=layer(lambda i:i.alpha==lay,b);gm=g.i>=0
            if not gm.any():continue
            grgb,gm,gids=shade(g,s.items,cam,s.r,s.u,s.f,w,h,sc,s.sx,s.sy,None,ss)
            gs,gc=edges(g,s.f,sc,gm);out=np.where(gm[...,None],out*(1-lay)+grgb*lay,out)
            out=np.where((gc&gm)[...,None],out*.75+.25*np.array([.25,.28,.33]),out)
            out=np.where((gs&gm)[...,None],out*.45+.55*np.array([.25,.28,.33]),out)
            hi|=np.array([i.hi for i in s.items]+[False])[gids]&gm
        if hi.any():
            ring=dilate(dilate(hi,3*ss//2),ss)&~hi
            out=np.where(ring[...,None],np.array([.93,.36,.05]),out)
        s.alpha=m
        im=(np.clip(out,0,1)*255+.5).astype(np.uint8)
        im=im.reshape(s.h,ss,s.w,ss,3).astype(np.float32).mean((1,3));s.img=Image.fromarray((im+.5).astype(np.uint8));return s.img
