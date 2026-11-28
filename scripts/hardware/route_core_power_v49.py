import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""VDD11 edge-ball/capacitor and ground-return routing without rule relaxation."""
from pathlib import Path
import json,math,shutil,subprocess
import pcbnew as p
from power_host_native_utils import sha,copper
from core_power_graph_v49 import named_groups as partition
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/host-core-cluster';O=R/'hardware/v10/research/core-power-routing';H=O/'host';assert not(O/'review-manifest.json').exists();H.mkdir(parents=True,exist_ok=True);old='rehber-v48-core-cluster';name='rehber-v49-core-power';cp=json.loads((S/'checkpoint-check.json').read_text())
for row in cp['current_reports']:
 f=R/row['report'];assert sha(f)==row['sha256'];assert all(sha(R/a)==h for a,h in json.loads(f.read_text())['source_sha256'].items())
for a,h in cp['deliverables_sha256'].items():assert sha(R/a)==h
for f in(S/'host').iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True)
 elif f.suffix in['.kicad_sch','.kicad_sym']or f.name in['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
source=S/'host'/(old+'.kicad_pcb');target=H/(name+'.kicad_pcb');b=p.LoadBoard(str(source));fps={f.GetReference():f for f in b.GetFootprints()};before=partition(b);oldcu=copper(b);ids=[];specs=[];layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu];V='MCU_VDD11';G='GND'
def xy(v):return(p.ToMM(v.x)-100,p.ToMM(v.y)-100)
def pad(r,n):return next(q for q in fps[r].Pads()if q.GetNumber()==n)
def at(r,n):return xy(pad(r,n).GetPosition())
def vec(a):return p.VECTOR2I(p.FromMM(100+a[0]),p.FromMM(100+a[1]))
def track(a,c,l,net,w=.15):
 if math.dist(a,c)<1e-7:return
 t=p.PCB_TRACK(b);t.SetStart(vec(a));t.SetEnd(vec(c));t.SetWidth(p.FromMM(w));t.SetLayer(l);t.SetNet(b.FindNet(net));s=['track',net,l,sorted([list(a),list(c)]),w];u=ident('core49/'+json.dumps(s,sort_keys=True));t.m_Uuid.Clone(p.KIID(u));b.Add(t);ids.append(u);specs.append(s)
def branch(points,l,net):
 for a,c in zip(points,points[1:]):track(a,c,l,net)
def via(a,net,side=None):
 v=p.PCB_VIA(b);v.SetPosition(vec(a));v.SetNet(b.FindNet(net));pair=[p.F_Cu,p.B_Cu]if side is None else[p.In1_Cu,p.In2_Cu]if side=='I'else[p.F_Cu,p.In1_Cu]if side=='F'else[p.In2_Cu,p.B_Cu];v.SetViaType(p.VIATYPE_THROUGH if side is None else p.VIATYPE_BLIND_BURIED if side=='I'else p.VIATYPE_MICROVIA);v.SetLayerPair(*pair);d,dr=(.5,.3)if side in[None,'I']else(.3,.1);v.SetDrill(p.FromMM(dr))
 for l in layers:v.SetWidth(l,p.FromMM(d))
 s=['via',net,list(a),pair,d,dr];u=ident('core49/'+json.dumps(s,sort_keys=True));v.m_Uuid.Clone(p.KIID(u));b.Add(v);ids.append(u);specs.append(s)
# Both VDD11 balls are perimeter balls. Their tracks leave the array outwards;
# the vias sit outside the maximum MCU body with project placement margin.
a17=(36.12,18.9);k2=(39.0,23.69);fa=(36.25,18.7);fk=(38.9,22.3);fb=(40.65,22.4);ba=(36.35,19.3);bk=(38.9,23.15);bb=(40.2,23.15)
for point,side in[(a17,'B'),(k2,'B'),(fa,'F'),(fk,'F'),(fb,'F'),(ba,'I'),(bk,'I'),(bb,'I')]:via(point,V,side)
track(at('U201','A17'),a17,p.B_Cu,V);track(at('U201','K2'),k2,p.B_Cu,V);branch([a17,ba,bk,k2],p.In2_Cu,V);track(bb,k2,p.In2_Cu,V);track(fa,ba,p.In1_Cu,V);track(fk,bk,p.In1_Cu,V);track(fb,bb,p.In1_Cu,V)
track(at('C1111','1'),fa,p.F_Cu,V);track(at('C1112','1'),fk,p.F_Cu,V);track(at('C1114','1'),fb,p.F_Cu,V);track(at('C1113','1'),a17,p.B_Cu,V)
# Each return reaches a real inner GND plane. Separate F bypass return avoids
# forcing the100nF return through the neighbouring2.2uF capacitor terminal.
g1=(35.2,20.55);g2=(39.6,22.65);g3=(36.1,18.1);g4=(40.0,22.5)
via(g1,G,'F');via(g2,G,'F');via(g3,G);via(g4,G,'F');track(g3,(35.65,8.25),p.In1_Cu,G,.25);track(at('C1111','2'),g1,p.F_Cu,G);track(at('C1112','2'),g2,p.F_Cu,G);branch([at('C1114','2'),(40.0,23.5),g4],p.F_Cu,G);branch([at('C1113','2'),(35.05,18.0),(36.1,18.0),g3],p.B_Cu,G)
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(target),b);assert set(copper(b))-set(oldcu)==set(ids)and all(copper(b)[u]==x for u,x in oldcu.items())
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('drc',['pcb','drc','--all-track-errors','--schematic-parity','--format','json','-o',str(O/'native-all-tracks.json'),str(target)]),('erc',['sch','erc','--format','json','-o',str(H/'erc.json'),str(target.with_suffix('.kicad_sch'))]),('netlist',['sch','export','netlist','--format','kicadxml','-o',str(H/'netlist.xml'),str(target.with_suffix('.kicad_sch'))])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=180);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(label,q.stderr)
drc=json.loads((O/'native-all-tracks.json').read_text());viol=[q for q in drc['violations']if any(t['uuid']in ids for t in q['items'])];(O/'new-copper-violations.json').write_text(json.dumps(viol,indent=2)+'\n');groups=partition(b)
def together(net,refs):return any(set(refs)<=set(g)for g in groups[net])
goals={'all_VDD11_edge_balls_and_four_caps':together(V,['U201.A17','U201.K2','C1111.1','C1112.1','C1113.1','C1114.1']),'all_four_cap_returns_to_RF_ground':together(G,['C1111.2','C1112.2','C1113.2','C1114.2','U901.105'])};splits={net:g for net,gs in before.items()for g in gs if not any(set(g)<=set(h)for h in groups[net])}
report={'status':'CORE_VDD11_GROUND_ROUTE_ATTEMPT_NOT_YET_ACCEPTED','new_copper_UUIDs':ids,'new_geometry_specs':specs,'new_copper_DRC':viol,'goals':goals,'source_pad_group_splits':splits,'source_copper':len(oldcu),'final_copper':len(b.GetTracks()),'native_whole_DRC_ratsnest':[len(drc['violations']),b.GetConnectivity().GetUnconnectedCount(False)],'schematic_parity':len(drc['schematic_parity']),'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),R/'scripts/common/core_power_graph_v49.py',R/'scripts/common/power_host_native_utils.py',R/'scripts/hardware/check_power_blade_native.py',R/'scripts/common/kicad_sheet_writer.py',S/'checkpoint-check.json',source,target,O/'native-all-tracks.json',H/'erc.json',H/'netlist.xml']},'HDI_process_PDN_effectiveC_ESR_physical_validation_NOT_done':True,'full_core_3V3_other_ground_NRST_and_remaining_MCU_signals_NOT_routed':True,'physical_test':False,'goal_complete':False};(O/'routing-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['source_sha256','new_geometry_specs','new_copper_UUIDs']},indent=2));assert not viol and all(goals.values())and not splits and not drc['schematic_parity'];report['status']='PASS_LOCAL_VDD11_AND_FOUR_CAP_RETURNS_NOT_WORKING_MCU_OR_FULL_HOST';(O/'routing-check.json').write_text(json.dumps(report,indent=2)+'\n')
