#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Integrate audited79 native poses into the complete238part staged circuit."""
from pathlib import Path
import hashlib,json,subprocess
import pcbnew as p
from kicad_sexpr import parse,children,child,emit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-edge-placement';S=R/'hardware/v10/research/nrf9151-packing-extension/spacing-candidate';G=R/'hardware/v10/research/nrf9151-whole-placement/ground-network';O=G.parent/'full-ground-board';O.mkdir(exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
oldname='rehber-v11-spacing';name='rehber-v11-ground';sources=[Path(__file__),R/'scripts/common/kicad_sexpr.py',S/(oldname+'.kicad_pcb'),G/'rehber-ground-network.kicad_pcb',B/'reports/native-core-check.json',G/'drc.json']
drc=read(G/'drc.json');assert not drc['violations'] and len(drc['unconnected_items'])==199
# Keep all schematic sheets local and all library references resolvable within the archive.
for f in sorted(S.glob('*.kicad_sch')):
 sources.append(f);dest=O/(name+'.kicad_sch' if f.stem==oldname else f.name);dest.write_text(f.read_text().replace(oldname,name))
for suffix in ['.kicad_pro','.kicad_dru']:
 f=S/(oldname+suffix)
 if f.exists():sources.append(f);(O/(name+suffix)).write_bytes(f.read_bytes())
rules=B/'core-fine-pitch-candidate/rehber-core-fine-pitch.kicad_dru';sources.append(rules);(O/(name+'.kicad_dru')).write_bytes(rules.read_bytes())
for table in ['fp-lib-table','sym-lib-table']:
 f=S/table;sources.append(f);tree=parse(f.read_text())
 for lib in children(tree,'lib'):
  uri=child(lib,'uri');uri[1]=uri[1].replace('${KIPRJMOD}/','${KIPRJMOD}/../../nrf9151-packing-extension/spacing-candidate/')
 (O/table).write_text(emit(tree)+'\n')
full=p.LoadBoard(str(S/(oldname+'.kicad_pcb')));diag=p.LoadBoard(str(G/'rehber-ground-network.kicad_pcb'));old={f.GetReference():f for f in full.GetFootprints()};selected={f.GetReference():f for f in diag.GetFootprints()};assert len(old)==238 and len(selected)==79 and not full.GetTracks()
def signature(f):
 return (f.GetLayer(),tuple(f.GetPosition()),f.GetOrientationDegrees(),f.GetValue(),str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),sorted((a.GetNumber(),a.GetNetname(),tuple(a.GetPosition()),tuple(a.GetSize()),a.GetShape(),a.GetLayerSet().FmtHex()) for a in f.Pads()))
def nets(f):return sorted((a.GetNumber(),a.GetNetname()) for a in f.Pads())
before={r:signature(f) for r,f in old.items()};net_before={r:nets(f) for r,f in old.items()}
for ref,source in selected.items():
 target=old[ref]
 if target.GetLayer()!=source.GetLayer():target.Flip(target.GetPosition(),False)
 target.SetOrientation(source.GetOrientation());target.SetPosition(source.GetPosition())
 assert signature(target)==signature(source),ref
assert all(nets(f)==net_before[r] for r,f in old.items())
assert all(signature(f)==before[r] for r,f in old.items() if r not in selected)
assert len(list(diag.GetTracks()))==36
for via in diag.GetTracks():
 copy=via.Duplicate();copy.SetNet(full.FindNet(via.GetNetname()));full.Add(copy)
for zone in diag.Zones():
 if not zone.GetIsRuleArea():
  copy=zone.Duplicate();copy.SetNet(full.FindNet(zone.GetNetname()));full.Add(copy)
p.ZONE_FILLER(full).Fill(full.Zones())
path=O/(name+'.kicad_pcb');p.SaveBoard(str(path),full)
check=p.LoadBoard(str(path));fps={f.GetReference():f for f in check.GetFootprints()};assert len(fps)==238
for r,f in fps.items():assert signature(f)==(signature(selected[r]) if r in selected else before[r]),r
assert check.GetDesignSettings().GetBoardThickness()==p.FromMM(.6) and check.GetCopperLayerCount()==6
for kind in ['sch','pcb']:
 command=['kicad-cli',kind,'erc' if kind=='sch' else 'drc','--format','json','-o',str(O/(kind+'-check.json')),str(O/(name+('.kicad_sch' if kind=='sch' else '.kicad_pcb')))];run=subprocess.run(command,capture_output=True,text=True);assert run.returncode==0,run.stderr
sch=read(O/'sch-check.json');erc=sum(len(s['violations']) for s in sch['sheets']);assert erc==0
native_drc=read(O/'pcb-check.json');pin_nets={(r,a.GetNumber(),a.GetNetname()) for r,f in fps.items() for a in f.Pads() if a.GetNumber() and a.GetNetname()}
assert len(pin_nets)==771
out=dict(status='INTEGRATED_STAGED_CIRCUIT_NOT_FULL_FIT',components=238,integrated_native_subset=79,transferred_GND_vias=36,transferred_inner_GND_fills=2,unchanged_other_native_poses=159,unique_connected_pin_nets=771,board_thickness_mm=.6,copper_layers=6,ERC_violations=erc,DRC_violations=len(native_drc['violations']),unconnected=len(native_drc['unconnected_items']),tracks=len(list(check.GetTracks())),native_net_geometry_readback_pass=True,scope='All238parts and complete schematic retained.79native checked poses integrated; remaining159poses retained from the prior incomplete staged board. Whole board placement remains incomplete.36 central-ground vias and two inner fills are transferred; all other nets/perimeter grounds remain open. SubsetDRC0 is not whole-boardDRC0.',full_fit_proven=False,physical_test=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sources},output_sha256={str(f.relative_to(R)):sha(f) for f in O.iterdir() if f.is_file() and f.suffix!='.kicad_prl' and f.name!='integration-check.json'})
(O/'integration-check.json').write_text(json.dumps(out,indent=2)+'\n');print('Integrated79 native poses into238part board; ERC',erc,'DRC',out['DRC_violations'],'unconnected',out['unconnected'])
