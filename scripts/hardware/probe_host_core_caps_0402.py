import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Hypothesis only: reuse native0402 pad/courtyard geometry for two core caps."""
from pathlib import Path
import json
import pcbnew as p
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-mcu-inside';source=O/'cap-probes/mcu37p5y21p2.kicad_pcb';b=p.LoadBoard(str(source));fs={f.GetReference():f for f in b.GetFootprints()};template=fs['C1108'];rows=[]
for ref in['C1111','C1112']:
 f=fs[ref];f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));assert f.GetLayer()==template.GetLayer()==p.F_Cu
 for q in f.Pads():
  t=next(t for t in template.Pads()if t.GetNumber()==q.GetNumber());q.SetSize(t.GetSize());q.SetPosition(f.GetPosition()+t.GetPosition()-template.GetPosition())
 gs=[g for g in f.GraphicalItems()if g.GetLayer()==p.F_CrtYd];ts=[g for g in template.GraphicalItems()if g.GetLayer()==p.F_CrtYd];assert len(gs)==len(ts)==4
 for g,t in zip(gs,ts):g.SetStart(f.GetPosition()+t.GetStart()-template.GetPosition());g.SetEnd(f.GetPosition()+t.GetEnd()-template.GetPosition());g.SetWidth(t.GetWidth())
 rows.append({'ref':ref,'net_contracts_preserved':[(q.GetNumber(),q.GetNetname())for q in f.Pads()],'hypothesis':'TDK C1005X5R1A225K050BC nominal2.2uF10V0402; use nativegeneric0402 land/courtyard for XY study only','MPN_NOT_written_to_schematic_or_BOM':True})
target=O/'cap-probes/mcu37p5-core0402-HYPOTHESIS.kicad_pcb';p.SaveBoard(str(target),b);report={'status':'GEOMETRY_HYPOTHESIS_ONLY_NOT_ADOPTED_FOOTPRINT_FAB_AND_ID_NOT_UPDATED','parts':rows,'primary_source':'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X5R1A225K050BC','vendor_size_mm':[1.0,.5,.5],'vendor_size_tolerance_mm':.05,'vendor_capacitance_uF':2.2,'vendor_voltage_V':10,'ESR_effective_capacitance_with_voltage_temperature_and_ST_VCAP_limits_NOT_qualified':True,'manufacturer_recommended_lands_vs_generic_IPC_lands_NOT_qualified':True,'not_manufacturable_review_deliverable':True,'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),source,target]},'goal_complete':False};(O/'core-cap-hypothesis.json').write_text(json.dumps(report,indent=2)+'\n');print(target)
