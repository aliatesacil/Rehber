import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""65refs,13real100n substitutions; two-face XY search, not body-fit proof."""
from pathlib import Path
import os,sys,json,hashlib,copy,shutil,subprocess,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-compact-moving-'+k.lower())
from kicad_sexpr import parse,emit,child,children
import pcbnew as pcb
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/moving-camera-circuit';O=R/'hardware/v10/research/compact-moving-camera';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();old='rehber-moving-camera';name='rehber-compact-moving-camera';sources={Path(__file__),R/'scripts/common/kicad_sexpr.py'}
for p in S.iterdir():
 if p.is_dir()and p.name in ['MovingBridge.pretty','symbols']:shutil.copytree(p,O/p.name,dirs_exist_ok=True);sources|={v for v in p.rglob('*')if v.is_file()}
 elif p.suffix in ['.kicad_sch','.kicad_pro','.kicad_dru']or p.name in ['fp-lib-table','sym-lib-table']:
  dest=O/p.name.replace(old,name);dest.write_text(p.read_text().replace(old,name));sources.add(p)
changed={'C'+str(i)for i in [703,706,709,*range(710,720)]};assert len(changed)==13
smallFP='MovingBridge:BridgePower__TDK_C0603_0201_REVIEW';mpn='C0603X5R1A104K030BC'
for p in O.glob('*.kicad_sch'):
 d=parse(p.read_text());modified=False
 for s in children(d,'symbol'):
  ref=next(v[2]for v in children(s,'property')if v[1]=='Reference')
  if ref not in changed:continue
  next(v for v in children(s,'property')if v[1]=='Footprint')[2]=smallFP
  props={v[1]:v for v in children(s,'property')}
  for key,val in [('MPN',mpn),('Datasheet','https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no='+mpn),('Qualification','0201 candidate;Ceff/ESR/placement/assembly unqualified')]:
   if key in props:props[key][2]=val
   else:s.append(['property',key,val,['at',*child(s,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
  modified=True
 if modified:p.write_text(emit(d)+'\n')
# Native source footprint local geometry, including line stroke, converted to um.
board=pcb.LoadBoard(str(S/(old+'.kicad_pcb')));sources.add(S/(old+'.kicad_pcb'));plugin=pcb.PCB_IO_MGR.PluginFind(pcb.PCB_IO_MGR.KICAD_SEXP)
for f in list(board.GetFootprints()):
 if f.GetReference()not in changed:continue
 g=plugin.FootprintLoad(str(O/'MovingBridge.pretty'),smallFP.split(':')[1]);assert g
 g.SetReference(f.GetReference());g.SetValue(f.GetValue());g.SetFPID(pcb.LIB_ID(*smallFP.split(':')));g.SetPath(f.GetPath());g.SetPosition(f.GetPosition());g.Reference().SetVisible(True);g.Reference().SetLayer(pcb.F_Fab);g.Reference().SetTextSize(pcb.VECTOR2I(pcb.FromMM(.7),pcb.FromMM(.7)));g.Value().SetVisible(False)
 nets={p.GetNumber():(p.GetNetname(),p.GetPinFunction(),p.GetPinType())for p in f.Pads()if p.GetNumber()};board.Add(g)
 for pad in g.Pads():
  if not pad.GetNumber():continue
  net,func,typ=nets[pad.GetNumber()];pad.SetNet(board.FindNet(net));pad.SetPinFunction(func);pad.SetPinType(typ)
 board.DeleteNative(f)
fps={f.GetReference():f for f in board.GetFootprints()};assert len(fps)==65
entries=[]
# Only selected low-height candidates use front; other heights remain unqualified.
frontEligible={r for r in fps if r.startswith('R')}|changed|{'C1802','C1803','C702','C705','C708','J1801','J1802'}
for ref,f in sorted(fps.items()):
 bounds=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==pcb.F_CrtYd];assert bounds
 l=min(b.GetLeft()for b in bounds)//1000;t=min(b.GetTop()for b in bounds)//1000;r=-(-max(b.GetRight()for b in bounds)//1000);b=-(-max(b.GetBottom()for b in bounds)//1000)
 # Extra4um on every rectangle to avoid equality/rounding ambiguity.
 entries.append({'ref':ref,'offset_um':[l-int(f.GetPosition().x)//1000,t-int(f.GetPosition().y)//1000],'width_um':r-l+4,'height_um':b-t+4,'allowed_faces':['F','B']if ref in frontEligible else['B']})

settings=board.GetDesignSettings();settings.SetBoardThickness(pcb.FromMM(.4));pcb.SaveBoard(str(O/'seed.kicad_pcb'),board)
padOptions={}
for ref,numbers in [('U1801',['2','3']),('C1801',['1']),('C1802',['1'])]:
 f=fps[ref];padOptions[ref]={}
 for side in ['F','B']:
  f.SetOrientationDegrees(0)
  if side=='B':f.Flip(f.GetPosition(),False)
  for rot in range(4):
   f.SetOrientationDegrees(90*rot);bb=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==(pcb.F_CrtYd if side=='F'else pcb.B_CrtYd)];left=min(v.GetLeft()for v in bb);top=min(v.GetTop()for v in bb)
   padOptions[ref][side+str(rot)]={pad.GetNumber():[round((pad.GetPosition().x-left)/1000),round((pad.GetPosition().y-top)/1000)]for pad in f.Pads()if pad.GetNumber()in numbers}
(O/'geometry.json').write_text(json.dumps({'entries':entries,'power_pad_options_um':padOptions,'source_sha256':{str(p.relative_to(R)):sha(p)for p in sorted(sources)}},indent=2)+'\n')
print('PREPARED65native footprints;13capacitor substitutions')
