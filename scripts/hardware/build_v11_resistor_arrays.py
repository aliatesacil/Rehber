#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Two isolated resistor arrays; separate native candidate, no production claim."""
from pathlib import Path
import copy,csv,hashlib,json,os,re,shutil
import pcbnew as p
from kicad_sexpr import parse,emit,children,child
from kicad_sheet_writer import ident,write_sheet
from audit_whole_placement import audit
from placement_origins import allowed_origins

R=Path(__file__).resolve().parents[2]
S=R/'hardware/v10/research/bias-consolidation'
O=R/'hardware/v10/research/resistor-array-candidate'
L=O/'RehberArray.pretty'
for d in [O,L,O/'reports',O/'preview',O/'sources']:d.mkdir(parents=True,exist_ok=True)
GROUPS={'RN101':['R102','R103','R104','R105'], 'RN102':['R101','R108','R112','R604']}
DROP={x for g in GROUPS.values() for x in g}
URL='https://industrial.panasonic.com/ww/products/pt/resistor-network-array/models/EXB18V104JX'
LIB='RehberArray:EXB18V_4_Isolated'
FP='RehberArray:Panasonic_EXB18V_1p4x0p6_P0p4'
VALUE='4x100k 5% EXB18V104JX'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda path,obj:path.write_text(json.dumps(obj,indent=2)+'\n')
original=json.loads((S/'design.json').read_text());by={r['ref']:r for r in original}
assert len(original)==237 and all(by[x]['value']=='100k' for x in DROP)
rows=[copy.deepcopy(r) for r in original if r['ref'] not in DROP]
parts=[]
for i,(ref,refs) in enumerate(GROUPS.items()):
    pins={}
    for j,old in enumerate(refs,1):
        pins[str(j)]=by[old]['pins']['1'];pins[str(9-j)]=by[old]['pins']['2']
    row=dict(ref=ref,value=VALUE,lib=LIB,footprint=FP,pins=pins,xy=[139.7,60.96+i*76.2],
             group='isolated_default_bias',source=URL,
             note='Four electrically isolated100k elements; replaces '+','.join(refs)+
             '. 5%/200ppm tolerance screened separately; no production or startup qualification.')
    parts.append(row);rows.append(row)
assert len(rows)==231
write(O/'design.json',rows)
with (O/'bom.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['ref','value','footprint','source','note']);w.writeheader()
    w.writerows({k:r.get(k,'') for k in w.fieldnames} for r in rows)

removed={}
for path in sorted(S.glob('*.kicad_sch')):
    tree=parse(path.read_text());ids=[]
    for s in list(children(tree,'symbol')):
        props={a[1]:a[2] for a in children(s,'property')}
        if props['Reference'] not in DROP:continue
        assert child(s,'lib_id')[1]=='Device:R' and child(s,'at')[3]=='0'
        x,y=map(float,child(s,'at')[1:3]);items=[s]
        for direction in [-1,1]:
            pin=(round(x,2),round(y+direction*3.81,2));end=(round(x,2),round(y+direction*7.62,2))
            wires=[w for w in children(tree,'wire') if [tuple(round(float(v),2) for v in q[1:]) for q in children(child(w,'pts'),'xy')]==[pin,end]]
            labels=[q for q in children(tree,'global_label') if tuple(round(float(v),2) for v in child(q,'at')[1:3])==end]
            assert len(wires)==len(labels)==1,props['Reference']
            items+=wires+labels
        for item in items:ids.append(child(item,'uuid')[1]);tree.remove(item)
    (O/path.name).write_text(emit(tree)+'\n' if ids else path.read_text())
    if ids:removed[path.name]=ids
root=parse((O/'rehber-pico1.kicad_sch').read_text());rootid=child(root,'uuid')[1];sid=ident('isolated-bias-array-sheet')
new_sheet=f'''(sheet (at 312.42 157.48) (size 76.2 22.86) (stroke (width 0) (type default))
 (fill (color 0 0 0 0)) (uuid {sid})
 (property "Sheetname" "Isolated bias arrays" (at 312.42 156.21 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
 (property "Sheetfile" "isolated-bias-arrays.kicad_sch" (at 312.42 181.61 0) (effects (font (size 1.27 1.27)) (justify left top)))
 (instances (project "rehber-pico1" (path "/{rootid}" (page "24")))))'''
# Place the new sheet in a free bottom-right area of the overview; this is not PCB placement.
root_text=(S/'rehber-pico1.kicad_sch').read_text()
idx=root_text.rfind('(embedded_fonts')
assert idx>0
(O/'rehber-pico1.kicad_sch').write_text(root_text[:idx]+new_sheet+'\n'+root_text[idx:])
name=LIB.split(':')[1]
symbol=['symbol',LIB,['pin_names',['offset','0'],['hide','yes']],['in_bom','yes'],['on_board','yes']]
for key,val,y in [('Reference','RN',12.7),('Value',VALUE,10.16)]:
    symbol.append(['property',key,val,['at','0',str(y),'0'],['effects',['font',['size','1','1']]]])
unit=['symbol',name+'_1_1']
for j in range(1,5):
    y=7.62-(j-1)*5.08
    unit.append(['rectangle',['start','-3.81',str(y+1.016)],['end','3.81',str(y-1.016)],['stroke',['width','.254'],['type','default']],['fill',['type','none']]])
    for number,x,angle in [(j,-7.62,0),(9-j,7.62,180)]:
        unit.append(['pin','passive','line',['at',str(x),str(y),str(angle)],['length','3.81'],
                     ['name','~',['effects',['font',['size','1','1']]]],['number',str(number),['effects',['font',['size','1','1']]]]])
symbol.append(unit)
write_sheet(O/'isolated-bias-arrays.kicad_sch','rehber-pico1',rootid,sid,parts,{LIB:symbol},[
    'RN101: R102/R103/R104/R105. RN102: R101/R108/R112/R604. Four isolated resistors per package.',
    'Pairs 1-8,2-7,3-6,4-5. RN101 pin6 connects to MCU_3V3; it is NOT a common-ground network.',
    '100k nominal retained; tolerance changes to5%,200ppm/K. See electrical-screen.json for assumptions.',
    'Whole PCB remains unrouted. Power transitions, EMI, assembly, thermal and physical fit unqualified.'])
libsym=copy.deepcopy(symbol);libsym[1]=name
(O/'RehberArray.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+emit(libsym)+')\n')
for filename,newname,newpath in [('sym-lib-table','RehberArray','RehberArray.kicad_sym'),('fp-lib-table','RehberArray','RehberArray.pretty')]:
    text=(S/filename).read_text()
    for uri in re.findall(r'\(uri "([^\"]+)"\)',text):
        if '${KIPRJMOD}' in uri:
            target=Path(uri.replace('${KIPRJMOD}',str(S))).resolve();assert target.exists()
            text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(target,O))
    text=text.rstrip();assert text[-1]==')'
    text=text[:-1]+f'(lib (name "{newname}") (type "KiCad") (uri "${{KIPRJMOD}}/{newpath}") (options "") (descr "Isolated resistor array candidate")))\n'
    (O/filename).write_text(text)
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')

