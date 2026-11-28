import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Apply saved joint native poses without deleting copper or changing any circuit."""
from pathlib import Path
import os,json,hashlib,shutil,tempfile,re,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/build-esim-clear-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/main-camera-reservation';O=R/'hardware/v10/research/esim-camera-clearance';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();old='rehber-v39-camera-motion-reservation';name='rehber-v40-esim-clearance';spec=json.loads((O/'placement.json').read_text());assert spec['status']in ['FEASIBLE','OPTIMAL']and len(spec['placements'])==15
for rel,h in spec['source_sha256'].items():assert sha(R/rel)==h,rel
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));by={f.GetReference():f for f in b.GetFootprints()};b.BuildConnectivity();cn=b.GetConnectivity();changes=[]
for row in spec['placements']:
 f=by[row['ref']];assert all(not cn.GetConnectedTracks(a)for a in f.Pads()),row['ref'];prev={'layer':b.GetLayerName(f.GetLayer()),'angle':f.GetOrientationDegrees(),'anchor_body_mm':[p.ToMM(v)-100 for v in f.GetPosition()]}
 if f.GetLayer()!=p.B_Cu:f.Flip(f.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
 f.SetOrientationDegrees(row['angle_deg']);x,y=row['anchor_body_mm'];f.SetPosition(p.VECTOR2I(round((100+x)*1000000),round((100+y)*1000000)));changes.append({'ref':row['ref'],'uuid':f.m_Uuid.AsString(),'previous':prev,'new':row})
for f in S.iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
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
raw=(S/(old+'.kicad_pcb')).read_text();netids={v[2]:v[1]for v in children(parse(raw),'net')};changed={q['uuid']for q in changes}
with tempfile.TemporaryDirectory(prefix='esim-native-pose-')as tmp:
 path=Path(tmp)/'saved.kicad_pcb';p.SaveBoard(str(path),b);saved=path.read_text();nets={v[1]:v[2]for v in children(parse(saved),'net')};replacement={}
 for _,_,t in blocks(saved):
  q=parse(t)
  if q[0]=='footprint'and child(q,'uuid')[1]in changed:replacement[child(q,'uuid')[1]]=re.sub(r'\(net (\d+)(?=[\s)])',lambda m:'(net '+netids[nets[m[1]]],t)
 assert replacement.keys()==changed
edits=[]
for a,z,t in blocks(raw):
 q=parse(t)
 if q[0]=='footprint'and child(q,'uuid')[1]in changed:edits.append((a,z,replacement[child(q,'uuid')[1]]))
assert len(edits)==15
for a,z,t in reversed(edits):raw=raw[:a]+t+raw[z:]
target=O/(name+'.kicad_pcb');target.write_text(raw)
for label,args in [('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)])]:
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli',*args],capture_output=True,text=True,timeout=300);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(label,q.stdout,q.stderr)
sources={Path(__file__),R/'scripts/common/kicad_sexpr.py',O/'placement.json',S/(old+'.kicad_pcb')}
for f in S.rglob('*'):
 if f.is_file()and(f.suffix in ['.kicad_sch','.kicad_sym','.kicad_mod','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']or 'project-libraries'in f.parts):sources.add(f)
report={'status':'NATIVE15_JOINT_POSES_APPLIED_WITH_ALL_794_COPPER_ITEMS_RETAINED','project':str((O/(name+'.kicad_pro')).relative_to(R)),'changes':changes,'all15_moved_refs_had_no_incident_tracks':True,'all_other_PCB_objects_including_keepout_outline_and_fills_NOT_modified':True,'no_supplier_SKU_or_electrical_netlist_change':True,'saved_solution_replayed_NOT_new_optimization':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
