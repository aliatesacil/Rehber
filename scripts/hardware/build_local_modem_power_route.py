import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,shutil,re,tempfile,subprocess,uuid
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-power-route-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from shapely.geometry import Polygon
from kicad_sexpr import parse,child,children
from local_modem_power_router import Router,NS
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/rear-rf-main';O=R/'hardware/v10/research/local-modem-power-route';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists() and(S/'review-manifest.json').exists();old='rehber-v31-rear-rf-main';name='rehber-v32-local-modem-power';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();sources={Path(__file__),R/'scripts/common/local_modem_power_router.py',R/'scripts/common/kicad_sexpr.py',S/(old+'.kicad_pcb')}
for f in sorted(S.iterdir()):
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,O/f.name,dirs_exist_ok=True);sources|={q for q in f.rglob('*')if q.is_file()}
 elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name));sources.add(f)
cut=R/'mechanical/v26-lowered-main/lowered_main.scad';text=cut.read_text().split('module main26(){',1)[1].split('module uncut26(){',1)[0];outlines=[Polygon(json.loads(s))for s in re.findall(r'polygon\((\[\[.*?\]\])\);',text)];outline=outlines[0]
for hole in outlines[1:]:outline=outline.difference(hole)
sources.add(cut);b=p.LoadBoard(str(S/(old+'.kicad_pcb')));router=Router(b,outline)
for ref,num in [('U3','4'),('C13','2'),('C18','2'),('C17','2'),('R12','2'),('C14','2')]:router.ground(ref,num)
router.connect(('C18','2'),('C13','2'),.25,'GND_LOCAL_BRIDGE')
qod_start=router.pos(router.pad('U3','5').GetPosition());qod_end=router.pos(router.pad('R11','1').GetPosition())
for endpoint,point,label in [(qod_start,(40.2,24.6),'QOD_U3'),(qod_end,(40.5,20.9),'QOD_R11')]:
 ix,iy=router.snap(point);assert router.via_mask('NRF_MAIN_QOD')[iy,ix],label
 router.route('NRF_MAIN_QOD',endpoint,point,.15,label+'_escape',allow_vias=False);router.via('NRF_MAIN_QOD',point,label+'_microvia')
for i,(a,bp)in enumerate(zip([(40.2,24.6),(43.5,24.65),(43.5,20.75)],[(43.5,24.65),(43.5,20.75),(40.5,20.9)])):router.route('NRF_MAIN_QOD',a,bp,.15,'QOD_inner_'+str(i),startlayer=1,endlayer=1,allow_vias=False)
for A,B,w,label in [(('U3','1'),('U3','2'),.25,'VBIAS_VIN'),(('C13','1'),('U3','2'),.25,'INPUT_BYPASS'),(('U3','6'),('C18','1'),.25,'OUTPUT_BYPASS'),(('C18','1'),('C17','1'),.25,'OUTPUT_BULK'),(('C17','1'),('R11','2'),.25,'QOD_OUTPUT_BRANCH'),(('U3','8'),('R12','1'),.15,'ON'),(('U3','7'),('C14','1'),.15,'CT')]:router.connect(A,B,w,label)
z=p.ZONE(b);z.m_Uuid.Clone(p.KIID(str(uuid.uuid5(NS,'local_GND_plane_In1'))));z.SetLayer(p.In1_Cu);z.SetNetCode(router.codes['GND']);z.SetLocalClearance(p.FromMM(.2));z.SetMinThickness(p.FromMM(.2));z.SetThermalReliefGap(p.FromMM(.2));z.SetThermalReliefSpokeWidth(p.FromMM(.25));z.SetPadConnection(p.ZONE_CONNECTION_FULL);z.Outline().NewOutline()
for x,y in [(34,16),(44.4,16),(44.4,24.9),(34,24.9)]:pt=router.xy((x,y));z.Outline().Append(pt.x,pt.y)
b.Add(z);router.newids.append(z.m_Uuid.AsString());p.ZONE_FILLER(b).Fill(b.Zones())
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
raw=(S/(old+'.kicad_pcb')).read_text();doc=parse(raw);oldnetids={q[2]:q[1]for q in children(doc,'net')};oldzones={child(q,'uuid')[1]for q in children(doc,'zone')};replacement={}
with tempfile.TemporaryDirectory(prefix='rehber-power-native-')as tmp:
 temp=Path(tmp)/'native.kicad_pcb';p.SaveBoard(str(temp),b);native=temp.read_text();netnames={q[1]:q[2]for q in children(parse(native),'net')}
 for _,_,block in blocks(native):
  q=parse(block);uids=children(q,'uuid')
  if uids and uids[0][1]in oldzones|set(router.newids):replacement[uids[0][1]]=re.sub(r'\(net (\d+)(?=[\s)])',lambda m:'(net '+oldnetids[netnames[m[1]]],block)
assert replacement.keys()==oldzones|set(router.newids);edits=[]
for a,c,block in blocks(raw):
 q=parse(block);uids=children(q,'uuid')
 if uids and uids[0][1]in oldzones:edits.append((a,c,replacement[uids[0][1]]))
for a,c,block in reversed(edits):raw=raw[:a]+block+raw[c:]
raw=raw.rstrip()[:-1]+'\n'+'\n'.join(replacement[u]for u in router.newids)+'\n)\n';target=O/(name+'.kicad_pcb');target.write_text(raw)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)])]:
 proc=subprocess.run([cli,*args],capture_output=True,text=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr);assert proc.returncode==0,(label,proc.stdout,proc.stderr)
report={'status':'LOCAL_MODEM_POWER_TRACKS_AND_IN1_GND_PLANE_GENERATED_NOT_QUALIFIED','project':str((O/(name+'.kicad_pro')).relative_to(R)),'routes':router.routes,'new_vias':router.vias,'new_object_UUIDs':router.newids,'new_GND_zone_UUID':z.m_Uuid.AsString(),'zone_layer':'In1.Cu','zone_polygon_body_mm':[[34,16],[44.4,16],[44.4,24.9],[34,24.9]],'source_zones_refilled_UUIDs':sorted(oldzones),'all_footprint_positions_preserved':True,'all_legacy60_tracks_preserved':True,'manufacturing_current_thermal_RF_transient_and_full_supply_not_qualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
