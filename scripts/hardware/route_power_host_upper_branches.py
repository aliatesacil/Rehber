import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Local power/return branches inside the upper main board; no route to off-body MCU."""
from pathlib import Path
import json,shutil,subprocess,collections,math
import pcbnew as p
from power_host_native_utils import sha,partition,copper
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-host-routing';H=O/'host';assert not(O/'review-manifest.json').exists();source=O/'orphan-cleaned-host.kicad_pcb';target=H/'rehber-v46-power-host.kicad_pcb';probe=H/'upper-route-probe.kicad_pcb';b=p.LoadBoard(str(source));by={f.GetReference():f for f in b.GetFootprints()};layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu];newids=[];specs=[];cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for ext in ['.kicad_pro','.kicad_dru']:shutil.copyfile(target.with_suffix(ext),probe.with_suffix(ext))
def drc(path,label,all_tracks=False,parity=False):
 args=[cli,'pcb','drc','--format','json','-o',str(O/(label+'.json'))]
 if all_tracks:args.append('--all-track-errors')
 if parity:args.append('--schematic-parity')
 q=subprocess.run([*args,str(path)],capture_output=True,text=True,timeout=180);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0;return json.loads((O/(label+'.json')).read_text())
p.SaveBoard(str(probe),b);baseline=drc(probe,'upper-before-all-tracks',True);before_groups=partition(b)
def pad(ref,pin):return next(q for q in by[ref].Pads()if q.GetNumber()==pin)
def xy(q):return(p.ToMM(q.x)-100,p.ToMM(q.y)-100)
def vec(q):return p.VECTOR2I(p.FromMM(100+q[0]),p.FromMM(100+q[1]))
def track(a,c,layer,net,width):
 if math.dist(a,c)<1e-7:return
 t=p.PCB_TRACK(b);t.SetStart(vec(a));t.SetEnd(vec(c));t.SetWidth(p.FromMM(width));t.SetLayer(layer);t.SetNet(b.FindNet(net));key=['track',net,layer,sorted([list(a),list(c)]),width];uid=ident('host46/'+json.dumps(key,sort_keys=True));t.m_Uuid.Clone(p.KIID(uid));b.Add(t);newids.append(uid);specs.append(key)
def via(q,net,front=None):
 v=p.PCB_VIA(b);v.SetPosition(vec(q));v.SetNet(b.FindNet(net));pair=[p.F_Cu,p.B_Cu]if front is None else[p.F_Cu,p.In1_Cu]if front else[p.In2_Cu,p.B_Cu];v.SetViaType(p.VIATYPE_THROUGH if front is None else p.VIATYPE_MICROVIA);v.SetLayerPair(*pair);v.SetDrill(p.FromMM(.3 if front is None else .1))
 for l in layers:v.SetWidth(l,p.FromMM(.5 if front is None else .3))
 key=['via',net,list(q),pair,.5 if front is None else .3,.3 if front is None else .1];uid=ident('host46/'+json.dumps(key,sort_keys=True));v.m_Uuid.Clone(p.KIID(uid));b.Add(v);newids.append(uid);specs.append(key)
def branch(points,layer,net,width):
 for a,c in zip(points,points[1:]):track(a,c,layer,net,width)
# PRE source terminal pair to the existing health-host PRE terminal; buck feed remains open.
pre=(28.65,4.1);health_pre=(36.325,2.9);via(pre,'PRE_3V8');via(health_pre,'PRE_3V8',False);branch([xy(pad('J2101','2').GetPosition()),xy(pad('J2101','1').GetPosition()),pre],p.F_Cu,'PRE_3V8',.25);track(pre,health_pre,p.In2_Cu,'PRE_3V8',.25);track(health_pre,xy(pad('J1901','3').GetPosition()),p.B_Cu,'PRE_3V8',.15)
# Switch OUT pair to ferrite input. The existing ferrite output/remaining rail layout is unchanged.
out=(28.65,7.3);ferrite=(24.0,8.075);via(out,'NRF_MAIN_3V8');via(ferrite,'NRF_MAIN_3V8',False);branch([xy(pad('J2101','6').GetPosition()),xy(pad('J2101','5').GetPosition()),out],p.F_Cu,'NRF_MAIN_3V8',.25);track(out,ferrite,p.In2_Cu,'NRF_MAIN_3V8',.25);track(ferrite,xy(pad('FB901','1').GetPosition()),p.B_Cu,'NRF_MAIN_3V8',.25)
# All six switch-host return contacts to the established inner ground reference.
ground=(26.75,6.0);via(ground,'GND');branch([xy(pad('J2101','3').GetPosition()),(26.75,5.7),ground,(26.75,6.5),xy(pad('J2101','4').GetPosition())],p.F_Cu,'GND',.25)
for pin in ['7','8','10','12']:
 a=xy(pad('J2101',pin).GetPosition());q=(28.65,a[1]);via(q,'GND',True);track(a,q,p.F_Cu,'GND',.25)
# Four health-host ground contacts fan away from the 0.5mm terminal row.
for pin in ['1','4','14','15']:
 a=xy(pad('J1901',pin).GetPosition());q=(a[0]-.2,5.45)if pin=='15'else(a[0],5.15);via(q,'GND',False);track(a,q,p.B_Cu,'GND',.15)
branch([(35.325,5.15),(36.825,5.15),(41.825,5.15),(42.125,5.45)],p.In2_Cu,'GND',.25);branch([(35.325,5.15),(35.325,8.25),(35.65,8.25)],p.In2_Cu,'GND',.25)
# PG to its local pull-up; the U201 input at X77.3mm is deliberately still unrouted.
pg=(27.1,12.1);pull=(30.75,20.8);via(pg,'NRF_MAIN_PG',True);via(pull,'NRF_MAIN_PG',True);track(xy(pad('J2101','11').GetPosition()),pg,p.F_Cu,'NRF_MAIN_PG',.15);branch([pg,(27.0,18.5),pull],p.In1_Cu,'NRF_MAIN_PG',.15);track(pull,xy(pad('R13','1').GetPosition()),p.F_Cu,'NRF_MAIN_PG',.15)
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(probe),b);after=drc(probe,'upper-attempt-all-tracks',True);violations=[v for v in after['violations']if any(t['uuid']in newids for t in v['items'])];actual=partition(b)
def together(net,refs):return any(set(refs)<=set(g)for g in actual[net])
goals={'PRE_health_branch':together('PRE_3V8',['J2101.1','J2101.2','J1901.3']),'OUT_ferrite_input':together('NRF_MAIN_3V8',['J2101.5','J2101.6','FB901.1']),'PG_local_pullup':together('NRF_MAIN_PG',['J2101.11','R13.1']),'port_health_and_RF_ground':together('GND',['J2101.'+n for n in ['3','4','7','8','10','12']]+['J1901.'+n for n in ['1','4','14','15']]+['U901.105'])};splits={net:g for net,groups in before_groups.items()for g in groups if not any(set(g)<=set(h)for h in actual.get(net,[]))}
report={'status':'UPPER_LOCAL_BRANCH_ATTEMPT_NOT_YET_ACCEPTED','new_copper_UUIDs':newids,'new_geometry_specs':specs,'new_copper_native_DRC':violations,'goals':goals,'preexisting_pad_group_splits':splits,'baseline_all_track_DRC':len(baseline['violations']),'attempt_all_track_DRC':len(after['violations']),'MCU_REQ_and_PG_inputs_at_X77mm_NOT_routed':True,'lower_buck_to_upper_PRE_feed_NOT_routed':True,'physical_test':False,'goal_complete':False};(O/'upper-attempt.json').write_text(json.dumps(report,indent=2)+'\n')
assert not violations,violations;assert all(goals.values())and not splits,(goals,splits)
shutil.copyfile(probe,target);final=drc(target,'upper-final-drc',False,True);assert not final['schematic_parity'];report['status']='PASS_LOCAL_UPPER_POWER_RETURN_AND_PULLUP_BRANCHES_NOT_COMPLETE_HOST';report['native_whole_DRC']=len(final['violations']);report['native_ratsnest']=b.GetConnectivity().GetUnconnectedCount(False);report['source_sha256']={str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/common/power_host_native_utils.py',R/'scripts/hardware/check_power_blade_native.py',R/'scripts/common/kicad_sheet_writer.py',source,target,O/'upper-before-all-tracks.json',O/'upper-attempt-all-tracks.json',O/'upper-final-drc.json']};(O/'routing-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],report['goals'],report['native_whole_DRC'],report['native_ratsnest'])
