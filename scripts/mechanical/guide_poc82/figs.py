"""Every drawing of the guide. FIG[name]=function returning a Fig."""
import numpy as np
from asm import *
import models as M
from models import K
FIG={}
def fig(f):FIG[f.__name__]=f;return f
def guides(g,names,d,**kw):
    """dashed lines from the raised part's lower corners down (or back) to where it sits"""
    a,b=bbox(names,**kw);d=np.asarray(d,float)
    for x,y in((a[0],a[1]),(b[0],a[1]),(b[0],b[1]),(a[0],b[1])):
        p=np.array([x,y,a[2]]);g.line(p,p+d,'#1257a8',1.6,'5 5')
def drop(g,names,d,off=(0,0),**kw):
    a,b=bbox(names);c=(a+b)/2;d=np.asarray(d,float);p0=np.array([c[0],c[1],a[2]])+d;p1=np.array([c[0],c[1],b[2]])
    q0,q1=np.array(g.P(p0)),np.array(g.P(p1));u=(q1-q0)/np.hypot(*(q1-q0));g.arrow2(q0+u*8+off,q1-u*4+off,**kw)
def old(n):return many(upto(n),dim=True)
# ---------- cover / orientation ----------
@fig
def closed():
    g=Fig(many(['base']+upto(25)+['lid_closed','hood','capread','capstop'])+[Item(t,c,'screws') for p in K.POSTS for t,c in M.screw(p[0],p[1],K.H-.2)],size=(900,700),az=-30,el=34,margin=1.08);return g
@fig
def exploded():
    L=[(['base'],(0,0,0)),(upto(9),(0,0,0)),(['chg','acc','perf'],(0,0,34)),(['shelf'],(0,0,50)),(['ads','amp'],(0,0,64)),(['spk'],(0,10,64)),(['deck'],(0,0,82)),(['gpsm'],(0,0,94)),(['gpsa','bst_cap'],(0,0,104)),(['adasup'],(0,0,94)),(['servo','horn','drum','camera'],(-4,-40,34)),(['kplate','tacts'],(6,-40,36)),(['esp'],(0,0,74)),(['coupler','ffc'],(0,0,92)),(['capread','capstop'],(0,0,126)),(['lid_closed','hood'],(0,0,140))]
    it=[]
    for n,d in L:it+=many([x for x in n if x!='mb'],d=d)
    it+=mk('mb',d=(0,0,38))
    it+=[Item(np.asarray(t)+[0,0,154],c,'screws') for p in K.POSTS for t,c in M.screw(p[0],p[1],K.H)]
    g=Fig(it,size=(900,1230),az=-24,el=22,width=150,center=(34,20,96))
    for p,y,t in(((66.3,16.2,K.H+152),70,'4 vida M2×8'),((62,45,K.H+140),150,'kapak + kubbe'),((64,9,33.5+126),255,'READ / STOP'),((58,30,30+92),420,'kamera FFC'),((62,50,24+74),520,'ESP32-CAM'),((64,40,12+38),690,'MB kartı'),((69,-31,30+36),800,'tuş plakası'),((69,30,16),1000,'taban')):
        g.label(p,(888,y),t,25,anchor='end')
    for p,y,t in(((8,45,28+104),250,'anten'),((8,40,19+94),330,'GPS'),((4,40,16.6+82),415,'GPS rafı'),((5,36,12+64),520,'ADS1115'),((4,36,9.6+50),610,'ara raf'),((6,32,4+34),700,'TP4056'),((0,-31,26+34),800,'servo')):
        g.label(p,(10,y),t,25,anchor='start')
    g.label((36.75,-31,33+34),(560,1195),'kamera tamburu',25,anchor='middle')
    return g
@fig
def orient():
    g=Fig(many(['base']+upto(25)+['lid_closed','hood','capread','capstop']),size=(900,700),az=-30,el=40,width=128,center=(35,31,17))
    g.sides(26,at={'ARKA':(16,78,33),'SAĞ':(92,31,2),'SOL':(-22,31,0),'ÖN':(35,-16,0)})
    g.label((40.75,9,33.5),(470,48),'kamera tamburu',23,anchor='middle');g.label((12,8,37.5),(130,90),'servo kubbesi',23,anchor='middle')
    g.label((55,9,35),(700,60),'READ',23,anchor='start');g.label((64,9,35),(800,150),'STOP',23,anchor='start')
    return g
@fig
def regions():
    g=Fig(mk('base'),size=(900,800),az=0,el=89.9,width=114,center=(35,31,0))
    def zone(x0,y0,x1,y1,c,t,ts=26):
        (a,b),(e,f)=g.P((x0,y1,2)),g.P((x1,y0,2));g.o.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{e-a:.1f}" height="{f-b:.1f}" fill="{c}" fill-opacity=".30" stroke="{c}" stroke-width="2.5" rx="6"/>');g.text((a+e)/2,(b+f)/2+8-(t.count("\n")*ts*.6),t,ts)
    zone(2.3,19.2,39.6,56.6,'#b8860b','SOL BÖLME\n3 kat modül');zone(40.5,20,67.5,59.5,'#1257a8','KART BÖLMESİ\npil + MB +\nESP32-CAM');zone(2.2,2.2,67.8,17.6,'#2f7d32','ÖN ŞERİT: servo · tambur · tuşlar')
    g.sides(26);return g
@fig
def baseparts():
    g=Fig(basecut(front=1.9,z0=12),size=(900,760),az=16,el=56,width=108,center=(36,31,13))
    P=[((52,20.2,10.4),'1',(-46,50)),((52,59,10.4),'2',(-70,54)),((22,15.5,16),'3',(58,-46)),((50.4,9,29),'4',(40,-62)),((21.7,30,10),'5',(44,-20)),((21.7,50,10),'5',(44,-20)),((38.2,39.9,9),'6',(44,-26)),((38.2,55.5,9),'6',(-42,30)),((12,20.9,9),'6',(44,-22)),((2.8,39,9),'7',(70,-2)),((2.8,52,16),'8',(60,-30)),((54,61.8,13),'9',(20,-70)),((16,61.5,9),'10',(60,-64)),((36.6,9.3,1.6),'11',(0,80)),((69.9,7.2,11),'12',(48,40)),((62.6,14.6,23.5),'13',(-10,-66)),((52.9,14.6,23.5),'13',(-36,-70)),((2.8,60.2,31.4),'14',(-46,16)),((37.5,60.2,31.4),'14',(0,-40)),((66.3,16.2,31.4),'14',(52,-10)),((2.8,19.8,31.4),'14',(-50,-20))]
    for p,k,o in P:g.num(p,k,o,r=18)
    return g
# ---------- printed parts / modules ----------
def part(name,az=-30,el=38,col=None,size=(420,320),f=None,**kw):
    return Fig(mk(name,col=col,f=f),size=size,az=az,el=el,margin=1.14,**kw)
flip=lambda t:np.asarray(t)*np.array([1,-1,-1])
for n,a in(('base',{}),('shelf',{}),('deck',dict(el=28)),('adasup',{}),('batret',{}),('hood',{}),('drum',dict(az=-20,el=40)),('kplate',dict(az=-20,el=50))):
    FIG['p_'+n]=(lambda n=n,a=a:part(n,**a))
FIG['p_lid_closed']=lambda:Fig(mk('lid_closed',f=flip),size=(420,320),az=-24,el=44,margin=1.12)
FIG['p_lid_dev']=lambda:Fig(mk('lid_dev',f=flip),size=(420,320),az=-24,el=44,margin=1.12)
FIG['p_caps']=lambda:Fig(many(['capread','capstop']),size=(420,320),az=-20,el=42,margin=1.2)
@fig
def p_fittest():
    return Fig([Item(M.mesh('fittest'),M.INNER,'fit')],size=(420,320),az=-20,el=50,margin=1.12)
