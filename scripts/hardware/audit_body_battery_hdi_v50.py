import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read-only source audit; records constraints without modifying reviewed CAD/PCB."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/body-battery-hdi-audit'
O.mkdir(parents=True,exist_ok=True)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p): return json.loads(p.read_text())
base=R/'hardware/v10/research/core-power-routing'
checkpoint=load(base/'checkpoint-check.json')
verified={}
for name,digest in checkpoint['deliverables_sha256'].items():
 p=R/name
 assert sha(p)==digest, name
 verified[name]=digest
for row in checkpoint['current_reports']:
 p=R/row['report']; assert sha(p)==row['sha256'],str(p)
 verified[row['report']]=row['sha256']
board=R/'hardware/v10/research/core-power-routing/host/rehber-v49-core-power.kicad_pcb'
raw=board.read_text(); stack=raw.split('(stackup',1)[1].split('(copper_finish',1)[0]
layers=[{'name':n,'type':t,'thickness_mm':float(h)} for n,t,h in re.findall(r'\(layer "([^"]+)"\s*\(type "([^"]+)"\)\s*\(thickness ([\d.]+)\)',stack)]
assert len(layers)==9,layers
nominal=float(re.search(r'\(general\s*\(thickness ([\d.]+)',raw)[1])
assert abs(sum(q['thickness_mm'] for q in layers)-nominal)<1e-9
core=next(q['thickness_mm'] for q in layers if q['type']=='core')
# This is arithmetic on the existing native definition, not a proposed stack approval.
replacement_sum=round(nominal-core+.30,6)
cell_source=R/'mechanical/v25-health-under-battery/health_aux.scad'
s=cell_source.read_text()
m=re.search(r'module battery25\(\)\{translate\(\[([^]]+)\]\)cube\(\[([^]]+)\]\);\}',s)
assert m
origin=[float(v) for v in m[1].split(',')]; size=[float(v) for v in m[2].split(',')]
hi=[round(a+b,6)for a,b in zip(origin,size)]; envelope=[47,41,9.85]
assert all(a>=0 and b<=c for a,b,c in zip(origin,hi,envelope))
requirements=load(R/'hardware/current-requirements.json')
assert requirements['component_location_constraints']['battery']=='entirely_inside_main_body'
assert requirements['component_location_constraints']['strap_battery_allowed'] is False
report={
 'date':'2026-10-30','status':'BATTERY_MAIN_BODY_REQUIRED_HDI_STACK_NOT_APPROVED',
 'reviewed_CAD_PCB_unchanged':True,'v49_checkpoint_deliverables_and_reports_verified':verified,
 'source_sha256':{str(p.relative_to(R)):sha(p)for p in [cell_source,Path(__file__).resolve()]},
 'user_constraints':{'closed_body_mm':envelope,'CAD_axis_order':'X47,Y41,Z9.85','total_mass_including_strap_g':60,'battery_servo_camera_in_main_body':True,'strap_battery_allowed':False},
 'battery_nominal_reservation':{'origin_mm':origin,'size_mm':size,'maximum_mm':hi,'inside_external_AABB':True,'top_to_external_envelope_mm':round(envelope[2]-hi[2],6),'top_gap_is_NOT_internal_lid_or_swelling_clearance':True,'supplier_maximum_dimensions_swelling_retention_insulation_NOT_qualified':True,'whole_assembly_fit':False},
 'native_stack':{'layers':layers,'nominal_thickness_mm':nominal,'buried_core_mm':core},
 'JLCPCB_specific_HDI_process_screen':{'source':'https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq','retrieved':'2026-10-30','finished_min_mm':.5,'buried_core_min_mm':.3,'current_thickness_pass':nominal>=.5,'current_core_pass':core>=.3,'same_native_stack_with_only_core_changed_to_minimum_total_mm':replacement_sum,'arithmetic_NOT_orderable_stack':True,'general_FR4_04mm_capability_does_not_override_specific_HDI_limits':True},
 'other_public_evidence':[
 {'source':'https://hiberxen.com/hdi-pcb-capabilities/','assessment':'Page lists four-layer 0.4mm but table is titled Rigid-Flex PCB Capabilities; no explicit 0.1mm laser/core/fill stack approval. Not accepted for this design.'},
 {'source':'https://www.szjhpcba.com/en/proview-59.html','assessment':'Search excerpt advertises four-layer 0.4mm HDI; page could not be fetched. Lead only, not verified feature combination or approval.'}],
 'decision':{'retain_v49_as_electrical_research_candidate':True,'release_for_manufacture':False,'silently_increase_PCB_or_body_thickness':False,'reuse_v48_mechanical_proof_after_stack_change':False,'local_025_01_via_rule_adopted':False},
 'next_work':['Obtain a publicly documented compatible thin HDI stack or derive thicker-PCB mechanical candidate and rerun all geometry checks.','Complete MCU 3V3, remaining ground pins and signals under the selected process.','Validate battery maximum/swelling/insulation/retention and full enclosure fit without moving battery to strap.'],
 'physical_test':False,'goal_complete':False}
(O/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'output':str(O/'audit.json'),'native_stack_mm':nominal,'native_core_mm':core,'arithmetic_core_replacement_mm':replacement_sum,'battery_external_AABB_containment_only':True,'v49_checked_files':len(verified),'manufacture_release':False}))
