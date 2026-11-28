#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native comparison of transferred ground copper in the complete circuit."""
from pathlib import Path
import hashlib,json
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-whole-placement';S=B/'ground-network';O=B/'full-ground-board';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=p.LoadBoard(str(S/'rehber-ground-network.kicad_pcb'));b=p.LoadBoard(str(O/'rehber-v11-ground.kicad_pcb'))
def via(v):return (tuple(v.GetPosition()),v.GetNetname(),v.GetWidth(p.F_Cu),v.GetDrill(),v.TopLayer(),v.BottomLayer())
assert len(list(b.GetFootprints()))==238 and sorted(via(v) for v in a.GetTracks())==sorted(via(v) for v in b.GetTracks())
c=b.GetConnectivity();fps={f.GetReference():f for f in b.GetFootprints()};pads={q.GetNumber():q for q in fps['U901'].Pads()};ids=lambda seq:{v.m_Uuid.AsString() for v in seq};allvias=ids(b.GetTracks());checks=[]
for z in b.Zones():
 if not z.GetIsRuleArea():
  assert z.GetNetname()=='GND' and z.IsFilled() and z.GetFilledPolysList(z.GetLayer()).OutlineCount()==1 and ids(c.GetConnectedTracks(z))==allvias
  checks.append(dict(layer=p.LayerName(z.GetLayer()),filled_area_mm2=z.GetFilledArea()/1e12,native_via_contacts=36))
assert len(checks)==2
for n in range(105,114):assert len(ids(c.GetConnectedTracks(pads[str(n)])))==4
record=json.loads((O/'integration-check.json').read_text());assert record['unique_connected_pin_nets']==771 and record['ERC_violations']==0 and record['tracks']==36 and record['DRC_violations']==263 and record['unconnected']==499
files=[Path(__file__),S/'rehber-ground-network.kicad_pcb',O/'rehber-v11-ground.kicad_pcb',O/'integration-check.json']
(O/'ground-transfer-check.json').write_text(json.dumps(dict(status='PASS',components=238,copied_vias=36,native_filled_zone_contacts=checks,unique_connected_pin_nets=771,ERC_violations=0,full_DRC_violations=263,full_unconnected=499,full_fit_proven=False,physical_test=False,scope='Exact via geometry/net copy and native adjacency in full238part circuit.159parts still staged;7additional DRC issues against that incomplete staging remain visible.',source_sha256={str(f.relative_to(R)):sha(f) for f in files}),indent=2)+'\n');print('PASS:36 ground vias/two fills transferred;238parts/771pin-nets retained. Whole-boardDRC263/499open remains incomplete.')
