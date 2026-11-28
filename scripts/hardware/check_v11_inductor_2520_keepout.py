#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exercise the new footprint's no-copper core with positive/negative DRC coupons."""
from pathlib import Path
import hashlib,json,subprocess
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/lte-inductor-2520'
Q=O/'footprint-qa';Q.mkdir(exist_ok=True)
(Q/'fp-lib-table').write_text('(fp_lib_table (lib (name "RehberLteInductor") (type "KiCad") (uri "${KIPRJMOD}/../footprints/RehberLteInductor.pretty") (options "") (descr "DFE252012F test")))\n')
outputs=[]
for mode in ['clear','forbidden-track','forbidden-via']:
 b=p.BOARD();b.SetCopperLayerCount(2)
 f=p.FootprintLoad(str(O/'footprints/RehberLteInductor.pretty'),'Murata_DFE252012F');b.Add(f)
 f.SetFPID(p.LIB_ID('RehberLteInductor','Murata_DFE252012F'));f.SetReference('L2');f.SetValue('DFE252012F-R47M=P2');f.SetPosition(p.VECTOR2I(p.FromMM(10),p.FromMM(10)))
 for start,end in [((5,5),(15,5)),((15,5),(15,15)),((15,15),(5,15)),((5,15),(5,5))]:
  s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(p.VECTOR2I(*[p.FromMM(v) for v in start]));s.SetEnd(p.VECTOR2I(*[p.FromMM(v) for v in end]));s.SetWidth(p.FromMM(.05));s.SetLayer(p.Edge_Cuts);b.Add(s)
 if mode=='forbidden-track':
  t=p.PCB_TRACK(b);t.SetStart(p.VECTOR2I(p.FromMM(9.8),p.FromMM(10)));t.SetEnd(p.VECTOR2I(p.FromMM(10.2),p.FromMM(10)));t.SetWidth(p.FromMM(.15));t.SetLayer(p.F_Cu);b.Add(t)
 if mode=='forbidden-via':
  v=p.PCB_VIA(b);v.SetPosition(p.VECTOR2I(p.FromMM(10),p.FromMM(10)));v.SetWidth(p.F_Cu,p.FromMM(.6));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);b.Add(v)
 board=Q/(mode+'.kicad_pcb');report=Q/(mode+'.json');p.SaveBoard(str(board),b)
 run=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(report),str(board)],capture_output=True,text=True)
 (Q/(mode+'.log')).write_text(run.stdout+run.stderr);assert run.returncode==0,(mode,run.returncode)
 d=json.loads(report.read_text());keep=[v for v in d['violations'] if v['type']=='items_not_allowed' and 'keepout' in v['description'].lower()]
 outputs.append({'mode':mode,'all_violation_types':[v['type'] for v in d['violations']],'keepout_violations':len(keep),'unconnected_count':len(d.get('unconnected_items',[]))})
 if mode=='clear':assert not keep
 else:
  assert keep,(mode,d['violations'])
  expected='track' if mode=='forbidden-track' else 'via'
  assert any(expected in i['description'].lower() for v in keep for i in v['items'])
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
(O/'reports/keepout-check.json').write_text(json.dumps({'scope':'Footprint core F.Cu track and through-via exclusion only; not full board DRC or routing qualification','cases':outputs,'source_sha256':{str(f.relative_to(R)):sha(f) for f in [Path(__file__),O/'footprints/RehberLteInductor.pretty/Murata_DFE252012F.kicad_mod',*[Q/(mode+'.json') for mode in ['clear','forbidden-track','forbidden-via']]]}},indent=2)+'\n')
print(outputs)
