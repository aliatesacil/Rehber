#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Manufacturer land checks and negative tests of service-pad routing rules."""
from pathlib import Path
import json,subprocess,tempfile,shutil
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/electrical'
b=p.LoadBoard(str(out/'rehber-v10-electrical.kicad_pcb'))
fps={x.GetReference():x for x in b.GetFootprints()}
mm=lambda v:round(p.ToMM(v),4)
for ref,signal in [('SW1','CHG_QON'),('SW201','BUTTON_READ_CONTACT'),('SW202','BUTTON_STOP_CONTACT')]:
    f=fps[ref];pads={x.GetNumber():x for x in f.Pads()}
    assert set(pads)=={'1','2'} and len(list(f.Pads()))==2
    assert pads['1'].GetNetname()==signal and pads['2'].GetNetname()=='GND'
    assert abs(mm(pads['1'].GetPosition().x-pads['2'].GetPosition().x))==3.4
    assert all(tuple(mm(v) for v in x.GetSize())==(.8,1.7) for x in pads.values())
    assert all(x.GetAttribute()==p.PAD_ATTRIB_SMD for x in pads.values())
f=fps['J201'];pads={x.GetNumber():x for x in f.Pads() if x.GetNumber()}
assert f.GetAttributes() & p.FP_EXCLUDE_FROM_BOM
assert f.GetAttributes() & p.FP_EXCLUDE_FROM_POS_FILES
assert set(pads)==set('123456')
mapping={1:('GND',-1.27,.635),2:('MCU_3V3',-1.27,-.635),3:('USB_SERVICE_DM',0,.635),4:('USB_SERVICE_DP',0,-.635),5:('MCU_BOOT_N',1.27,.635),6:('MCU_MR_N',1.27,-.635)}
for n,(net,x,y) in mapping.items():
    pad=pads[str(n)];assert pad.GetNetname()==net
    assert tuple(mm(v) for v in pad.GetPosition()-f.GetPosition())==(x,y)
    assert tuple(mm(v) for v in pad.GetSize())==(.7874,.7874)
    assert not pad.IsOnLayer(p.F_Paste) and pad.IsOnLayer(p.F_Mask)
holes=[x for x in f.Pads() if not x.GetNumber()]
assert sorted(tuple(mm(v) for v in x.GetPosition()-f.GetPosition()) for x in holes)==[(-2.54,0),(2.54,-1.016),(2.54,1.016)]
assert all(x.GetAttribute()==p.PAD_ATTRIB_NPTH and mm(x.GetDrillSize().x)==.9906 for x in holes)
z=list(f.Zones());assert len(z)==1 and z[0].GetDoNotAllowTracks() and z[0].GetDoNotAllowVias()
parts=json.loads((out/'design.json').read_text());assert next(x for x in parts if x['ref']=='J201')['exclude_from_bom']
for ref,net in [('R230','BUTTON_READ'),('R231','BUTTON_STOP')]:
    r=next(x for x in parts if x['ref']==ref)
    assert r['value']=='330R 1%' and r['pins']=={'1':net,'2':net+'_CONTACT'}
# MCU input low threshold is0.25*VDD; this divider remains comfortably below
# it even with independent1% resistor tolerances. Initial contact pulse<50mA.
assert 330*1.01/(10000*.99+330*1.01)<.25
assert 3.6/(330*.99)<.05
assert 'J201,' not in (out/'bom.csv').read_text()
# Inject two tracks into a temporary board: one in the shaded centre and one
# outside it,0.2413mm from pad1. The latter passes0.15mm default but must fail
# the dedicated0.508mm rule. The real board remains unchanged.
original=(out/'rehber-v10-electrical.kicad_pcb').read_bytes()
for xa,xb,y in [(-.2,.2,0),(-1.45,-1.09,1.32)]:
    t=p.PCB_TRACK(b);c=f.GetPosition()
    t.SetStart(c+p.VECTOR2I(p.FromMM(xa),p.FromMM(y)))
    t.SetEnd(c+p.VECTOR2I(p.FromMM(xb),p.FromMM(y)))
    t.SetWidth(p.FromMM(.1));t.SetLayer(p.F_Cu);t.SetNet(pads['2'].GetNet());b.Add(t)
with tempfile.TemporaryDirectory(prefix='rehber-interface-check-') as td:
    td=Path(td);base=td/'rehber-v10-electrical'
    p.SaveBoard(str(base.with_suffix('.kicad_pcb')),b)
    for ext in ['.kicad_pro','.kicad_dru']:shutil.copyfile(out/('rehber-v10-electrical'+ext),base.with_suffix(ext))
    (td/'fp-lib-table').write_text((out/'fp-lib-table').read_text().replace('${KIPRJMOD}',str(out)))
    run=subprocess.run(['kicad-cli','pcb','drc',str(base.with_suffix('.kicad_pcb')),'--format','json','-o',str(td/'drc.json')],capture_output=True,text=True)
    assert run.returncode==0,run.stderr
    drc=json.loads((td/'drc.json').read_text())
    assert any(x['type']=='items_not_allowed' for x in drc['violations'])
    hits=[x for x in drc['violations'] if x['type']=='clearance' and 'TC2030 surrounding copper clearance' in x['description']]
    assert hits,'Custom surrounding-copper rule did not reject injected track'
assert (out/'rehber-v10-electrical.kicad_pcb').read_bytes()==original
result=dict(passed=True,scope='3 switch land geometries and service pads/holes/pinout, plus KiCad routing-rule negative tests only',switch_max_actuator_height_mm=1.75,service_pad_count=6,alignment_holes=3,service_pad_surrounding_clearance_mm=.508,negative_keepout_test=True,negative_clearance_test=True,full_assembly_fit=False,USB_fixture_tested=False,switch_actuators_and_sealing_qualified=False)
(out/'reports/interface-connectivity.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
