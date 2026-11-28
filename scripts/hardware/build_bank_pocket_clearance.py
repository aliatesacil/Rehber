import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native KiCad derivative: conditional 3x22uF rear bank, not electrical approval."""
from pathlib import Path
import os, json, shutil, copy, uuid, re, subprocess, tempfile
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:
    os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-parallel-'+k.lower())
import pcbnew as p
from kicad_sexpr import parse, emit, child, children
from parallel_bulk_router import Router
from shapely.geometry import Polygon, box, Point

R=Path(__file__).resolve().parents[2]
S=R/'hardware/v10/research/vdd-filter-route'
O=R/'hardware/v10/research/bank-pocket-clearance'
O.mkdir(exist_ok=True)
assert not (O/'review-manifest.json').exists()
old='rehber-v33-vdd-filter'; name='rehber-v35-bank-clearance'
NS=uuid.UUID('d8c231a8-b12d-42ef-93a8-4698bfd95412')
uid=lambda s: str(uuid.uuid5(NS,s))
MPN='GRM158R61A226ME15D'
URL='https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM158R61A226ME15-01A.pdf'
for f in sorted(S.iterdir()):
    if f.is_dir() and (f.name.endswith('.pretty') or f.name=='project-libraries'):
        shutil.copytree(f,O/f.name,dirs_exist_ok=True)
    elif f.suffix in ['.kicad_sch','.kicad_sym'] or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:
        (O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))

def blocks(raw):
    depth=0; quote=False; escape=False; start=0
    for i,ch in enumerate(raw):
        if quote:
            if escape: escape=False
            elif ch=='\\': escape=True
            elif ch=='"': quote=False
        elif ch=='"': quote=True
        elif ch=='(':
            depth+=1
            if depth==2: start=i
        elif ch==')':
            if depth==2: yield start,i+1,raw[start:i+1]
            depth-=1

# Rip up only the exact v33 filter producer objects. Keep earlier U3 PDN copper.
raw=(S/(old+'.kicad_pcb')).read_text()
parent_filter=json.loads((S/'build-check.json').read_text())
# Retain the earlier shield/return zones: other ground paths may already use them.
retained_filter_zones={z['uuid'] for z in parent_filter['new_zones']}
removed=set(parent_filter['new_object_UUIDs'])-retained_filter_zones
edits=[]
for a,z,block in blocks(raw):
    q=parse(block); uu=children(q,'uuid')
    if uu and uu[0][1] in removed: edits.append((a,z))
assert len(edits)==len(removed)
for a,z in reversed(edits): raw=raw[:a]+raw[z:]
(O/'source-with-filter-ripped-up.kicad_pcb').write_text(raw)
b=p.LoadBoard(str(O/'source-with-filter-ripped-up.kicad_pcb'))
(O/'source-with-filter-ripped-up.kicad_pcb').unlink()
fps={f.GetReference():f for f in b.GetFootprints()}
assert not {'C934','C935'}&fps.keys()
source_cap=fps['C903']
source_fp_uuid=source_cap.m_Uuid.AsString()
source_pad_uuid={q.GetNumber():q.m_Uuid.AsString() for q in source_cap.Pads()}
source_nets={q.GetNumber():q.GetNetCode() for q in source_cap.Pads()}
source_pin_properties={q.GetNumber():(q.GetPinFunction(),q.GetPinType()) for q in source_cap.Pads()}
old_path=source_cap.GetPath().AsString()

# Update existing schematic capacitor; add two separately visible parallel caps.
sch=O/'nrf_module.kicad_sch'; doc=parse(sch.read_text())
c=next(c for c in children(doc,'symbol') if any(q[1:3]==['Reference','C903'] for q in children(c,'property')))
props={q[1]:q for q in children(c,'property')}
props['Value'][2]='22uF 10V'; props['Footprint'][2]='Capacitor_SMD:C_0402_1005Metric';props['Datasheet'][2]=URL
for key,value in [('MPN',MPN),('Manufacturer','Murata')]:
    q=copy.deepcopy(props['Datasheet']); q[1:3]=[key,value];c.append(q)
schema_ids={'C903':child(c,'uuid')[1]}
def shift_coords(node,dx,dy):
    if not isinstance(node,list): return
    if node and node[0]=='at': node[1]=str(float(node[1])+dx);node[2]=str(float(node[2])+dy)
    for q in node: shift_coords(q,dx,dy)
for ref,x in [('C934',317.5),('C935',340.36)]:
    nc=copy.deepcopy(c); schema_ids[ref]=uid(ref+'_schematic');child(nc,'uuid')[1]=schema_ids[ref]
    shift_coords(nc,x-317.5,100.33-40.64)
    next(q for q in children(nc,'property') if q[1]=='Reference')[2]=ref
    inst=child(child(child(nc,'instances'),'project'),'path');child(inst,'reference')[1]=ref
    doc.append(nc)
    # Short labelled stubs expose both pins without crossing other circuits.
    for net,y,direction in [('NRF_VDD',96.52,90),('GND',104.14,270)]:
        doc.append(['global_label',net,['shape','input'],['at',str(x),str(y),str(direction)],
                    ['effects',['font',['size','1','1']],['justify','left']],['uuid',uid(ref+'_'+net+'_label')]])
sch.write_text(emit(doc)+'\n')

replaced=[]
for ref,y in [('C903',11.3),('C934',13.3),('C935',15.3)]:
    fp=p.FootprintLoad(str(O/'project-libraries/Capacitor_SMD.pretty'),'C_0402_1005Metric')
    fp.m_Uuid.Clone(p.KIID(source_fp_uuid if ref=='C903' else uid(ref+'_footprint')))
    fp.SetReference(ref);fp.SetValue('22uF 10V');fp.SetFPID(p.LIB_ID('Capacitor_SMD','C_0402_1005Metric'))
    path=old_path if ref=='C903' else old_path.rsplit('/',1)[0]+'/'+schema_ids[ref]
    fp.SetPath(p.KIID_PATH(path))
    for key,value in [('Datasheet',URL),('MPN',MPN),('Manufacturer','Murata')]:
        field=fp.GetFieldByName(key)
        if field is None: field=p.PCB_FIELD(fp,fp.GetNextFieldId(),key);fp.AddField(field)
        field.SetText(value);field.SetVisible(False)
    for i,g in enumerate(fp.GraphicalItems()):g.m_Uuid.Clone(p.KIID(uid(ref+'_graphic_'+str(i))))
    for field in fp.GetFields():field.m_Uuid.Clone(p.KIID(uid(ref+'_field_'+field.GetName())));field.SetVisible(False)
    for pad in fp.Pads():
        num=pad.GetNumber();pad.m_Uuid.Clone(p.KIID(source_pad_uuid[num] if ref=='C903' else uid(ref+'_pad_'+num)))
        pad.SetPinFunction(source_pin_properties[num][0]);pad.SetPinType(source_pin_properties[num][1])
    if ref=='C903':b.RemoveNative(source_cap)
    b.Add(fp)
    fp.SetPosition(p.VECTOR2I(p.FromMM(125.545),p.FromMM(100+y)))
    fp.Flip(fp.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT);fp.SetOrientationDegrees(90)
    for pad in fp.Pads():pad.SetNetCode(source_nets[pad.GetNumber()])
    replaced.append(fp.m_Uuid.AsString())

f=fps['FB901'];f.Flip(f.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
f.SetPosition(p.VECTOR2I(p.FromMM(125.18),p.FromMM(107.4)));f.SetOrientationDegrees(90)
replaced.append(f.m_Uuid.AsString())
delta=p.VECTOR2I(p.FromMM(.4),0);fps['U901'].Move(delta);replaced.append(fps['U901'].m_Uuid.AsString())
rf=json.loads((R/'hardware/v10/research/rear-rf-main/build-check.json').read_text())
move=set(rf['moved_thermal_through_via_UUIDs']+rf['moved_GND_zone_UUIDs'])
for q in list(b.GetTracks())+list(b.Zones()):
    if q.m_Uuid.AsString() in move:q.Move(delta)

# Rebuild all removed filter connections against the new pad coordinates.
cut=R/'mechanical/v26-lowered-main/lowered_main.scad'
ct=cut.read_text().split('module main26(){',1)[1].split('module uncut26(){',1)[0]
polys=[Polygon(json.loads(s)) for s in re.findall(r'polygon\((\[\[.*?\]\])\);',ct)]
outline=polys[0]
for h in polys[1:]:outline=outline.difference(h)
front=Router(b,outline)
mask=front.via_mask('NRF_MAIN_3V8',micro=False)
import numpy as np, math
candidates=[]
for iy,ix in zip(*np.where(mask)):
    xy=front.coord(ix,iy)
    if box(23.9,7.8,24.6,8.9).covers(Point(xy)):
        candidates.append((math.dist(xy,(24.2,8.3)),xy))
assert candidates, 'No filter input through transition'
viaxy=min(candidates)[1]
front.via('NRF_MAIN_3V8',viaxy,'parallel_filter_input_through',micro=False)
front.route('NRF_MAIN_3V8',front.pos(front.pad('C17','1').GetPosition()),viaxy,.25,'C17_TO_FILTER_INPUT')
front.connect(('C902','1'),('C17','1'),.2,'RESTORE_C902_INPUT_BYPASS')
back=Router(b,outline,layers=[p.B_Cu,p.In2_Cu],ground_area=box(23.85,5.9,26.15,17.7))
back.route('NRF_MAIN_3V8',viaxy,back.pos(back.pad('FB901','1').GetPosition()),.25,'INPUT_TO_REAR_FERRITE')
for ref in ['C903','C934','C935','C904']:back.ground(ref,'2')
for a,z,label,width in [
    (('FB901','2'),('C903','1'),'BEAD_TO_BULK1',.25),
    (('C903','1'),('C934','1'),'BULK1_TO_BULK2',.25),
    (('C934','1'),('C935','1'),'BULK2_TO_BULK3',.25),
    (('C903','1'),('C904','1'),'BULK_TO_LOCAL_CAP',.25),
    (('C904','1'),('U901','14'),'LOCAL_CAP_TO_VDD14',.2),
]:
    back.connect(a,z,width,label)
added=front.newids+back.newids
zone=p.ZONE(b);zone.m_Uuid.Clone(p.KIID(uid('parallel_GND_In2')))
zone.SetLayer(p.In2_Cu);zone.SetNetCode(back.codes['GND']);zone.SetLocalClearance(p.FromMM(.2))
zone.SetMinThickness(p.FromMM(.2));zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
zone.Outline().NewOutline()
zone_points=[(23.6,5.7),(32,5.7),(32,18.5),(23.6,18.5)]
for xy in zone_points:
    pt=back.xy(xy);zone.Outline().Append(pt.x,pt.y)
b.Add(zone);added.append(zone.m_Uuid.AsString())
p.ZONE_FILLER(b).Fill(b.Zones())

# Native objects are patched back into the original text to preserve untouched IDs.
oldzones={child(q,'uuid')[1] for q in children(parse(raw),'zone')}
replaceids=set(replaced)|move|oldzones|set(added);replacement={}
netids={q[2]:q[1] for q in children(parse(raw),'net')}
with tempfile.TemporaryDirectory(prefix='rehber-parallel-native-') as tmp:
    path=Path(tmp)/'native.kicad_pcb';p.SaveBoard(str(path),b);saved=path.read_text()
    netnames={q[1]:q[2] for q in children(parse(saved),'net')}
    for _,_,block in blocks(saved):
        q=parse(block);uu=children(q,'uuid')
        if uu and uu[0][1] in replaceids:
            replacement[uu[0][1]]=re.sub(r'\(net (\d+)(?=[\s)])',lambda m:'(net '+netids[netnames[m[1]]],block)
assert replacement.keys()==replaceids
edits=[];existing=set()
for a,z,block in blocks(raw):
    q=parse(block);uu=children(q,'uuid')
    if uu and uu[0][1] in replacement:
        existing.add(uu[0][1]);edits.append((a,z,replacement[uu[0][1]]))
for a,z,block in reversed(edits):raw=raw[:a]+block+raw[z:]
raw=raw.rstrip()[:-1]+'\n'+'\n'.join(replacement[u] for u in sorted(replaceids-existing))+'\n)\n'
target=O/(name+'.kicad_pcb');target.write_text(raw)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)])]:
    proc=subprocess.run([cli,*args],capture_output=True,text=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr)
    assert proc.returncode==0,(label,proc.stdout,proc.stderr)
report={'status':'NATIVE_PARALLEL_BULK_AND_FILTER_ROUTE_CANDIDATE_NOT_SUPPLY_APPROVAL',
        'project':str((O/(name+'.kicad_pro')).relative_to(R)), 'candidate_MPN':MPN,'catalog_reference':URL,
        'changed_footprints_UUIDs':replaced,'moved_RF_object_UUIDs':sorted(move),
        'removed_v33_filter_object_UUIDs':sorted(removed),
        'retained_parent_filter_GND_zone_UUIDs':sorted(retained_filter_zones),
        'bulk_bank_references':['C903','C934','C935'],'bulk_bank_nominal_uF':66,
        'bulk_bank_tolerance_only_interval_uF':[52.8,79.2],
        'bank_center_X_mm':25.545, 'bank_shift_vs_v34_X_mm':.1,
        'C902_input_bypass_connection_restored_explicitly':True,
        'DC_bias_and_full_supply_impedance_NOT_qualified':True,
        'new_filter_route_objects_UUIDs':added,'routes':front.routes+back.routes,
        'new_vias':front.vias+back.vias,'filter_input_through_body_XY_mm':list(viaxy),
        'new_GND_In2_zone':{'uuid':zone.m_Uuid.AsString(),'body_polygon_mm':zone_points},
        'U901_X_shift_mm':.4,'FB901_body_center_mm':[25.18,7.4],
        'new_filter_signal_and_GND_paths_routed_but_native_connectivity_check_required':True,
        'ferrite_height_and_case_changes_NOT_qualified':True,
        'physical_test':False,'goal_complete':False}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'])
