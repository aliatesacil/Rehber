import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,sys,json,subprocess
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-compact-apply-'+k.lower())
import pcbnew as pcb
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/front-socket-clearance-moving';assert not(O/'review-manifest.json').exists(),'Frozen stage';name='rehber-clearance-moving-camera'
result=json.loads((O/'solver-check.json').read_text());entries=result['entries'];board=pcb.LoadBoard(str(O/'seed.kicad_pcb'));fps={f.GetReference():f for f in board.GetFootprints()}
placed=[]
for e in entries:
 choice=next(p for p in result['solver_placements']if p['ref']==e['ref']);x,y,side,rot,w,h=choice['x'],choice['y'],choice['side'],choice['rot'],choice['w'],choice['h'];f=fps[e['ref']]
 if e['ref']=='J701':f.SetValue('5034802400 / FLAT CAMERA REVIEW')
 # Place using the actual transformed courtyard box after native flip/rotation.
 if side=='B':f.Flip(f.GetPosition(),False)
 f.SetOrientationDegrees(90*rot)
 bb=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==(pcb.F_CrtYd if side=='F'else pcb.B_CrtYd)]
 left=min(b.GetLeft()for b in bb);top=min(b.GetTop()for b in bb);dx=x*1000-left;dy=y*1000-top;f.Move(pcb.VECTOR2I(int(dx),int(dy)))
 if f.GetFPID().GetLibItemName()=='RehberCamera__TI_DQN0004A_TPS7A20':
  for g in f.GraphicalItems():
   if g.GetLayer()==pcb.B_SilkS and g.GetShape()==pcb.SHAPE_T_CIRCLE:g.SetLayer(pcb.B_Fab)
 placed.append({'ref':e['ref'],'face':side,'rotation_deg':90*rot,'rect_um':[x,y,x+w,y+h],'native_anchor_mm':[pcb.ToMM(f.GetPosition().x),pcb.ToMM(f.GetPosition().y)]})
for d in list(board.GetDrawings()):board.RemoveNative(d)
for a,z in [((0,0),(21.7,0)),((21.7,0),(21.7,13.2)),((21.7,13.2),(19.7,15.2)),((19.7,15.2),(0,15.2)),((0,15.2),(0,0))]:
 d=pcb.PCB_SHAPE(board);d.SetShape(pcb.SHAPE_T_SEGMENT);d.SetStart(pcb.VECTOR2I(pcb.FromMM(a[0]),pcb.FromMM(a[1])));d.SetEnd(pcb.VECTOR2I(pcb.FromMM(z[0]),pcb.FromMM(z[1])));d.SetLayer(pcb.Edge_Cuts);d.SetWidth(pcb.FromMM(.05));board.Add(d)
settings=board.GetDesignSettings();settings.SetBoardThickness(pcb.FromMM(.4));board.SetFileName(str(O/(name+'.kicad_pcb')));pcb.SaveBoard(str(O/(name+'.kicad_pcb')),board)
# Preserve hierarchy path root UUID; changed project names are resolved from XML.
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
def run(a,log):
 p=subprocess.run([cli,*a],text=True,capture_output=True);(O/log).write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr
run(['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],'netlist.log')
run(['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))],'erc.log');run(['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(O/(name+'.kicad_pcb'))],'drc.log')
result['placements']=placed;result['board_thickness_candidate_mm']=.4;result['full_fit_proven']=False;(O/'placement.json').write_text(json.dumps(result,indent=2)+'\n');print('APPLIED65two-face native footprint coordinates')
