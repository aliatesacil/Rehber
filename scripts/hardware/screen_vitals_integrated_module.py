import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native v25 courtyard counterfactuals; never deletes functional circuitry."""
from pathlib import Path
from decimal import Decimal as D,ROUND_CEILING,ROUND_FLOOR
import json,csv,hashlib,sys,os
os.environ.setdefault("KICAD9_SYMBOL_DIR","/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols")
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/vitals-integrated-module';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
pcb=R/'hardware/v10/research/slider-feedback-circuit/rehber-v25-slider-feedback.kicad_pcb';doc=parse(pcb.read_text());fps={next(v[2]for v in children(f,'property')if v[1]=='Reference'):f for f in children(doc,'footprint')};assert len(fps)==358
csvpath=R/'hardware/v10/research/body-full354/health-reservations.csv';rows=list(csv.DictReader(csvpath.open()));assert len(rows)==44
native=[];total=0
for row in rows:
 f=fps[row['Reference']];graphics=[v for v in f if isinstance(v,list)and v[0]in['fp_rect','fp_line','fp_arc','fp_circle']and child(v,'layer')[1]=='F.CrtYd'];assert graphics and all(v[0]in['fp_rect','fp_line']for v in graphics)
 bounds=[]
 for g in graphics:
  a=[D(v)for v in child(g,'start')[1:]];b=[D(v)for v in child(g,'end')[1:]];r=D(child(child(g,'stroke'),'width')[1])/2
  bounds.append((min(a[0],b[0])-r,min(a[1],b[1])-r,max(a[0],b[0])+r,max(a[1],b[1])+r))
 left=min(v[0]for v in bounds)*1000;right=max(v[2]for v in bounds)*1000;top=min(v[1]for v in bounds)*1000;bottom=max(v[3]for v in bounds)*1000
 w=int(right.to_integral_value(rounding=ROUND_CEILING)-left.to_integral_value(rounding=ROUND_FLOOR))+4;h=int(bottom.to_integral_value(rounding=ROUND_CEILING)-top.to_integral_value(rounding=ROUND_FLOOR))+4
 assert D(row['Area_mm2'])==D(w*h)/1000000
 native.append({'ref':row['Reference'],'width_um':w,'height_um':h,'area_um2':w*h});total+=w*h
basepath=R/'hardware/v10/research/body-full354/screen.json';base=json.loads(basepath.read_text());incpath=R/'hardware/v10/research/slider-feedback-circuit/body-area-increment.json';inc=json.loads(incpath.read_text());cutpath=R/'hardware/v10/research/body-full354/upper-resistor-netlist-cut.json';cut=json.loads(cutpath.read_text());assert len(cut['candidate_refs'])==100 and not(set(cut['candidate_refs'])&{r['ref']for r in native})
area=D(total)/1000000;assert area==D(str(base['new_health_courtyard_only_area_mm2']))
deficit=D(str(inc['new_deficit_mm2']));freeR=D(str(base['optimistic100_resistor_upper_transfer_area_mm2']));module=D('4.5')*D('4.1');four=sum(D(r['area_um2'])/1000000 for r in native if r['ref']in ['U1501','U1502','D1552','D1553'])
remaining=deficit-freeR-area;assert remaining>0
cases=[{'name':'Current358 necessary projection bound','remaining_deficit_mm2':float(deficit)}, {'name':'Only AFE+hub+2PD replaced by nominal module body; new surround cost zero','remaining_deficit_mm2':float(deficit-four+module)}, {'name':'Same partial substitution plus free100 upper resistors','remaining_deficit_mm2':float(deficit-four+module-freeR)}, {'name':'Impossible optimistic all44health vanish, no replacement, plus free100 resistors','remaining_deficit_mm2':float(remaining)}, {'name':'All44health vanish, nominal module body only, plus free100 resistors','remaining_deficit_mm2':float(remaining+module)}]
files=[Path(__file__),pcb,csvpath,basepath,incpath,cutpath,O/'source-facts.json',R/'scripts/common/kicad_sexpr.py']
result={'status':'HEALTH_CONSOLIDATION_ALONE_CANNOT_CLOSE_INHERITED_AREA_DEFICIT','scope':'Inherited projected lower-board model only, NOT universal 3D impossibility','native_reference_count':358,'native_health_courtyards_checked':44,'native_health_rows':native,'all44_health_courtyard_mm2':float(area),'four_direct_replaced_parts_courtyard_mm2':float(four),'module_nominal_body_only_area_mm2':float(module),'module_landpattern_courtyard_max_dimensions_and_full_circuit_not_qualified':True,'100_upper_refs_disjoint_from_health':True,'cases':cases,'zero_health_and_free100_still_short_mm2':float(remaining),'nominal_module_height_mm':.88,'battery_upper_assembled_allocation_mm':.49,'uniform_guaranteed_under_rigid_camera_allocation_mm':.8,'nominal_body_exceeds_those_uniform_allocations':True,'not_a_local_3D_placement_impossibility_proof':True,'module_selected_for_replacement':False,'native_parts_or_reserves_removed':False,'PCB_firmware_mechanics_changed':False,'total_mass_or_runtime_saving_claimed':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in files}}
(O/'screen.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'all44_health_area_mm2':float(area),'four_parts_mm2':float(four),'module_body_nominal_mm2':float(module),'zero_health_free100_still_short_mm2':float(remaining),'cases':cases},indent=2))
