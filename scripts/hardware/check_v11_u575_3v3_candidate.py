#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read back both complete native graphs; enforce narrowly enumerated changes."""
from pathlib import Path
import hashlib,json,xml.etree.ElementTree as E,collections,copy,csv,subprocess
import pcbnew as p
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-3v3-candidate';F=O/'full-candidate';S=B/'nrf9151-joint-layout/dtq-full-candidate'
name='rehber-v11-u575-3v3';old='rehber-v11-dtq-candidate'
d=json.loads((O/'core-spec.json').read_text());removed=set(d['removed_ESP_only_parts']);added={x['ref'] for x in d['added_parts']}
def graph(path):
 t=E.parse(path).getroot();refs={x.get('ref') for x in t.findall('components/comp') if not x.get('ref').startswith('#')}
 g={r:{} for r in refs}
 for net in t.findall('nets/net'):
  if net.get('name').startswith('unconnected-'):continue
  for n in net.findall('node'):
   if n.get('ref') in g:g[n.get('ref')][n.get('pin')]=net.get('name')
 return g
oldgraph=graph(S/'netlist.xml');newgraph=graph(F/'netlist.xml')
expected=copy.deepcopy(oldgraph)
for r in removed:del expected[r]
expected['U201']={k:v for k,v in d['pin_nets'].items() if v}
expected['J201']['5']='MCU_BOOT0';expected['R203']={'1':'GND','2':'MCU_BOOT0'}
for x in d['added_parts']:expected[x['ref']]=x['pins']
def accept_graph(g):
 assert g==expected,'Unexpected complete-product circuit delta'
 assert len(g)==248
 for i in range(704,709):assert g[f'U{i}']==oldgraph[f'U{i}'],'Camera translator/off isolation lost'
 for i in [701,702,703,905,906,901,101]:assert g[f'U{i}']==oldgraph[f'U{i}'],'Peripheral circuit changed'
accept_graph(newgraph)
oldboard=p.LoadBoard(str(S/(old+'.kicad_pcb')));board=p.LoadBoard(str(F/(name+'.kicad_pcb')))
of={x.GetReference():x for x in oldboard.GetFootprints()};nf={x.GetReference():x for x in board.GetFootprints()}
assert set(nf)==set(newgraph)
native={r:{a.GetNumber():a.GetNetname() for a in f.Pads() if a.GetNumber() and a.GetNetname() and not a.GetNetname().startswith('unconnected-')} for r,f in nf.items()}
accept_graph(native)
def geom(f):
 return dict(position=tuple(f.GetPosition()),angle=f.GetOrientation().AsDegrees(),layer=f.GetLayer(),fpid=[f.GetFPID().GetLibNickname(),f.GetFPID().GetLibItemName()],
  pads=sorted((a.GetNumber(),int(a.GetShape()),int(a.GetAttribute()),tuple(a.GetPosition()),tuple(a.GetSize()),tuple(a.GetDrillSize()),tuple(a.GetLayerSet().Seq())) for a in f.Pads()))
same=set(of)-removed-{'U201'}
for r in same:assert geom(of[r])==geom(nf[r]),r
for r in same-{'C211','J201','R203'}:
 assert of[r].GetValue()==nf[r].GetValue(),r
 assert oldgraph[r]==newgraph[r],r
assert nf['C211'].GetValue()=='100nF 10V / NRST'
def copper(b):
 return sorted((type(t).__name__,t.GetNetname(),int(t.GetLayer()),tuple(t.GetStart()),tuple(t.GetEnd()),t.GetWidth(t.GetLayer()) if isinstance(t,p.PCB_VIA) else t.GetWidth(),t.GetDrillValue() if isinstance(t,p.PCB_VIA) else 0) for t in b.GetTracks())
assert copper(oldboard)==copper(board),'Existing copper changed'
assert len(list(oldboard.Zones()))==len(list(board.Zones()))
assert children(parse((S/(old+'.kicad_pcb')).read_text()),'zone')==children(parse((F/(name+'.kicad_pcb')).read_text()),'zone'),'Existing zone geometry/fill changed'
assert children(parse((S/(old+'.kicad_pcb')).read_text()),'gr_line')==children(parse((F/(name+'.kicad_pcb')).read_text()),'gr_line'),'Board drawing/outline changed'
assert (S/(old+'.kicad_pro')).read_bytes()==(F/(name+'.kicad_pro')).read_bytes(),'Default project rules changed'
for table in ['fp-lib-table','sym-lib-table']:
 for lib in children(parse((F/table).read_text()),'lib'):
  uri=child(lib,'uri')[1].replace('${KIPRJMOD}',str(F));assert Path(uri).exists(),uri
