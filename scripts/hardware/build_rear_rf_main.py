import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native B-side RF placement; keep untouched raw PCB blocks unchanged."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,re
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-rear-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/four-layer-thin-main';O=R/'hardware/v10/research/rear-rf-main';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists();assert(S/'review-manifest.json').exists();old='rehber-v30-four-layer-main';name='rehber-v31-rear-rf-main';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();sources={Path(__file__),R/'scripts/common/kicad_sexpr.py',S/(old+'.kicad_pcb')}
for f in sorted(S.iterdir()):
 if f.is_dir() and (f.name.endswith('.pretty') or f.name=='project-libraries'):
  shutil.copytree(f,O/f.name,dirs_exist_ok=True);sources|={q for q in f.rglob('*') if q.is_file()}
 elif f.suffix in ['.kicad_sch','.kicad_sym'] or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:
  (O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name));sources.add(f)
placements={"R6":[28.135,20.434,0],"U3":[39.403,23.357,0],"C17":[35.0,20.8,90],"C14":[36.8,22.14,0],"C18":[37.709,23.669,90],"Q501":[42.671,22.774,90],"C23":[24.735,20.815,0],"R502":[41.936,20.009,90],"R12":[34.654,23.608,90],"C13":[36.179,23.358,0],"R11":[40.8,19.755,90]}
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));by={f.GetReference():f for f in b.GetFootprints()};f=by['U901'];assert f.GetLayer()==p.F_Cu;oldpos=p.VECTOR2I(f.GetPosition());oldangle=f.GetOrientationDegrees();b.BuildConnectivity();cn=b.GetConnectivity();thermal={t.m_Uuid.AsString() for pad in f.Pads() for t in cn.GetConnectedTracks(pad)};assert len(thermal)==36
tracks={t.m_Uuid.AsString():t for t in b.GetTracks()};assert all(isinstance(tracks[u],p.PCB_VIA) and tracks[u].GetNetname()=='GND' and tracks[u].GetViaType()==p.VIATYPE_THROUGH for u in thermal)
removed={t.m_Uuid.AsString() for r in placements for pad in by[r].Pads() for t in cn.GetConnectedTracks(pad)};assert not removed & thermal
zone_ids={'dd1a92a0-166a-48bb-9f1b-62d0e7637ea4','c766e9e3-57bb-4bc8-9224-63a5bcb2f4e3'};zones=[q for q in b.Zones() if q.m_Uuid.AsString() in zone_ids];assert len(zones)==2 and all(q.GetNetname()=='GND' for q in zones)
f.Flip(oldpos,p.FLIP_DIRECTION_LEFT_RIGHT);afterflip=f.GetOrientationDegrees();delta=0-afterflip;newpos=p.VECTOR2I(p.FromMM(132),p.FromMM(111.5));f.SetOrientationDegrees(0);f.SetPosition(newpos)
for q in [tracks[u] for u in thermal]+zones:
 q.Flip(oldpos,p.FLIP_DIRECTION_LEFT_RIGHT);q.Rotate(oldpos,p.EDA_ANGLE(delta,p.DEGREES_T));q.Move(newpos-oldpos)
for r,(x,y,a) in placements.items():
 q=by[r];assert q.GetLayer()==p.B_Cu;q.Flip(q.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT);q.SetOrientationDegrees(a);q.SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)))
# Raw block substitution retains every unrelated object verbatim and removes
# obsolete incident stubs explicitly, rather than leaving misleading old routes.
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
changed_fp={by[r].m_Uuid.AsString() for r in ['U901',*placements]};changed=changed_fp|thermal|zone_ids
with tempfile.TemporaryDirectory(prefix='rehber-rear-native-') as tmp:
 path=Path(tmp)/'native.kicad_pcb';p.SaveBoard(str(path),b);replacement={}
 old_netids={q[2]:q[1] for q in children(parse((S/(old+'.kicad_pcb')).read_text()),'net')};saved_netnames={q[1]:q[2] for q in children(parse(path.read_text()),'net')}
 def restore_netids(text):return re.sub(r'\(net (\d+)(?=[\s)])',lambda m:'(net '+old_netids[saved_netnames[m[1]]],text)
 for a,z,t in blocks(path.read_text()):
  q=parse(t);uu=children(q,'uuid')
  if uu and uu[0][1] in changed:replacement[uu[0][1]]=restore_netids(t)
 assert replacement.keys()==changed
raw=(S/(old+'.kicad_pcb')).read_text();edits=[]
for a,z,t in blocks(raw):
 q=parse(t);uu=children(q,'uuid')
 if not uu:continue
 uid=uu[0][1]
 if uid in changed:edits.append((a,z,replacement[uid]))
 elif uid in removed:edits.append((a,z,''))
assert len(edits)==len(changed)+len(removed)
for a,z,t in reversed(edits):raw=raw[:a]+t+raw[z:]
target=O/(name+'.kicad_pcb');target.write_text(raw);rebuilt=p.LoadBoard(str(target));assert len(list(rebuilt.GetFootprints()))==295 and rebuilt.GetCopperLayerCount()==4
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)])]:
 proc=subprocess.run([cli,*args],capture_output=True,text=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr);assert proc.returncode==0,(label,proc.stdout,proc.stderr)
report={'status':'REAR_RF_NATIVE295_CANDIDATE_WITH11_B_TO_F_RELOCATIONS','project':str((O/(name+'.kicad_pro')).relative_to(R)),'U901_new_body_center_mm':[32,11.5],'U901_layer':'B.Cu','U901_orientation_deg':0,'eleven_F_placements_body_mm_deg':placements,'moved_thermal_through_via_UUIDs':sorted(thermal),'moved_GND_zone_UUIDs':sorted(zone_ids),'obsolete_incident_tracks_removed_UUIDs':sorted(removed),'removed_track_net_names':{u:tracks[u].GetNetname() for u in sorted(removed)},'changed_footprint_UUIDs':sorted(changed_fp),'old_U901_position_mm':[p.ToMM(oldpos.x),p.ToMM(oldpos.y)],'old_U901_orientation_deg':oldangle,'flip_direction':'LEFT_RIGHT','rotation_after_flip_deg':delta,'new_U901_position_mm':[132,111.5],'changed_object_count':len(changed),'new_signal_fanout_NOT_routed':True,'native_outline_NOT_lowered_MCAD_cut':True,'finished_assembly_mount_Z_not_in_PCB_file':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(q.relative_to(R)):sha(q) for q in sorted(sources)}}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','obsolete_incident_tracks_removed_UUIDs','removed_track_net_names','changed_object_count']}))
