#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Import official Nordic DK for inspection; never mutate wearable design."""
from pathlib import Path
import hashlib,json
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-nrf-ground-reference';src=O/'400797.PcbDoc'
sha=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
project=O/'nordic-nrf9151-dk-inspection.kicad_pro'
seed_path=R/'hardware/v10/research/stm32u575-usb-vbus/full-candidate/rehber-v11-u575-usb-vbus.kicad_pcb'
project.write_bytes(seed_path.with_suffix('.kicad_pro').read_bytes())
seed=p.LoadBoard(str(seed_path))
b=p.PCB_IO_MGR.Load(p.PCB_IO_MGR.ALTIUM_DESIGNER,str(src),aProject=seed.GetProject())
assert b is not None
fps={f.GetReference():f for f in b.GetFootprints()};f=fps['M1'];pads={q.GetNumber():q for q in f.Pads() if q.GetNumber()};assert len(pads)==113
v=[t for t in b.GetTracks() if isinstance(t,p.PCB_VIA)]
grounds=[1,7,13,15,20,25,30,34,36,38,39,40,41,43,46,51,55,60,66,71,76,*range(105,114)]
assert all(pads[str(n)].GetNetname()=='GND' for n in grounds)
path=O/'nordic-nrf9151-dk-inspection.kicad_pcb';p.SaveBoard(str(path),b)
q=p.LoadBoard(str(path));m=next(x for x in q.GetFootprints() if x.GetReference()=='M1');outpads={a.GetNumber():a for a in m.Pads() if a.GetNumber()}
assert all(tuple(outpads[str(n)].GetPosition())==tuple(pads[str(n)].GetPosition()) and tuple(outpads[str(n)].GetSize())==tuple(pads[str(n)].GetSize()) and outpads[str(n)].GetNetname()==pads[str(n)].GetNetname() for n in range(1,114))
rows=[]
for n in grounds:
 a=outpads[str(n)];box=a.GetBoundingBox();inside=[]
 for t in q.GetTracks():
  if not isinstance(t,p.PCB_VIA) or t.GetNetname()!='GND':continue
  xy=t.GetPosition()
  if box.Contains(xy):inside.append(dict(position_nm=list(xy),diameter_nm=t.GetWidth(p.F_Cu),drill_nm=t.GetDrill(),top=p.LayerName(t.TopLayer()),bottom=p.LayerName(t.BottomLayer()),type=t.GetViaType()))
 rows.append(dict(pin=n,position_nm=list(a.GetPosition()),size_nm=list(a.GetSize()),GND_via_centers_inside_pad_bbox=inside,point_bbox_is_not_connectivity_proof=True))
d=dict(status='OFFICIAL_DK_NATIVE_INSPECTION_IMPORTED',source_url=json.loads((O/'source-download.json').read_text())['url'],official_dk_revision='PCA10171 1_0_1',module_value=f.GetValue(),footprints=len(fps),tracks=sum(not isinstance(t,p.PCB_VIA) for t in b.GetTracks()),vias=len(v),zones=len(list(b.Zones())),copper_layers=b.GetCopperLayerCount(),module_ground_pads=rows,native_module_113_pad_centers_sizes_nets_preserved_on_save_reload=True,wearable_changed=False,ground_shadow_relaxed=False,fit_proven=False,RF_thermal_qualified=False,scope='Converted official large DK inspection board only. Import fidelity of all polygons/arcs/constraints/3D/whole-board connectivity unverified;not a wearable or a qualified replacement for its whole opposite-face reservation.',source_sha256={str(q.relative_to(R)):sha(q) for q in [Path(__file__),src,O/'source-download.json',path,seed_path,seed_path.with_suffix('.kicad_pro'),project]})
(O/'native-import-check.json').write_text(json.dumps(d,indent=2)+'\n');print('Official DK imported:',len(fps),'footprints',len(v),'vias',b.GetCopperLayerCount(),'layers;113module pads preserved;wearable unchanged.')