# Standard flat terminals. Land a=.25,b=c=.20,f=.90,P=.40mm from Panasonic drawing.
# Body maximum1.50x.70; .25mm courtyard beyond max body/land extents =>2.00x1.40.
board=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'))
mm=lambda x:p.FromMM(x)
point=lambda x,y:p.VECTOR2I(mm(x),mm(y))
f=p.FOOTPRINT(board);f.SetReference('RN101');f.SetValue(VALUE);f.SetFPID(p.LIB_ID('RehberArray',FP.split(':')[1]));f.SetAttributes(p.FP_SMD)
f.Reference().SetVisible(False);f.Value().SetVisible(False)
for j in range(1,5):
    x=-.6+(j-1)*.4
    for number,y in [(j,.2875),(9-j,-.2875)]:
        q=p.PAD(f);q.SetNumber(str(number));q.SetAttribute(p.PAD_ATTRIB_SMD);q.SetShape(p.PAD_SHAPE_RECT)
        q.SetSize(point(.2,.325));q.SetPosition(point(x,y));layers=p.LSET()
        for layer in [p.F_Cu,p.F_Mask,p.F_Paste]:layers.AddLayer(layer)
        q.SetLayerSet(layers);q.SetLocalSolderMaskMargin(mm(.025));q.SetLocalSolderPasteMargin(0);f.Add(q)
for layer,w,h in [(p.F_Fab,1.4,.6),(p.F_CrtYd,1.95,1.35)]:
    g=p.PCB_SHAPE();g.SetShape(p.SHAPE_T_RECT);g.SetStart(point(-w/2,-h/2));g.SetEnd(point(w/2,h/2));g.SetWidth(mm(.05));g.SetLayer(layer);f.Add(g)
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);plugin.FootprintSave(str(L),f)
# Native board is a staged review, not the solver's invalid placement. Preserve every other byte.
text=(S/'rehber-pico1.kicad_pcb').read_text();edits=[]
original_nets={name:int(code) for code,name in re.findall(r'^\t\(net (\d+) "([^\"]*)"\)',text,re.M)}
for m in re.finditer(r'^\t\(footprint ',text,re.M):
    end=text.index('\n\t)\n',m.start())+len('\n\t)');block=text[m.start():end]
    ref=re.search(r'\(property "Reference" "([^\"]+)"',block).group(1)
    if ref in DROP:edits.append((m.start(),end))
