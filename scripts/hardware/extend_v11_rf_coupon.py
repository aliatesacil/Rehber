#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Actual connector/ESD/shunt copper coupon; no controlled-impedance or RF claim."""
from pathlib import Path
import hashlib,json,math,subprocess,os,re
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-packing-extension/rf-coupon';O.mkdir(exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
source=B/'rehber-molex-camera.kicad_pcb';before=sha(source)
old=p.LoadBoard(str(source));oldfs={f.GetReference():f for f in old.GetFootprints()}
refs={'J901','D901','C926','J902','C929'}
b=p.BOARD();b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(p.FromMM(.6))
for name in sorted({q.GetNetname() for ref in refs for q in oldfs[ref].Pads() if q.GetNetname()}):b.Add(p.NETINFO_ITEM(b,name))
def xy(a):return p.VECTOR2I(*(p.FromMM(v) for v in a))
poses={'J901':(20,20,0),'J902':(32,20,0),'D901':(22.454,21.2,0),
       'C926':(17.651,21.2,180),'C929':(34.349,21.2,0)}
for ref in sorted(refs):
 f=oldfs[ref].Duplicate();b.Add(f)
 if f.GetLayer()!=p.F_Cu:f.Flip(f.GetPosition(),False)
 x,y,angle=poses[ref];f.SetOrientationDegrees(angle);f.SetPosition(xy((x,y)))
 for pad in f.Pads():
  if pad.GetNumber():pad.SetNet(b.FindNet(pad.GetNetname()))
 f.Reference().SetVisible(False);f.Value().SetVisible(False)
fps={f.GetReference():f for f in b.GetFootprints()}
def point(ref,num):
 pad=next(q for q in fps[ref].Pads() if q.GetNumber()==num)
 return [p.ToMM(pad.GetPosition().x),p.ToMM(pad.GetPosition().y)]
def track(net,a,z,width=.15):
 t=p.PCB_TRACK(b);t.SetStart(xy(a));t.SetEnd(xy(z));t.SetWidth(p.FromMM(width));t.SetLayer(p.F_Cu);t.SetNet(b.FindNet(net));b.Add(t)
def via(at):
 v=p.PCB_VIA(b);v.SetPosition(xy(at));v.SetWidth(p.F_Cu,p.FromMM(.5));v.SetDrill(p.FromMM(.3))
 v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(b.FindNet('GND'));b.Add(v)
# Straight connections meet the native connector signal copper at y=+1.2mm.
# This is within the actual +0.9mm-centred0.6x0.7 land. The line remains below
# side ground lands and does not cross the manufacturer's all-layer keepout.
for ref in ['D901','C926']:track('GNSS_ANT',(20,21.2),point(ref,'1'))
track('LTE_ANT',(32,21.2),point('C929','1'))
for ref,end in [('D901',(23.45,21.2)),('C926',(16.75,21.2)),('C929',(35.25,21.2))]:
 track('GND',point(ref,'2'),end,.2);via(end)
for ref,x in [('J901',20),('J902',32)]:
 for a,z in [((x-1,20),(x-2,20)),((x+1,20),(x+2,20)),((x,19.125),(x,18.1))]:
  track('GND',a,z,.2);via(z)
for a,z in [((15.5,17),(37,17)),((37,17),(37,25)),((37,25),(15.5,25)),((15.5,25),(15.5,17))]:
 sh=p.PCB_SHAPE();sh.SetShape(p.SHAPE_T_SEGMENT);sh.SetStart(xy(a));sh.SetEnd(xy(z));sh.SetLayer(p.Edge_Cuts);sh.SetWidth(p.FromMM(.05));b.Add(sh)
for layer in [p.In1_Cu,p.B_Cu]:
 zone=p.ZONE(b);zone.SetLayer(layer);zone.SetNet(b.FindNet('GND'));zone.SetLocalClearance(p.FromMM(.15))
 zone.SetPadConnection(p.ZONE_CONNECTION_FULL);zone.SetMinThickness(p.FromMM(.1));poly=zone.Outline();poly.NewOutline()
 for at in [(15.8,17.3),(36.7,17.3),(36.7,24.7),(15.8,24.7)]:v=xy(at);poly.Append(v.x,v.y)
 b.Add(zone)
