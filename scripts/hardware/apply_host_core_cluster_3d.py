import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Apply the16-cap/MCU plan that includes actual3D Hall and swept-camera constraints."""
from pathlib import Path
import json,shutil,subprocess
import pcbnew as p
from power_host_native_utils import sha,copper,partition
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-core-cluster';H=O/'host';assert not(O/'review-manifest.json').exists();target=H/'rehber-v48-core-cluster.kicad_pcb';planfile=O/'placement-3d-plan.json';j=json.loads(planfile.read_text());assert j['status']in['OPTIMAL','FEASIBLE'];assert all(sha(R/f)==h for f,h in j['source_sha256'].items());assert len(j['selected_NOT_applied'])==16
source=O/'before-3d-placement.kicad_pcb'
if not source.exists():
 shutil.copyfile(target,source);shutil.copyfile(O/'native-all-tracks.json',O/'before-3d-native-all-tracks.json');old=json.loads((O/'build-check.json').read_text());old['source_sha256'][str(source.relative_to(R))]=old['source_sha256'].pop(str(target.relative_to(R)));old['source_sha256'][str((O/'before-3d-native-all-tracks.json').relative_to(R))]=old['source_sha256'].pop(str((O/'native-all-tracks.json').relative_to(R)));old['status']='INITIAL_NATIVE_ONLY_BUILD_BEFORE_HALL_CAMERA_3D_REPLACEMENT';(O/'initial-build-check.json').write_text(json.dumps(old,indent=2)+'\n');(O/'build-check.json').unlink()
b=p.LoadBoard(str(source));pre=partition(b);cu=copper(b);fs={f.GetReference():f for f in b.GetFootprints()};contract=lambda board:{q.m_Uuid.AsString():(f.GetReference(),q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType(),q.GetSize().x,q.GetSize().y,q.GetShape())for f in board.GetFootprints()for q in f.Pads()};oldcontracts=contract(b)
for ref,s in j['selected_NOT_applied'].items():
 f=fs[ref]
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T))
 if s['side']=='B':f.Flip(f.GetPosition(),False)
 f.Rotate(f.GetPosition(),p.EDA_ANGLE(s['rotation_deg'],p.DEGREES_T));f.SetPosition(p.VECTOR2I(p.FromMM(100+s['body_XY_mm'][0]),p.FromMM(100+s['body_XY_mm'][1])))
x,y=j['MCU_body_XY_mm'];fs['U201'].SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)));assert fs['U201'].GetLayer()==p.B_Cu and contract(b)==oldcontracts and copper(b)==cu;p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(target),b)
q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','drc','--all-track-errors','--format','json','--schematic-parity','-o',str(O/'native-all-tracks.json'),str(target)],capture_output=True,text=True,timeout=180);(O/'drc-3d-placement.log').write_text(q.stdout+q.stderr);assert q.returncode==0
v=json.loads((O/'native-all-tracks.json').read_text());refs=set(j['selected_NOT_applied'])|{'U201'};ids={q.m_Uuid.AsString()for r in refs for q in[fs[r],*list(fs[r].Pads())]};selected=[z for z in v['violations']if any(q['uuid']in ids for q in z['items'])];(O/'selected-core-violations.json').write_text(json.dumps(selected,indent=2)+'\n');assert not selected and not v['schematic_parity'],selected;post=partition(b);assert all(any(set(g)<=set(h)for h in post[n])for n,groups in pre.items()for g in groups)
parts=json.loads((O/'component-candidates.json').read_text())['parts'];current=[]
for s in parts:
 f=fs[s['ref']];s['pose']={'side':'F'if f.GetLayer()==p.F_Cu else'B','body_XY_mm':[p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100],'orientation_deg':f.GetOrientationDegrees()};current.append(s)
(O/'component-placement.json').write_text(json.dumps({'status':'CURRENT_NATIVE16_CAP_MPN_AND_POSES','parts':current,'MCU_B_body_XY_mm':j['MCU_body_XY_mm'],'effectiveC_ESR_process_HDI_and_routes_NOT_qualified':True,'physical_test':False,'goal_complete':False},indent=2)+'\n')
report={'status':'PASS_NATIVE17_PART_3D_PLAN_APPLICATION_PENDING_INDEPENDENT_HEIGHT_AND_CONTRACT_CHECKS','native_refs':284,'native_pad_primitives':1444,'native_copper':512,'all512_source_copper_and_all_pad_UUID_net_function_type_sizes_preserved':True,'source_pad_groups_NO_splits':True,'moved_capacitors':16,'MCU_B_body_XY_mm':j['MCU_body_XY_mm'],'native_selected17_all_track_DRC':0,'native_whole_DRC_ratsnest':[len(v['violations']),b.GetConnectivity().GetUnconnectedCount(False)],'schematic_parity':0,'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),R/'scripts/common/power_host_native_utils.py',source,target,planfile,O/'component-placement.json',O/'native-all-tracks.json']},'physical_test':False,'goal_complete':False};(O/'placement-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