assert len(edits)==8
for start,end in reversed(edits):text=text[:start]+text[end:]
for i,row in enumerate(parts):
    small=p.BOARD()
    for n in board.GetNetsByNetcode().values():
        if n.GetNetCode():small.Add(p.NETINFO_ITEM(small,n.GetNetname(),n.GetNetCode()))
    new=p.FootprintLoad(str(L),FP.split(':')[1]);new.SetReference(row['ref']);new.SetValue(VALUE)
    new.SetPosition(point(151+i*3,98));new.SetPath(p.KIID_PATH('/'+rootid+'/'+sid+'/'+ident(row['ref'])))
    for q in new.Pads():q.SetNet(small.FindNet(row['pins'][q.GetNumber()]))
    small.Add(new);temp=O/'reports'/('native-'+row['ref']+'.kicad_pcb');p.SaveBoard(str(temp),small)
    block=temp.read_text();start=block.index('\n\t(footprint ')+1;end=block.index('\n\t)\n',start)+len('\n\t)')
    block=block[start:end]
    block=re.sub(r'\(net \d+ "([^\"]*)"\)',lambda m:f'(net {original_nets[m.group(1)]} "{m.group(1)}")',block)
    idx=text.rfind('\n)');text=text[:idx]+'\n'+block+text[idx:];temp.unlink()
    for suffix in ['.kicad_pro','.kicad_prl']:
        temp.with_suffix(suffix).unlink(missing_ok=True)
(O/'rehber-pico1.kicad_pcb').write_text(text)

problem=json.loads((S/'problem.json').read_text());oldentries={e['ref']:e for e in problem['entries']}
problem['entries']=[e for e in problem['entries'] if e['ref'] not in DROP]
for ref in GROUPS:
    e=copy.deepcopy(oldentries['R102']);e['ref']=ref
    for option in e['options']:
        w,h=(2004,1404) if option['rotation']==0 else (1404,2004)
        option.update(w=w,h=h);option['members'][0].update(ref=ref,rect=[0,0,w,h])
    problem['entries'].append(e)
problem.update(scope='231 physical packages, nominal237-element circuit; all173placement entries required',
    design_variant='resistor-array-candidate',native_candidate_folder=str(O.relative_to(R)),
    parent_problem_sha256=sha(S/'problem.json'),array_replacements=GROUPS,electrical_qualified=False)
problem['source_sha256'][str((O/'design.json').relative_to(R))]=sha(O/'design.json')
write(O/'problem.json',problem)
oldseed=json.loads((S/'seed.json').read_text());poses=[q for q in oldseed['placements'] if q['ref'] not in DROP]
bypos={q['ref']:q for q in oldseed['placements']}
for ref,anchor in [('RN101','R102'),('RN102','R101')]:
    pos=copy.deepcopy(bypos[anchor]);pos['ref']=ref
    entry=next(e for e in problem['entries'] if e['ref']==ref)
    choices=[]
    for oi,option in enumerate(entry['options']):
        for a,b,c,d in allowed_origins(problem,entry,option):
            x=min(max(pos['x'],a),c);y=min(max(pos['y'],b),d)
            choices.append((abs(x-pos['x'])+abs(y-pos['y'])+(oi!=pos['option'])*1000,oi,x,y))
    assert choices
    _,oi,x,y=min(choices);poses.append(dict(ref=ref,option=oi,x=x,y=y))
check=audit(problem,poses)
write(O/'seed.json',dict(check,placements=poses,problem_sha256=sha(O/'problem.json'),unplaced=[],essential_only=False,
     applied=False,solver='Old seed with8individuals removed and2arrays anchored; invalid positions are not applied to native PCB'))
sources=list(S.glob('*.kicad_sch'))+[S/n for n in ['design.json','bom.csv','rehber-pico1.kicad_pcb','rehber-pico1.kicad_pro','fp-lib-table','sym-lib-table','problem.json','seed.json']]+[Path(__file__),R/'scripts/common/kicad_sheet_writer.py',R/'scripts/common/kicad_sexpr.py',R/'scripts/common/audit_whole_placement.py']
write(O/'manifest.json',dict(groups=GROUPS,removed_refs=sorted(DROP),removed_schematic_uuids=removed,added_sheet_uuid=sid,
    components=231,connected_pin_nets=771,elements=237,placement_entries=173,
    pin_pairs=[[1,8],[2,7],[3,6],[4,5]],old_courtyard_area_mm2=8*1.404*.904,
    new_courtyard_area_mm2=2*2.004*1.404,area_reduction_mm2=8*1.404*.904-2*2.004*1.404,
    land_mm=dict(a=.25,b=.20,c=.20,f=.90,P=.40,pad_width=.20,pad_height=.325,row_offset=.2875),
    native_courtyard_bbox_mm=[2,1.4],packing_reserve_mm=[2.004,1.404],body_nominal_mm=[1.4,.6,.35],body_max_mm=[1.5,.7,.45],
    full_fit_proven=False,electrical_qualified=False,physical_test=False,firmware_changed=False,
    source_sha256={str(x.relative_to(R)):sha(x) for x in sources}))
print('231 packages /771 pin-nets;4.526496mm2 packing-reserve reduction; no routing or fit claim.')
