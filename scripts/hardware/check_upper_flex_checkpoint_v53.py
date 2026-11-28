import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/upper-flex-clearance';sha=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
checks=[]
for path in [O/'native-check.json',O/'mechanical-check.json',O/'render-check.json',R/'hardware/v10/research/static-main-flex-reservation/screen-check.json']:
 d=json.loads(path.read_text())
 for f,h in d['source_sha256'].items():assert sha(R/f)==h,(str(path),f)
 checks.append({'report':str(path.relative_to(R)),'sha256':sha(path),'direct_sources_current':True})
parent=R/'hardware/v10/research/core-power-routing/checkpoint-check.json';d=json.loads(parent.read_text())
for f,h in d['deliverables_sha256'].items():assert sha(R/f)==h,f
native=json.loads((O/'native-check.json').read_text());mech=json.loads((O/'mechanical-check.json').read_text())
assert not native['selected_DRC']and native['all334_source_DRC_signatures_exact']and native['all_schematic_logical_net_contracts_exact']
assert mech['all5_fixed_queries_empty']and mech['all_camera_gaps_ge02']and mech['upper_flap_conflicts']==0 and mech['lower_flap_conflicts']==13
pcb=O/'host/rehber-v53-upper-flex.kicad_pcb';b=p.LoadBoard(str(pcb));counts=[len(list(b.GetFootprints())),sum(len(list(f.Pads()))for f in b.GetFootprints()),len(b.GetTracks())];assert counts==[284,1444,545],counts
# Bind the exact project, schemas, local libraries and review outputs checked now.
files=sorted(q for q in(O/'host').rglob('*')if q.is_file()and q.suffix not in['.lck','.bak'])+[O/'README.md',O/'connector-screen.json',O/'preview/upper-flex-clearance.svg',O/'preview/upper-flex-clearance.png',Path(__file__).resolve()]
report={'status':'CURRENT_INPUTS_VERIFIED_UPPER_FLAP_CLEARANCE_NOT_WORKING_PRODUCT','current_reports':checks,'v49_checkpoint':str(parent.relative_to(R)),'v49_checkpoint_sha256':sha(parent),'native_refs_pads_copper':counts,'selected_DRC':0,'whole_DRC_ratsnest':native['native_whole_DRC_ratsnest'],'upper_lower_flap_conflicts':[0,13],'deliverables_sha256':{str(q.relative_to(R)):sha(q)for q in files},'full_archive_rebuild_replay_NOT_claimed':True,'full_fit_proven':False,'physical_test':False,'goal_complete':False}
(O/'checkpoint-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['current_reports','deliverables_sha256']},indent=2))
