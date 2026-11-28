import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-compact-access-'+k.lower())
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/compact-moving-camera';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
meta=json.loads((O/'native-main-outline.json').read_text());main=p.LoadBoard(str(R/meta['source']));pol=p.SHAPE_POLY_SET();assert main.GetBoardPolygonOutlines(pol)and pol.OutlineCount()==1;contour=pol.Outline(0);actual=[[p.ToMM(contour.CPoint(i).x),p.ToMM(contour.CPoint(i).y)]for i in range(contour.PointCount())];assert actual==meta['points_mm']
check=json.loads((O/'native-check.json').read_text());rects=check['native_rectangles'];row=next(v for v in rects if v['ref']=='J701');l,t,r,b=row['rect_um'];board=p.LoadBoard(str(O/'rehber-compact-moving-camera.kicad_pcb'));f=next(v for v in board.GetFootprints()if v.GetReference()=='J701');assert f.GetLayer()==p.B_Cu and abs(f.GetOrientationDegrees())<.001
anchorY=f.GetPosition().y/1000;assert abs(t-anchorY+4125)<1 and abs(b-anchorY-775)<1 # actual native mirrored +Y entry becomes -Y
strip=[l,t-2500,r,t];conflicts=[]
for v in rects:
 if v['face']!='B'or v['ref']=='J701':continue
 x,y,z,w=v['rect_um'];overlap=max(0,min(r,z)-max(l,x))*max(0,min(t,w)-max(t-2500,y))
 if overlap>1:conflicts.append(v['ref'])
assert not conflicts
world=[23.25+l/1000,25.8+(t-2500)/1000,23.25+r/1000,25.8+t/1000];assert 0<=world[0]<world[2]<=47 and 0<=world[1]<world[3]<=41
sip=next(v for v in board.GetFootprints()if v.GetReference()=='U1801');supplies={str(k):next(pad for pad in sip.Pads()if pad.GetNumber()==str(k)).GetPosition()for k in [2,3]};power=[]
for ref in ['C1801','C1802']:
 cap=next(v for v in board.GetFootprints()if v.GetReference()==ref);v=next(pad for pad in cap.Pads()if pad.GetNumber()=='1').GetPosition();distance=min(abs(v.x-z.x)+abs(v.y-z.y)for z in supplies.values())/1000000
 power.append({'ref':ref,'nearest_SiP_pin2_or3_L1_mm':distance,'same_face_as_SiP':cap.GetLayer()==sip.GetLayer(),'inherited_project_target_max_L1_mm':1.5,'project_target_met':distance<=1.5 and cap.GetLayer()==sip.GetLayer(),'current_short_connection_XY_target_met':distance<=1.5,'bypass_requires_unqualified_via_path':ref=='C1802','not_manufacturer_trace_or_PI_qualification':True})
assert all(v['current_short_connection_XY_target_met']for v in power) and power[0]['same_face_as_SiP'] and not power[1]['same_face_as_SiP']
report={'status':'PASS_NATIVE_OUTLINE_ENTRY_XY_WITH_POWER_PROXIMITY_REPORTED','SiP_power_proximity_screen':power,'power_proximity_targets_in_XY_solver':json.loads((O/'placement.json').read_text()).get('SiP_bulk_B_bypass_F_pin2_or3_L1_target_um')==1500,'native_main_outline_matches_source_PCB':True,'main_XY_translation_mm':[-100,-100],'main_Z_is_unqualified_mechanical_candidate':True,'entry_strip_local_um':strip,'entry_strip_global_closed_mm':world,'entry_strip_vs_B_courtyards_conflicts':conflicts,'nominal_2p5mm_entry_is_not_complete_FPC_lead_or_actuator_or_mating_proof':True,'height_checks_must_not_be_replaced_by_this_XY_check':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),O/'native-main-outline.json',R/meta['source']]}};(O/'access-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
