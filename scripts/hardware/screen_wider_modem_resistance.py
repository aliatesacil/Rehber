import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""First-order native matched trace-walk resistance budget, not an equivalent PDN model."""
from pathlib import Path
import os,json,math,hashlib,collections,heapq,sys,subprocess
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/trace-budget-'+k.lower())
import pcbnew as p
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wider-modem-power'
assert not(O/'review-manifest.json').exists()
BASELINE_MODE='--baseline-audit'in sys.argv
board=(R/'hardware/v10/research/thin-ferrite-candidate/rehber-v37-thin-ferrite.kicad_pcb')if BASELINE_MODE else O/'rehber-v38-wider-modem-power.kicad_pcb'
b=p.LoadBoard(str(board))
stack=child(child(parse(board.read_text()),'setup'),'stackup')
thickness={q[1]:float(child(q,'thickness')[1])for q in children(stack,'layer')if q[1].endswith('.Cu')}
assert thickness=={'F.Cu':.035,'In1.Cu':.018,'In2.Cu':.018,'B.Cu':.035}
rho20=1.7241e-5;alpha=.00393
def xy(q):return tuple(round(p.ToMM(v)-100,5)for v in q)
def key(layer,net,a,z):return layer,net,tuple(sorted([tuple(round(v,5)for v in a),tuple(round(v,5)for v in z)]))
native=collections.defaultdict(list)
for q in b.GetTracks():
 if not isinstance(q,p.PCB_VIA):native[key(b.GetLayerName(q.GetLayer()),q.GetNetname(),xy(q.GetStart()),xy(q.GetEnd()))].append(q)
stages=['local-modem-power-route','bank-pocket-clearance']
records=[];sources={Path(__file__),board,R/'scripts/common/kicad_sexpr.py'}
for stage in stages:
 f=R/'hardware/v10/research'/stage/'build-check.json';sources.add(f);records.extend(json.loads(f.read_text())['routes'])
labels=['OUTPUT_BYPASS','OUTPUT_BULK','C17_TO_FILTER_INPUT','INPUT_TO_REAR_FERRITE','BEAD_TO_BULK1','BULK_TO_LOCAL_CAP','LOCAL_CAP_TO_VDD14']
rows=[];seen=set();duplicate_walk_segments=0
graph=collections.defaultdict(dict)
def node(layer,net,point):return(layer,net,*tuple(point))
def edge(a,z,value,label):
 for u,v in [(a,z),(z,a)]:
  if v not in graph[u]or value<graph[u][v][0]:graph[u][v]=(value,label)
for label in labels:
 row=next(q for q in records if q['label']==label);lengths=collections.defaultdict(float);width_lengths=collections.defaultdict(float);res=0.;ids=[]
 for seg in row['segments']:
  k=key(seg['layer'],row['net'],seg['start'],seg['end']);matches=native[k];assert matches,(label,seg)
  q=matches[0];assert q.GetNetname()==row['net'];ids.append(q.m_Uuid.AsString())
  length=math.dist(tuple(q.GetStart()),tuple(q.GetEnd()))/1e6
  if k in seen:duplicate_walk_segments+=1
  seen.add(k);lengths[seg['layer']]+=length;width_lengths[str(p.ToMM(q.GetWidth()))]+=length
  res+=rho20*length/(p.ToMM(q.GetWidth())*thickness[seg['layer']])
  edge(node(seg['layer'],row['net'],xy(q.GetStart())),node(seg['layer'],row['net'],xy(q.GetEnd())),
       rho20*length/(p.ToMM(q.GetWidth())*thickness[seg['layer']]),'track:'+q.m_Uuid.AsString())
 assert math.isclose(sum(lengths.values()),row['trace_length_mm'],rel_tol=0,abs_tol=2e-5)
 rows.append({'route':label,'net':row['net'],'legacy_route_width_mm':row['width_mm'],'native_width_length_mm':dict(width_lengths),
              'native_segment_UUIDs':ids,'length_by_layer_mm':dict(lengths),'Cu_R20_ohm':res})
# Ideal zero-R transitions are allowed only at actual native vias on their spanned layers.
for q in b.GetTracks():
 if not isinstance(q,p.PCB_VIA)or q.GetNetname()not in ['NRF_MAIN_3V8','NRF_VDD']:continue
 ns=[node(layer,q.GetNetname(),xy(q.GetPosition()))for layer in thickness if q.IsOnLayer(b.GetLayerID(layer))]
 ns=[u for u in ns if u in graph]
 for i,u in enumerate(ns):
  for v in ns[i+1:]:edge(u,v,0.,'via_ideal_zero_R:'+q.m_Uuid.AsString())
fps={f.GetReference():f for f in b.GetFootprints()}
def padnode(ref,num):
 pad=next(q for q in fps[ref].Pads()if q.GetNumber()==num)
 return node(b.GetLayerName(fps[ref].GetLayer()),pad.GetNetname(),xy(pad.GetPosition()))
edge(padnode('FB901','1'),padnode('FB901','2'),.007,'ferrite_reference_7mohm')
start,end=padnode('U3','6'),padnode('U901','14');distance={start:0.};previous={};heap=[(0.,start)]
while heap:
 value,u=heapq.heappop(heap)
 if value!=distance[u]:continue
 if u==end:break
 for v,(res,label)in sorted(graph[u].items()):
  total=value+res
  if total<distance.get(v,math.inf):distance[v]=total;previous[v]=(u,label);heapq.heappush(heap,(total,v))
assert end in previous
path=[];u=end
while u!=start:
 v,label=previous[u];path.append(label);u=v
path.reverse();assert path.count('ferrite_reference_7mohm')==1
shortest_Cu20=distance[end]-.007
scenarios=[]
for temp in [20,45,85]:
 for scale in [1.,.8]:
  cu=sum(r['Cu_R20_ohm']for r in rows)*(1+alpha*(temp-20))/scale
  shortest_cu=shortest_Cu20*(1+alpha*(temp-20))/scale
  scenarios.append({'copper_temperature_C':temp,'project_copper_thickness_scale':scale,
                    'series_trace_walk_Cu_ohm':cu,'plus_ferrite_initial_reference_ohm':cu+.007,
                    'plus_ferrite_after_reference_test_limit_ohm':cu+.012,
                    'trace_walk_Cu_above_0p1ohm':cu>.1})
  scenarios[-1].update({'selected_graph_shortest_walk_Cu_ohm':shortest_cu,
                        'selected_shortest_walk_plus_initial_ferrite_ohm':shortest_cu+.007,
                        'selected_shortest_walk_Cu_above_0p1ohm':shortest_cu>.1})
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report={'status':'NATIVE_MATCHED_SERIES_TRACE_WALK_RESISTANCE_ESTIMATE_NOT_EQUIVALENT_NETWORK_OR_PI_PROOF',
 'scope':'Existing selected trace walk U3.VOUT through C18,C17,FB901,C903,C904 to U901.VDD14',
 'rho20_ohm_mm':rho20,'project_temperature_coefficient_per_C':alpha,'native_stackup_copper_thickness_mm':thickness,
 'Cu_reference':'https://nvlpubs.nist.gov/nistpubs/Legacy/hb/nbshandbook100.pdf',
 'Nordic_VDD_reference':'https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_056/vdd.html',
 'routing_DCR_target_ohm':.1,'actual_target_acceptance_NOT_proven':True,
 'rows':rows,'series_walk_duplicate_exact_segments':duplicate_walk_segments,'scenarios':scenarios,
 'selected_graph_shortest_path_edge_labels':path,'selected_graph_shortest_walk_Cu20_ohm':shortest_Cu20,
 'limitations':['selected walk sum is not solved equivalent network resistance; branches/partial overlaps may reduce path resistance',
                'shortest walk is on selected route centerlines, includes ideal zero-R native vias, and is not full-board equivalent resistance; pad spreading and interior intersections omitted',
                'nominal stackup not fabrication acceptance; 0.8 thickness scale is a project sensitivity example, not supplier tolerance',
                'bulk copper model; vias, joints, pad spreading, converter/source feed, load-switch Ron and connector resistance omitted',
                'ferrite reference DCR held constant in temperature sweep; actual TCR and current bias unknown',
                'no AC impedance, capacitor effective values, transient, thermal safety, runtime or manufacturing proof'],
 'source_sha256':{str(p.relative_to(R)):sha(p)for p in sorted(sources)},'physical_test':False,'goal_complete':False}
if BASELINE_MODE:
 print(json.dumps({'native_matched_baseline_Cu20_ohm':shortest_Cu20}));sys.exit(0)
baseline=R/'hardware/v10/research/thin-ferrite-candidate/resistance-screen.json'
old_budget=json.loads(baseline.read_text());old_cu=old_budget['selected_graph_shortest_walk_Cu20_ohm']
recheck=subprocess.run([sys.executable,str(Path(__file__)),'--baseline-audit'],capture_output=True,text=True,timeout=60)
assert recheck.returncode==0,recheck.stdout+recheck.stderr
same_method_old=json.loads(recheck.stdout.strip())['native_matched_baseline_Cu20_ohm']
assert math.isclose(same_method_old,old_cu,rel_tol=0,abs_tol=1e-10),(same_method_old,old_cu)
assert shortest_Cu20<old_cu
report['source_sha256'][str(baseline.relative_to(R))]=sha(baseline)
report['comparison_to_v37']={'old_selected_shortest_walk_Cu20_ohm':old_cu,'new_selected_shortest_walk_Cu20_ohm':shortest_Cu20,'model_reduction_fraction':1-shortest_Cu20/old_cu,'old_native_board_recomputed_with_same_variable_width_matching_method':same_method_old,'same_scope_assumptions_not_measurement_or_PI_acceptance':True}
(O/'resistance-screen.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'series_walk_Cu20_ohm':scenarios[0]['series_trace_walk_Cu_ohm'],
 'shortest_walk_Cu20_ohm':shortest_Cu20,'shortest_walk_Cu85_nominal_ohm':scenarios[4]['selected_graph_shortest_walk_Cu_ohm'],
 'shortest_walk_Cu85_scale0p8_ohm':scenarios[5]['selected_graph_shortest_walk_Cu_ohm'],'duplicate_walk_segments':duplicate_walk_segments}))
