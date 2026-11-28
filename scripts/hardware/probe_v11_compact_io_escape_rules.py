#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native negative probes: conditional exceptions cannot cover other objects."""
from pathlib import Path
import hashlib,json,os,subprocess
import pcbnew as p
from kicad_sexpr import parse,emit,children,child

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/nrf9151-compact-io-escape';PROBES=OUT/'rule-probes';PROBES.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
source=OUT/'compact-io-escape.kicad_pcb';rulesfile=source.with_suffix('.kicad_dru');rules=rulesfile.read_text()
hashes={str(f.relative_to(ROOT)):sha(f) for f in [source,rulesfile,source.with_suffix('.kicad_pro'),Path(__file__)]}
table=parse((OUT/'fp-lib-table').read_text())
for lib in children(table,'lib'):
 uri=child(lib,'uri');target=Path(uri[1].replace('${KIPRJMOD}',str(OUT))).resolve();uri[1]='${KIPRJMOD}/'+os.path.relpath(target,PROBES)
(PROBES/'fp-lib-table').write_text(emit(table)+'\n')
def without(name):
 # Each rule is a balanced top-level expression; keep all other constraints.
 start=rules.index('(rule "'+name+'"');depth=0;quoted=False;end=None
 for i in range(start,len(rules)):
  ch=rules[i]
  if ch=='"':quoted=not quoted
  if quoted:continue
  if ch=='(':depth+=1
  if ch==')':
   depth-=1
   if depth==0:end=i+1;break
 assert end
 return rules[:start]+rules[end:]
results=[]
for label in ['no_annular_exception','no_pair_exception','through_via_in_group','foreign_pad','track_pair']:
 b=p.LoadBoard(str(source));text=rules;pair=None
 micro=next(t for t in b.GetTracks() if isinstance(t,p.PCB_VIA) and t.GetViaType()==p.VIATYPE_MICROVIA)
 if label=='no_annular_exception':text=without('Six EX1 microvia rings')
 if label=='no_pair_exception':text=without('EX1 pad/microvia or local microvia pairs')
 if label=='through_via_in_group':micro.SetViaType(p.VIATYPE_THROUGH);micro.SetLayerPair(p.F_Cu,p.B_Cu)
 if label=='foreign_pad':
  port=next(f for f in b.GetFootprints() if f.GetReference()=='P_A1');a=next(iter(port.Pads()))
  micro.SetPosition(p.VECTOR2I(a.GetPosition().x,a.GetPosition().y-p.FromMM(.4)))
  pair={micro.m_Uuid.AsString(),a.m_Uuid.AsString()}
 if label=='track_pair':
  pair=set()
  for y,net in [(8.5,'MCU_3V3'),(8.75,'GND')]:
   t=p.PCB_TRACK(b);t.SetStart(p.VECTOR2I(p.FromMM(8.8),p.FromMM(y)));t.SetEnd(p.VECTOR2I(p.FromMM(10.8),p.FromMM(y)));t.SetWidth(p.FromMM(.1));t.SetLayer(p.F_Cu);t.SetNet(b.FindNet(net));b.Add(t);pair.add(t.m_Uuid.AsString())
 path=PROBES/(label+'.kicad_pcb');p.SaveBoard(str(path),b)
 path.with_suffix('.kicad_pro').write_bytes(source.with_suffix('.kicad_pro').read_bytes());path.with_suffix('.kicad_dru').write_text(text)
 r=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(PROBES/(label+'.json')),str(path)],capture_output=True,text=True);assert r.returncode==0,r.stderr
 d=read(PROBES/(label+'.json'));kinds={v['type'] for v in d['violations']}
 if label=='no_annular_exception':assert {'annular_width','via_diameter'}<=kinds,kinds
 if label=='no_pair_exception':assert 'clearance' in kinds,kinds
 if label=='through_via_in_group':assert {'annular_width','via_diameter','drill_out_of_range'}<=kinds,kinds
 if pair:
  found=[v for v in d['violations'] if v['type']=='clearance' and {q['uuid'] for q in v['items']}==pair]
  assert found and all('0.2000 mm' in v['description'] for v in found),found
 results.append(dict(probe=label,expected_rejection=True,DRC_types=sorted(kinds),specific_pair_checked=bool(pair)))
assert all(sha(ROOT/f)==h for f,h in hashes.items())
(OUT/'rule-probes-check.json').write_text(json.dumps(dict(status='PASS',probes=results,source_sha256=hashes,scope='Five intentionally invalid separate boards; they are never manufacturing outputs. Original escape remains unchanged. Real ring/diameter/pair/default-track constraints reject the targeted mutations.'),indent=2)+'\n')
print('PASS5 native negative probes; local exceptions do not relax other pads, tracks or through-via rings.')
