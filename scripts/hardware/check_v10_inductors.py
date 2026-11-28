#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Inductor drawing anchors and exported nets; not qualification of load limits."""
from pathlib import Path
import json
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/electrical'
b=p.LoadBoard(str(out/'rehber-v10-electrical.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()}
mm=lambda x:round(p.ToMM(x),4)
records=[]
for ref,name,pitch,size,body,ends in [
 ('L1','Coilcraft_XGL3512',1.8,(.81,3.2),(3.35,3.65),('CHG_SW','SYS')),
 ('L2','Coilcraft_XFL4012',2.37,(.98,3.4),(4.3,4.3),('BB_LX1','BB_LX2')),
 ('L3','Murata_DFE201612E',1.6,(.8,1.8),(2.2,1.8),('MCU_SW','MCU_3V3'))]:
    fp=p.FootprintLoad(str(out/'footprints/RehberPower.pretty'),name)
    pads={x.GetNumber():x for x in fp.Pads()}
    assert set(pads)=={'1','2'}
    for n,sign in [('1',1),('2',-1)]:
        assert tuple(mm(v) for v in pads[n].GetPosition())==(sign*pitch/2,0)
        assert tuple(mm(v) for v in pads[n].GetSize())==size
        assert pads[n].GetShape()==p.PAD_SHAPE_RECT
    fab=next(g for g in fp.GraphicalItems() if g.GetLayer()==p.F_Fab and isinstance(g,p.PCB_SHAPE) and g.GetShape()==p.SHAPE_T_RECT)
    assert tuple(mm(v) for v in fab.GetEnd()-fab.GetStart())==body
    court=next(g for g in fp.GraphicalItems() if g.GetLayer()==p.F_CrtYd).GetBoundingBox()
    assert all(court.Contains(x.GetBoundingBox()) for x in pads.values())
    placed={x.GetNumber():x for x in fps[ref].Pads()}
    assert tuple(placed[n].GetNetname() for n in ['1','2'])==ends
    assert fps[ref].GetFPID().GetLibItemName()==name
    zones=list(fp.Zones())
    if ref=='L3':
        assert len(zones)==1
        z=zones[0];assert z.GetIsRuleArea() and z.GetDoNotAllowTracks() and z.GetDoNotAllowVias() and z.GetDoNotAllowPads() and z.GetDoNotAllowCopperPour()
        assert z.GetLayer()==p.F_Cu
    else:assert not zones
    records.append(dict(reference=ref,footprint=name,pad_centres_mm=pitch,land_mm=size,max_body_xy_mm=body,max_body_height_mm=1.2))
result=dict(passed=True,scope='Manufacturer land dimensions, body tolerance reservation and board pad-net import only',parts=records,manufacturer_assembly_approved=False,load_transients_qualified=False,full_placement=False)
(out/'reports/inductor-connectivity.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
