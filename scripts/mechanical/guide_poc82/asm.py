"""Named parts of the assembly -> renderer items, plus the vector annotations drawn over a render."""
import numpy as np
from render import Item,Scene,view
import models as M
from models import K
PRINTED={'base':M.CASE,'shelf':M.INNER,'deck':M.INNER,'adasup':M.INNER,'batret':M.INNER,'lid_closed':M.LID,'lid_dev':M.LID,'hood':(.74,.79,.85),'drum':(.55,.68,.84),'kplate':M.INNER,'capread':(.95,.60,.20),'capstop':(.86,.28,.22)}
FUNC={'bat':M.bat,'mb':M.mb,'esp':M.esp,'erm':M.erm,'ppg':M.ppg,'reg':M.reg,'bst':M.bst,'sw':M.sw,'drv':M.drv,'chg':M.chg,'acc':M.acc,'perf':M.perf,'ads':M.ads,'amp':M.amp,'spk':M.spk,'gpsm':M.gpsm,'gpsa':M.gpsa,'bst_cap':M.bst_cap,'servo':M.servo,'horn':M.horn,'camera':M.camera,'tail':M.tail,'coupler':M.coupler,'ffc':M.ffc,'tacts':M.tacts}
STEP={1:['bat'],2:['batret'],3:['mb'],4:['erm'],5:['ppg'],6:['reg'],7:['bst'],8:['sw'],9:['drv'],10:['chg'],11:['acc'],12:['perf'],13:['shelf'],14:['ads'],15:['amp'],16:['spk'],17:['deck'],18:['gpsm','gpsa'],19:['bst_cap'],20:['adasup'],21:['servo','horn','drum','camera'],22:['kplate','tacts'],23:['esp'],24:['tail','coupler'],25:['ffc'],26:['lid_closed','hood','capread','capstop']}
def upto(n):return[p for k in range(1,n+1) for p in STEP[k]]
def raw(name,**kw):
    if name in PRINTED:return[(M.mesh(name),PRINTED[name])]
    return FUNC[name](**kw)
def mk(name,hi=False,dim=False,alpha=1.,clip=(),d=(0,0,0),col=None,f=None,part=None,**kw):
    o=[]
    for k,(t,c) in enumerate(raw(name,**kw)):
        c=np.asarray(c,float)
        if hi and name in PRINTED and name!='drum' and col is None:c=np.asarray(M.AMBER)
        if col is not None:c=np.asarray(col)
        if dim:c=c*.42+np.array([.90,.91,.92])*.58
        t=np.asarray(t,float)
        if f is not None:t=f(t)
        o.append(Item(t+np.asarray(d,float),c,part or name,hi,alpha,clip,sub=k))
    return o