note=p.PCB_TEXT(b);note.SetText('5-PART COPPER GEOMETRY COUPON ONLY / NOT RF-QUALIFIED\n0.6mm target; dielectric stack and50ohm impedance NOT defined')
note.SetPosition(xy((26,15.5)));note.SetTextSize(xy((.55,.55)));note.SetLayer(p.Dwgs_User);b.Add(note)
name='rf-spacing-coupon';path=O/(name+'.kicad_pcb');p.SaveBoard(str(path),b)
b=p.LoadBoard(str(path));p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(path),b)
proj=json.loads((B/'rehber-molex-camera.kicad_pro').read_text())
proj['board']['design_settings']['drc_exclusions']=[]
(O/(name+'.kicad_pro')).write_text(json.dumps(proj,indent=2)+'\n')
table=re.sub(r'\(uri "([^\"]+)"\)',lambda m:'(uri "${KIPRJMOD}/'+os.path.relpath(Path(m[1].replace('${KIPRJMOD}',str(B))).resolve(),O)+'")',(B/'fp-lib-table').read_text())
(O/'fp-lib-table').write_text(table)
q=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(O/'drc.json'),str(path)],capture_output=True,text=True)
assert q.returncode==0,(q.stdout,q.stderr)
out=p.LoadBoard(str(path));fs={f.GetReference():f for f in out.GetFootprints()}
assert set(fs)==refs and out.GetCopperLayerCount()==6 and out.GetDesignSettings().GetBoardThickness()==p.FromMM(.6)
for ref,f in fs.items():
 g=oldfs[ref].Duplicate()
 if g.GetLayer()!=p.F_Cu:g.Flip(g.GetPosition(),False)
 g.SetOrientationDegrees(poses[ref][2]);g.SetPosition(xy(poses[ref][:2]))
 def pad_signature(h):return sorted((a.GetNumber(),a.GetNetname(),tuple(a.GetPosition()),tuple(a.GetSize()),str(a.GetShape()),a.GetLayerSet().FmtHex()) for a in h.Pads())
 assert pad_signature(f)==pad_signature(g),ref
measurements=[]
for a,z in [('D901','J901'),('C926','J901'),('C929','J902')]:
 ap=next(q for q in fs[a].Pads() if q.GetNumber()=='1');zp=next(q for q in fs[z].Pads() if q.GetNumber()=='1')
 delta=ap.GetPosition()-zp.GetPosition();distance=abs(delta.x)+abs(delta.y)
 assert distance<=2998000
 measurements.append(dict(pair=[a+':1',z+':1'],pin_centre_L1_mm=p.ToMM(distance)))
tracks=[t for t in out.GetTracks() if not isinstance(t,p.PCB_VIA)]
signal_tracks=[t for t in tracks if t.GetNetname()!='GND']
assert len(signal_tracks)==3
drc=json.loads((O/'drc.json').read_text())
assert sha(source)==before
report=dict(status='PASS' if not drc['violations'] and not drc['unconnected_items'] else 'DRC_REVIEW',
 components=5,tracks=len(tracks),through_vias=len(list(out.GetTracks()))-len(tracks),
 connector_and_component_pad_geometry_preserved=True,measurements=measurements,
 signal_track_lengths_mm=[p.ToMM(t.GetLength()) for t in signal_tracks],
 DRC_violations=len(drc['violations']),DRC_unconnected=len(drc['unconnected_items']),DRC_exclusions=0,
 thickness_mm=.6,copper_layers=6,physical_stackup_defined=False,controlled_impedance_verified=False,
 RF_ESD_validated=False,full_board_routed=False,full_fit_proven=False,physical_test=False,
 scope='Five-component local signal/ground geometric coupon with manufacturer connector keepouts. No LNA/complete antenna/feed integration or RF/ESD performance proof.',
 source_sha256={str(f.relative_to(R)):sha(f) for f in [source,B/'rehber-molex-camera.kicad_pro',B/'fp-lib-table',Path(__file__),path,O/(name+'.kicad_pro'),O/'fp-lib-table',O/'drc.json']})
(O/'check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
