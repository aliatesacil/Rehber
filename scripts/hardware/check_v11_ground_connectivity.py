#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read native pad/via/filled-zone adjacency instead of trusting GND labels."""
from pathlib import Path
import hashlib,json
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-whole-placement/ground-network';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
board=O/'rehber-ground-network.kicad_pcb';b=p.LoadBoard(str(board));c=b.GetConnectivity();module=next(f for f in b.GetFootprints() if f.GetReference()=='U901');pads={a.GetNumber():a for a in module.Pads()};vias=list(b.GetTracks());uuid=lambda a:a.m_Uuid.AsString();allvias={uuid(v) for v in vias};assert len(allvias)==36
zones=[z for z in b.Zones() if not z.GetIsRuleArea()];assert len(zones)==2;zchecks=[]
for z in zones:
 layer=z.GetLayer();assert z.IsFilled() and z.GetNetname()=='GND' and z.GetFilledPolysList(layer).OutlineCount()==1
 connected={uuid(v) for v in c.GetConnectedTracks(z)};assert connected==allvias
 zchecks.append(dict(layer=p.LayerName(layer),filled_polygons=1,filled_area_mm2=z.GetFilledArea()/1e12,directly_connected_vias=len(connected)))
used=set();checks=[]
for n in range(105,114):
 a=pads[str(n)];direct={uuid(v) for v in c.GetConnectedTracks(a)};assert len(direct)==4 and direct<=allvias and not direct&used;used|=direct
 checks.append(dict(pad=n,directly_connected_GND_vias=len(direct),shared_filled_zone_paths=2))
assert used==allvias
assert all(v.GetWidth(p.F_Cu)==p.FromMM(.6) and v.GetDrill()==p.FromMM(.3) and v.GetNetname()=='GND' for v in vias)
d=dict(status='PASS',native_components=79,ground_pad_adjacency=checks,filled_zone_adjacency=zchecks,complete_circuit_routed=False,physical_thermal_result=False,scope='Nine central pads each reach four unique vias; all36 vias contact both single-island filled inner GND regions. Thus the nine pads are in one native copper-connected cluster. Perimeter grounds and all other connections remain open.',source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),board,O/'drc.json',O/'validation.json']})
(O/'connectivity-check.json').write_text(json.dumps(d,indent=2)+'\n');print('PASS:9pads ->36vias ->2 single-island filled zones; actual native adjacency, not net names alone.')
