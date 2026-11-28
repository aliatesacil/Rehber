#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Actual three-part DTQ power/bypass escape, separate from full-board layout."""
from pathlib import Path
import hashlib,json,subprocess
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-joint-layout';F=O/'dtq-full-candidate';D=O/'dtq-bypass';D.mkdir(exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();src=F/'rehber-v11-dtq-candidate.kicad_pcb';base=p.LoadBoard(str(src));templates={f.GetReference():f for f in base.GetFootprints()}
mm=p.FromMM;pt=lambda x,y:p.VECTOR2I(mm(x),mm(y));rows=[]
for side in ['front','back']:
 b=p.BOARD();b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(mm(.6))
 nets=['GND','NRF_GPIO_3V3','LNA_1V8','LNA_EN_IN','LNA_EN_1V8']
 for n in nets:b.Add(p.NETINFO_ITEM(b,n))
 for ref,x,y,angle in [('U909',20,20,0),('C921',18.46,19.6,180),('C922',21.54,20.0,0)]:
  f=templates[ref].Duplicate();f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T));f.SetPosition(pt(x,y));b.Add(f)
  for a in f.Pads():
   if a.GetNetname():a.SetNet(b.FindNet(a.GetNetname()))
 group=p.PCB_GROUP(b);group.SetName('LOCAL_DTQ_HDI');b.Add(group)
 leadgroup=p.PCB_GROUP(b);leadgroup.SetName('DTQ_INTERNAL_LEADS');b.Add(leadgroup)
 def track(net,layer,points,internal=False):
  for i,(a,z) in enumerate(zip(points,points[1:])):
   t=p.PCB_TRACK(b);t.SetNet(b.FindNet(net));t.SetLayer(layer);t.SetWidth(mm(.1));t.SetStart(pt(*a));t.SetEnd(pt(*z));b.Add(t)
   if internal and i==0:leadgroup.AddItem(t)
 def via(net,x,y):
  v=p.PCB_VIA(b);v.SetPosition(pt(x,y));v.SetNet(b.FindNet(net));v.SetViaType(p.VIATYPE_MICROVIA);v.SetLayerPair(p.F_Cu,p.In1_Cu);v.SetWidth(p.F_Cu,mm(.25));v.SetDrill(mm(.1));b.Add(v);group.AddItem(v)
 for points in [[(18.175,19.6),(18.175,20.15)],[(19.8,20),(19,20),(19,20.1)],[(21.825,20.0),(21.825,19.75)]]:track('GND',p.F_Cu,points,internal=points[0]==(19.8,20));via('GND',*points[-1])
 track('NRF_GPIO_3V3',p.F_Cu,[(18.745,19.6),(19.7,19.6)]);via('NRF_GPIO_3V3',19.3,19.6)
 track('NRF_GPIO_3V3',p.F_Cu,[(20.2,20),(20.82,20),(20.82,20.45)],internal=True);via('NRF_GPIO_3V3',20.82,20.45)
 track('NRF_GPIO_3V3',p.In1_Cu,[(19.3,19.6),(19.3,19.15),(20.82,19.15),(20.82,20.45)])
 track('LNA_1V8',p.F_Cu,[(20.3,19.6),(21.4,19.6),(21.4,20.0),(21.255,20.0)])
 zone=p.ZONE(b);zone.SetLayer(p.In1_Cu);zone.SetNet(b.FindNet('GND'));zone.SetLocalClearance(mm(.15));zone.SetPadConnection(p.ZONE_CONNECTION_FULL);zone.SetMinThickness(mm(.05));outline=zone.Outline();outline.NewOutline()
 for x,y in [(17.85,18.9),(22.15,18.9),(22.15,20.95),(17.85,20.95)]:outline.Append(int(mm(x)),int(mm(y)))
 b.Add(zone)
 if side=='back':
  for item in [*b.GetFootprints(),*b.GetTracks(),*b.Zones()]:
   item.Flip(pt(20,20),False)
   if isinstance(item,p.PCB_VIA):item.SetLayerPair(p.In4_Cu,p.B_Cu)
   if isinstance(item,p.ZONE):item.SetLayer(p.In4_Cu)
   if isinstance(item,p.PCB_TRACK) and not isinstance(item,p.PCB_VIA) and item.GetLayer()==p.In1_Cu:item.SetLayer(p.In4_Cu)
 for a,z in [((16.5,17.5),(23.5,17.5)),((23.5,17.5),(23.5,22.5)),((23.5,22.5),(16.5,22.5)),((16.5,22.5),(16.5,17.5))]:
  t=p.PCB_SHAPE();t.SetShape(p.SHAPE_T_SEGMENT);t.SetStart(pt(*a));t.SetEnd(pt(*z));t.SetLayer(p.Edge_Cuts);t.SetWidth(mm(.05));b.Add(t)
 stem='dtq-bypass-'+side;path=D/(stem+'.kicad_pcb');p.SaveBoard(str(path),b)
 path.with_suffix('.kicad_pro').write_bytes((F/'rehber-v11-dtq-candidate.kicad_pro').read_bytes())
 path.with_suffix('.kicad_dru').write_text((F/'rehber-v11-dtq-candidate.kicad_dru').read_text()+'''\n(rule "Local DTQ microvia rings"
 (condition "A.isMicroVia() && A.memberOfGroup('LOCAL_DTQ_HDI')")
 (constraint annular_width (min 0.075mm)) (constraint via_diameter (min 0.25mm)))
# Only two lead segments touching the middle triangular DTQ pads. This uses
# the same0.1mm package copper gap as the existing U909 pad-pair rule. It is a
# conditional100um copper process requirement; all other tracks/holes retain
# the product0.2mm/0.25mm settings. Fabricator acceptance remains open.
(rule "DTQ two middle-pad lead clearances"
 (condition "(A.Type == 'Track' && A.memberOfGroup('DTQ_INTERNAL_LEADS') && B.Type == 'Pad' && B.memberOfFootprint('U909')) || (B.Type == 'Track' && B.memberOfGroup('DTQ_INTERNAL_LEADS') && A.Type == 'Pad' && A.memberOfFootprint('U909'))")
 (constraint clearance (min 0.1mm)))\n''')
 table=(F/'fp-lib-table').read_text().replace('${KIPRJMOD}/','${KIPRJMOD}/../dtq-full-candidate/');(D/'fp-lib-table').write_text(table)
 b=p.LoadBoard(str(path));p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(path),b)
 r=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(D/(side+'-drc.json')),str(path)],capture_output=True,text=True);assert r.returncode==0,r.stderr
 d=json.loads((D/(side+'-drc.json')).read_text());rows.append(dict(side=side,parts=3,DRC=len(d['violations']),unconnected=len(d['unconnected_items']),vias=5,scope='Local bypass power nets only. Bare A/B pins are external interface; no full-board signal paths/load/power/assembly claim.'))
 print(side,rows[-1],flush=True)
record=dict(status='DTQ_THREE_PART_BYPASS_CONDITIONAL_100UM_LEADS',internal_lead_tracks=2,internal_pad_lead_clearance_mm=.1,other_track_clearance_mm=.2,hole_clearance_mm=.25,fabricator_accepted=False,full_model_escape_reservations_applied=False,boards=rows,full_board_changed=False,full_fit_proven=False,physical_test=False,assembly_qualified=False,source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),src,F/'rehber-v11-dtq-candidate.kicad_pro',F/'rehber-v11-dtq-candidate.kicad_dru']})
(D/'check.json').write_text(json.dumps(record,indent=2)+'\n')
