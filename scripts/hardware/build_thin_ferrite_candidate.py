import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Assign the recovered ferrite ordering code; preserve all PCB copper and poses."""
from pathlib import Path
import os,json,copy,shutil,uuid,tempfile,subprocess,re,csv,io,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/ferrite-floor-'+k.lower())
import pcbnew as p
from kicad_sexpr import parse,emit,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/ferrite-floor-candidate'
O=R/'hardware/v10/research/thin-ferrite-candidate';O.mkdir(exist_ok=True)
assert not (O/'review-manifest.json').exists()
old='rehber-v36-ferrite-floor';name='rehber-v37-thin-ferrite'
MPN='BLM18SG260TN1D';URL='https://www.murata.com/products/productdata/8796738650142/ENFA0003.pdf'
for f in sorted(S.iterdir()):
    if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,O/f.name,dirs_exist_ok=True)
    elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:
        (O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
sch=O/'nrf_module.kicad_sch';doc=parse(sch.read_text())
symbol=next(s for s in children(doc,'symbol')if any(q[1:3]==['Reference','FB901']for q in children(s,'property')))
props={q[1]:q for q in children(symbol,'property')}
props['Value'][2]='26R@100MHz 6A 7mR'
for key,value in [('Datasheet',URL),('MPN',MPN),('Manufacturer','Murata')]:
    if key in props:props[key][2]=value
    else:q=copy.deepcopy(props['Datasheet']);q[1:3]=[key,value];symbol.append(q)
sch.write_text(emit(doc)+'\n')
board=S/(old+'.kicad_pcb');b=p.LoadBoard(str(board))
ns=uuid.UUID('3b11ed5b-b219-45bd-9fc6-7aec86b8bb6b')
components={c.get('ref'):c for c in E.parse(S/'netlist.xml').getroot().findall('./components/comp')}
reconciled={};fpids={}
for ref in ['FB901','C903','C934','C935','C904']:
    fp=next(f for f in b.GetFootprints()if f.GetReference()==ref)
    if ref=='FB901':fp.SetValue('26R@100MHz 6A 7mR')
    expected={q.get('name'):q.text or''for q in components[ref].findall('./fields/field')}
    fields={'Datasheet':components[ref].findtext('datasheet'),'MPN':expected.get('MPN'),'Manufacturer':expected.get('Manufacturer')}
    if ref=='FB901':fields={'Datasheet':URL,'MPN':MPN,'Manufacturer':'Murata'}
    assert all(fields.values()),ref
    for key,value in fields.items():
        field=fp.GetFieldByName(key)
        if field is None:
            field=p.PCB_FIELD(fp,fp.GetNextFieldId(),key)
            field.m_Uuid.Clone(p.KIID(str(uuid.uuid5(ns,ref+'_'+key))))
            field.SetText(value);field.SetVisible(False);fp.AddField(field)
            # AddField copies the input: always set/read the actual parented field.
            field=fp.GetFieldByName(key)
        field.SetText(value);field.SetVisible(False)
    reconciled[ref]=fields;fpids[ref]=fp.m_Uuid.AsString()
fpuid=fpids['FB901']
def blocks(raw):
    depth=0;quote=False;escape=False;start=0
    for i,ch in enumerate(raw):
        if quote:
            if escape:escape=False
            elif ch=='\\':escape=True
            elif ch=='"':quote=False
        elif ch=='"':quote=True
        elif ch=='(':
            depth+=1
            if depth==2:start=i
        elif ch==')':
            if depth==2:yield start,i+1,raw[start:i+1]
            depth-=1
raw=board.read_text();netids={q[2]:q[1]for q in children(parse(raw),'net')}
with tempfile.TemporaryDirectory(prefix='rehber-ferrite-native-')as tmp:
    path=Path(tmp)/'native.kicad_pcb';p.SaveBoard(str(path),b);saved=path.read_text()
    netnames={q[1]:q[2]for q in children(parse(saved),'net')};replacement={}
    for _,_,block in blocks(saved):
        q=parse(block);uu=children(q,'uuid')
        if uu and uu[0][1]in fpids.values():replacement[uu[0][1]]=re.sub(r'\(net (\d+)(?=[\s)])',lambda m:'(net '+netids[netnames[m[1]]],block)
assert len(replacement)==5
changes=[]
for a,z,block in blocks(raw):
    q=parse(block);uu=children(q,'uuid')
    if uu and uu[0][1]in replacement:changes.append((a,z,uu[0][1]))
assert len(changes)==5
for a,z,u in reversed(changes):raw=raw[:a]+replacement[u]+raw[z:]
target=O/(name+'.kicad_pcb');target.write_text(raw)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)])]:
    proc=subprocess.run([cli,*args],capture_output=True,text=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr)
    assert proc.returncode==0,(label,proc.stdout,proc.stderr)
report={'status':'THIN_26R_FERRITE_ALTERNATIVE_NO_COPPER_OR_POSE_CHANGE_NOT_FILTER_EQUIVALENCE',
        'project':str((O/(name+'.kicad_pro')).relative_to(R)),
        'FB901_MPN':MPN,'reference_specification':URL,'reference_specification_number':'JENF243A_0003AM-01',
        'FB901_footprint_UUID':fpuid,'footprint_preserved_value_changed_to_26R_6A_7mR':True,
        'reconciled_footprint_UUIDs':fpids,'PCB_metadata_reconciled_to_schematic':reconciled,
        'alternative_to':'BLM18SD220SN1D', 'frequency_and_bias_behavior_NOT_equivalent_or_qualified':True,
        'ordering_D_suffix_paper_tape_not_supplier_order_approval':True,
        'electrical_qualification_footprint_mount_and_case_strength_NOT_proven':True,
        'physical_test':False,'goal_complete':False}
selection=io.StringIO();writer=csv.writer(selection)
writer.writerow(['Reference','Value','Manufacturer','Candidate MPN','Footprint','Reference datasheet','Status'])
for ref,fields in reconciled.items():
    writer.writerow([ref,('26R@100MHz 6A 7mR'if ref=='FB901'else components[ref].findtext('value')),fields['Manufacturer'],fields['MPN'],components[ref].findtext('footprint'),fields['Datasheet'],'Reference candidate; assembly and PI not approved'])
(O/'selected-parts.csv').write_text(selection.getvalue())
report['selected_part_identity_CSV']='selected-parts.csv'
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'])
