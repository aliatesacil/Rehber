#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native/schema/model delta audit and explicit conditional power screen."""
from pathlib import Path
import hashlib,json,math,xml.etree.ElementTree as ET
import pcbnew as p
from placement_rectangles import overlaps
from functional_placement import check_functional_solution
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/lte-small-inductor';A=R/'hardware/v10/research/aligned-controls'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old,b=[p.LoadBoard(str(f)) for f in [A/'rehber-controls-review.kicad_pcb',O/'rehber-pico1.kicad_pcb']]
oldfps,fps=[{f.GetReference():f for f in v.GetFootprints()} for v in [old,b]]
assert len(fps)==241 and set(fps)==set(oldfps) and len(b.GetTracks())==len(old.GetTracks())==0
def geometry(f):
 gs=[]
 for g in f.GraphicalItems():
  if isinstance(g,p.PCB_TEXT):gs.append(('t',g.GetText(),tuple(g.GetPosition()),g.GetLayer(),tuple(g.GetTextSize()),g.GetTextAngle().AsDegrees()%180))
  else:gs.append(('s',g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetLayer(),g.GetWidth()))
 return (f.GetValue(),str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),q.GetShape(),q.GetLayerSet().FmtHex()) for q in f.Pads()),sorted(gs))
for ref in fps:
 if ref!='L2':assert geometry(fps[ref])==geometry(oldfps[ref]),ref
assert tuple(fps['L2'].GetPosition())==tuple(oldfps['L2'].GetPosition())
assert fps['L2'].GetOrientationDegrees()==oldfps['L2'].GetOrientationDegrees()
assert fps['L2'].Zones().size()==1
rows={v['ref']:v for v in json.loads((O/'design.json').read_text())}
want={(ref,pin):net for ref,v in rows.items() for pin,net in v['pins'].items() if net is not None}
got={(ref,q.GetNumber()):q.GetNetname() for ref,f in fps.items() for q in f.Pads() if q.GetNumber() and rows[ref]['pins'][q.GetNumber()] is not None}
assert got==want and len(want)==779
xml=ET.parse(O/'candidate.net.xml').getroot();comps={v.attrib['ref']:v for v in xml.findall('components/comp')}
assert set(comps)==set(rows)
for ref,v in rows.items():assert comps[ref].findtext('value')==v['value'] and comps[ref].findtext('footprint')==v['footprint']
got={}
for net in xml.findall('nets/net'):
 for node in net.findall('node'):
  ref,pin=node.attrib['ref'],node.attrib['pin']
  if ref in rows and rows[ref]['pins'][pin] is not None:got[ref,pin]=net.attrib['name']
assert got==want
assert not [v for s in json.loads((O/'reports/erc.json').read_text())['sheets'] for v in s['violations']]
cell=next(v for v in json.loads((R/'hardware/v10/research/power-groups-refined/cells.json').read_text())['cells'] if v['ref']=='U2')
pairs=[]
for rule in cell['pair_rules']:
 f,g=fps[rule['from_ref']],fps[rule['to_ref']]
 a=[q for q in f.Pads() if q.GetNumber() in rule['from_pins']];c=next(q for q in g.Pads() if q.GetNumber()==rule['to_pin'])
 assert all(q.GetNetname()==rule['net']==c.GetNetname() for q in a)
 distance=min(math.hypot(p.ToMM(q.GetPosition().x-c.GetPosition().x),p.ToMM(q.GetPosition().y-c.GetPosition().y)) for q in a)
 assert distance<=rule['XY_limit_mm'],(rule,distance)
 pairs.append(dict(rule=rule,distance_mm=distance))
model=json.loads((O/'whole-board-cp/problem.json').read_text());original=json.loads((A/'whole-board-cp/problem.json').read_text())
assert len(model['entries'])==183 and sum(not e['mandatory'] for e in model['entries'])==128
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps']:assert model[key]==original[key]
for e,oldentry in zip(model['entries'],original['entries']):
 if e['ref']!='U2':assert e==oldentry
 else:
  for o,oo in zip(e['options'],oldentry['options']):
   oldm={v['ref']:v for v in oo['members']};newm={v['ref']:v for v in o['members']}
   assert oldm.keys()==newm.keys()
   # Compare centre-to-centre offsets; only the L2 reservation shrinks.
   origin=lambda q:((q['rect'][0]+q['rect'][2])/2,(q['rect'][1]+q['rect'][3])/2)
   for ref,q in newm.items():
    assert [a-b for a,b in zip(origin(q),origin(newm['U2']))]==[a-b for a,b in zip(origin(oldm[ref]),origin(oldm['U2']))]
    if ref!='L2':assert [q['rect'][i+2]-q['rect'][i] for i in [0,1]]==[oldm[ref]['rect'][i+2]-oldm[ref]['rect'][i] for i in [0,1]]
   for i,q in enumerate(o['members']):
    for z in o['members'][i+1:]:assert q['side']!=z['side'] or not overlaps(q['rect'],z['rect'])
for name,h in model['source_sha256'].items():assert sha(R/name)==h,name