native88=p.LoadBoard(str(B/'nrf9151-compact-complete/native-88/compact-ground-88.kicad_pcb'));poses={f.GetReference():f for f in native88.GetFootprints()}
preserved=set(poses)&same
assert len(preserved)==86
for r in preserved:assert geom(nf[r])==geom(poses[r]),r
# Fail closed: validate circuit mistakes against the complete expected graph.
probes=[]
for label,change in [('old_boot_pullup',lambda g:g['R203'].update({'1':'MCU_3V3'})),('camera_isolation_removed',lambda g:g.pop('U707')),('core_cap_missing',lambda g:g.pop('C1111')),('DCMI_data_swapped',lambda g:g['U201'].update({'G7':'CAM_D1','F4':'CAM_D0'}))]:
 g=copy.deepcopy(newgraph);change(g)
 try:accept_graph(g)
 except AssertionError:probes.append(label)
 else:raise AssertionError('Bad circuit accepted: '+label)
erc=json.loads((F/'erc.json').read_text());viol=[v for s in erc['sheets'] for v in s['violations']];assert len(viol)==0
drc=json.loads((F/'drc.json').read_text())
with (O/'pin-allocation.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['net','ball','GPIO','peripheral','AF','domain','direction'])
 for a in d['allocations']:w.writerow([a['net'],a['ball'],a['pin'],a.get('function','GPIO'),a.get('AF',''),'MCU_3V3',a['direction']])
sources=[Path(__file__),O/'core-spec.json',F/'netlist.xml',F/'erc.json',F/'drc.json',F/(name+'.kicad_pcb'),S/'netlist.xml',S/(old+'.kicad_pcb'),B/'nrf9151-compact-complete/native-88/compact-ground-88.kicad_pcb']
record=dict(status='FULL248_SCHEMATIC_NATIVE_NET_AND_PERIPHERAL_CONSERVATION_PASS',body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,
 physical_parts=248,connected_pin_nets=sum(map(len,newgraph.values())),MCU_functional_pins=39,MCU_connected_pins=len(newgraph['U201']),
 schematic_sheets=len(erc['sheets']),ERC=0,DRC=len(drc['violations']),unconnected=len(drc['unconnected_items']),DRC_types=dict(collections.Counter(v['type'] for v in drc['violations'])),
 preserved_other_geometry_parts=len(same),unchanged_other_geometry_values_and_pin_nets=len(same-{'C211','J201','R203'}),preserved_checked_poses=len(preserved),still_staged_parts=len(nf)-len(preserved),
 old_peripheral_tracks_vias_preserved=len(list(oldboard.GetTracks())),old_zones_preserved=len(list(oldboard.Zones())),removed_parts=sorted(removed),added_parts=sorted(added),
 explicit_changes={'U201':'U57590ball,3.3V,LDO only','R203':'BOOT0 pulldown instead of ESP boot pullup','J201':'pin5 active-high BOOT0','C211':'NRST100nF, formerly1uF'},
 camera_translation_parts_removed=0,camera_three_regulators_preserved=True,UART_translators_and_OEs_preserved=True,negative_graph_probes_rejected=probes,
 HDI_escape_routed=False,capacitor_MPN_bias_ESR_qualified=False,clock_tree_implemented=False,USB_attach_port_qualified=False,ARM_firmware_ported=False,
 full_fit_proven=False,production_ready=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
 source_sha256={str(z.relative_to(R)):hashlib.sha256(z.read_bytes()).hexdigest() for z in sources})
(O/'candidate-check.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k in ['status','physical_parts','connected_pin_nets','ERC','DRC','unconnected','preserved_other_geometry_parts','preserved_checked_poses','still_staged_parts','negative_graph_probes_rejected']},indent=2))
# Export native schematic sheets for visual inspection, without synthesizing geometry.
P=O/'preview';P.mkdir(exist_ok=True)
r=subprocess.run(['kicad-cli','sch','export','svg','-o',str(P)+'/',str(F/(name+'.kicad_sch'))],capture_output=True,text=True);assert r.returncode==0,r.stderr
import cairosvg
for f in P.glob('*.svg'):
 if 'mcu' in f.name.lower():cairosvg.svg2png(url=str(f),write_to=str(f.with_suffix('.png')),output_width=1800)
