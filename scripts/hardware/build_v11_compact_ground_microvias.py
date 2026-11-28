#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Fork two native bypass cells; only GND through-vias become outer/adjacent laser vias."""
from pathlib import Path
import hashlib,json,shutil,subprocess
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-compact-complete/ground-microvias'
O.mkdir(parents=True,exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
read=lambda f:json.loads(f.read_text())
cells=[('motor','motor-dqn-candidate','motor-bypass-coupon','U501','RehberMotorSmall.pretty'),
       ('sccb','sccb-yzp-candidate','sccb-bypass-coupon','U708','RehberSccb.pretty')]
inputs=[Path(__file__)]+[B/folder/(name+ext) for _,folder,name,_,_ in cells for ext in ['.kicad_pcb','.kicad_pro']]
before={str(f.relative_to(R)):sha(f) for f in inputs}
def pads(b):
 return sorted((f.GetReference(),a.GetNumber(),a.GetNetname(),a.GetPosition().x,a.GetPosition().y,a.GetSize().x,a.GetSize().y) for f in b.GetFootprints() for a in f.Pads() if a.GetNumber())
def tracks(b):
 return sorted((t.GetNetname(),t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetWidth(),t.GetLayer()) for t in b.GetTracks() if not isinstance(t,p.PCB_VIA))
def run(cmd):
 r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stderr
rows=[]
for kind,folder,name,chip,lib in cells:
 src=B/folder/(name+'.kicad_pcb');original=p.LoadBoard(str(src))
 assert len(list(original.GetFootprints()))==3
 for side in ['front','back']:
  out=O/(kind+'-'+side);out.mkdir(exist_ok=True);stem=kind+'-ground-'+side
  b=p.LoadBoard(str(src));b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(p.FromMM(.6))
  group=p.PCB_GROUP(b);group.SetName('LOCAL_GND_HDI');b.Add(group)
  vias=[t for t in b.GetTracks() if isinstance(t,p.PCB_VIA)];assert len(vias)==3
  for v in vias:
   assert v.GetNetname()=='GND' and v.GetViaType()==p.VIATYPE_THROUGH
   v.SetViaType(p.VIATYPE_MICROVIA);v.SetLayerPair(p.F_Cu,p.In1_Cu)
   v.SetWidth(p.F_Cu,p.FromMM(.25));v.SetDrill(p.FromMM(.1));group.AddItem(v)
  assert pads(b)==pads(original) and tracks(b)==tracks(original)
  zones=list(b.Zones());assert len(zones)==1 and zones[0].GetNetname()=='GND'
  zones[0].UnFill();zones[0].SetLayer(p.In1_Cu)
  if side=='back':
   center=p.VECTOR2I(p.FromMM(20),p.FromMM(20))
   for item in [*b.GetFootprints(),*b.GetTracks()]:
    item.Flip(center,False)
    if isinstance(item,p.PCB_VIA):item.SetLayerPair(p.In4_Cu,p.B_Cu)
   zones[0].Flip(center,False);zones[0].SetLayer(p.In4_Cu)
  path=out/(stem+'.kicad_pcb');p.SaveBoard(str(path),b)
  project=read(B/folder/(name+'.kicad_pro'))
  assert project['board']['design_settings']['drc_exclusions']==[]
  (out/(stem+'.kicad_pro')).write_text(json.dumps(project,indent=2)+'\n')
  (out/(stem+'.kicad_dru')).write_text('''(version 1)
# Only these three local GND microvias; no pad/track/hole spacing relaxation.
(rule "Local ground microvia rings"
 (condition "A.isMicroVia() && A.NetName == 'GND' && A.memberOfGroup('LOCAL_GND_HDI')")
 (constraint annular_width (min 0.075mm))
 (constraint via_diameter (min 0.25mm)))
''')
  shutil.copytree(B/folder/lib,out/lib,dirs_exist_ok=True)
  (out/'fp-lib-table').write_text(f'(fp_lib_table (version 7) (lib (name "{lib.removesuffix(".pretty")}") (type "KiCad") (uri "${{KIPRJMOD}}/{lib}") (options "") (descr "Preserved native bypass cell")))\n')
  b=p.LoadBoard(str(path));p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(path),b)
  run(['kicad-cli','pcb','drc','--format','json','-o',str(out/'drc.json'),str(path)])
  d=read(out/'drc.json');b=p.LoadBoard(str(path));c=b.GetConnectivity();inner=p.In1_Cu if side=='front' else p.In4_Cu
  layer=p.F_Cu if side=='front' else p.B_Cu;zone=list(b.Zones())[0]
  assert zone.GetLayer()==inner and zone.IsFilled() and zone.HasFilledPolysForLayer(inner)
  items={t.m_Uuid.AsString():t for t in b.GetTracks()}
  adjacent=lambda a:[items[t.m_Uuid.AsString()] for t in c.GetConnectedTracks(a)]
  grounds=[]
  for f in b.GetFootprints():
   for a in f.Pads():
    if a.GetNetname()!='GND':continue
    pending=adjacent(a);reached=set();local=[]
    while pending:
     t=pending.pop();uid=t.m_Uuid.AsString()
     if uid in reached:continue
     reached.add(uid);assert t.GetNetname()=='GND'
     if isinstance(t,p.PCB_VIA):
      assert t.GetViaType()==p.VIATYPE_MICROVIA and t.GetWidth(layer)==p.FromMM(.25) and t.GetDrill()==p.FromMM(.1)
      assert (t.TopLayer(),t.BottomLayer())==((p.F_Cu,p.In1_Cu) if side=='front' else (p.In4_Cu,p.B_Cu))
      assert zone.HitTestFilledArea(inner,t.GetPosition()),uid
      local.append(uid)
     else:assert t.GetLayer()==layer
     pending.extend(adjacent(t))
    assert local,(f.GetReference(),a.GetNumber())
    grounds.append(dict(ref=f.GetReference(),pad=a.GetNumber(),native_track_to_microvia=True,
                        filled_inner_GND_contact=True,microvia_uuids=sorted(local)))
  assert len(grounds)==(4 if kind=='motor' else 3)
  assert len([t for t in b.GetTracks() if isinstance(t,p.PCB_VIA)])==3
  assert not d['violations'] and not d['unconnected_items'],[(x['type'],x['description']) for x in d['violations']]
  run(['kicad-cli','pcb','export','svg','--layers',('F.Cu,In1.Cu,F.Fab,Edge.Cuts' if side=='front' else 'B.Cu,In4.Cu,B.Fab,Edge.Cuts'),'--page-size-mode','2','-o',str(out/'preview'),str(path)])
  rows.append(dict(cell=kind,face=side,native_board=str(path.relative_to(R)),parts=3,
                   tracks=9 if kind=='motor' else 5,ground_microvias=3,
                   ground_pad_paths=grounds,DRC_violations=0,unconnected=0,
                   inner_plane_layer=p.LayerName(inner),original_pad_geometry_nets_and_tracks_retained=True,
                   project_rules_unchanged=True,back_face_reservation_removed_only_for_ground_vias=True))
for f,h in before.items():assert sha(R/f)==h,f
report=dict(status='FOUR_NATIVE_GROUND_CELLS_PASS',cells=rows,body_target_mm=[47,41,9.85],
 copper_layers=6,nominal_board_thickness_mm=.6,microvia_diameter_mm=.25,microvia_hole_mm=.1,
 ring_mm=.075,max_outer_dielectric_mm=.1,laser_filled_planarized_required=True,
 scope='Both native three-part bypass cells retain every pad/net and surface track. Three GND vias per cell end on the adjacent filled GND layer; other outer face has no via copper/hole. Local grounds joined; external supply/load/SCCB signals not routed. Original footprint envelopes remain reserved. These isolated coupons do not establish full-board ground topology, thermal/current performance or complete placement.',
 stackup_qualified=False,fabricator_accepted=False,full_fit_proven=False,physical_test=False,
 source_sha256=before,
 sources=[dict(url='https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq',updated='2026-09-07',basis='Laser0.1mm/filled planarized;ring0.075mm minimum;blindAR<=1:1;exact6-layer0.6mm stack not accepted.')])
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('Four native3-part cells PASS: pad/GND tracks/microvia/filled-plane continuity; DRC0/open0 each; whole-fit unproven.')