def evaluate_hint(filename):
 hint=json.loads(filename.read_text());assert hint['problem_sha256']==sha(O/'whole-board-cp/problem.json')
 es={v['ref']:v for v in model['entries']};poses=hint['placements']
 assert len(poses)==183 and {v['ref'] for v in poses}==set(es) and not hint['unplaced']
 rules=check_functional_solution(model,hint);assert len(rules)==8
 boxes=[];count=0;area=0
 for pose in poses:
  e=es[pose['ref']];option=e['options'][pose['option']];x,y=pose['x'],pose['y']
  for a,c,z,t in [[2000,2000,45000,39000]]+([e['region']] if e.get('region') else []):assert a<=x and c<=y and x+option['w']<=z and y+option['h']<=t
  for v in option['members']+option['shadows']:
   a,c,z,t=v['rect'];r=[a+x,c+y,z+x,t+y]
   assert not any(overlaps(r,q) for q in model['exclusions'])
   assert not any(v['side']==q['side'] and overlaps(r,q['rect']) for q in model['fixed'])
   for q in boxes:
    if v['side']==q['side'] and overlaps(r,q['rect']):
     rr=q['rect'];count+=1;area+=(min(r[2],rr[2])-max(r[0],rr[0]))*(min(r[3],rr[3])-max(r[1],rr[1]))
   boxes.append({'side':v['side'],'rect':r})
 if 'violations' in hint:assert len(hint['violations'])==count and all(v['kind']=='overlap' for v in hint['violations'])
 return {'file':str(filename.relative_to(R)),'required_entries':183,'omitted_entries':0,'functional_rules_passed':8,'overlaps':count,'overlap_area_mm2':area/1e6,'full_fit_proven':False,'applied':False}
search=[evaluate_hint(O/'whole-board-cp'/name) for name in ['initial-hint.json','full-hint.json']]
(O/'reports/search-check.json').write_text(json.dumps({'runs':search,'native_PCB_not_moved_to_hint':True,'source_sha256':{str(f.relative_to(R)):sha(f) for f in [Path(__file__),O/'whole-board-cp/problem.json',O/'whole-board-cp/initial-hint.json',O/'whole-board-cp/full-hint.json']}},indent=2)+'\n')

# TI SLVSEK4C equation2. This is sensitivity analysis, not guaranteed corners.
scenarios=[]
for name,vin,eff,freq,L in [('nominal',3.3,.9,2e6,.47e-6),('tolerance_and_30pct_drop',3.3,.85,2e6,.47e-6*.8*.7),('lower_frequency_sensitivity',3.1,.8,1.5e6,.47e-6*.8*.7),('low_input_fault_sensitivity',2.5,.8,1.5e6,.47e-6*.8*.7)]:
 vo=3.8*1.035;duty=(vo-vin)/vo;avg=2/(eff*(1-duty));ripple=duty*vin/(freq*L);peak=avg+ripple/2;rms=math.sqrt(avg*avg+ripple*ripple/12)
 scenarios.append(dict(name=name,Vin_V=vin,Vout_V=vo,efficiency_assumed=eff,frequency_assumed_Hz=freq,L_assumed_H=L,average_A=avg,peak_A=peak,rms_A=rms,required_Isat_with_20pct_margin_A=peak*1.2,Isat_5p5A_screen_pass=peak*1.2<=5.5,DC_copper_loss_25C_W=rms*rms*.026,measured=False))
power={'part':'DFE201612E-R47M=P2','nominal_uH':.47,'tolerance_percent':20,'DCR_max_ohm_25C':.026,'Isat_A_at_30pct_drop':5.5,'Itemp_A_at_40C_rise_on_manufacturer_6layer_PCB':4.5,'maximum_body_mm':[2.2,1.8,1.2],'mass_typ_g':.0188,'scenarios':scenarios,
 'converter_recommended_L_nH':[390,560],'zero_bias_tolerance_interval_nH':[376,564],
 'nominal_matches_recommendation_but_full_tolerance_and_bias_not_qualified':True,
 'boost_current_limit_max_A_at_TI_test_condition':6.5,'inductor_30pct_rating_exceeds_fault_current_limit':False,
 'decision':'NOT_QUALIFIED; geometry candidate only. Do not promote to production BOM.',
 'limitations':['Frequency and efficiency are assumed, not bounded over all conditions.','Inductance vs current/temperature and regulator stability not demonstrated.','5.5A at30% drop is below converter6.5A maximum boost current limit; fault behavior unresolved.','DC copper loss excludes AC/core loss and cannot establish case or skin temperature.','0.47uH +/-20% spans376..564nH, outside literal390..560nH recommended interval at tolerance endpoints; interpretation/acceptance requires validation. This tolerance issue also applies to the previous +/-20%0.47uH part.','Keepout and final routed copper/thermal area must be verified.'],
 'sources':[{'url':rows['L2']['source'],'revision':'J(E)TE243A-0006D-01','sha256':'6fbbdccedc9f58904a3e60d7e9c0e33917a03b7dd0d96716821988e89e4fb8ad','pages_visually_reviewed':[1,2,5]}, {'url':'https://www.ti.com/lit/ds/symlink/tps63810.pdf','revision':'SLVSEK4C','sha256':'0f96fceae24087f6c6c696aeab27876c0479d3bf968b813d998d6a8ab5271559','pages_reviewed':[4,5,26]}]}
(O/'reports/power-screen.json').write_text(json.dumps(power,indent=2)+'\n')
report={'components':241,'logical_pin_net_matches':779,'unchanged_other_native_footprints':240,'ERC_violations':0,'U2_native_pair_checks':pairs,'model_entries':183,'required_independent_RCs':128,'group_rotations_checked':8,'changed_footprints':['L2'],'native_centre_unchanged':True,'new_footprint_core_keepout_present':True,'power_qualified':False,'full_fit_proven':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in [Path(__file__),O/'rehber-pico1.kicad_pcb',O/'design.json',O/'candidate.net.xml',O/'reports/erc.json',O/'whole-board-cp/problem.json']}}
(O/'reports/candidate-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('241parts,779pin-nets,240unchanged footprints,ERC0,7localpairs,8modelrotations PASS. Power NOT qualified.')
print('Full required entry overlaps:',[(v['overlaps'],v['overlap_area_mm2']) for v in search])
