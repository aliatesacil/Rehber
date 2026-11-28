#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Consolidate four duplicated gate biases in a separate native review project.

No route, mechanical reserve or unrelated component is removed. Local 30.1k
pulldowns replace the previous 47k || (330R + 100k) off-state networks.
"""
from pathlib import Path
import copy, csv, hashlib, json, os, re, shutil
from kicad_sexpr import parse, emit, children, child
from audit_whole_placement import audit

R = Path(__file__).resolve().parents[2]
S = R/'hardware/v10/research/speaker-metadata-corrected'
P = R/'hardware/v10/research/charger-flexible-bootstrap/whole-board-cp'
O = R/'hardware/v10/research/bias-consolidation'
DROP = {'R109','R110','R207','R208'}
KEEP = {'R502','R504','R607','R609'}
URL = 'https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ1RHD3012C'
VALUE = '30.1k 0.5%'
NOTE = ('ERJ1RHD3012C, 30.1k +/-0.5%, 50ppm/K; local gate pulldown. '
        'Replaces 47k with upstream100k removed; 330R series retained. '
        'Comparative DC screen only; startup, power-off, drain transients and thermal corners unqualified.')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
write = lambda p,x: p.write_text(json.dumps(x,indent=2)+'\n')
O.mkdir(exist_ok=True); (O/'reports').mkdir(exist_ok=True)

rows = json.loads((S/'design.json').read_text())
assert len(rows)==241
rows = [copy.deepcopy(r) for r in rows if r['ref'] not in DROP]
for r in rows:
    if r['ref'] in KEEP:
        assert r['value']=='47k'
        r.update(value=VALUE,source=URL,note=NOTE)
assert len(rows)==237
write(O/'design.json',rows)
with (O/'bom.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['ref','value','footprint','source','note'])
    w.writeheader();w.writerows({k:r.get(k,'') for k in w.fieldnames} for r in rows)

removed=[];changed=[];removed_uuid={}
for path in sorted(S.glob('*.kicad_sch')):
    tree=parse(path.read_text());dirty=False;uuids=[]
    for s in list(children(tree,'symbol')):
        props={p[1]:p for p in children(s,'property')};ref=props['Reference'][2]
        if ref in DROP:
            # These generated resistor islands contain one symbol, two wires,
            # and two global labels. Refuse deletion of arbitrary nearby items.
            assert child(s,'lib_id')[1]=='Device:R' and child(s,'at')[3]=='0'
            x,y=map(float,child(s,'at')[1:3]);island=[s]
            for direction in [-1,1]:
                pin=(round(x,2),round(y+direction*3.81,2))
                label_at=(round(x,2),round(y+direction*7.62,2))
                ws=[w for w in children(tree,'wire') if
                    [tuple(round(float(v),2) for v in q[1:]) for q in children(child(w,'pts'),'xy')]==[pin,label_at]]
                ls=[l for l in children(tree,'global_label') if
                    tuple(round(float(v),2) for v in child(l,'at')[1:3])==label_at]
                assert len(ws)==len(ls)==1,(ref,ws,ls)
                island+=ws+ls
            for item in island:
                uuids.append(child(item,'uuid')[1]);tree.remove(item)
            removed.append(ref);dirty=True
        elif ref in KEEP:
            assert props['Value'][2]=='47k'
            props['Value'][2]=VALUE;props['Datasheet'][2]=URL
            changed.append(ref);dirty=True
    (O/path.name).write_text(emit(tree)+'\n' if dirty else path.read_text())
    if uuids:removed_uuid[path.name]=uuids
assert set(removed)==DROP and set(changed)==KEEP

# Keep every surviving native PCB token byte-for-byte except changed values and
# metadata. The shared S-expression emitter is for schematics, not PCB enums.
board=(S/'rehber-pico1.kicad_pcb').read_text();edits=[]
for m in re.finditer(r'^\t\(footprint ',board,re.M):
    end=board.index('\n\t)\n',m.start())+len('\n\t)')
    block=board[m.start():end]
    ref=re.search(r'\(property "Reference" "([^"]+)"',block).group(1)
    if ref in DROP:edits.append((m.start(),end,''))
    elif ref in KEEP:
        for key,value in [('Value',VALUE),('Datasheet',URL),('Description',NOTE)]:
            pattern=r'(\(property "'+key+r'" )"(?:\\.|[^"\\])*"'
            block,n=re.subn(pattern,lambda m:m.group(1)+json.dumps(value),block)
            assert n==1
        edits.append((m.start(),end,block))
assert len(edits)==8
for start,end,text in reversed(edits):board=board[:start]+text+board[end:]
(O/'rehber-pico1.kicad_pcb').write_text(board)
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')
for name in ['fp-lib-table','sym-lib-table']:
    text=(S/name).read_text()
    for uri in re.findall(r'\(uri "([^"]+)"\)',text):
        if '${KIPRJMOD}' in uri:
            target=Path(uri.replace('${KIPRJMOD}',str(S))).resolve();assert target.exists()
            text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(target,O))
    (O/name).write_text(text)

problem=json.loads((P/'problem.json').read_text())
old_entries=copy.deepcopy(problem['entries'])
problem['entries']=[e for e in problem['entries'] if e['ref'] not in DROP]
assert len(problem['entries'])==179
assert all(len(e['options'])==4 and all(len(o['members'])==1 and not o['shadows'] for o in e['options']) for e in old_entries if e['ref'] in DROP)
problem.update(scope='237-part circuit after explicit four-resistor bias consolidation; all remaining179entries required',
               design_variant='bias-consolidation',native_candidate_folder=str(O.relative_to(R)),
               removed_circuit_refs=sorted(DROP),changed_bias_refs=sorted(KEEP),
               parent_problem_sha256=sha(P/'problem.json'),electrical_qualified=False)
problem['source_sha256'].update({str(O.joinpath('design.json').relative_to(R)):sha(O/'design.json')})
write(O/'problem.json',problem)
hint=json.loads((P/'joint-hint.json').read_text())
poses=[q for q in hint['placements'] if q['ref'] not in DROP]
check=audit(problem,poses)
seed=dict(check,placements=poses,problem_sha256=sha(O/'problem.json'),unplaced=[],essential_only=False,
          solver='No placement search: remove only four electrically consolidated resistor entries',applied=False)
write(O/'seed.json',seed)

inputs=list(S.glob('*.kicad_sch'))+[S/n for n in ['design.json','bom.csv','rehber-pico1.kicad_pcb','rehber-pico1.kicad_pro','fp-lib-table','sym-lib-table']]
inputs += [P/'problem.json',P/'joint-hint.json',Path(__file__),R/'scripts/common/audit_whole_placement.py']
write(O/'manifest.json',dict(removed_refs=sorted(DROP),changed_refs=sorted(KEEP),removed_schematic_uuids=removed_uuid,
    source_sha256={str(p.relative_to(R)):sha(p) for p in inputs},components=237,expected_connected_pin_nets=771,
    total_removed_courtyard_area_mm2=4*1.404*.904,placement_entries=179,independent_RC=124,
    overlap_count=len(check['violations']),required_firmware_folder='release/firmware/pico1-wlp-ov3660-experimental',
    firmware_haptic_pullup_fix_required=True,full_fit_proven=False,physical_test=False,electrical_qualified=False))
print(f"237 parts,179 entries, {len(check['violations'])} remaining overlaps. Native staged geometry retained; no fit claim.")
