"""Builds the v82 PoC assembly guide: exports every part from poc82.scad, renders the drawings, writes the page and the PDF.
Output: mechanical/v82-poc-dilimlenmis/montaj-rehberi/ (index.html, page.html, img/, REHBER-PoC-Birlestirme-Rehberi.pdf).
Needs: OPENSCAD env var (as check_poc82.py), gcc, firefox, gs; run with .tools/placement-python/bin/python.
Arguments: figure name patterns to redraw only those; --svg redraws only the lettering; --nopdf skips the PDF."""
import fnmatch,os,subprocess,sys,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[2];V=R/'mechanical/v82-poc-dilimlenmis';SCAD=V/'poc82.scad';OUT=V/'montaj-rehberi'
CACHE=Path(os.environ.setdefault('REHBER_GUIDE_CACHE','/tmp/rehber-guide-poc82'));MESH=CACHE/'mesh'
sys.path.insert(0,str(HERE))
PARTS={'base':'base();','shelf':'shelf();','deck':'deck();','adasup':'ada_sup();','batret':'bat_ret();','lid_closed':'lid_plate("closed");','lid_dev':'lid_plate("dev");','hood':'hood_tile();','drum':'drum(0);','kplate':'kplate();',
 'capread':'intersection(){keycaps();translate([0,-50,0])cube([59.5,200,200]);}','capstop':'difference(){keycaps();translate([0,-50,0])cube([59.5,200,200]);}','fittest':'fit_test();'}
CONST='''L W H WALL FLOOR LID ZTOP AX DR DWALL JR CAM CAM_X SG_H SG_TOWER SG_W SG_L SG_SHAFT SERVO_P SERVO_S SG_STACK DX JX BOSS_X AXCLR HORN_R HOOD BRD_P BRD_S MB_H BTOP SOCK USB_X USB_Z BAT_P BAT_S BR_X BR_TX BR_Y BR_BY BR_Z BR_DY CHG_P CHG_S ACC_P ACC_S PERF_P PERF_S ADS_P ADS_S AMP_P AMP_S SH_Z SH_T Z2 PILLARS GD_Z GD_T GD_LEGS GPSM_P GPSM_S GPSA_P GPSA_S SPK_P SPK_S PPG_P PPG_S PPG_WIN REG_P REG_S REG_CAP_P REG_CAP_S BST_P BST_S BST_CAP_P BST_CAP_S DRV_P DRV_S ERM_C ERM_D ERM_H KPCB_P KPCB_S KEYS KSW KLEG CAP_Z KCAP_D KPOST KPOST2 SW_P SW_S SW_LEV SW_LEV_L SW_TRAVEL POSTS POST_D LUG_X LUG_H WIRES WIRE_NAMES FPC_W FPC_EXIT_Z ADA_Y0 ADA_W ADA_L ADA_H FPC_Z1 FPC_Z2 FPC_Z3 FPC_YB1 FPC_YB2 FB_Y0 FB_Y1 FPC_SOCK_S0 FPC_STIFF FPC_T FPC_INS_4524'''.split()
def export():
    MESH.mkdir(parents=True,exist_ok=True);stamp=MESH/'const.echo'
    if stamp.exists() and stamp.stat().st_mtime>SCAD.stat().st_mtime:return
    o=os.environ.get('OPENSCAD','/tmp/rehber-build-tools/kicad/usr/bin/openscad');k=Path(o).parents[1];env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':f"{k}/lib:{k}/lib/x86_64-linux-gnu:"+os.environ.get('LD_LIBRARY_PATH','')}
    P=[]
    for n,body in PARTS.items():
        s=CACHE/f'{n}.scad';s.write_text(f'include <{SCAD}>\n{body}\n');P.append((n,subprocess.Popen([o,'-o',str(MESH/f'{n}.stl'),str(s)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)))
    for n,p in P:
        e=p.communicate()[1]
        if p.returncode:sys.exit(f'{n}: {e.decode()[-400:]}')
    s=CACHE/'const.scad';s.write_text(f'include <{SCAD}>\n'+'\n'.join(f'echo("C","{v}",{v});' for v in CONST));subprocess.run([o,'-o',str(stamp),str(s)],env=env,check=True,capture_output=True)
def one(a):
    n,svgonly=a;import figs,asm,content
    big={f for s in content.PREP+content.ASM if len(s[5])>=3 for f,_ in s[5]}|{'w1','w2','w3'}
    asm.Fig.SCALE=1.24 if n in big else 1.06;g=figs.FIG[n]()
    if not svgonly:g.save(OUT/'img'/f'{n}.webp')
    (CACHE/'svg'/f'{n}.inner').write_text(g.svg('img/'+n+'.webp'))
def main():
    pats=[a for a in sys.argv[1:] if not a.startswith('--')];svgonly='--svg' in sys.argv;t=time.time()
    export();(OUT/'img').mkdir(parents=True,exist_ok=True);(CACHE/'svg').mkdir(exist_ok=True)
    import figs,page
    used=page.used();L=[n for n in figs.FIG if n in used and(not pats or any(fnmatch.fnmatch(n,p) for p in pats))]
    with ProcessPoolExecutor(min(8,os.cpu_count())) as e:list(e.map(one,[(n,svgonly) for n in L]))
    page.build(OUT,CACHE/'svg')
    if '--nopdf' not in sys.argv:
        raw=CACHE/'raw.pdf';pdf=OUT/'REHBER-PoC-Birlestirme-Rehberi.pdf';subprocess.run([sys.executable,str(HERE/'pdf.py'),str(OUT/'index.html'),str(raw),str(CACHE/'firefox-profile')],check=True)
        q='<< /QFactor 0.35 /Blend 1 /HSamples [1 1 1 1] /VSamples [1 1 1 1] >>'
        subprocess.run(['gs','-q','-dNOPAUSE','-dBATCH','-sDEVICE=pdfwrite','-dCompatibilityLevel=1.6',f'-sOutputFile={pdf}','-dAutoFilterColorImages=false','-dColorImageFilter=/DCTEncode','-dColorImageResolution=300','-dColorImageDownsampleThreshold=1.1','-dDownsampleColorImages=true','-c',f'<< /ColorACSImageDict {q} /ColorImageDict {q} >> setdistillerparams','-f',str(raw)],check=True)
    print(len(L),'drawings,',round(time.time()-t),'s')
if __name__=='__main__':main()