for n,a in(('bat',{}),('mb',{}),('esp',dict(el=46)),('erm',{}),('ppg',{}),('reg',{}),('bst',{}),('sw',dict(az=40)),('drv',{}),('chg',{}),('acc',{}),('perf',{}),('ads',{}),('amp',{}),('spk',dict(az=-30,el=30)),('gpsm',{}),('gpsa',{}),('bst_cap',{}),('coupler',dict(el=50)),('tacts',{})):
    FIG['m_'+n]=(lambda n=n,a=a:part(n,**a))
FIG['m_servo']=lambda:Fig(mk('servo',cable=True,ears=True),size=(420,320),az=-40,el=24,margin=1.12)
FIG['m_horn']=lambda:Fig(mk('horn'),size=(420,320),az=60,el=20,margin=1.2)
def camera_items(d=(0,0,0)):
    x,z=K.CAM_X,K.FPC_EXIT_Z+.15;o=[Item(np.asarray(t)+np.asarray(d),c,'camera',sub=k) for k,(t,c) in enumerate(M.camera())]
    P=[[x,K.AX[1]+K.CAM[1]/2-.2,z],[x,K.AX[1]+8,z],[x,K.AX[1]+14,z-1.6],[x,K.AX[1]+21,z-1.0]]
    t,c=M.strip(M.round_path(P,3),9.0,.2,M.KAP);o.append(Item(t+np.asarray(d),c,'tail',sub=90));t,c=M.strip([[x,K.AX[1]+20.9,z-1.0],[x,K.AX[1]+25,z-.9]],K.FPC_W,.3,M.FFC_B);o.append(Item(t+np.asarray(d),c,'tail',sub=91));return o
FIG['m_camera']=lambda:Fig(camera_items(),size=(420,320),az=-40,el=36,margin=1.16)
@fig
def m_ffc():
    o=[];t,c=M.strip([[0,0,0],[0,54,0]],12.5,.4,M.FFC_C);o.append(Item(t,c,'f'))
    for a in(0,62):
        t,c=M.strip([[0,a-8,0],[0,a,0]],12.5,.5,M.FFC_B);o.append(Item(t,c,'s'+str(a)))
    return Fig(o,size=(420,320),az=-40,el=42,margin=1.14)
FIG['m_screw']=lambda:Fig([Item(t,c,'s',sub=k) for k,(t,c) in enumerate(M.screw(0,0,8)*1)],size=(420,320),az=-30,el=30,margin=1.35)
# ---------- preparation ----------
@fig
def a_screw():
    x,y=K.POSTS[1];cl=[(-1,0,0,-x)]
    it=mk('base',clip=cl)+mk('lid_closed',clip=cl)+[Item(t,c,'screw',hi=True,sub=k) for k,(t,c) in enumerate(M.screw(x,y,K.H))]
    g=Fig(it,size=(900,620),az=-90,el=6,width=34,center=(x,y+1,26))
    g.label((x,y,K.H+.8),(640,80),'M2 × 8 vida',26,anchor='start');g.label((x,y-6,K.H-.8),(120,120),'kapak 1,6 mm',26,anchor='middle')
    g.dim((x,y-3.6,K.H-1.6),(x,y-3.6,K.H-8),'',c=RED);q=g.P((x,y-3.6,K.H-4.8));g.text(q[0]+14 if False else q[0]+16,q[1]+8,'6,4 mm diş',24,RED,'start')
    g.dim((x,y+3.6,K.H-8),(x,y+3.6,K.ZTOP-8.5),'');q=g.P((x,y+3.6,K.H-9));g.text(q[0]-16,q[1]+8,'2,1 mm boşluk',24,RED,'end')
    return g
@fig
def a_screwtop():
    it=mk('base',dim=True)+mk('lid_closed',d=(0,0,0),alpha=.45)+[Item(np.asarray(t)+[0,0,9],c,'screw',hi=True,sub=k) for p in K.POSTS for k,(t,c) in enumerate(M.screw(p[0],p[1],K.H))]
    g=Fig(it,size=(900,620),az=-24,el=46,margin=1.1)
    for k,p in enumerate(K.POSTS):g.arrow((p[0],p[1],K.H+2+.5),(p[0],p[1],K.H+.2),w=7,head=16)
    return g
@fig
def a_servo1():
    g=Fig(mk('servo',cable=False,ears=True),size=(900,640),az=-38,el=24,margin=1.25)
    p,s=K.SERVO_P,K.SERVO_S
    for z,up in((p[2],-1),(p[2]+s[2],1)):
        for yy in(p[1],):
            a=(p[0]+12,yy-.05,z);b=(p[0]+21,yy-.05,z);g.line(a,b,RED,4,'9 6')
    g.label((p[0]+16.8,p[1],p[2]+s[2]+3),(640,70),'kulağı gövde hizasından kesin',25,RED,anchor='middle');g.label((p[0]+16.8,p[1],p[2]-3),(650,600),'bu kulağı da kesin',25,RED,anchor='middle')
    return g
@fig
def a_servo2():
    it=mk('servo',cable=False)+mk('horn',hi=True,d=(0,0,0))
    g=Fig(it,size=(900,640),az=48,el=16,margin=1.35)
    x=K.DX[0];y,z=K.AX[1],K.AX[2];g.dim((x,y-6,z-9.5),(x,y+6,z-9.5),'');q=g.P((x,y,z-9.5));g.text(q[0],q[1]+34,'kol Ø12 mm',28,RED)
    g.label((x,y,z),(120,90),'orta vida (PH0)',26,anchor='start')
    return g
@fig
def a_drum1():
    it=mk('drum',dim=False)+camera_items((0,0,15))
    for i in it:
        if i.part in('camera','tail'):i.hi=True
    g=Fig(it,size=(900,680),az=-34,el=40,margin=1.18)
    g.arrow((K.CAM_X,9,K.AX[2]+15),(K.CAM_X,9,K.AX[2]+6.8),w=10)
    g.label((K.CAM_X-5,9,K.AX[2]+6.0),(70,330),'üst pencere',26,anchor='start');g.label((K.CAM_X,9,K.AX[2]+19),(90,80),'mercek yukarı',26,anchor='start')
    return g
@fig
def a_drum2():
    it=mk('drum')+camera_items()
    for i in it:
        if i.part in('camera','tail'):i.hi=True
    g=Fig(it,size=(900,680),az=208,el=34,margin=1.2)
    g.label((K.CAM_X+5.5,9+6.4,K.FPC_EXIT_Z),(120,110),'arka yarık',26,anchor='start');g.label((K.CAM_X,30,K.FPC_EXIT_Z-1),(560,630),'kısa şerit buradan çıkar',26,anchor='middle')
    return g
@fig
def a_drum3():
    it=mk('servo',cable=False,dim=True)+mk('horn',dim=False)+mk('drum',hi=True,d=(12,0,0))+[Item(np.asarray(t)+[12,0,0],c,'camera',hi=True,sub=k) for k,(t,c) in enumerate(M.camera())]
    g=Fig(it,size=(900,560),az=-24,el=26,margin=1.14)
    g.arrow((K.DX[0]+11.6,9,K.AX[2]),(K.DX[0]+1.5,9,K.AX[2]),w=10)
    g.label((K.CAM_X+12,9,K.AX[2]+6),(760,60),'pencere yukarı',26,anchor='middle');g.label((K.JX[1]+12,9,K.AX[2]),(800,440),'mil',26,anchor='middle')
    return g
@fig
def a_drum4():
    cl=[(0,-1,0,-9.)]
    it=mk('servo',cable=False,dim=True,clip=cl)+mk('horn',clip=cl)+mk('drum',clip=cl)+[Item(t,c,'camera',sub=k,clip=[]) for k,(t,c) in enumerate(M.camera())]
    g=Fig(it,size=(900,420),az=0,el=4,width=58,center=(34,9,27))
    g.label((K.DX[0]+.4,9,K.AX[2]+1.4),(300,56),'Ø5 merkez deliği',25,anchor='middle');g.label((K.DX[0]-1.2,9,K.AX[2]-5),(330,400),'yapıştırıcı: kol yüzü ile tambur arası',25,RED,anchor='middle')
    return g
