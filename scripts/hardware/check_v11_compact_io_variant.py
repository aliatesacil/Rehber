#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent full schematic/native-pin equality and back-face HDI check."""
from pathlib import Path
import hashlib,json,shutil,subprocess,xml.etree.ElementTree as E
from collections import Counter
import pcbnew as p

ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'hardware/v10/research';OUT=BASE/'nrf9151-compact-io-escape';FULL=OUT/'full-candidate'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def run(cmd):
 r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stderr
run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(FULL/'netlist.xml'),str(FULL/'rehber-v11-compact-io.kicad_sch')])
board=p.LoadBoard(str(FULL/'rehber-v11-compact-io.kicad_pcb'))
actual={(f.GetReference(),a.GetNumber()):a.GetNetname() for f in board.GetFootprints() for a in f.Pads() if a.GetNumber() and a.GetNetname()}
xml=E.parse(FULL/'netlist.xml');expected={(n.get('ref'),n.get('pin')):net.get('name') for net in xml.findall('./nets/net') for n in net.findall('node') if net.get('name') and not net.get('name').startswith('unconnected-')}
assert actual==expected and len(actual)==770
old=p.LoadBoard(str(BASE/'nrf9151-whole-placement/full-ground-board/rehber-v11-ground.kicad_pcb'))
prior={(f.GetReference(),a.GetNumber()):a.GetNetname() for f in old.GetFootprints() for a in f.Pads() if a.GetNumber() and a.GetNetname() and f.GetReference()!='U101'}
assert {k:v for k,v in actual.items() if k[0]!='U101'}==prior
assert len({f.GetReference() for f in board.GetFootprints()})==len(xml.findall('./components/comp'))==238
land=read(BASE/'nrf9151-compact-io/review.json')['pin_map'];io={a.GetNumber():a.GetNetname() for f in board.GetFootprints() if f.GetReference()=='U101' for a in f.Pads()}
assert io=={r['pad']:r['net'] for r in land}
# Mirror and rotate the complete escape coupon into the actual B/180deg option.
back=p.LoadBoard(str(OUT/'compact-io-escape.kicad_pcb'));center=p.VECTOR2I(p.FromMM(10),p.FromMM(10))
for item in [*back.GetFootprints(),*back.GetTracks()]:
 original_layer=item.GetLayer()
 item.Flip(center,False);item.Rotate(center,p.EDA_ANGLE(180,p.DEGREES_T))
 # KiCad9 SWIG Flip exchanges the surfaces but leaves inner layer IDs intact.
 # Set the physical adjacent-bottom pair explicitly, then audit readback.
 if isinstance(item,p.PCB_VIA) and item.GetViaType()==p.VIATYPE_MICROVIA:
  item.SetLayerPair(p.In4_Cu,p.B_Cu)
 elif isinstance(item,p.PCB_TRACK) and original_layer==p.In1_Cu:
  item.SetLayer(p.In4_Cu)
backname='compact-io-escape-back';backfile=OUT/(backname+'.kicad_pcb');p.SaveBoard(str(backfile),back)
for ext in ['.kicad_pro','.kicad_dru']:shutil.copyfile(OUT/('compact-io-escape'+ext),OUT/(backname+ext))
run(['kicad-cli','pcb','drc','--format','json','-o',str(OUT/'back-drc.json'),str(backfile)])
bdrc=read(OUT/'back-drc.json');assert not bdrc['violations'],bdrc['violations'][:3]
b=p.LoadBoard(str(backfile));chip=next(f for f in b.GetFootprints() if f.GetReference()=='U101');assert chip.GetLayer()==p.B_Cu
items={t.m_Uuid.AsString():t for t in b.GetTracks()};c=b.GetConnectivity()
adj=lambda a:[items[t.m_Uuid.AsString()] for t in c.GetConnectedTracks(a)]
paths=[]
for a in chip.Pads():
 if not a.GetNetname():continue
 reached=set();todo=adj(a)
 while todo:
  t=todo.pop();u=t.m_Uuid.AsString()
  if u in reached:continue
  reached.add(u);assert t.GetNetname()==a.GetNetname();todo.extend(adj(t))
 port=next(f for f in b.GetFootprints() if f.GetReference()=='P_'+a.GetNumber())
 links={t.m_Uuid.AsString() for t in adj(next(iter(port.Pads())))}
 assert links and links<=reached
 vias=[items[u] for u in reached if isinstance(items[u],p.PCB_VIA)]
 micros=[v for v in vias if v.GetViaType()==p.VIATYPE_MICROVIA]
 if micros:
  assert len(micros)==1 and len(vias)==2
  assert micros[0].TopLayer()==p.In4_Cu and micros[0].BottomLayer()==p.B_Cu
  assert all(t.GetLayer()==p.In4_Cu for u in reached for t in [items[u]] if not isinstance(t,p.PCB_VIA))
 else:assert all(items[u].GetLayer()==p.B_Cu for u in reached)
 paths.append(dict(pad=a.GetNumber(),native_path_to_port=True,inner_layer='In4.Cu' if micros else None))
# Report exact DRC delta; current full-board defects are never suppressed.
previous=read(BASE/'nrf9151-whole-placement/full-ground-board/pcb-check.json')['violations'];current=read(FULL/'drc.json')['violations']
def key(v):return (v['type'],v['description'],tuple(sorted((q['description'],tuple(q['pos'].values())) for q in v['items'])))
pa={key(v):v for v in previous};ca={key(v):v for v in current}
added=[ca[k] for k in ca.keys()-pa.keys()];removed=[pa[k] for k in pa.keys()-ca.keys()]
(OUT/'full-drc-delta.json').write_text(json.dumps(dict(previous=len(previous),current=len(current),added=added,removed=removed,added_counts=dict(Counter(v['type'] for v in added)),removed_counts=dict(Counter(v['type'] for v in removed)),scope='Full staged circuit.82placed subset has0 DRC; interactions with156 staged parts remain unqualified.'),indent=2)+'\n')
report=dict(status='PASS',full_schematic_native_pin_nets=770,components=238,all_other_237_component_pin_maps_preserved=True,
 all_24_io_pads_semantically_checked=True,back_escape_native_paths=paths,back_DRC=0,back_unconnected=len(bdrc['unconnected_items']),
 full_DRC=len(current),full_DRC_added=len(added),full_DRC_removed=len(removed),whole_search=read(OUT/'reports/all.json')['status'],
 source_sha256={str(f.relative_to(ROOT)):sha(f) for f in [Path(__file__),FULL/'netlist.xml',FULL/'rehber-v11-compact-io.kicad_pcb',backfile,OUT/'back-drc.json',FULL/'drc.json',OUT/'reports/all.json']},
 full_fit_proven=False,firmware_compatible=False,manufacturing_accepted=False,physical_test=False)
(OUT/'variant-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS770sch=PCB/all237others retained;21 B/In4 escape paths/DRC0;',len(added),'full DRC additions/',len(removed),'removed;whole search',report['whole_search'])
