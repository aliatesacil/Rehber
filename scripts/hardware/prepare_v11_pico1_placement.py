#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Build a separate 242-part SiP placement problem from native candidate geometry."""
from pathlib import Path
import copy, hashlib, json
import pcbnew as p

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'hardware/v10/research/pico1-candidate'
BASE=ROOT/'hardware/v10/research/mcu-bypass-vdda2/whole-board-cp/problem.json'
OUT=SRC/'whole-board-cp';OUT.mkdir(exist_ok=True)
d=json.loads(BASE.read_text());original=copy.deepcopy(d)
manifest=json.loads((SRC/'manifest.json').read_text())
removed=set(manifest['removed_refs'])
boardpath=SRC/'rehber-pico1.kicad_pcb';b=p.LoadBoard(str(boardpath))
fps={f.GetReference():f for f in b.GetFootprints()}
assert len(fps)==242 and not removed&set(fps)
d['entries']=[a for a in d['entries'] if a['ref'] not in removed]
entries={a['ref']:a for a in d['entries']}

def court(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==layer]
 return [min(v.GetLeft() for v in bs)//1000,min(v.GetTop() for v in bs)//1000,
         -(-max(v.GetRight() for v in bs)//1000),-(-max(v.GetBottom() for v in bs)//1000)]

def transform(f,side,angle):
 if ('B' if f.GetLayer()==p.B_Cu else 'F')!=side:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T))

# New SiP and bulk pass only their conditional height screen, so both faces
# are admissible. Every quarter-turn is explicit; legacy unrelated options stay.
changed={'U201','C201','C202','L203'}
for ref in changed:
 a=entries[ref];a['mandatory']=True;a['options']=[]
 for side in ['F','B']:
  for rotation,angle in enumerate([0,90,180,-90]):
   f=fps[ref].Duplicate();b.Add(f);transform(f,side,angle);c=court(f)
   w,h=c[2]-c[0]+4,c[3]-c[1]+4
   a['options'].append(dict(side=side,rotation=rotation,w=w,h=h,
     members=[dict(ref=ref,rect=[0,0,w,h],side=side,kind='SiP review native courtyard',rotate_relative=False,absolute_angle=angle)],shadows=[]))
   b.DeleteNative(f)
# SiP contains the external bare-die crystal and associated bypass networks.
# Retain the two independent GNSS pairs verbatim. Numeric SiP limits below are
# conservative PROJECT targets, not manufacturer distance specifications.
d['functional_pairs']=[r for r in d['functional_pairs'] if r['from'].startswith('U301:')]
assert len(d['functional_pairs'])==2
for a,z,limit in [('U201:2','C202:1',1500),('U201:3','C202:1',1500),('C202:1','C201:1',3000)]:
 d['functional_pairs'].append({'from':a,'to':z,'net':'MCU_3V3','max_L1_um':limit,'same_face':True,'numeric_limit_is_project_assumption':True})
d['functional_gaps']=[]
d['functional_points']={}
for name in sorted({r[k] for r in d['functional_pairs'] for k in ['from','to']}):
 ref,pin=name.split(':');f=fps[ref];pad=next(v for v in f.Pads() if v.GetNumber()==pin)
 point=dict(ref=ref,pin=pin,net=pad.GetNetname())
 if ref not in entries:
  assert any(v['ref']==ref for v in d['fixed'])
  point.update(fixed_um=[round(pad.GetPosition().x/1000)-100000,round(pad.GetPosition().y/1000)-100000],side=int(f.GetLayer()==p.B_Cu))
 else:
  entries[ref]['mandatory']=True;point.update(entry=ref,options=[])
  for option in entries[ref]['options']:
   assert len(option['members'])==1
   member=option['members'][0];f=fps[ref].Duplicate();b.Add(f)
   transform(f,member['side'],member['absolute_angle']);c=court(f)
   assert c[2]-c[0]+2<=option['w'] and c[3]-c[1]+2<=option['h'],ref
   pad=next(v for v in f.Pads() if v.GetNumber()==pin)
   point['options'].append(dict(offset_um=[round(pad.GetPosition().x/1000)-c[0]+2,round(pad.GetPosition().y/1000)-c[1]+2],side=int(member['side']=='B')))
   b.DeleteNative(f)
 d['functional_points'][name]=point
for r in d['functional_pairs']:assert d['functional_points'][r['from']]['net']==d['functional_points'][r['to']]['net']==r['net']
# Completeness means every actual footprint has an entry or fixed reservation;
# three legacy interface reservations are still envelopes, not native fits.
refs={m['ref'] for a in d['entries'] for m in a['options'][0]['members']}|{a['ref'] for a in d['fixed']}
assert set(fps)<=refs and refs-set(fps)=={'CAM_BODY','CAM_NECK','CAM_TAIL'}
assert all(a==next(z for z in original['entries'] if z['ref']==a['ref']) for a in d['entries'] if a['ref'] not in changed)
assert d['fixed']==original['fixed'] and d['exclusions']==original['exclusions']
d.update(scope='242-part SiP candidate; all omitted R/C remain required for complete circuit; three interface envelopes still unqualified',
 functional_scope='Two preserved GNSS pairs plus three project-assumed SiP supply-entry proximity rules; not routing/ground/PDN qualification',
 design_variant='PICO1-N8R2 circuit substitution; 12 external parts removed; U201/C201/C202/L203 native options regenerated',
 functional_sources=['https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf'],
 base_problem_sha256=hashlib.sha256(BASE.read_bytes()).hexdigest(),
 source_sha256={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [BASE,boardpath,SRC/'design.json',SRC/'manifest.json',SRC/'source.json',Path(__file__)]},
 complete_height_audit=False,full_fit_proven=False)
problem=OUT/'problem.json';problem.write_text(json.dumps(d,indent=2)+'\n');digest=hashlib.sha256(problem.read_bytes()).hexdigest()
hint=json.loads((ROOT/'hardware/v10/research/front-middle-placement/whole-board-cp/verified-feasible-hint.json').read_text())
hint['placements']=[v for v in hint['placements'] if v['ref'] not in removed|changed]
hint['unplaced']=sorted(set(entries)-{v['ref'] for v in hint['placements']})
hint.update(problem_sha256=digest,all_mandatory_present=False,independently_checked_expanded_boxes=False,scope='Legacy partial positions only; four rebuilt entries omitted; not a feasible hint')
(OUT/'initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
anchor={'problem_sha256':digest,'placements':[v for v in hint['placements'] if entries[v['ref']]['mandatory']],'scope':'Diagnostic restricted search: legacy mandatory groups fixed, all new SiP group entries free'}
(OUT/'essential-anchor.json').write_text(json.dumps(anchor,indent=2)+'\n')
print(len(entries),'entries;',sum(a['mandatory'] for a in entries.values()),'mandatory;',len(anchor['placements']),'diagnostic anchors;',len(fps),'native footprints accounted for')