@fig
def a_keys1():
    it=mk('kplate',hi=True)+mk('tacts',d=(0,0,9))
    g=Fig(it,size=(900,620),az=-24,el=40,margin=1.2)
    for k in K.KEYS:g.arrow((k[0],k[1],K.KPCB_P[2]+10.5),(k[0],k[1],K.KPCB_P[2]+2.0),w=8,head=20)
    g.label((55,9,K.KPCB_P[2]+15.6),(150,70),'READ',28,anchor='middle');g.label((64,9,K.KPCB_P[2]+15.6),(720,70),'STOP',28,anchor='middle')
    return g
@fig
def a_keys2():
    it=mk('kplate',f=flip)+mk('tacts',f=flip)
    g=Fig(it,size=(900,620),az=-10,el=62,margin=1.25)
    f=lambda x,y:(x,-y,-(K.KPCB_P[2]-1.4))
    R,ST=K.KEYS;a,b=K.KLEG
    for k,(p,t,c) in enumerate(((f(R[0]-a,R[1]-b),'READ 1',BLUE),(f(R[0]+a,R[1]+b),'READ 2',RED),(f(ST[0]-a,ST[1]-b),'STOP 1',BLUE),(f(ST[0]+a,ST[1]+b),'STOP 2',RED))):
        x,y=g.P(p);tx,ty=((170,600),(330,50),(560,600),(780,50))[k];g.ringmark(p,17,c,4);g.label(p,(tx,ty),t,25,c,anchor='middle',dot=False)
    return g
@fig
def a_lid1():
    it=mk('lid_closed',dim=True)+mk('hood',hi=True,d=(0,0,12))
    g=Fig(it,size=(900,640),az=-28,el=42,margin=1.1)
    guides(g,['hood'],(0,0,12));g.arrow((16,8,K.HOOD[2]+12-6.5),(16,8,K.H+.5),w=10)
    g.label((8.8,18,K.HOOD[2]+12),(330,64),'baca ARKADA',26,anchor='middle');return g
@fig
def a_lid2():
    it=mk('lid_closed',dim=True,f=flip)+mk('hood',dim=True,f=flip)+[i for n in('capread','capstop') for i in mk(n,f=lambda t:flip(t)+np.array([0,0,11]),hi=True,col=PRINTED[n])]
    g=Fig(it,size=(900,640),az=-152+180-6,el=48,margin=1.1)
    for k in K.KEYS:g.arrow((k[0],-k[1],-K.CAP_Z+10.5),(k[0],-k[1],-K.ZTOP+1.4),w=9,head=22)
    g.label((K.KEYS[1][0],-K.KEYS[1][1],-K.CAP_Z+11),(800,80),'flanş',25,anchor='middle');return g
# ---------- assembly ----------
@fig
def s01a():
    it=mk('base',dim=True)+mk('bat',hi=True,d=(0,0,30));g=Fig(it,size=(900,800),az=-24,el=52,width=108,center=(36,30,17));drop(g,['bat'],(0,0,30));guides(g,['bat'],(0,0,30));g.sides(22,only=('ÖN','SAĞ'));return g
@fig
def s01b():
    g=Fig(mk('base',dim=True)+mk('bat',hi=True),size=(900,760),az=0,el=89.9,width=112,center=(35,31,0));p,s=K.BAT_P,K.BAT_S
    g.sides(22);g.text(*g.P((p[0]+s[0]/2,p[1]+18,7)),'PİL',34,bg=True);g.label((40.5,27,6),(290,470),'pil kabloları\nsola',25,anchor='middle')
    g.dim((42,58,7),(67,58,7),'25 mm');return g
def bret(a=0,dy=0,dz=0):
    def f(t):
        c=np.array([0,57.,7.]);t=np.asarray(t)+[0,K.BR_DY,0]-c;r=np.radians(a);R=np.array([[1,0,0],[0,np.cos(r),-np.sin(r)],[0,np.sin(r),np.cos(r)]]);return t@R.T+c+[0,dy,dz]
    return f
def ret_section(f,marks):
    x=54.5;cl=[(1,0,0,x)]
    it=mk('base',clip=cl)+mk('bat',clip=cl,col=(.80,.82,.86))+mk('batret',hi=True,clip=cl,f=f)
    g=Fig(it,size=(900,330),az=90,el=2,width=52,center=(x,39,8.6));g.text(*g.P((x,40,3.2)),'PİL',32);marks(g,x);return g
@fig
def s02a():
    def m(g,x):
        g.curve([(x,24,18.2),(x,26,17.0),(x,27.2,15.6)]) if False else None
        g.arrow((x,47,14.6),(x,55.6,10.4),w=9,head=24);g.label((x,59.0,7.8),(770,52),'arka yuva',27,anchor='middle');g.label((x,20.2,7.8),(110,190),'ön ray',27,anchor='middle')
        g.text(450,48,'≈10° eğik sokun',28,BLUE)
    return ret_section(bret(-10,0,.5),m)
@fig
def s02b():
    def m(g,x):g.arrow((x,24,16.0),(x,24,9.2),w=10,head=26);g.text(560,60,'önü indirin: düz yatsın',28,BLUE,'middle')
    return ret_section(bret(0,0,0),m)
@fig
def s02c():
    def m(g,x):
        g.arrow((x,36,10.6),(x,28,10.6),w=9,head=24);g.text(520,60,'1,3 mm öne kaydırın',28,BLUE,'middle');g.ringmark((x,20.4,7.7),30);g.ringmark((x,58.8,7.7),30)
    return ret_section(lambda t:np.asarray(t),m)
@fig
def s02d():
    kap=[];z=K.BR_Z[1]
    kap=[Item(M.box([49.0,20.85,6.2],[1.4,.1,2.2],M.KAP)[0],M.KAP,'kap',hi=False),Item(M.box([48.7,20.9,z],[1.9,2.6,.08],M.KAP)[0],M.KAP,'kap'),Item(M.box([58.7,20.9,z],[1.6,2.6,.08],M.KAP)[0],M.KAP,'kap')]
    g=Fig(mk('base',dim=True)+mk('bat',dim=True)+mk('batret',hi=True)+kap,size=(900,640),az=-18,el=60,width=62,center=(50,38,6))
    g.ringmark((54.5,20.3,8.3),34);g.ringmark((54.5,59.2,8.3),34);g.label((59.5,22,8.4),(640,610),'Kapton: omuz + ray yanı',27,anchor='middle');g.label((46,40,6.8),(120,330),'pil',28,anchor='middle');return g
