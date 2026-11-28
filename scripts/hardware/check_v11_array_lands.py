#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Rebuild isolated-pad DRC fixture. Does not demonstrate any routed circuit."""
from pathlib import Path
import pcbnew as p,json,subprocess,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/resistor-array-candidate'
b=p.BOARD();b.SetCopperLayerCount(2)
f=p.FootprintLoad(str(O/'RehberArray.pretty'),'Panasonic_EXB18V_1p4x0p6_P0p4')
f.SetPosition(p.VECTOR2I(p.FromMM(5),p.FromMM(5)));f.SetReference('RN1');b.Add(f)
for q in f.Pads():
 n=p.NETINFO_ITEM(b,'ISOLATED_PAD_'+q.GetNumber());b.Add(n);q.SetNet(n)
s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_RECT);s.SetStart(p.VECTOR2I(0,0));s.SetEnd(p.VECTOR2I(p.FromMM(10),p.FromMM(10)))
s.SetLayer(p.Edge_Cuts);s.SetWidth(p.FromMM(.05));b.Add(s)
out=O/'reports/array-land-check.kicad_pcb';p.SaveBoard(str(out),b)
proj=json.loads((O/'rehber-pico1.kicad_pro').read_text());proj['board']['design_settings']['drc_exclusions']=[]
assert proj['net_settings']['classes'][0]['clearance']==.2
out.with_suffix('.kicad_pro').write_text(json.dumps(proj,indent=2)+'\n')
c=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(O/'reports/land-drc.json'),str(out)],capture_output=True,text=True)
assert c.returncode==0,(c.stdout,c.stderr)
j=json.loads((O/'reports/land-drc.json').read_text());assert not j['violations'] and not j['unconnected_items']
loaded=p.LoadBoard(str(out));assert len(loaded.GetFootprints())==1 and not loaded.GetTracks()
assert len({q.GetNetname() for q in list(loaded.GetFootprints())[0].Pads()})==8
files=[Path(__file__),out,out.with_suffix('.kicad_pro'),O/'reports/land-drc.json',O/'RehberArray.pretty/Panasonic_EXB18V_1p4x0p6_P0p4.kicad_mod']
(O/'reports/land-check.json').write_text(json.dumps(dict(scope='One isolated package,8unique single-pad nets; only copper/mask geometry, not routing or mainboard DRC',
 violations=0,unconnected_items=0,clearance_mm=.2,tracks=0,physical_test=False,
 source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}),indent=2)+'\n')
print('Isolated8pad geometry DRC0;0tracks;not a routed-circuit test.')
