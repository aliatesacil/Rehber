#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Partial native ground routing; preserve all79 checked component poses/nets."""
from pathlib import Path
import hashlib,json,os,subprocess
import pcbnew as p
from kicad_sexpr import parse,children,child,emit
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/nrf9151-edge-placement/core-fine-pitch-candidate';O=R/'hardware/v10/research/nrf9151-whole-placement/ground-network';O.mkdir(exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
name='rehber-ground-network';sources=[Path(__file__),R/'scripts/common/kicad_sexpr.py']+[S/('rehber-core-fine-pitch'+ext) for ext in ['.kicad_pcb','.kicad_pro','.kicad_dru']]+[S/'fp-lib-table'];before={str(f.relative_to(R)):sha(f) for f in sources}
b=p.LoadBoard(str(S/'rehber-core-fine-pitch.kicad_pcb'));assert len(list(b.GetFootprints()))==79 and not b.GetTracks()
def signature(f):return (f.GetReference(),f.GetLayer(),tuple(f.GetPosition()),f.GetOrientationDegrees(),sorted((a.GetNumber(),a.GetNetname(),tuple(a.GetPosition()),tuple(a.GetSize()),a.GetLayerSet().FmtHex()) for a in f.Pads()))
sig=sorted(signature(f) for f in b.GetFootprints());module=next(f for f in b.GetFootprints() if f.GetReference()=='U901');pads={a.GetNumber():a for a in module.Pads()};ground=[pads[str(i)] for i in range(105,114)];assert all(a.GetNetname()=='GND' for a in ground)
net=ground[0].GetNetCode();via_records=[]
for a in ground:
 assert min(a.GetSize().x,a.GetSize().y)>=p.FromMM(1.6)
 for dx in [-.4,.4]:
  for dy in [-.4,.4]:
   # Both native rectangular ground dimensions contain this four-via pattern
   # regardless of the module's90deg rotation. Copper radius0.30 leaves0.10mm.
   position=p.VECTOR2I(a.GetPosition().x+p.FromMM(dx),a.GetPosition().y+p.FromMM(dy));v=p.PCB_VIA(b);v.SetPosition(position);v.SetWidth(p.F_Cu,p.FromMM(.6));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNetCode(net);b.Add(v)
   box=a.GetBoundingBox();assert position.x-p.FromMM(.3)>=box.GetLeft() and position.x+p.FromMM(.3)<=box.GetRight() and position.y-p.FromMM(.3)>=box.GetTop() and position.y+p.FromMM(.3)<=box.GetBottom()
   via_records.append(dict(module_pad=a.GetNumber(),position_nm=list(position),diameter_mm=.6,drill_mm=.3,annular_ring_mm=.15))
boxes=[a.GetBoundingBox() for a in ground];rect=[min(a.GetLeft() for a in boxes)-p.FromMM(.2),min(a.GetTop() for a in boxes)-p.FromMM(.2),max(a.GetRight() for a in boxes)+p.FromMM(.2),max(a.GetBottom() for a in boxes)+p.FromMM(.2)]
# Central ground envelope stays away from the outer ANT/GPS signal pad boxes.
for n in ['35','42']:
 box=pads[n].GetBoundingBox();assert rect[2]<=box.GetLeft() or rect[0]>=box.GetRight() or rect[3]<=box.GetTop() or rect[1]>=box.GetBottom()
for layer in [p.In1_Cu,p.In4_Cu]:
 z=p.ZONE(b);z.SetLayer(layer);z.SetNetCode(net);z.SetLocalClearance(p.FromMM(.2));z.SetPadConnection(p.ZONE_CONNECTION_FULL);z.SetMinThickness(p.FromMM(.15));poly=z.Outline();poly.NewOutline()
 for x,y in [(rect[0],rect[1]),(rect[2],rect[1]),(rect[2],rect[3]),(rect[0],rect[3])]:poly.Append(x,y)
 b.Add(z)
p.ZONE_FILLER(b).Fill(b.Zones());path=O/(name+'.kicad_pcb');p.SaveBoard(str(path),b)
for ext in ['.kicad_pro','.kicad_dru']:(O/(name+ext)).write_bytes((S/('rehber-core-fine-pitch'+ext)).read_bytes())
t=parse((S/'fp-lib-table').read_text())
for lib in children(t,'lib'):
 u=child(lib,'uri');target=Path(u[1].replace('${KIPRJMOD}',str(S))).resolve();u[1]='${KIPRJMOD}/'+os.path.relpath(target,O)
(O/'fp-lib-table').write_text(emit(t)+'\n')
run=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(O/'drc.json'),str(path)],capture_output=True,text=True);assert run.returncode==0,run.stderr
drc=read(O/'drc.json');assert not drc['violations'],drc['violations'][:3]
check=p.LoadBoard(str(path));assert sorted(signature(f) for f in check.GetFootprints())==sig
vias=list(check.GetTracks());assert len(vias)==36 and all(isinstance(v,p.PCB_VIA) and v.GetNetname()=='GND' and v.GetWidth(p.F_Cu)==p.FromMM(.6) and v.GetDrill()==p.FromMM(.3) for v in vias)
assert all(sha(R/f)==h for f,h in before.items())
out=dict(status='PARTIAL_GROUND_NETWORK_DRC_PASS',components=79,ground_pads=list(range(105,114)),through_vias=36,filled_inner_GND_layers=['In1.Cu','In4.Cu'],central_ground_plane_rect_nm=rect,via_records=via_records,DRC_violations=len(drc['violations']),unconnected=len(drc['unconnected_items']),previous_unconnected=207,all_original_component_poses_and_nets_preserved=True,filled_capped_via_in_pad_required=True,fabricator_accepted=False,thermal_test=False,RF_50ohm_validated=False,full_fit_proven=False,physical_test=False,scope='Nine central nRF9151 grounds connected locally by36 through vias and two filled central inner-plane regions. Remaining perimeter grounds, full planes, other nets and whole238 placement/routing remain open. Filled/capped via-in-pad is a conditional manufacturing requirement; ordinary open holes are not a released solder process.',sources=[dict(url='https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_054/gnd.html',basis='Ground pins105–113 and many vias to solid inner grounds; pins15/40 not sole reference.'),dict(url='https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_054/thermal_design.html',basis='Pad108 is main RF PA thermal path; published thermal measurement PCB differs from this small thin wearable.'),dict(url='https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_054/pcb_stack_up.html',basis='Adjacent reference grounds and thermal via guidance; no50ohm or qualified stackup claim.')],source_sha256=before,output_sha256={str(f.relative_to(R)):sha(f) for f in O.iterdir() if f.is_file() and f.name!='validation.json' and f.suffix!='.kicad_prl'})
(O/'validation.json').write_text(json.dumps(out,indent=2)+'\n');print('79parts preserved;36 GND vias and two inner fills;DRC0 /',out['unconnected'],'open; manufacturing/thermal acceptance pending.')
