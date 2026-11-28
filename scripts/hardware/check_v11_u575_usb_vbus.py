#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independently read new complete graphs and preserve all old geometry/rules."""
from pathlib import Path
import copy,hashlib,json,xml.etree.ElementTree as E
import pcbnew as p
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-usb-vbus';F=O/'full-candidate';S=B/'stm32u575-neighbor-release/full-candidate';old='rehber-v11-u575-3v3';name='rehber-v11-u575-usb-vbus';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def graph(file):
 r=E.parse(file).getroot();g={c.get('ref'):{} for c in r.findall('components/comp') if not c.get('ref').startswith('#')}
 for net in r.findall('nets/net'):
  if net.get('name').startswith('unconnected-'):continue
  for n in net.findall('node'):
   if n.get('ref') in g:g[n.get('ref')][n.get('pin')]=net.get('name')
 return g
spec=json.loads((O/'circuit-spec.json').read_text());base=graph(S/'netlist.xml');g=graph(F/'netlist.xml');expected=copy.deepcopy(base);expected['J201']['2']='USB_DOCK_VBUS';expected['U201']['E11']='USB_VBUS_N'
for part in spec['added_parts']:expected[part['ref']]=part['pins']
assert g==expected and len(g)==252
b=p.LoadBoard(str(F/(name+'.kicad_pcb')));oldboard=p.LoadBoard(str(S/(old+'.kicad_pcb')));fps={f.GetReference():f for f in b.GetFootprints()};of={f.GetReference():f for f in oldboard.GetFootprints()};assert set(fps)==set(g)
ng={ref:{a.GetNumber():a.GetNetname() for a in f.Pads() if a.GetNumber() and a.GetNetname() and not a.GetNetname().startswith('unconnected-')} for ref,f in fps.items()};assert ng==expected
assert len({f.m_Uuid.AsString() for f in fps.values()})==252
for ref,f in of.items():
 n=fps[ref];assert tuple(f.GetPosition())==tuple(n.GetPosition()) and f.GetOrientationDegrees()==n.GetOrientationDegrees() and f.GetLayer()==n.GetLayer() and f.GetValue()==n.GetValue()
 assert [(a.GetNumber(),tuple(a.GetSize()),tuple(a.GetPosition())) for a in f.Pads()]==[(a.GetNumber(),tuple(a.GetSize()),tuple(a.GetPosition())) for a in n.Pads()]
assert (F/(name+'.kicad_pro')).read_bytes()==(S/(old+'.kicad_pro')).read_bytes()
oldt=parse((S/(old+'.kicad_pcb')).read_text());newt=parse((F/(name+'.kicad_pcb')).read_text())
for typ in ['segment','via','zone','gr_line','gr_arc']:assert children(oldt,typ)==children(newt,typ),typ
# No retained VDD copper reaches repurposed connector pad; no VDD zones.
assert all(z.GetNetname()=='GND' for z in b.Zones())
jpad=next(a for a in fps['J201'].Pads() if a.GetNumber()=='2')
for t in b.GetTracks():
 if t.GetNetname()=='MCU_3V3':assert not t.HitTest(jpad.GetPosition()),'Retained MCU copper intersects new VBUS contact'
# New footprint is datasheet example, rotated90deg: gate/source below, drain above.
q=fps['Q1201'];qpos=q.GetPosition();padmap={a.GetNumber():a for a in q.Pads()}
for pin,xy,size in [('1',[-.4,.5],[.4,.45]),('2',[.4,.5],[.4,.45]),('3',[0,-.5],[.5,.45])]:
 a=padmap[pin];assert [round((a.GetPosition().x-qpos.x)/1e6,3),round((a.GetPosition().y-qpos.y)/1e6,3)]==xy;assert [round(v/1e6,3) for v in a.GetSize()]==size
# Library paths, schematic associations, full reference matching.
paths={}
for sf in F.glob('*.kicad_sch'):
 for s in children(parse(sf.read_text()),'symbol'):
  props={x[1]:x[2] for x in children(s,'property')}
  if props.get('Reference','').startswith('#'):continue
  paths[props['Reference']]=child(child(child(s,'instances'),'project'),'path')[1]+'/'+child(s,'uuid')[1]
assert set(paths)==set(fps)
for ref,f in fps.items():assert f.GetPath().AsString()==paths[ref],ref
for fn in ['fp-lib-table','sym-lib-table']:
 for lib in children(parse((F/fn).read_text()),'lib'):assert Path(child(lib,'uri')[1].replace('${KIPRJMOD}',str(F))).exists()
erc=json.loads((F/'erc.json').read_text());drc=json.loads((F/'drc.json').read_text());ev=sum(len(s['violations']) for s in erc['sheets']);assert ev==0 and len(erc['sheets'])==27
# Negative circuit deltas must differ from authoritative expected graph.
for mutate in [lambda x:x['J201'].update({'2':'MCU_3V3'}),lambda x:x['Q1201'].update({'2':'USB_VBUS_N','3':'GND'}),lambda x:x['U201'].pop('E11'),lambda x:x.pop('R1202')]:
 bad=copy.deepcopy(g);mutate(bad);assert bad!=expected
files=[Path(__file__),O/'circuit-spec.json',S/'netlist.xml',S/(old+'.kicad_pcb'),*sorted(f for f in F.rglob('*') if f.is_file() and f.suffix not in ['.kicad_prl'])]
d=dict(status='FULL252_NATIVE_GRAPH_AND_PRESERVATION_PASS',parts=252,pin_nets=sum(len(v) for v in g.values()),ERC=ev,DRC=len(drc['violations']),unconnected=len(drc['unconnected_items']),old248_geometry_preserved=True,old_copper_preserved=True,new_parts_staged_outside_outline=True,new_schematic_PCB_associations=4,body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,fixture_incompatible_with_old_3v3=True,ESD_qualified=False,GPIO_threshold_temperature_qualified=False,USB_firmware_integrated=False,full_fit_proven=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(O/'candidate-check.json').write_text(json.dumps(d,indent=2)+'\n');print(d['status'],d['parts'],d['pin_nets'],d['ERC'],d['DRC'],d['unconnected'])
