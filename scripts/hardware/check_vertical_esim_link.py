import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native eight-lane continuity and folded pin correspondence; no solder/bend acceptance."""
from pathlib import Path
import os,json,hashlib,math
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-vertical-link-'+k.lower())
import pcbnew as p
from vertical_esim_fingerprint import fingerprint
from shapely.geometry import Point,box
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/vertical-esim';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();spec=json.loads((O/'link-check.json').read_text());paths=[O/'host/rehber-v41-esim-host.kicad_pcb',O/'card/rehber-vertical-esim.kicad_pcb',O/'flex/rehber-static-esim-flex.kicad_pcb'];H,D,F=[p.LoadBoard(str(f))for f in paths]
fp=lambda b,r:next(f for f in b.GetFootprints()if f.GetReference()==r);pad=lambda b,r,n:next(a for a in fp(b,r).Pads()if a.GetNumber()==n);checks=[]
F.BuildConnectivity();cn=F.GetConnectivity();cn.RecalculateRatsnest();assert cn.GetUnconnectedCount(False)==0
assert len(list(F.GetTracks()))==8 and all(t.GetLayer()==p.F_Cu for t in F.GetTracks());drc=json.loads((O/'flex/drc.json').read_text());assert not drc['violations'];origin=spec['rigid_card_global_origin_mm'];materialY=3.175
for n,row in spec['flex_lanes_by_pin'].items():
 hp=pad(H,'J2001',n);dp=pad(D,'J2002',n);a=pad(F,'J2003',n);b=pad(F,'J2004',n);assert hp.GetNetname()==dp.GetNetname()==row['board_net'];assert a.GetNetname()==b.GetNetname()==row['flat_flex_net']
 tracks=cn.GetConnectedTracks(a);assert len(tracks)==1 and tracks[0].GetNetname()==row['flat_flex_net'];assert b.m_Uuid.AsString()in{x.m_Uuid.AsString()for x in cn.GetConnectedPads(tracks[0])}
 yhost=p.ToMM(hp.GetPosition().y)-100;ycard=origin[1]+p.ToMM(dp.GetPosition().x)-100;yflex=materialY+p.ToMM(a.GetPosition().y)-100;assert max(abs(yhost-ycard),abs(yhost-yflex))<1e-6
 zcard=origin[2]+p.ToMM(dp.GetPosition().y)-100;zflex=5.6-(p.ToMM(a.GetPosition().x)-100);assert abs(zcard-zflex)<1e-6
 checks.append({'pin':n,'board_net':row['board_net'],'lane_net':row['flat_flex_net'],'same_number_global_Y_mm':yhost,'vertical_contact_global_Z_mm':zcard,'native_lane_connected_and_no_reversal':True})
assert spec['minimum_lap_overlap_mm']>.90 and spec['minimum_inner_bend_radius_mm']>.35
# Classify the actual native via close to a paste land; this is a fabrication
# dependency, never hidden by a green DRC result.
close=[]
for t in D.GetTracks():
 if not isinstance(t,p.PCB_VIA):continue
 centre=Point(p.ToMM(t.GetPosition().x)-100,p.ToMM(t.GetPosition().y)-100);radius=p.ToMM(t.GetWidth(p.F_Cu))/2
 for f in D.GetFootprints():
  for a in f.Pads():
   if not a.IsOnLayer(p.F_Paste):continue
   bb=a.GetBoundingBox();g=box(p.ToMM(bb.GetLeft())-100,p.ToMM(bb.GetTop())-100,p.ToMM(bb.GetRight())-100,p.ToMM(bb.GetBottom())-100)
   if g.distance(centre)<radius-1e-9:close.append({'ref':f.GetReference(),'pin':a.GetNumber(),'via_net':t.GetNetname(),'via_position_mm':list(centre.coords)[0],'via_overlaps_paste_land_bbox':True,'filled_capped_and_solder_process_qualification_required':True})
report={'status':'PASS_EIGHT_NATIVE_STATIC_LANES_AND_FOLDED_PIN_CORRESPONDENCE_NOT_BEND_OR_PROCESS_APPROVAL','checks':sorted(checks,key=lambda q:int(q['pin'])),'canonical_native_flex_geometry_SHA256':fingerprint(F),'flex_DRC':0,'flex_unrouted':0,'used_copper_layer':'F.Cu only','all_signal_and_repeated_ground_lanes_independent_on_flex':True,'board_level_net_names_match_across_host_and_card':True,'host_lap_minimum_project_overlap_mm':spec['minimum_lap_overlap_mm'],'inner_static_bend_minimum_project_radius_mm':spec['minimum_inner_bend_radius_mm'],'via_paste_land_overlap_cases':sorted(close,key=lambda q:(q['ref'],q['pin'],q['via_position_mm'])),'fabricator_filled_capped_via_static_flex_stack_bend_and_retention_qualified':False,'native_functional_board_refs_with_health_and_camera':409,'native_flex_two_termination_identifiers':2,'combined_native_reference_count':411,'host_port_is_NOT_physically_routed_to_modem_yet':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/common/vertical_esim_fingerprint.py',O/'link-check.json',O/'flex/drc.json',*paths]}}
(O/'link-native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'flex_DRC':0,'flex_unrouted':0,'paste_overlap':close}))
