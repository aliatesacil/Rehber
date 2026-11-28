#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check old and wider flex against native U202, and screen 35um conductor widths.
No thermal qualification, connector pin map, or global fit inference.
"""
from pathlib import Path
import hashlib,json,math
import pcbnew as p
from battery_flex_geometry import geometry
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bm25-battery-interface'
O.mkdir(exist_ok=True);(O/'reports').mkdir(exist_ok=True)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,d):path.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
bp=R/'hardware/v10/research/pico1-candidate/joint-placement/rehber-pico1-placement.kicad_pcb'
b=p.LoadBoard(str(bp));f=next(f for f in b.GetFootprints() if f.GetReference()=='U202')
native=dict(source=str(bp.relative_to(R)),sha256=sha(bp),ref=f.GetReference(),value=f.GetValue(),footprint=str(f.GetFPID().GetLibItemName()),center_mm=[p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100],angle_deg=f.GetOrientationDegrees(),side='F' if f.GetLayer()==p.F_Cu else 'B')
assert native['side']=='F' and native['angle_deg']==0 and native['value']=='TPS3808G33DBVR'
save(O/'reports/native-supervisor.json',native)
g,scad=geometry();model=json.loads((R/'mechanical/v11/interface.json').read_text());sup=next(v for v in model['items'] if v['ref']=='SUP')
# Existing project envelope includes mold and lead-span allowances. Relocate it
# with the native footprint; do not silently keep the historical SUP location.
cx,cy=native['center_mm'];sx,sy,sz=sup['size'];box=[cx-sx/2,cy-sy/2,3.2,cx+sx/2,cy+sy/2,3.2+sz]

def clip(poly,axis,bound,lower):
 out=[]
 for a,z in zip(poly,poly[1:]+poly[:1]):
  ia=(a[axis]>=bound) if lower else (a[axis]<=bound);iz=(z[axis]>=bound) if lower else (z[axis]<=bound)
  if ia:out.append(a)
  if ia!=iz:
   t=(bound-a[axis])/(z[axis]-a[axis]);out.append(tuple(a[j]+t*(z[j]-a[j]) for j in (0,1)))
 return out

def intersection(poly,rect):
 for axis,edge,low in [(0,rect[0],True),(0,rect[2],False),(1,rect[1],True),(1,rect[3],False)]:
  poly=clip(poly,axis,edge,low)
  if not poly:return 0.0
 return abs(sum(a[0]*z[1]-z[0]*a[1] for a,z in zip(poly,poly[1:]+poly[:1])))/2
# Independent known rectangle-overlap checks guard against a vacuous collision pass.
assert math.isclose(intersection([(0,0),(4,0),(4,2),(0,2)],[1,1,3,3]),2)
assert intersection([(0,0),(4,0),(4,2),(0,2)],[5,0,6,2])==0
rows=[]
oldbox=[*sup['origin'],*[sup['origin'][i]+sup['size'][i] for i in range(3)]]
for label,bb,width in [('historical_supervisor',oldbox,5),('current_supervisor',box,5),('current_supervisor_wide_flex',box,8)]:
 ylo=23.75-width/2;yhi=23.75+width/2;dy=max(0,min(yhi,bb[4])-max(ylo,bb[1]))
 area=intersection(g['polygon_xz_mm'],[bb[0],bb[2],bb[3],bb[5]])
 rows.append(dict(case=label,width_mm=width,supervisor_box_mm=bb,y_overlap_mm=dy,xz_overlap_area_mm2=area,envelope_overlap_mm3=area*dy,clearance_model_pass=area*dy<1e-8))
assert rows[0]['clearance_model_pass'] and all(not v['clearance_model_pass'] for v in rows[1:])
# At the old flat run the supported flex bottom is only 3.65 mm. This is
# a design ceiling, not a measured maximum height of every underlying part.
flat_start=g['bend_x_range_mm'][1];flat_end=38.85
placement_path=R/'hardware/v10/research/pico1-candidate/joint-placement/placement.json';placement=json.loads(placement_path.read_text())
under=[]
for v in placement['placements']:
 if v['side']!='F' or v['ref']=='J2':continue
 x0,y0,x1,y1=[a/1000 for a in v['rect']]
 if max(x0,flat_start)<min(x1,flat_end) and max(y0,21.25)<min(y1,26.25):under.append(v['ref'])
current=json.loads((R/'hardware/v10/power/reports/power-limits.json').read_text())['cell_current_estimate_A']
width_each=3.3;gap=.25;ntc=.3;edge=.3;width=2*width_each+2*gap+ntc+2*edge
assert math.isclose(width,8.0) and width_each>=current
minwidth=2*current+2*gap+ntc+2*edge
rho=1.724e-5;length=g['centerline_length_mm'];ohm=2*rho*length/(width_each*.035)
report=dict(scope='35um flex sizing and relocated U202 clearance screen; no connector land/pin assignment or full-board qualification',
 manufacturer_guideline='https://www.hirose.com/en/product/document?clcode=CL0677-1201-2-53&documentid=0001443197&documenttype=Guideline&lang=en&productname=BM25-4P%2F2-V%2853%29&series=BM25',
 manufacturer_rule=dict(page=7,copper_um=35,width_mm_per_A=1,scope='PWB pattern recommendation, not certification of this flex assembly'),
 current_scenario_A=current,minimum_35um_width_with_project_clearances_mm=minwidth,
 candidate=dict(width_mm=width,power_width_each_mm=width_each,signal_width_mm=ntc,intertrace_gap_mm=gap,edge_margin_mm=edge,copper_um=35,substrate_total_thickness_assumed_mm=.15,y_range_mm=[19.75,27.75]),
 dc_only=dict(temperature_C=20,length_mm=length,pair_resistance_ohm=ohm,pair_drop_V=ohm*current,pair_heat_W=ohm*current**2,excludes=['connector','pad necks','PCM','tabs','temperature rise','fabrication tolerances']),
 prior_5mm_70um_design_not_qualified=True,prior_70um_rule_not_inferred_from_35um_rule=True,
 relocated_U202=native,supervisor_envelope_source=sup,clearance_cases=rows,
 flat_section_without_support_height_above_PCB_mm=3.9-3.2,
 flat_section_with_025mm_support_height_above_PCB_mm=3.9-.25-3.2,
 other_front_courtyards_under_old_flat_section=under,
 decision='Both 5mm and 8mm old XZ routes fail the current supervisor maximum-envelope clearance. Keep old study as historical only. Move or lower U202 and redesign the flex/connector approach before accepting a new whole-board fit.',
 geometry_only=True,connector_pinmap_verified=False,FPC_designed=False,thermal_qualified=False,full_fit_proven=False,physical_test=False,
 source_sha256={str(v.relative_to(R)):sha(v) for v in [bp,placement_path,R/'mechanical/v11/interface.json',R/'hardware/v10/power/reports/power-limits.json',R/'scripts/common/battery_flex_geometry.py',Path(__file__)]})
save(O/'reports/flex-screen.json',report)
# Separate review model, not installed into the active enclosure.
wide=scad.replace('26.25','27.75').replace('height=5)','height=8)')
review=wide+'\n// Current U202 maximum assembly envelope, footprint position from KiCad\nmodule supervisor_current(){translate('+str(box[:3])+')cube('+str([sx,sy,sz])+');}\ncolor("orange")battery_flex_path();\ncolor("red",0.7)supervisor_current();\n'
(O/'battery-flex-8mm-review.scad').write_text(review)
print(json.dumps(dict(minimum_35um_width_mm=minwidth,review_width_mm=width,cases=rows,flat_section_underlying_refs=under,full_fit_proven=False),indent=2))