WC={'5V':(.85,.15,.12),'GND':(.12,.12,.14),'3V3':(.95,.55,.10),'14':(.15,.45,.80),'15':(.25,.65,.85),'13':(.20,.60,.30),'4':(.85,.75,.15),'12':(.55,.25,.65),'2':(.55,.35,.20)}
def harness(d=(0,0,0),up=False):
    """nine wires under the MB, left out through WU into WL"""
    o=[];n=0
    for k,(nm,c) in enumerate(WC.items()):
        left=nm!='3V3';x=M.MB_XL if left else M.MB_XR;idx={'5V':0,'GND':1,'12':2,'13':3,'15':4,'14':5,'2':6,'4':7,'3V3':0}[nm];y=M.MB_PIN_Y[idx];zz=9.75-.12*(k%3)
        if up:
            P=[[x,y,9.4],[x+(1.5 if left else -2),y-.4,8.2],[44,y-1.5-k*.2,7.2-k*.15],[36-k*.4,y-5-k*1.0,4-k*.5],[30-k*.8,y-12-k*.6,1-k*.6]]
        else:
            P=([[x,y,9.3],[x-.5,y-.6,8.6],[41.0,y-1.4,8.2]] if left else [[x,y,9.4],[x-2,y,9.7],[44,y-.4,9.5],[41.4,y-1.4,8.4]])+[[40.5+(k%3-1)*.45,y-4,7.2-(k//3)*1.1],[40.5+(k%3-1)*.45,24+k*.6,6.8-(k//3)*1.1]]
        t,cc=M.tube(P,.42,c,rad=1.5);o.append(Item(np.asarray(t)+np.asarray(d,float),cc,'wire'+nm,sub=k))
    return o
@fig
def s03a():
    it=mk('base',dim=True)+old(2)+mk('mb',hi=True,d=(0,0,26))+harness((0,0,26),True);g=Fig(it,size=(900,820),az=-24,el=46,width=108,center=(36,30,20));drop(g,['mb'],(0,0,26),off=(60,0));guides(g,['mb'],(0,0,26),joints=False);g.label((31,38,24),(120,250),'9 kablo, sola',27,anchor='middle');g.sides(22,only=('ÖN','SAĞ'));return g
@fig
def s03b():
    g=Fig(mk('base')+old(2)+mk('mb',hi=True),size=(900,420),az=180,el=8,width=66,center=(44,62,15));p=(K.USB_X,64,K.USB_Z);g.ringmark(p,70);g.label((K.USB_X-6.9,63,K.USB_Z+3),(720,90),'Micro-USB, deliğin\nortasında',28,anchor='middle');g.label((16,63,9),(130,150),'hoparlör ızgarası',24,anchor='middle') if False else None;return g
@fig
def s03c():
    g=Fig(mk('base',dim=True)+mk('bat',dim=True)+mk('batret',dim=True)+mk('mb',alpha=.30)+harness(),size=(900,760),az=0,el=89.9,width=112,center=(35,31,0))
    g.label((40.5,30,7),(250,600),'WL kanalı',26,anchor='middle');g.sides(22,only=('ÖN','ARKA'));return g
@fig
def s04a():
    it=basecut(front=1.9,z0=2.2,dim=True)+old(3)+mk('erm',hi=True,d=(0,0,20))+mk('ppg',hi=True,d=(0,0,24));g=Fig(it,size=(900,680),az=-16,el=44,width=78,center=(40,16,14))
    drop(g,['erm'],(0,0,20));drop(g,['ppg'],(0,0,24));g.label((36.6,9,28),(250,70),'nabız sensörü (yüzü AŞAĞI)',25,anchor='middle');g.label((57.5,9.4,24),(720,120),'titreşim motoru',25,anchor='middle');return g
@fig
def s04b():
    it=mk('base',dim=True,f=flip)+mk('ppg',hi=True,f=flip)+mk('erm',dim=True,f=flip);g=Fig(it,size=(900,560),az=0,el=70,width=74,center=(35,-18,-2))
    g.ringmark((36.65,-9.3,0),58);g.label((36.65,-9.3,0),(640,90),'sensör pencereden\ngörünür',26,anchor='middle');g.text(*g.P((35,-34,0)),'TABANIN ALTI',28,'#3a4352');return g
@fig
def s04c():
    g=Fig(mk('base',dim=True)+old(3)+mk('erm',hi=True)+mk('ppg',hi=True),size=(900,520),az=0,el=89.9,width=72,center=(38,14,0))
    g.label((36.6,15.6,5),(420,70),'VIN·SDA·SCL·GND ayakları ARKADA',25,anchor='middle');g.label((57.5,9.4,5),(760,470),'motor: tuş rafının\narkası',24,anchor='middle');return g
@fig
def s05a():
    it=basecut(front=1.9,z0=2.2,dim=True)+old(5)+mk('reg',hi=True,d=(0,0,16))+mk('bst',hi=True,d=(0,0,27));g=Fig(it,size=(900,700),az=-16,el=40,width=74,center=(40,14,18))
    drop(g,['reg'],(0,0,16));g.arrow((35,10,38.5),(35,10,34.5),w=8,head=16);g.label((33.5,10,44),(180,90),'5 V yükseltici\n(sol yarı)',25,anchor='middle');g.label((45,9,30),(700,230),'ön kart',25,anchor='middle');g.label((45.5,14,30),(740,330),'yatık 470 µF (sağ)',25,anchor='middle');return g
@fig
def s05b():
    cl=[(0,-1,0,-9.)];it=mk('base',clip=cl,dim=True)+mk('ppg',clip=[])+mk('reg',hi=False)+mk('bst')+mk('drum',alpha=.35)
    it+=[Item(M.box([30.4,2.2,6.12],[18,13.6,.16],M.KAP)[0],M.KAP,'kap',hi=True),Item(M.box([30.0,4.2,12.52],[10,11,.16],(.95,.95,.95))[0],M.KAP,'kap2',hi=True)]
    g=Fig(it,size=(900,560),az=0,el=3,width=46,center=(39,9,16.5));g.label((47.8,2.2,6.2),(800,380),'Kapton',25,RED,anchor='middle');g.label((30.2,4.2,12.6),(130,260),'Kapton + çift\ntaraflı bant',25,RED,anchor='middle')
    g.label((28.5,2,4.0),(130,430),'nabız sensörü',24,anchor='middle');g.label((47.5,2,8),(800,300),'ön kart',24,anchor='middle');g.label((35,4,16),(150,130),'yükseltici',24,anchor='middle');g.label((44.4,2.2,12),(800,180),'470 µF',24,anchor='middle');g.label((41,3,30),(720,60),'tambur (sonra gelir)',24,anchor='middle');return g
@fig
def s06a():
    it=basecut(front=1.9,z0=2.2,dim=True)+old(7)+mk('sw',hi=True,d=(-5,0,18));g=Fig(it,size=(900,700),az=-12,el=34,width=62,center=(52,12,17))
    p=K.SW_P;a=np.array([p[0]-5+3,p[1]+2,p[2]+18-1]);b=np.array([p[0]-5+3,p[1]+2,p[2]+11.5])
    g.arrow(a,b,w=9,head=22);g.num((p[0]-5+3,p[1]+2,p[2]+14.2),'1',(-64,0),c=BLUE)
    g.label((p[0]-5+9,p[1]+3,p[2]+18+5),(800,150),'kol SAĞA',25,anchor='middle');g.label((p[0]-5-1,p[1]+6.5,p[2]+18+5),(330,110),'ayaklar ARKAYA',25,anchor='middle');return g
@fig
def s06b():
    it=basecut(front=1.9,z0=2.2,dim=True)+old(7)+mk('sw',hi=True,d=(-5,0,0));g=Fig(it,size=(900,620),az=-8,el=24,width=46,center=(56,10,12))
    p=K.SW_P;g.arrow((p[0]-5+1,p[1],p[2]+5),(p[0]+4.5,p[1],p[2]+5),w=10,head=24);g.num((p[0]-5+.6,p[1],p[2]+5),'2',(-52,0),c=BLUE);g.label((69.2,7.2,10.2),(830,120),'yarık',26,anchor='middle');return g
@fig
def s06c():
    it=mk('base')+old(7)+mk('sw',hi=True);g=Fig(it,size=(900,520),az=62,el=20,width=70,center=(60,16,14));g.ringmark((70.5,7.2,10.2),44);g.label((71,7.2,10.2),(150,110),'kol yarıktan çıkar;\nyukarı-aşağı kayar',26,anchor='start');return g
@fig
def s06d():
    it=basecut(front=1.9,z0=2.2,dim=True)+old(8)+mk('drv',hi=True,d=(0,0,20));g=Fig(it,size=(900,620),az=-12,el=36,width=58,center=(52,12,18));drop(g,['drv'],(0,0,20));g.label((55,9,37),(330,110),'titreşim sürücüsü\n(makaron içinde)',25,anchor='middle');g.label((57.5,9.4,4.6),(760,540),'motorun sol üstüne',25,anchor='middle');return g
@fig
def s07a():
    it=mk('base',dim=True)+old(9)+many(['chg','acc','perf'],hi=True,d=(0,0,30));g=Fig(it,size=(900,740),az=-14,el=56,width=96,center=(33,31,22))
    for n in('chg','acc','perf'):drop(g,[n],(0,0,30))
    g.label((12,44,37),(90,140),'TP4056',26,anchor='middle');g.label((31,49,36),(430,90),'bölme kartı',26,anchor='middle');g.label((36,24,36),(720,330),'MPU6050',26,anchor='middle');return g
@fig
def s07b():
    g=Fig(mk('base',dim=True)+old(9)+many(['chg','acc','perf'],hi=True),size=(900,760),az=0,el=89.9,width=88,center=(30,32,0))
    g.text(*g.P((11.9,36,8)),'TP4056',27);g.text(*g.P((31.2,27,8)),'MPU6050',25);g.text(*g.P((31,47,8)),'bölme kartı',22)
    for p in K.PILLARS:g.ringmark((p[0],p[1],9),13,'#7a5c00',3)
    g.curve([(14.5,22.2,9),(14.5,20.6,9),(16,18.2,9),(30,18.0,9),(38.5,18.0,9)],c=RED,w=6,head=20);g.label((18,18.1,9),(250,735),'TP4056 kabloları önden, 5. direğin sağından',23,RED,anchor='start');return g
@fig
def s08a():
    it=mk('base',dim=True)+old(12)+mk('shelf',hi=True,d=(0,0,26));g=Fig(it,size=(900,740),az=-14,el=52,width=96,center=(33,31,18))
    for p in K.PILLARS[:2]:g.arrow((p[0],p[1],K.SH_Z+25.5),(p[0],p[1],K.SH_Z+1.8),w=8,head=22)
    g.label((21.7,50,K.SH_Z+27.2),(330,80),'pim delikleri (2)',26,anchor='middle');g.label((38.6,47,K.SH_Z+27),(740,250),'kablo yarığı SAĞDA',26,anchor='middle');return g
@fig
def s08b():
    g=Fig(mk('base',dim=True)+old(12)+mk('shelf',hi=True),size=(900,760),az=0,el=89.9,width=88,center=(30,32,0))
    for k,p in enumerate(K.PILLARS):g.num((p[0],p[1],10.4),str(k+1),(-34,-30) if k in(0,1) else(-40,24) if k!=4 else(42,40),r=16,c=RED if k<2 else '#7a5c00')
    g.label((2.6,39,9),(60,420),'duvar\nrafı',24,anchor='middle');g.curve([(40.5,40,10),(40.5,46,10),(38.6,47.5,10.6),(31,48,10.6)],c=BLUE,w=7);g.label((35,48,10.6),(640,120),'MB ve alt kat kabloları\nyarıktan yukarı',24,BLUE,anchor='middle');return g
@fig
def s09a():
    it=mk('base',dim=True)+old(13)+many(['ads','amp'],hi=True,d=(0,0,24));g=Fig(it,size=(900,740),az=-14,el=54,width=96,center=(33,31,24));drop(g,['ads'],(0,0,24));drop(g,['amp'],(0,0,24));g.label((11,46,37),(100,130),'ADS1115',26,anchor='middle');g.label((34,27,37),(740,330),'PAM8403',26,anchor='middle');return g
@fig
def s09b():
    g=Fig(mk('base',dim=True)+old(13)+many(['ads','amp'],hi=True),size=(900,760),az=0,el=89.9,width=88,center=(30,32,0))
    g.text(*g.P((11.9,40,14)),'ADS1115',26);g.text(*g.P((30.2,24.5,14)),'PAM8403',26)
    (a,b),(c,d)=g.P((24.2,56.4,12)),g.P((37.2,41.0,12));g.o.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{c-a:.1f}" height="{d-b:.1f}" fill="#1257a8" fill-opacity=".18" stroke="#1257a8" stroke-width="2.5" stroke-dasharray="8 6"/>');g.text((a+c)/2,(b+d)/2-6,'WH cebi:\nkablo fazlası',23,BLUE)
    g.curve([(17,22.8,13),(17,20.2,13),(19,18.2,11),(38.5,18.0,10)],c=RED,w=6,head=20);g.label((24,18.1,11),(300,740),'ADS1115 kabloları önden sağa',23,RED,anchor='start');return g
@fig
def s10a():
    it=mk('base',dim=True)+old(15)+mk('spk',hi=True,d=(0,0,26));g=Fig(it,size=(900,700),az=-14,el=40,width=88,center=(28,40,20));drop(g,['spk'],(0,0,26));g.label((16,58,40),(240,60),'hoparlör',26,anchor='middle');g.ringmark((16,61.5,9),40) if False else None;return g
@fig
def s10b():
    g=Fig(mk('base',dim=True)+old(15)+mk('spk',hi=True),size=(900,760),az=0,el=89.9,width=88,center=(30,32,0))
    g.curve([(11.2,57.2,14),(11.2,55.4,14),(20.5,55.2,14),(23.4,54.2,14),(23.4,42.5,14),(24.6,41.0,13),(26,40,12.5)],c=RED,w=7,head=24);g.label((23.4,48,14),(620,180),'hoparlör kablosu',27,RED,anchor='middle');return g
@fig
def s10c():
    g=Fig(mk('base')+old(15)+mk('spk',hi=True),size=(900,440),az=180,el=8,width=66,center=(32,63,15));g.ringmark((16,63,9),80);g.label((16,63,9),(330,110),'ızgara = hoparlörün önü',26,anchor='middle');return g
@fig
def s11a():
    it=mk('base',dim=True)+old(16)+mk('deck',hi=True,d=(0,0,20));g=Fig(it,size=(900,740),az=-14,el=44,width=92,center=(33,31,20))
    for p in K.GD_LEGS:g.arrow((p[0],p[1],K.Z2+19.6),(p[0],p[1],K.Z2+.6),w=7,head=20)
    g.label((2.6,52,16),(90,150),'duvar çıkıntısı',25,anchor='middle');g.label((2.6,26,16),(90,660),'duvar çıkıntısı',25,anchor='middle');return g
@fig
def s11b():
    g=Fig(mk('base',dim=True)+old(16)+mk('deck',hi=True,alpha=.55),size=(900,760),az=0,el=89.9,width=88,center=(30,32,0))
    for k,p in enumerate(K.GD_LEGS):g.num((p[0],p[1],10.4),str(k+1),((44,-36),(-46,-34),(50,30))[k],r=17,c=RED)
    for y0,y1 in((23,29),(49,56)):
        (a,b),(c,d)=g.P((1.8,y1,16)),g.P((3.0,y0,16));g.o.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{c-a:.1f}" height="{d-b:.1f}" fill="{RED}" fill-opacity=".5" stroke="{RED}" stroke-width="2"/>')
    g.label((36.8,48.5,17),(700,260),'kablo yarığı',25,anchor='middle');return g
@fig
def s12a():
    it=mk('base',dim=True)+old(17)+mk('gpsm',hi=True,d=(0,0,14))+mk('gpsa',hi=True,d=(0,0,28));g=Fig(it,size=(900,740),az=-16,el=42,width=90,center=(30,31,30));drop(g,['gpsm'],(0,0,14));g.arrow((17.5,30.4,22.6+28),(17.5,30.4,22.6+14),w=9,head=22);g.label((8,52,56),(110,120),'25 × 25 anten',25,anchor='middle');g.label((31,24,33),(740,470),'GPS modülü',25,anchor='middle');return g
@fig
def s12b():
    it=mk('base',dim=True)+old(18)+mk('bst_cap',hi=True,d=(0,0,14));g=Fig(it,size=(900,680),az=-16,el=48,width=76,center=(24,28,24));drop(g,['bst_cap'],(0,0,14));g.label((21,24.5,42),(420,70),'2. 470 µF (Kapton ile)',25,anchor='middle');g.label((11.6,18.6,38),(140,330),'uçlar öne, servonun\narkasına',24,anchor='middle');return g
@fig
def s12c():
    g=Fig(mk('base',dim=True)+old(17)+many(['gpsm','gpsa','bst_cap'],hi=True),size=(900,760),az=0,el=89.9,width=88,center=(30,32,0))
    g.text(*g.P((17.5,43,30)),'ANTEN',28);g.dim((15,29.5,31),(27,29.5,31),'');g.text(*g.P((31.5,31.8,31)),'',20)
    g.dim((1.8,58.2,30),(5,58.2,30),'');g.text(*g.P((3.4,59.6,30)),'3,2 mm',21,RED);g.label((21,24.5,30),(640,640),'470 µF, antenin 2 mm önünde',24,anchor='middle');g.label((30.6,44,20),(640,250),'GPS uçları sağ yarıktan aşağı',24,BLUE,anchor='middle');return g
@fig
def s13a():
    it=mk('base',dim=True)+old(19)+mk('adasup',hi=True,d=(0,0,16));g=Fig(it,size=(900,700),az=-18,el=44,width=72,center=(34,28,28));drop(g,['adasup'],(0,0,16));g.label((36,24,42),(680,80),'taşıyıcı ayak',26,anchor='middle');return g
@fig
def s13b():
    cl=[(0,-1,0,-25.)];it=mk('base',clip=cl,dim=True)+many(['shelf','deck'],clip=cl,dim=True)+mk('adasup',hi=True,clip=cl)+many(['chg','acc','perf','ads','amp','gpsm','mb','bat','batret'],dim=True)+mk('esp',alpha=.35)
    g=Fig(it,size=(900,560),az=0,el=3,width=50,center=(46,25,16));g.line((30,25,K.BTOP),(68,25,K.BTOP),RED,2.5,'9 6');g.text(*g.P((35.6,25,28.6)),'Z = 26,4 mm: aynı hiza',25,RED);g.ringmark((36,25,16.6),34);g.label((36,25,16.6),(560,520),'desteksiz köşe: BASTIRMAYIN',25,RED,anchor='middle');return g
@fig
def s14a():
    it=mk('base',dim=True)+old(20)+mk('servo',hi=True,d=(0,0,24),cable=False)+many(['horn','drum','camera'],hi=True,d=(0,0,24));g=Fig(it,size=(900,720),az=-20,el=40,width=92,center=(34,22,30))
    g.arrow((14,9,33),(14,9,20),w=10,head=24);g.arrow((49.6,9,49),(49.6,9,31),w=8,head=22);g.label((50.4,9,29.5),(800,400),'U yuvası',26,anchor='middle');g.label((14,9,58),(220,60),'servo',26,anchor='middle');return g
@fig
def s14b():
    it=basecut(front=1.9,z0=9.0,dim=True)+old(20)+mk('servo',hi=True)+many(['horn','drum','camera'],hi=True);g=Fig(it,size=(900,640),az=-8,el=20,width=76,center=(32,9,20));g.ringmark((50.4,9,27),34);g.label((50.4,9,27),(700,90),'mil, U yuvasında',27,anchor='middle');g.ringmark((14,3,10),34);g.label((14,3,10.2),(250,600),'servo tabana tam oturur',25,anchor='middle');return g
@fig
def s14c():
    it=mk('base',dim=True)+old(20)+mk('servo')+many(['horn','drum','camera'],dim=True);g=Fig(it,size=(900,560),az=0,el=89.9,width=58,center=(25,16,24))
    g.num((8.4,11.5,34.9),'1',(-96,60),r=22,c=RED);g.num((8.4,17.4,28),'2',(-110,-56),r=22,c=RED);g.num((24,18.1,10.6),'3',(60,-96),r=22,c=RED);return g
@fig
def s14d():
    g=Fig(mk('base',dim=True)+old(20)+mk('servo')+many(['horn','drum','camera'],dim=False),size=(900,460),az=0,el=89.9,width=66,center=(33,9,0));x0,x1=K.DX
    g.ringmark((48.7,9,30),26);g.label((48.7,7.4,30),(760,390),'≈1 mm boşluk',26,RED,anchor='middle',dot=False);g.ringmark((33.0,9,30),26);g.label((33.0,7.4,30),(300,390),'kol + tambur\nduvara değmez',24,RED,anchor='middle',dot=False);return g
@fig
def s15a():
    it=basecut(front=1.9,z0=14,dim=True)+old(21)+many(['kplate','tacts'],hi=True,d=(0,0,16));g=Fig(it,size=(900,680),az=-14,el=40,width=58,center=(54,12,27));drop(g,['kplate'],(0,0,16))
    for n,p in(('sol direk',(52.9,14.6,23.5)),('sağ direk',(62.6,14.6,23.5))):g.ringmark(p,17,'#7a5c00',3)
    g.label((52.9,14.6,23.5),(150,180),'direk',24,anchor='middle');g.label((62.6,14.6,23.5),(820,250),'direk',24,anchor='middle');g.label((60,3.0,23.5),(790,560),'ön duvar rafı',24,anchor='middle');return g
@fig
def s15b():
    g=Fig(mk('base',dim=True)+old(21)+many(['kplate','tacts'],hi=True),size=(900,620),az=0,el=89.9,width=52,center=(52,14,0));g.text(*g.P((55,12.6,34)),'READ',24);g.text(*g.P((64,12.6,34)),'STOP',24);g.curve([(58.4,14.6,24),(58.8,17.4,24),(52,18.6,10),(44,18.6,8)],c=RED,w=7,head=24);g.label((50,18.6,9),(330,90),'anahtar, motor ve tuş kabloları\nön kanaldan bölmeye',24,RED,anchor='middle');return g
@fig
def s16a():
    it=mk('base',dim=True)+old(22)+mk('esp',hi=True,d=(0,0,24));g=Fig(it,size=(900,800),az=-24,el=44,width=104,center=(38,30,27));drop(g,['esp'],(0,0,24),off=(0,20));g.label((50,21,49),(720,470),'microSD ÖNDE',26,anchor='middle');g.label((54,59,47.5),(250,90),'anten ucu ARKADA',26,anchor='middle');return g
@fig
def s16b():
    cl=[(1,0,0,M.MB_XR+.01)];it=mk('base',clip=[(1,0,0,M.MB_XR)],dim=True)+many(['bat','batret'],clip=[],dim=True)+mk('mb')+mk('esp',hi=True);g=Fig(it,size=(900,430),az=90,el=2,width=60,center=(54,39,16));g.dim((66,59.0,10.4),(66,59.0,26.4),'',c=RED);q=g.P((66,60.4,18.4));g.text(q[0],q[1],'16 mm',24,RED,'middle');g.label((66,20.2,9),(110,390),'ön ray',26,anchor='middle');g.label((66,59,9),(800,390),'arka ray',26,anchor='middle');g.label((66,45,20.5),(330,60),'pinler sonuna kadar',25,anchor='middle');return g
# ---------- camera extension ----------
def cam_base(hi=(),a=0,extra=()):
    return mk('base',dim=True)+many(upto(20),dim=True)+many(['servo','horn'],dim=True)+mk('drum',dim=True)+mk('camera',dim=True)+many(['kplate','tacts'],dim=True)+mk('esp',dim=True)
@fig
def s17a():
    """4524 and cables joined outside the case"""
    o=[];x=K.CAM_X;y0=K.ADA_Y0;z=K.FPC_Z1
    o+=mk('coupler',hi=True)
    t,c=M.strip([[x,y0-16,z-1.0],[x,y0-6,z-.6],[x,y0+3,z]],9,.2,M.KAP);o.append(Item(t,c,'tail'));t,c=M.strip([[x,y0-4.5,z-.5],[x,y0+3,z]],12.5,.3,M.FFC_B);o.append(Item(t,c,'tail2'))
    t,c=M.strip([[x,y0+K.ADA_L-3,z],[x,y0+K.ADA_L+5,z]],12.5,.3,M.FFC_B);o.append(Item(t,c,'ffc'));t,c=M.strip([[x,y0+K.ADA_L+5,z],[x,y0+K.ADA_L+28,z+.6]],12.5,.25,M.FFC_C);o.append(Item(t,c,'ffc2'))
    for(a,b)in((y0-3.6,y0-.8),(y0+K.ADA_L+.8,y0+K.ADA_L+3.6)):
        t,c=M.box([x-6.0,a,z+.18],[1.3,b-a,.08],(.80,.10,.12));o.append(Item(t,c,'mark'+str(a)))
    g=Fig(o,size=(900,600),az=-30,el=46,margin=1.16);g.label((x-5.4,y0-2,z+.3),(150,470),'pin 1 işareti',27,RED,anchor='middle');g.label((x-5.4,y0+K.ADA_L+2,z+.3),(150,180),'pin 1 işareti:\nAYNI kenar',27,RED,anchor='middle');g.label((x,y0-13,z-.8),(330,570),'kamera kuyruğu',27,anchor='middle');g.label((x,y0+K.ADA_L+22,z+.6),(640,110),'70 mm FFC',27,anchor='middle');return g
@fig
def s17b():
    it=cam_base()+mk('coupler',hi=True,open_=True,d=(0,0,14));g=Fig(it,size=(900,680),az=-22,el=46,width=64,center=(44,24,30));drop(g,['coupler'],(0,0,14));g.label((34,24,26.4),(110,300),'taşıyıcı ayak',24,anchor='middle');g.label((56,24,26),(790,470),'ESP32-CAM',24,anchor='middle');return g
@fig
def s17c():
    g=Fig(cam_base()+mk('coupler',hi=True)+mk('tail',hi=False),size=(900,640),az=0,el=89.9,width=54,center=(46,24,0));y=K.ADA_Y0
    g.line((62,y,28),(70,y,28),RED,2);g.line((62,K.BRD_P[1],28),(70,K.BRD_P[1],28),RED,2);g.text(*g.P((66,y-2.2,28)),'0,8 mm taşar',24,RED);g.dim((31.6,32.2,29),(49.9,32.2,29),'18,3 mm');g.label((40.75,17.2,26),(200,600),'kısa şerit',24,anchor='middle');return g
def ffc_stage(n):
    x,w,t=K.CAM_X,K.FPC_W,.24;y0=K.ADA_Y0+K.ADA_L;z1,z2,z3=K.FPC_Z1+.08,K.FPC_Z2+.08,K.FPC_Z3+.08;o=[];st=5
    def add(p,c,nm):o.append(Item(p[0] if isinstance(p,tuple) else p,c,nm,hi=True))
    add(M.strip([[x,y0-3,z1],[x,y0+st,z1]],w,.3,M.FFC_B),M.FFC_B,'ffc');th=np.linspace(-np.pi/2,np.pi/2,14);r=(z2-z1)/2;r2=(z3-z2)/2
    if n==1:
        add(M.strip([[x,y0+st,z1],[x,y0+20,z1+5],[x,y0+40,z1+12],[x,y0+59,z1+16]],w,t,M.FFC_C),M.FFC_C,'ffc');add(M.strip([[x,y0+59,z1+16],[x,y0+67,z1+17]],w,.3,M.FFC_B),M.FFC_B,'ffc')
    if n>=2:
        P=[[x,y0+st,z1]]+[[x,K.FPC_YB1+r*np.cos(a),z1+r+r*np.sin(a)] for a in th]
        if n==2:
            add(M.strip(P+[[x,18,z2+4.0],[x,8,z2+8],[x,-2,z2+10]],w,t,M.FFC_C),M.FFC_C,'ffc');add(M.strip([[x,-2,z2+10],[x,-10,z2+11]],w,.3,M.FFC_B),M.FFC_B,'ffc')
        else:
            P+=[[x,K.FPC_YB2-r2*np.cos(a),z2+r2+r2*np.sin(a)] for a in th]
            if n==3:
                add(M.strip(P+[[x,42,z3+.6],[x,52,z3+1.5]],w,t,M.FFC_C),M.FFC_C,'ffc');add(M.strip([[x,52,z3+1.5],[x,60,z3+2.2]],w,.3,M.FFC_B),M.FFC_B,'ffc')
            else:
                h=w/2;a,b=K.FB_Y0,K.FB_Y1;xs=K.SOCK[0];add(M.strip(P+[[x,a,z3]],w,t,M.FFC_C),M.FFC_C,'ffc');add(M.poly([[x-h,a],[x+h,a],[x-h,b]],z3-.08,.16,M.FFC_C),M.FFC_C,'f1')
                if n==4:
                    add(M.poly([[x+h,a],[x+h+14,a],[x+h+14,b],[x-h,b]],z3+3.0,.16,(.80,.85,.95)),(.80,.85,.95),'f2');add(M.poly([[x+h+14,a],[x+h+22,a],[x+h+22,b],[x+h+14,b]],z3+3.0,.16,M.FFC_B),M.FFC_B,'f3')
    return o
FW=dict(size=(900,700),az=0,el=89.9,width=62,center=(50,32,0))
def ffig(n,f=None,**kw):
    k={**FW,**kw};return Fig(cam_base()+mk('coupler')+mk('tail')+(ffc_stage(n) if n<5 else mk('ffc',hi=True)),**k)
@fig
def s18a():
    g=ffig(1,center=(48,44,0),width=86,size=(900,760));g.arrow((40.75,52,32),(40.75,66,32),w=10);g.text(*g.P((66,72,30)),'düz, ARKAYA',30,BLUE);return g
@fig
def s18b():
    g=ffig(2,center=(48,22,0),width=86,size=(900,760));g.arrow((40.75,20,34),(40.75,4,34),w=10);y=K.FPC_YB1;g.line((33,y+.4,32),(48.5,y+.4,32),RED,3,'9 6');g.label((47.5,y+.4,32),(680,120),'1. dönüş: üstten öne',28,RED,anchor='middle');return g
@fig
def s18c():
    g=ffig(3,center=(48,34,0),width=86,size=(900,760));g.arrow((40.75,42,34),(40.75,56,34),w=10);y=K.FPC_YB2;g.line((33,y-.6,32),(48.5,y-.6,32),RED,3,'9 6');g.label((47.5,y-.6,32),(640,640),'2. dönüş: üstten arkaya',28,RED,anchor='middle');return g
@fig
def s18d():
    g=ffig(4,center=(52,32,0),width=70);h=K.FPC_W/2;x=K.CAM_X;g.line((x-h,K.FB_Y1,33),(x+h,K.FB_Y0,33),RED,4,'9 6');g.arrow((50,29.3,34),(62,29.3,34),w=10);g.label((x,29.4,33),(250,90),'1. 45° kat:\nsağa döner',28,RED,anchor='middle');return g
@fig
def s18e():
    g=ffig(5,center=(50,34,0),width=62);h=K.FPC_W/2;x=K.SOCK[0];g.line((x-h,K.FB_Y1,33),(x+h,K.FB_Y0,33),RED,4,'9 6');g.arrow((x,36,34),(x,42,34),w=9,head=22);g.label((x+3,28,33),(760,600),'2. 45° kat:\narkaya döner',28,RED,anchor='middle');g.label((x+5,46,27),(770,90),'sokete önden\ngirer',28,BLUE,anchor='middle');return g
@fig
def s18f():
    it=mk('coupler')+mk('esp',dim=True)+mk('tail')+mk('adasup',dim=True)+mk('ffc',hi=True)+mk('lid_closed',clip=[(1,0,0,40.75)],dim=True)+mk('drum',dim=True)
    g=Fig(it,size=(900,430),az=90,el=1,width=36,center=(40,31,27.4));g.num((54,34,27.65),'1',(-10,74),r=20,c=BLUE);g.num((47,38.1,28.2),'2',(60,-36),r=20,c=BLUE);g.num((47,22.4,29.3),'3',(-50,-46),r=20,c=BLUE);g.num((54,28,30.2),'4',(0,-54),r=20,c=RED);g.num((54,40.5,25.7),'5',(70,60),r=20,c=BLUE);g.text(*g.P((40,42,32.0)),'kapak',26);return g
# ---------- test / close ----------
def motion(a):
    it=mk('base',clip=[(1,0,0,K.CAM_X)],dim=True)+mk('lid_closed',clip=[(1,0,0,K.CAM_X)],dim=True)+mk('drum',f=lambda t:M.rot(t,a))+mk('camera',a=a,hi=True)+mk('tail',a=a)+mk('coupler')+mk('adasup',dim=True)+mk('ffc',dim=True)
    g=Fig(it,size=(600,420),az=90,el=2,width=38,center=(40.75,16.5,24.5));return g
@fig
def s19a():g=motion(-45);g.text(300,396,'−45°',44,BLUE);return g
@fig
def s19b():g=motion(0);g.text(300,396,'0°',44,BLUE);return g
@fig
def s19c():g=motion(45);g.text(300,396,'+45°',44,BLUE);return g
@fig
def s20a():
    it=mk('base',dim=True)+old(25)+many(['lid_closed','hood'],hi=True,d=(0,0,24))+mk('capread',hi=True,d=(0,0,24),col=PRINTED['capread'])+mk('capstop',hi=True,d=(0,0,24),col=PRINTED['capstop']);g=Fig(it,size=(900,760),az=-28,el=38,margin=1.08);g.arrow((46,40,55),(46,40,33),w=11,head=28) if False else None
    for p in K.POSTS:g.line((p[0],p[1],K.ZTOP+24),(p[0],p[1],K.ZTOP),'#1257a8',2,'5 5')
    g.label((8.8,18,61),(200,70),'baca servo kablosunun üstüne',25,anchor='start');g.label((50,9,K.ZTOP+22),(770,560),'tırnak U yuvasına',25,anchor='middle');return g
@fig
def s20b():
    it=many(['base']+upto(25)+['lid_closed','hood'],dim=True)+many(['capread','capstop'])+[Item(np.asarray(t)+[0,0,7],c,'scr',hi=True,sub=k) for p in K.POSTS for k,(t,c) in enumerate(M.screw(p[0],p[1],K.H))]
    g=Fig(it,size=(900,680),az=-28,el=44,margin=1.08)
    for k,p in zip('1342',K.POSTS):g.num((p[0],p[1],K.H+9),k,(0,-34),r=20,c=RED)
    return g
@fig
def s20c():
    it=many(['base']+upto(25),dim=True)+many(['lid_dev','hood','capread','capstop']);g=Fig(it,size=(900,680),az=-28,el=48,margin=1.08);return g
@fig
def s20d():
    """gap check: side view of the closed seam"""
    g=Fig(many(['base','lid_closed','hood','capread','capstop']),size=(900,420),az=-60,el=6,width=88,center=(35,31,20));g.label((0,12,31.4),(200,60),'boşluksuz oturmalı',26,RED,anchor='middle');return g
def strap_items():
    c=(.30,.36,.44);y=K.W/2;xl=-K.LUG_X+2.0+1.25;xr=70+1.3+1.25;o=[]
    for s,x in((-1,xl),(1,xr)):   # each half: from the wrist up through the lug slot, folded back outwards
        P=[[35+s*8,y,-39],[35+s*24,y,-36],[35+s*36,y,-26],[x+s*.6,y,-12],[x,y,-3],[x,y,6.2],[x+s*1.7,y,8.0],[x+s*4.6,y,5.6],[x+s*5.4,y,-3],[x+s*5.2,y,-13]]
        t,cc=M.strip(M.round_path(P,5.0,10),22,1.2,c,ax=(0,1,0));o.append(Item(t,cc,'st'+str(s),hi=True))
    return o
@fig
def s21a():
    it=many(['base']+upto(25)+['lid_closed','hood','capread','capstop'],dim=True)+strap_items();g=Fig(it,size=(900,680),az=-22,el=20,margin=1.1);g.label((-3,31,9),(150,180),'kulak yuvası\n22,5 × 2,5 mm',25,anchor='middle');return g
# ---------- wiring ----------
WN=K.WIRES if False else None
CHN={'WL':'#d9480f','WU_L':'#1257a8','WU_D':'#1257a8','WU_T':'#1257a8','WF':'#2f7d32','WD':'#8a2be2','WS':'#8a2be2','WE':'#2f7d32','WSP':'#c01c28','WSP2':'#c01c28','WA':'#d9480f','WG1':'#0b7285','WG2':'#0b7285','WSV':'#b8860b','WSV2':'#b8860b','WSV3':'#b8860b','WK':'#8a2be2','WT1':'#b8860b','WT2':'#b8860b','WT3':'#b8860b','WT4':'#b8860b','WR':'#5c4033','WCHG':'#c2255c','WADS':'#c2255c','WCAP':'#b8860b','WH':'#0b7285'}
def hexc(h):return tuple(int(h[k:k+2],16)/255 for k in(1,3,5))
def chan(names):
    o=[]
    for n,(a,b) in zip(M.C['WIRE_NAMES'],M.C['WIRES']):
        if n in names:o.append(Item(M.box(a,np.subtract(b,a),(0,0,0))[0],hexc(CHN[n]),'ch'+CHN[n]))
    return o
def chlabels(g,L):
    W=dict(zip(M.C['WIRE_NAMES'],M.C['WIRES']))
    for n,xy in L:
        a,b=W[n];c=((a[0]+b[0])/2,(a[1]+b[1])/2,b[2]);x,y=g.P(c)
        if xy is None:g.text(x,y+8,n,21,'#fff' if False else INK)
        else:g.label(c,xy,n,23,CHN[n],anchor='middle')
@fig
def w1():
    it=mk('base',dim=True)+many(['ppg','reg','erm','drv','sw','chg','acc','perf','bat','batret'],dim=True)+chan(['WL','WU_L','WU_D','WU_T','WF','WD','WS','WE','WCHG','WSV3','WSV2','WR']);g=Fig(it,size=(900,800),az=0,el=89.9,width=92,center=(35,30,0))
    chlabels(g,[('WL',(380,60)),('WU_T',(700,60)),('WF',(560,770)),('WD',(850,520)),('WS',(850,680)),('WCHG',(80,590)),('WSV3',(300,770)),('WSV2',(80,690)),('WR',(440,700))]);return g
@fig
def w2():
    it=mk('base',dim=True)+many(['shelf','ads','amp','spk','deck'][:4],dim=True)+chan(['WSP','WSP2','WA','WH','WADS','WT3','WT4','WSV3','WL']);g=Fig(it,size=(900,800),az=0,el=89.9,width=92,center=(35,30,0))
    chlabels(g,[('WSP',(120,60)),('WSP2',(330,60)),('WH',(520,60)),('WA',(720,300)),('WADS',(70,590)),('WT3',(60,700)),('WSV3',(420,770))]);return g
@fig
def w3():
    it=mk('base',dim=True)+many(['shelf','ads','amp','spk','deck','gpsm','gpsa','bst_cap','adasup','servo','horn','drum','kplate','tacts'],dim=True)+chan(['WG1','WT1','WT2','WCAP','WK']);g=Fig(it,size=(900,800),az=0,el=89.9,width=92,center=(35,30,0))
    chlabels(g,[('WG1',(640,200)),('WT1',(90,770)),('WCAP',(330,600)),('WK',(800,560))]);return g

@fig
def fit():
    g=Fig([Item(M.mesh('fittest'),M.INNER,'fit')],size=(900,520),az=-14,el=52,margin=1.12)
    for k,p,o in((1,(7,6,1.6),(-30,74)),(2,(34,6,12),(-40,60)),(3,(49,5,8),(30,74)),(4,(64,6,3),(40,66)),(5,(80,4,5.6),(20,70)),(6,(92,4,1.2),(20,60)),(7,(6.5,31,5),(-60,-50)),(8,(24,25,9),(-20,-70)),(9,(42,33,4),(0,-80)),(10,(67,28,1.6),(40,-60))):g.num(p,str(k),o,r=21)
    return g