def many(names,**kw):return[i for n in names for i in mk(n,**kw)]
ORANGE='#d9480f';BLUE='#1257a8';RED='#c01c28';INK='#1c222b'
class Fig:
    """render + annotations; viewBox is W x H units, the raster is PX times finer"""
    def __init__(s,items,size=(900,675),px=2,**kw):
        s.W,s.H=size;s.px=px;s.s=Scene(items,size=(size[0]*px,size[1]*px),**kw);s.o=[];s.defs=set()
    def P(s,p):x,y=s.s.P(p);return x/s.px,y/s.px
    def line(s,a,b,c=INK,w=2,dash=''):
        (x0,y0),(x1,y1)=s.P(a),s.P(b);s.o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{c}" stroke-width="{w}"'+(f' stroke-dasharray="{dash}"' if dash else '')+' stroke-linecap="round"/>')
    def arrow2(s,p,q,c=BLUE,w=9,head=26):
        """solid arrow p->q in drawing units, white casing"""
        p,q=np.array(p,float),np.array(q,float);d=q-p;L=np.hypot(*d);d/=L;n=np.array([-d[1],d[0]]);h=min(head,L*.6);b=q-d*h
        pts=[p+n*w/2,b+n*w/2,b+n*h*.52,q,b-n*h*.52,b-n*w/2,p-n*w/2]
        s.o.append('<polygon points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)+f'" fill="{c}" stroke="#fff" stroke-width="3" stroke-linejoin="round" paint-order="stroke"/>')
    def arrow(s,a,b,**k):s.arrow2(s.P(a),s.P(b),**k)
    def curve(s,pts,c=BLUE,w=8,head=26):
        q=np.array([s.P(p) for p in pts]);d=q[-1]-q[-2];d/=np.hypot(*d);n=np.array([-d[1],d[0]]);b=q[-1]-d*head*.8
        dd='M'+' L'.join(f'{x:.1f},{y:.1f}' for x,y in list(q[:-1])+[b])
        s.o.append(f'<path d="{dd}" fill="none" stroke="#fff" stroke-width="{w+5}" stroke-linejoin="round"/><path d="{dd}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round"/>')
        P=[q[-1],q[-1]-d*head+n*head*.55,q[-1]-d*head-n*head*.55];s.o.append('<polygon points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y in P)+f'" fill="{c}" stroke="#fff" stroke-width="2.5"/>')
    SCALE=1.   # drawings shown three or four to a page carry larger lettering
    def text(s,x,y,t,size=24,c=INK,anchor='middle',weight=600,bg=True):
        size=size*s.SCALE
        lines=t.split('\n')
        for k,l in enumerate(lines):
            s.o.append(f'<text x="{x:.1f}" y="{y+k*size*1.18:.1f}" font-size="{size}" fill="{c}" text-anchor="{anchor}" font-weight="{weight}"'+(' stroke="#fff" stroke-width="5" paint-order="stroke" stroke-linejoin="round"' if bg else '')+f'>{l}</text>')
    def label(s,p,xy,t,size=24,c=INK,anchor=None,dot=True,lw=1.8):
        """leader from 3D point p to text at drawing position xy"""
        x0,y0=s.P(p);x,y=xy;anchor=anchor or('start' if x>x0 else 'end');L=t.split('\n');size0=size;size=size*s.SCALE;w=max(len(l) for l in L)*size*.56
        xl=x if anchor=='start' else x-w if anchor=='end' else x-w/2;yt=y-size*.86;yb=y+(len(L)-1)*size*1.18+size*.28   # text box
        ex=min(max(x0,xl+4),xl+w-4);ey=min(max(y0,yt),yb)
        if not(xl-6<x0<xl+w+6):ex=xl-6 if x0<xl else xl+w+6;ey=min(max(y0,yt+size*.5),yb-size*.5)
        s.o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#fff" stroke-width="{lw+3}"/><line x1="{x0:.1f}" y1="{y0:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{c}" stroke-width="{lw}"/>')
        if dot:s.o.append(f'<circle cx="{x0:.1f}" cy="{y0:.1f}" r="4.5" fill="{c}" stroke="#fff" stroke-width="1.5"/>')
        s.text(x,y,t,size0,c,anchor)
    def num(s,p,k,off=(0,0),r=19,c=INK):
        x0,y0=s.P(p);x,y=x0+off[0],y0+off[1]
        if off!=(0,0):s.o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="#fff" stroke-width="5"/><line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="2"/><circle cx="{x0:.1f}" cy="{y0:.1f}" r="4.5" fill="{c}" stroke="#fff" stroke-width="1.5"/>')
        s.o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" stroke="#fff" stroke-width="2.5"/><text x="{x:.1f}" y="{y+r*.42:.1f}" font-size="{r*1.2:.0f}" font-weight="700" fill="#fff" text-anchor="middle">{k}</text>')
    def ringmark(s,p,r=34,c=RED,w=4):
        x,y=s.P(p);s.o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="none" stroke="#fff" stroke-width="{w+4}"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="none" stroke="{c}" stroke-width="{w}"/>')
    def sides(s,size=22,z=0,only=None,at=()):
        """ÖN / ARKA / SOL / SAĞ on the floor around the case"""
        for n,p in(('ÖN',(35,-9,z)),('ARKA',(35,72,z)),('SOL',(-14,31,z)),('SAĞ',(82,31,z))):
            if only is not None and n not in only:continue
            x,y=s.P(dict(at).get(n,p));w=len(n)*size*.68+18;s.o.append(f'<rect x="{x-w/2:.1f}" y="{y-size*.72:.1f}" width="{w:.1f}" height="{size*1.36:.1f}" rx="4" fill="#e7eaef" stroke="#8b94a3" stroke-width="1.2"/><text x="{x:.1f}" y="{y+size*.34:.1f}" font-size="{size}" font-weight="700" fill="#3a4352" text-anchor="middle" letter-spacing="1">{n}</text>')
    def dim(s,a,b,t,off=(0,0),size=22,c=RED):
        (x0,y0),(x1,y1)=s.P(a),s.P(b);x0+=off[0];x1+=off[0];y0+=off[1];y1+=off[1]
        s.o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="#fff" stroke-width="5"/><line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{c}" stroke-width="2.2" marker-start="url(#dm)" marker-end="url(#dm)"/>')
        s.text((x0+x1)/2,(y0+y1)/2-8,t,size,c)
    def save(s,path,quality=88):
        im=s.s.render();im.save(path,quality=quality,method=6);return im
    def svg(s,href):
        return f'<svg viewBox="0 0 {s.W} {s.H}" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" font-family="var(--f,\'IBM Plex Sans\',\'Noto Sans\',sans-serif)"><defs><marker id="dm" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M5 0 L5 10" stroke="{RED}" stroke-width="2.5"/></marker></defs><image href="{href}" xlink:href="{href}" width="{s.W}" height="{s.H}"/>'+''.join(s.o)+'</svg>'

def basecut(front=None,z0=9.,dim=False,left=None,back=None,right=None,**kw):
    """the base with the upper part (z>z0) of one wall cut away so the inside is visible"""
    pl=[]
    if front is not None:pl.append((0,-1,0,-front))
    if back is not None:pl.append((0,1,0,back))
    if left is not None:pl.append((-1,0,0,-left))
    if right is not None:pl.append((1,0,0,right))
    return mk('base',clip=[(0,0,1,z0)],dim=dim,**kw)+mk('base',clip=[(0,0,-1,-z0)]+pl,dim=dim,**kw)
def bbox(names,**kw):
    p=np.concatenate([np.asarray(t).reshape(-1,3) for n in names for t,c in raw(n,**kw)]);return p.min(0),p.max(0)
