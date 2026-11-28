import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Widen selected existing power segments with conservative foreign-copper screening."""
from pathlib import Path
import os,json,shutil,re,tempfile,subprocess,math
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/wider-power-'+k.lower())
import pcbnew as p
from shapely.geometry import box,Point,LineString,Polygon
from shapely.ops import unary_union
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/thin-ferrite-candidate'
O=R/'hardware/v10/research/wider-modem-power';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists()
old='rehber-v37-thin-ferrite';name='rehber-v38-wider-modem-power'
for f in sorted(S.iterdir()):
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:
  (O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
board=S/(old+'.kicad_pcb');b=p.LoadBoard(str(board));tracks={q.m_Uuid.AsString():q for q in b.GetTracks()}
budget=json.loads((S/'resistance-screen.json').read_text());selected={u for row in budget['rows']for u in row['native_segment_UUIDs']}
cut=R/'mechanical/v26-lowered-main/lowered_main.scad';ct=cut.read_text().split('module main26(){',1)[1].split('module uncut26(){',1)[0]
polys=[Polygon(json.loads(s))for s in re.findall(r'polygon\((\[\[.*?\]\])\);',ct)];outline=polys[0]
for h in polys[1:]:outline=outline.difference(h)
layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu]
def xy(v):return tuple(p.ToMM(q)-100 for q in v)
def shape(q):
 if isinstance(q,p.PCB_VIA):return Point(xy(q.GetPosition())).buffer(p.ToMM(q.GetWidth(q.TopLayer()))/2,resolution=64)
 return LineString([xy(q.GetStart()),xy(q.GetEnd())]).buffer(p.ToMM(q.GetWidth())/2,resolution=64)
padshapes=[]
for f in b.GetFootprints():
 for pad in f.Pads():
  bb=pad.GetBoundingBox();g=box(p.ToMM(bb.GetX())-100,p.ToMM(bb.GetY())-100,p.ToMM(bb.GetRight())-100,p.ToMM(bb.GetBottom())-100)
  for layer in layers:
   if pad.IsOnLayer(layer):padshapes.append((layer,pad.GetNetname(),g))
changed=[];kept=[]
for net in ['NRF_MAIN_3V8','NRF_VDD']:
 obstacles={}
 for layer in layers:
  gs=[g for l,n,g in padshapes if l==layer and n!=net]
  for q in b.GetTracks():
   if q.GetNetname()!=net and q.IsOnLayer(layer):gs.append(shape(q))
  obstacles[layer]=unary_union(gs)
 for u in sorted(selected):
  q=tracks[u]
  if q.GetNetname()!=net:continue
  assert not isinstance(q,p.PCB_VIA)
  line=LineString([xy(q.GetStart()),xy(q.GetEnd())]);oldwidth=p.ToMM(q.GetWidth())
  foreign_gap=line.distance(obstacles[q.GetLayer()]);edge_gap=line.distance(outline.boundary)
  chosen=oldwidth
  for width in [.5,.45,.4,.35,.3,.25]:
   if width<=oldwidth+1e-9:continue
   if outline.covers(line)and edge_gap-width/2>=.5-1e-8 and foreign_gap-width/2>=.205-1e-8:chosen=width;break
  if chosen>oldwidth+1e-9:
   q.SetWidth(p.FromMM(chosen));changed.append({'uuid':u,'net':net,'layer':b.GetLayerName(q.GetLayer()),'old_width_mm':oldwidth,'new_width_mm':chosen,'length_mm':q.GetLength()/1e6,'screen_foreign_copper_gap_mm':foreign_gap-chosen/2,'proposed_cut_gap_mm':edge_gap-chosen/2})
  else:kept.append(u)
assert changed
p.ZONE_FILLER(b).Fill(b.Zones())
def blocks(raw):
 depth=0;quote=False;escape=False;start=0
 for i,ch in enumerate(raw):
  if quote:
   if escape:escape=False
   elif ch=='\\':escape=True
   elif ch=='"':quote=False
  elif ch=='"':quote=True
  elif ch=='(':
   depth+=1
   if depth==2:start=i
  elif ch==')':
   if depth==2:yield start,i+1,raw[start:i+1]
   depth-=1
raw=board.read_text();doc=parse(raw);netids={q[2]:q[1]for q in children(doc,'net')}
zones={q.m_Uuid.AsString()for q in b.Zones()if not q.GetIsRuleArea()};replaceids=zones|{q['uuid']for q in changed}
replacement={}
with tempfile.TemporaryDirectory(prefix='wider-power-native-')as tmp:
 f=Path(tmp)/'native.kicad_pcb';p.SaveBoard(str(f),b);saved=f.read_text();netnames={q[1]:q[2]for q in children(parse(saved),'net')}
 for _,_,block in blocks(saved):
  q=parse(block);uu=children(q,'uuid')
  if uu and uu[0][1]in replaceids:replacement[uu[0][1]]=re.sub(r'\(net (\d+)(?=[\s)])',lambda m:'(net '+netids[netnames[m[1]]],block)
assert replacement.keys()==replaceids
edits=[]
for a,z,block in blocks(raw):
 q=parse(block);uu=children(q,'uuid')
 if uu and uu[0][1]in replaceids:edits.append((a,z,replacement[uu[0][1]]))
for a,z,block in reversed(edits):raw=raw[:a]+block+raw[z:]
target=O/(name+'.kicad_pcb');target.write_text(raw)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)])]:
 proc=subprocess.run([cli,*args],capture_output=True,text=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr);assert proc.returncode==0,(label,proc.stdout,proc.stderr)
report={'status':'SELECTED_POWER_TRACK_WIDTHS_INCREASED_NO_NEW_TRACKS_POSES_OR_SCHEMATIC_CHANGE',
 'project':str((O/(name+'.kicad_pro')).relative_to(R)),'changed_tracks':changed,'selected_tracks_kept_at_source_width_UUIDs':kept,
 'refilled_source_zone_UUIDs':sorted(zones),'conservative_foreign_pad_bounding_boxes_used':True,
 'net_groups_processed_sequentially_new_widths_block_later_foreign_net':True,
 'native_DRC_and_all_pad_connectivity_acceptance_still_required':True,
 'physical_test':False,'goal_complete':False}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'widened':len(changed),'kept':len(kept),'widths_mm':sorted({q['new_width_mm']for q in changed})}))
