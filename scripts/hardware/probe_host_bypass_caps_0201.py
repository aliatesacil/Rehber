import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native geometric hypothesis for vendor-sized100nF0201 with project courtyards."""
from pathlib import Path
import json
import pcbnew as p
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-mcu-inside';source=O/'cap-probes/mcu37p5-core0402-HYPOTHESIS.kicad_pcb';b=p.LoadBoard(str(source));fs={f.GetReference():f for f in b.GetFootprints()};refs=['C202','C211']+['C11%02d'%n for n in[1,2,3,4,5,6,7,9,13,14]]
for ref in refs:
 f=fs[ref]
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));pos=f.GetPosition()
 for q in f.Pads():q.SetSize(p.VECTOR2I(p.FromMM(.30),p.FromMM(.25)));q.SetPosition(pos+p.VECTOR2I(p.FromMM(-.30 if q.GetNumber()=='1'else .30),0))
 gs=[g for g in f.GraphicalItems()if g.GetLayer()==p.F_CrtYd];assert len(gs)==4
 segs=[((-.60,-.35),(.60,-.35)),((.60,-.35),(.60,.35)),((.60,.35),(-.60,.35)),((-.60,.35),(-.60,-.35))]
 for g,(a,c)in zip(gs,segs):g.SetStart(pos+p.VECTOR2I(p.FromMM(a[0]),p.FromMM(a[1])));g.SetEnd(pos+p.VECTOR2I(p.FromMM(c[0]),p.FromMM(c[1])));g.SetWidth(p.FromMM(.05))
target=O/'cap-probes/mcu37p5-bypass0201-HYPOTHESIS.kicad_pcb';p.SaveBoard(str(target),b);report={'status':'XY_GEOMETRY_HYPOTHESIS_ONLY_NOT_ADOPTED_FOOTPRINT_FAB_AND_ID_NOT_UPDATED','refs':refs,'primary_source':'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1C104K030BC','vendor_MPN':'C0603X5R1C104K030BC','vendor_nominal_LWT_mm':[.60,.30,.30],'vendor_dimension_tolerance_mm':.03,'vendor_capacitance_nF':100,'vendor_voltage_V':16,'project_land_length_width_gap_mm':[.30,.25,.30],'project_courtyard_bounds_relative_mm':[-.625,-.375,.625,.375],'courtyard_process_clearance_IS_project_assumption':True,'source_limits_PA_PB_PC_mm':[[.25,.35],[.20,.30],[.25,.35]],'manufacturer_land_diagram_dimensions_mapping_and_solder_process_NOT_qualified':True,'DCbias_effectiveC_and_ST_supply_limits_NOT_qualified':True,'core2p2uF_0402_hypothesis_inherited':True,'schematic_BOM_FPIDs_and_Fab_NOT_updated':True,'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),source,target]},'goal_complete':False};(O/'bypass-cap-hypothesis.json').write_text(json.dumps(report,indent=2)+'\n');print(target)
