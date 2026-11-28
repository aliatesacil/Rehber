#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native invalid rule probes plus actual product-project rule compatibility."""
from pathlib import Path
import hashlib,json,subprocess
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-compact-complete/ground-microvias'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
full=B/'nrf9151-compact-io-escape/full-candidate/rehber-v11-compact-io'
inputs=[Path(__file__),full.with_suffix('.kicad_pro'),full.with_suffix('.kicad_dru')]
rows=[]
for kind in ['motor','sccb']:
 src=O/f'{kind}-front/{kind}-ground-front.kicad_pcb';rule=src.with_suffix('.kicad_dru')
 inputs += [src,rule,src.with_suffix('.kicad_pro')]
 for probe in ['no_exception','through_in_group','wrong_net_in_group','foreign_group','thin_track','product_rules']:
  out=O/'rule-probes'/(kind+'-'+probe);out.mkdir(parents=True,exist_ok=True);path=out/'probe.kicad_pcb'
  b=p.LoadBoard(str(src));v=next(t for t in b.GetTracks() if isinstance(t,p.PCB_VIA));text=rule.read_text()
  if probe=='no_exception':text='(version 1)\n'
  if probe=='through_in_group':v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu)
  if probe=='wrong_net_in_group':
   # Isolate it from the original GND tracks; KiCad otherwise restores track
   # nets from connected pads before DRC and defeats a net-only mutation.
   v.SetPosition(p.VECTOR2I(p.FromMM(21.5),p.FromMM(18.5)))
   v.SetNet(b.FindNet('SYS' if kind=='motor' else 'CAM_DOVDD'))
  if probe=='foreign_group':
   for g in b.Groups():g.SetName('UNRELATED')
  if probe=='thin_track':
   t=next(t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA));t.SetWidth(p.FromMM(.1))
  p.SaveBoard(str(path),b)
  project=full.with_suffix('.kicad_pro') if probe=='product_rules' else src.with_suffix('.kicad_pro')
  path.with_suffix('.kicad_pro').write_bytes(project.read_bytes())
  if probe=='product_rules':text=full.with_suffix('.kicad_dru').read_text()+text.removeprefix('(version 1)')
  path.with_suffix('.kicad_dru').write_text(text)
  # Existing diagnostic footprint libraries remain resolvable, without copying.
  table=(src.parent/'fp-lib-table').read_text().replace('${KIPRJMOD}/','${KIPRJMOD}/../../'+kind+'-front/')
  (out/'fp-lib-table').write_text(table)
  r=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(out/'drc.json'),str(path)],capture_output=True,text=True);assert r.returncode==0,r.stderr
  d=read(out/'drc.json');kinds={x['type'] for x in d['violations']}
  if probe in ['no_exception','through_in_group','wrong_net_in_group','foreign_group']:assert {'annular_width','via_diameter'}<=kinds,kinds
  if probe=='through_in_group':assert 'drill_out_of_range' in kinds,kinds
  if probe=='thin_track':assert 'track_width' in kinds,kinds
  rows.append(dict(cell=kind,probe=probe,violations=len(d['violations']),unconnected=len(d['unconnected_items']),
                   DRC_types=sorted(kinds),expected_rejection=probe!='product_rules',
                   product_rule_compatibility=(not d['violations']) if probe=='product_rules' else None))
report=dict(status='NATIVE_NEGATIVE_PROBES_PASS',probes=rows,
 ten_invalid_probes_rejected=True,full_fit_proven=False,physical_test=False,
 scope='Ten intentionally invalid boards prove ring/diameter exception limited to microvia+GND+named group and no track relaxation. Product-rule boards use unchanged full238candidate project/netclasses/custom rules plus scoped GND microvia rings; any remaining violation reported explicitly. Probes never manufacturing outputs.',
 source_sha256={str(f.relative_to(R)):sha(f) for f in inputs})
(O/'rules-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('Native negative probes PASS; product compatibility:',[(x['cell'],x['violations'],x['DRC_types']) for x in rows if x['probe']=='product_rules'])
