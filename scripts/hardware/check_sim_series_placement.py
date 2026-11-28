import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independently check accepted placement only; routing attempts remain rejected."""
from pathlib import Path
import os,json,collections,hashlib,ast,math,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/sim-series-check-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from vertical_esim_fingerprint import fingerprint
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/sim-host-routing';assert not(O/'review-manifest.json').exists();H=O/'host';source=R/'hardware/v10/research/vertical-esim/host/rehber-v41-esim-host.kicad_pcb';target=H/'rehber-v42-sim-host.kicad_pcb';a=p.LoadBoard(str(source));b=p.LoadBoard(str(target));af={f.GetReference():f for f in a.GetFootprints()};bf={f.GetReference():f for f in b.GetFootprints()};assert af.keys()==bf.keys();assert len({q.m_Uuid.AsString()for f in a.GetFootprints()for q in f.Pads()})==1454;selected={'R920','R921','R922'};xy=lambda v:[int(v.x),int(v.y)]
def pg(q):return [q.m_Uuid.AsString(),q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType(),xy(q.GetPosition()),xy(q.GetSize()),q.GetShape(),list(q.GetLayerSet().Seq()),q.GetOrientationDegrees()]
for ref,f in af.items():
 g=bf[ref];assert(f.GetValue(),f.GetFPID().GetUniStringLibId(),f.GetPath().AsString())==(g.GetValue(),g.GetFPID().GetUniStringLibId(),g.GetPath().AsString())
 A={q.GetNumber():q for q in f.Pads()};B={q.GetNumber():q for q in g.Pads()};assert A.keys()==B.keys()
 for n,q in A.items():
  if ref not in selected:assert pg(q)==pg(B[n]),(ref,n)
  else:assert pg(q)[:5]==pg(B[n])[:5]and q.GetSize()==B[n].GetSize()
 if ref in selected:assert g.GetLayer()==p.B_Cu and g.GetValue()=='0R'
def copper(t):
 if isinstance(t,p.PCB_VIA):return[t.GetNetname(),xy(t.GetPosition()),t.GetDrillValue(),t.GetViaType(),[(l,t.GetWidth(l))for l in [p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu]if t.IsOnLayer(l)]]
 return[t.GetNetname(),xy(t.GetStart()),xy(t.GetEnd()),t.GetLayer(),t.GetWidth()]
A={t.m_Uuid.AsString():copper(t)for t in a.GetTracks()};B={t.m_Uuid.AsString():copper(t)for t in b.GetTracks()};assert A==B and len(A)==794
assert len(a.Zones())==len(b.Zones())
assert json.loads((source.with_suffix('.kicad_pro')).read_text())==json.loads(target.with_suffix('.kicad_pro').read_text())
# Reuse only the two pure graph functions, not the frozen helper's stage-writing body.
graph_source=R/'scripts/hardware/audit_wider_modem_connectivity.py';tree=ast.parse(graph_source.read_text());exec(compile(ast.Module(body=[q for q in tree.body if isinstance(q,ast.FunctionDef)and q.name in ['graph','compare']],type_ignores=[]),str(graph_source),'exec'))
normal=compare(str(source),str(target));assert not normal['old_common_pad_component_splits']and not normal['old_common_pad_component_merges']
refill=compare(str(source),str(H/'refilled-before-routing.kicad_pcb'));assert refill['old_common_pad_component_splits'];assert all(q[2]=='GND'for group in refill['old_common_pad_component_splits']for subgroup in group for q in subgroup)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)]),('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(target.with_suffix('.kicad_sch'))])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=120);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0
D=json.loads((O/'drc.json').read_text());E=json.loads((O/'erc.json').read_text());violations=E.get('violations',[])or[v for s in E.get('sheets',[])for v in s.get('violations',[])];errors=[q for q in violations if q['severity']=='error'];assert not errors;assert len(violations)==4
assert not D['schematic_parity'];assert len(D['violations'])==352
selected_ids={f.m_Uuid.AsString()for r,f in bf.items()if r in selected}|{q.m_Uuid.AsString()for r,f in bf.items()if r in selected for q in f.Pads()};assert not [v for v in D['violations']if any(q['uuid']in selected_ids for q in v['items'])]
a.BuildConnectivity();b.BuildConnectivity();c=p.LoadBoard(str(H/'refilled-before-routing.kicad_pcb'));c.BuildConnectivity();assert a.GetConnectivity().GetUnconnectedCount(True)==b.GetConnectivity().GetUnconnectedCount(True)==720;assert c.GetConnectivity().GetUnconnectedCount(True)==724
geometry={'candidate_MPN':'ERJ1GN0R00C_NOT_BOM_approved','source_body_max_L_W_T_mm':[.63,.33,.26],'assumed_solder_standoff_mm':.05,'mounted_height_screen_mm':.31,'host_B_lowest_project_Z_mm':1.96,'candidate_low_Z_mm':1.65,'retained_case_floor_top_mm':1.0,'nominal_floor_gap_mm':.65,'requires_actual_part_land_pattern_solder_tolerance_qualification':True,'physical_collision_or_full_fit_proof':False}
report={'status':'PASS_PLACEMENT_ONLY_WITH_ROUTING_AND_REFILL_FINDINGS_OPEN','refs':len(bf),'relocated_0R_refs':sorted(selected),'original_copper_items_preserved':len(A),'original_1454_pad_UUIDs_and_pin_contracts_retained':True,'all_other_pad_geometry_unchanged':True,'rules_and_netclasses_unchanged':True,'placement_new_DRC_on_selected_parts':0,'native_ERC_errors_warnings':[len(errors),len(violations)-len(errors)],'native_DRC':len(D['violations']),'schematic_parity':len(D['schematic_parity']),'cached_source_ratsnest_edges':720,'proper_refill_ratsnest_edges':724,'placement_connectivity_comparison':normal,'refill_discovered_existing_GND_splits':refill,'canonical_native_geometry_sha256':fingerprint(b),'height_screen':geometry,'routing_attempts_NOT_accepted':True,'old_plane_cache_NOT_manufacturing_approved':True,'main_v41_remains_default_review':True,'physical_test':False,'goal_complete':False}
report['source_sha256']={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in [Path(__file__),R/'scripts/hardware/build_sim_host_routing.py',graph_source,R/'scripts/common/vertical_esim_fingerprint.py',source,target,H/'refilled-before-routing.kicad_pcb']}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
