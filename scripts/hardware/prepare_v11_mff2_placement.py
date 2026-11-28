#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Replace the unconnected WLCSP box by native, net-connected MFF2 geometry."""
from pathlib import Path
import copy, hashlib, json
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'hardware/v10/research/pico1-candidate'
OUT=ROOT/'hardware/v10/research/esim-mff2-placement/whole-board-cp'
OUT.mkdir(parents=True,exist_ok=True)
base=SRC/'whole-board-cp/problem.json';d=json.loads(base.read_text());old=copy.deepcopy(d)
bp=SRC/'rehber-pico1.kicad_pcb';b=p.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()}
assert len(fps)==242 and d['candidate_only_refs']==['J2','J701','U604']
d['fixed']=[v for v in d['fixed'] if v['ref']!='U604'];d['candidate_only_refs']=['J2','J701']
def court(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==layer]
 return [min(v.GetLeft() for v in bs)//1000,min(v.GetTop() for v in bs)//1000,-(-max(v.GetRight() for v in bs)//1000),-(-max(v.GetBottom() for v in bs)//1000)]
def transform(f,side,angle):
 if ('B' if f.GetLayer()==p.B_Cu else 'F')!=side:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T))
a=dict(ref='U604',mandatory=True,region=None,options=[])
for side in ['F','B']:
 for rotation,angle in enumerate([0,90,180,-90]):
  f=fps['U604'].Duplicate();b.Add(f);transform(f,side,angle);c=court(f)
  w,h=c[2]-c[0]+4,c[3]-c[1]+4
  a['options'].append(dict(side=side,rotation=rotation,w=w,h=h,members=[dict(ref='U604',rect=[0,0,w,h],side=side,kind='native engineering MFF2 courtyard',rotate_relative=False,absolute_angle=angle)],shadows=[]))
  b.DeleteNative(f)
d['entries'].append(a);entries={v['ref']:v for v in d['entries']}
for ref,limit in [('C614',1500),('C615',2500)]:
 entries[ref]['mandatory']=True
 d['functional_pairs'].append(dict(**{'from':'U604:8','to':ref+':1'},net='LTE_SIM_VDD',max_L1_um=limit,same_face=True,numeric_limit_is_project_assumption=True))
for name in ['U604:8','C614:1','C615:1']:
 ref,pin=name.split(':');pad=next(v for v in fps[ref].Pads() if v.GetNumber()==pin)
 point=dict(ref=ref,pin=pin,net=pad.GetNetname(),entry=ref,options=[])
 for option in entries[ref]['options']:
  member=option['members'][0];f=fps[ref].Duplicate();b.Add(f);transform(f,member['side'],member['absolute_angle']);c=court(f)
  pad=next(v for v in f.Pads() if v.GetNumber()==pin)
  point['options'].append(dict(offset_um=[round(pad.GetPosition().x/1000)-c[0]+2,round(pad.GetPosition().y/1000)-c[1]+2],side=int(member['side']=='B')))
  b.DeleteNative(f)
 d['functional_points'][name]=point
assert d['functional_pairs'][:5]==old['functional_pairs']
assert all(v==next(z for z in old['entries'] if z['ref']==v['ref']) for v in d['entries'] if v['ref'] not in ['U604','C614','C615'])
assert d['exclusions']==old['exclusions']
assert set(fps)==({v['ref'] for v in d['fixed']}|{m['ref'] for a in d['entries'] for m in a['options'][0]['members']})-{'CAM_BODY','CAM_NECK','CAM_TAIL'}
d.update(scope='242-part PICO1 candidate with real MFF2 U604; J2/J701 remain envelopes; all omitted R/C still required',functional_scope='Five original SiP/GNSS pairs plus two project-assumed SIM bypass proximity limits',base_problem_sha256=hashlib.sha256(base.read_bytes()).hexdigest())
d['source_sha256'].update({str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [base,Path(__file__)]})
d['height_screen_U604']=dict(source='https://www.st.com/resource/en/data_brief/st4sim-200m.pdf',revision='DB4082 Rev5 January2021',page_1based=13,package_height_max_mm=1.0,assumed_solder_mm=.15,lower_cavity_mm=1.4,conditional_margin_mm=.25,complete_height_audit=False)
problem=OUT/'problem.json';problem.write_text(json.dumps(d,indent=2)+'\n');digest=hashlib.sha256(problem.read_bytes()).hexdigest()
hint=json.loads((SRC/'whole-board-cp/verified-best-hint.json').read_text())
hint['placements']=[v for v in hint['placements'] if v['ref'] not in ['C614','C615']]
hint.update(problem_sha256=digest,unplaced=sorted(set(entries)-{v['ref'] for v in hint['placements']}),all_mandatory_present=False,native_readback_passed=False,full_fit_proven=False,scope='Prior PICO coordinates only; new MFF2 and its supply capacitors omitted; not feasible')
hint.pop('native_board_sha256',None)
(OUT/'initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
anchor=dict(problem_sha256=digest,placements=[v for v in hint['placements'] if entries[v['ref']]['mandatory']],scope='Original 54 mandatory entries anchored; MFF2 and two bypass caps free; restricted diagnostic search')
(OUT/'essential-anchor.json').write_text(json.dumps(anchor,indent=2)+'\n')
print(len(entries),'entries;',sum(v['mandatory'] for v in entries.values()),'mandatory;',len(anchor['placements']),'anchors; native MFF2 area',a['options'][0]['w']*a['options'][0]['h']/1e6)
