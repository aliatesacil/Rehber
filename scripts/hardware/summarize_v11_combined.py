import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/combined-compact';folder=out/'joint-placement'
libs={'RehberCompact':'../../compact-passives/RehberCompact.pretty','RehberCompactRF':'../../compact-interfaces/RehberCompactRF.pretty','RehberCandidates':'../../txu-dtr-candidate/RehberCandidates.pretty','RehberCharge':'../../charge-contacts/RehberCharge.pretty','RehberMCU':'../../../electrical/RehberMCU.pretty','RehberPower':'../../../power/RehberPower.pretty','RehberControl':'../../../control/RehberControl.pretty'}
(folder/'fp-lib-table').write_text('(fp_lib_table\n'+''.join(f' (lib (name "{k}")(type "KiCad")(uri "${{KIPRJMOD}}/{v}")(options "")(descr "Review only"))\n' for k,v in libs.items())+')\n')
# Comparison draws on readback-checked rectangular models; no new full-fit claim.
a=json.loads((root/'hardware/v10/research/compact-esim/joint-placement/joint-xy.json').read_text());b=json.loads((folder/'joint-xy.json').read_text())
paths=['hardware/v10/research/txu-dtr-candidate/RehberCandidates.pretty/TI_DTR0012A_TXU0104_REFERENCE_ONLY.kicad_mod','hardware/v10/research/charge-contacts/RehberCharge.pretty/Rehber_Charge_2Pads_REVIEW.kicad_mod']
def area(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 boxes=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==layer]
 v=[min(q.GetLeft() for q in boxes),min(q.GetTop() for q in boxes),max(q.GetRight() for q in boxes),max(q.GetBottom() for q in boxes)]
 v=[n//1000 if i<2 else -(-n//1000) for i,n in enumerate(v)]
 return (v[2]-v[0]+4)*(v[3]-v[1]+4)/1e6
active=p.LoadBoard(str(root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'))
dtr=p.FootprintLoad(str(root/'hardware/v10/research/txu-dtr-candidate/RehberCandidates.pretty'),'TI_DTR0012A_TXU0104_REFERENCE_ONLY')
j1=p.FootprintLoad(str(root/'hardware/v10/research/charge-contacts/RehberCharge.pretty'),'Rehber_Charge_2Pads_REVIEW')
saving=round(sum(area(f) for f in active.GetFootprints() if f.GetReference() in ('U704','U705','U706','U707'))-4*area(dtr),6)
extra=round(area(j1)-24,6)
report={'scope':'Combined reference footprints and candidate envelopes; no complete mechanical allocation','previous_deficit_mm2':a['area_screen']['minimum_area_deficit_mm2'],'new_deficit_mm2':b['area_screen']['minimum_area_deficit_mm2'],'translator_courtyard_reduction_mm2':saving,'charge_pad_reservation_increase_mm2':extra,'net_reduction_mm2':round(saving-extra,6),'footprint_sources_sha256':{n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in paths},'camera_connector_current_drawing_attempt':'2026-10-03 official URL curlHTTP403; browser PDF blank; current source visual qualification remains open','camera_tail_mating_verified':False,'upper_charge_PCB_restraint_reserved':False,'active_board_changed':False,'full_fit_proven':False}
assert abs(report['translator_courtyard_reduction_mm2']-report['charge_pad_reservation_increase_mm2']-report['net_reduction_mm2'])<1e-8
assert abs(report['previous_deficit_mm2']-report['new_deficit_mm2']-report['net_reduction_mm2'])<.00011
(out/'comparison.json').write_text(json.dumps(report,indent=2)+'\n')
