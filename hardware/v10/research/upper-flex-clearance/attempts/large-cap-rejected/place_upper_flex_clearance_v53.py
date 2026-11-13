"""Real native two-part relocation to clear a static FPC flap; no port claim."""
from pathlib import Path
import json,shutil,re,subprocess
import pcbnew as p
from power_host_native_utils import sha,copper,blocks
from core_power_graph_v49 import uuid_groups
R=Path(__file__).resolve().parents[1];S=R/'hardware/v10/research/core-power-routing';O=R/'hardware/v10/research/upper-flex-clearance';H=O/'host';H.mkdir(parents=True,exist_ok=True)
old='rehber-v49-core-power';name='rehber-v53-upper-flex';cp=json.loads((S/'checkpoint-check.json').read_text())
for f,h in cp['deliverables_sha256'].items():assert sha(R/f)==h
for f in(S/'host').iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True)
 elif f.suffix in['.kicad_sch','.kicad_sym']or f.name in['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
source=S/'host'/(old+'.kicad_pcb');target=H/(name+'.kicad_pcb');b=p.LoadBoard(str(source));before=uuid_groups(b);cu=copper(b);fps={f.GetReference():f for f in b.GetFootprints()};poses={}
for ref,xy in [('U101',(25.482,21.984)),('R403',(27.4,22.5)),('C23',(33.4,23.0))]:
 f=fps[ref];poses[ref]={'before_XY_mm':[p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100],'before_side':f.GetLayerName()}
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 if ref in ['R403','C23']:f.SetOrientationDegrees(90)
 f.SetPosition(p.VECTOR2I(p.FromMM(100+xy[0]),p.FromMM(100+xy[1])));poses[ref].update(after_XY_mm=list(xy),after_side=f.GetLayerName(),orientation_degrees=f.GetOrientationDegrees())
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(target),b);assert copper(b)==cu
# All other footprint blocks must remain byte-identical, not just ref counts.
def fpblocks(path):
 return{re.search(r'\(property "Reference" "([^"\n]+)"',t)[1]:t for a,z,t in blocks(path.read_text())if t.startswith('(footprint ')}
a,z=fpblocks(source),fpblocks(target);assert set(a)==set(z)and len(a)==284
assert all(a[ref]==z[ref]for ref in a if ref not in poses)
after=uuid_groups(b);splits={net:g for net,gs in before.items()for g in gs if not any(set(g)<=set(h)for h in after[net])};assert not splits
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('drc',['pcb','drc','--all-track-errors','--schematic-parity','--format','json','-o',str(O/'native-all-tracks.json'),str(target)]),('erc',['sch','erc','--format','json','-o',str(H/'erc.json'),str(target.with_suffix('.kicad_sch'))]),('netlist',['sch','export','netlist','--format','kicadxml','-o',str(H/'netlist.xml'),str(target.with_suffix('.kicad_sch'))])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=180);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
j=json.loads((O/'native-all-tracks.json').read_text());ids={fps[ref].m_Uuid.AsString()for ref in poses}|{q.m_Uuid.AsString()for ref in poses for q in fps[ref].Pads()};selected=[q for q in j['violations']if any(v['uuid']in ids for v in q['items'])]
report={'status':'THREE_NATIVE_PARTS_PLACED_ON_F_FOR_FLEX_CLEARANCE_NOT_COMPLETE_HOST','poses':poses,'all281_other_footprint_blocks_exact':True,'all545_source_copper_exact':True,'assigned_physical_pad_group_splits':splits,'selected_DRC':selected,'native_whole_DRC_ratsnest':[len(j['violations']),b.GetConnectivity().GetUnconnectedCount(False)],'schematic_parity':len(j['schematic_parity']),'source_sha256':{str(q.relative_to(R)):sha(q)for q in[source,target,O/'native-all-tracks.json',H/'netlist.xml',H/'erc.json',Path(__file__).resolve()]},'physical_test':False,'goal_complete':False}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['source_sha256']},indent=2));assert not selected and not j['schematic_parity']
