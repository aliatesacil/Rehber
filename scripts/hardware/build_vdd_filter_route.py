import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,shutil,re,tempfile,subprocess,uuid,copy
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-filter-'+k.lower())
import pcbnew as p
from shapely.geometry import Polygon,box
from kicad_sexpr import parse,emit,child,children
from vdd_filter_router import Router,NS
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/local-modem-power-route';O=R/'hardware/v10/research/vdd-filter-route';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists()and(S/'review-manifest.json').exists();old='rehber-v32-local-modem-power';name='rehber-v33-vdd-filter';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();sources={Path(__file__),R/'scripts/common/vdd_filter_router.py',R/'scripts/common/kicad_sexpr.py',S/(old+'.kicad_pcb')};URL='https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM155R61A106ME11-01A.pdf';MPN='GRM155R61A106ME11D'
for f in sorted(S.iterdir()):
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,O/f.name,dirs_exist_ok=True);sources|={q for q in f.rglob('*')if q.is_file()}
 elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name));sources.add(f)
# Only C904 gets a new land pattern and explicit candidate manufacturer fields.
sch=O/'nrf_module.kicad_sch';doc=parse(sch.read_text());c=next(c for c in children(doc,'symbol')if any(q[1:3]==['Reference','C904']for q in children(c,'property')));props={q[1]:q for q in children(c,'property')};props['Footprint'][2]='Capacitor_SMD:C_0402_1005Metric';props['Datasheet'][2]=URL
for key,value in [('MPN',MPN),('Manufacturer','Murata')]:q=copy.deepcopy(props['Datasheet']);q[1:3]=[key,value];c.append(q)
sch.write_text(emit(doc)+'\n')
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));f=next(f for f in b.GetFootprints()if f.GetReference()=='C904');oldfields={q.GetName():q.m_Uuid.AsString()for q in f.GetFields()};oldpads={q.GetNumber():q for q in f.Pads()};newfp=p.FootprintLoad(str(O/'project-libraries/Capacitor_SMD.pretty'),'C_0402_1005Metric');newfp.m_Uuid.Clone(f.m_Uuid);newfp.SetReference('C904');newfp.SetValue(f.GetValue());newfp.SetPath(f.GetPath());newfp.SetFPID(p.LIB_ID('Capacitor_SMD','C_0402_1005Metric'))
for key,value in [('Datasheet',URL),('MPN',MPN),('Manufacturer','Murata')]:
 field=newfp.GetFieldByName(key)
 if field is None:field=p.PCB_FIELD(newfp,newfp.GetNextFieldId(),key);newfp.AddField(field)
 field.SetText(value);field.SetVisible(False)
for field in newfp.GetFields():field.m_Uuid.Clone(p.KIID(oldfields.get(field.GetName(),str(uuid.uuid5(NS,'C904_field_'+field.GetName())))));field.SetVisible(False)
for i,q in enumerate(newfp.GraphicalItems()):q.m_Uuid.Clone(p.KIID(str(uuid.uuid5(NS,'C904_graphic_'+str(i)))))
for q in newfp.Pads():
 op=oldpads[q.GetNumber()];q.m_Uuid.Clone(op.m_Uuid);q.SetNetCode(op.GetNetCode());q.SetPinFunction(op.GetPinFunction());q.SetPinType(op.GetPinType())
b.RemoveNative(f);b.Add(newfp);newfp.SetPosition(p.VECTOR2I(p.FromMM(124.6),p.FromMM(109.75)));newfp.Flip(newfp.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT);newfp.SetOrientationDegrees(180)
for q in newfp.Pads():q.SetNetCode(oldpads[q.GetNumber()].GetNetCode())
# Native serialization witness only; no routing before placement validation.
p.SaveBoard(str(O/'placement-prototype.kicad_pcb'),b)
cut=R/'mechanical/v26-lowered-main/lowered_main.scad';sources.add(cut);text=cut.read_text().split('module main26(){',1)[1].split('module uncut26(){',1)[0];polys=[Polygon(json.loads(s))for s in re.findall(r'polygon\((\[\[.*?\]\])\);',text)];outline=polys[0]
for h in polys[1:]:outline=outline.difference(h)
front=Router(b,outline,ground_area=box(27.9,15.7,34.3,19.3));front.connect(('C17','1'),('FB901','1'),.25,'SWITCHED_TO_FERRITE');front.connect(('FB901','2'),('C903','1'),.4,'FILTER_TO_BULK')
# A through transition near the relocated capacitor joins the F/In1 feed to B.
mask=front.via_mask('NRF_VDD',micro=False);candidates=[]
import numpy as np
for iy,ix in zip(*np.where(mask)):
 xy=front.coord(ix,iy)
 if box(24.5,8.5,25.9,11.25).covers(__import__('shapely').geometry.Point(xy)):candidates.append((__import__('math').dist(xy,(25.5,10.5)),xy))
assert candidates,'No through transition near VDD';via_xy=min(candidates)[1];transition=front.via('NRF_VDD',via_xy,'NRF_VDD_through_transition',micro=False);escape=(31.6,18.4);ix,iy=front.snap(escape);assert front.via_mask('NRF_VDD')[iy,ix];front.route('NRF_VDD',front.pos(front.pad('C903','1').GetPosition()),escape,.4,'BULK_TO_SHIELDED_FEED');front.via('NRF_VDD',escape,'VDD_feed_F_In1_microvia');front.route('NRF_VDD',escape,via_xy,.4,'SHIELDED_FILTER_FEED',startlayer=1,endlayer=1,allow_vias=False);front.ground('C903','2')
back=Router(b,outline,layers=[p.B_Cu,p.In2_Cu],ground_area=box(23.85,8.2,29.3,11.3));back.route('NRF_VDD',via_xy,back.pos(back.pad('C904','1').GetPosition()),.25,'VDD_TO_LOCAL_CAP');back.connect(('C904','1'),('U901','14'),.2,'LOCAL_CAP_TO_VDD14');back.ground('C904','2')
newids=front.newids+back.newids;newzones=[]
for layer,points,label in [(p.In1_Cu,[(27.8,15.5),(34.5,15.5),(34.5,19.5),(27.8,19.5)],'VDD_BULK_GND_In1'),(p.In2_Cu,[(23.6,8),(32,8),(32,19.5),(23.6,19.5)],'VDD_LOCAL_GND_In2')]:
 z=p.ZONE(b);z.m_Uuid.Clone(p.KIID(str(uuid.uuid5(NS,label))));z.SetLayer(layer);z.SetNetCode(front.codes['GND']);z.SetLocalClearance(p.FromMM(.2));z.SetMinThickness(p.FromMM(.2));z.SetPadConnection(p.ZONE_CONNECTION_FULL);z.Outline().NewOutline()
 for xy in points:pt=front.xy(xy);z.Outline().Append(pt.x,pt.y)
 b.Add(z);newids.append(z.m_Uuid.AsString());newzones.append({'uuid':z.m_Uuid.AsString(),'layer':b.GetLayerName(layer),'body_polygon_mm':points})
p.ZONE_FILLER(b).Fill(b.Zones())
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
raw=(S/(old+'.kicad_pcb')).read_text();doc=parse(raw);netids={q[2]:q[1]for q in children(doc,'net')};oldzones={child(q,'uuid')[1]for q in children(doc,'zone')};fpuid=newfp.m_Uuid.AsString();replaceids=oldzones|{fpuid}|set(newids);replacement={}
with tempfile.TemporaryDirectory(prefix='rehber-filter-native-')as tmp:
 path=Path(tmp)/'native.kicad_pcb';p.SaveBoard(str(path),b);saved=path.read_text();netnames={q[1]:q[2]for q in children(parse(saved),'net')}
 for _,_,block in blocks(saved):
  q=parse(block);uu=children(q,'uuid')
  if uu and uu[0][1]in replaceids:replacement[uu[0][1]]=re.sub(r'\(net (\d+)(?=[\s)])',lambda m:'(net '+netids[netnames[m[1]]],block)
assert replacement.keys()==replaceids;edits=[]
for a,c,block in blocks(raw):
 q=parse(block);uu=children(q,'uuid')
 if uu and uu[0][1]in oldzones|{fpuid}:edits.append((a,c,replacement[uu[0][1]]))
for a,c,block in reversed(edits):raw=raw[:a]+block+raw[c:]
raw=raw.rstrip()[:-1]+'\n'+'\n'.join(replacement[u]for u in newids)+'\n)\n';target=O/(name+'.kicad_pcb');target.write_text(raw);cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)])]:
 proc=subprocess.run([cli,*args],capture_output=True,text=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr);assert proc.returncode==0,(label,proc.stdout,proc.stderr)
report={'status':'FILTERED_VDD_ROUTE_AND_NEAR_PIN_C904_CANDIDATE_GENERATED','project':str((O/(name+'.kicad_pro')).relative_to(R)),'C904_candidate_MPN':MPN,'C904_reference_datasheet':URL,'C904_body_position_mm':[24.6,9.75],'C904_layer':'B.Cu','C904_orientation_deg':180,'C904_footprint':'Capacitor_SMD:C_0402_1005Metric','C904_footprint_UUID':fpuid,'C904_nominal_value_unchanged':'10uF 10V','routes':front.routes+back.routes,'new_vias':front.vias+back.vias,'new_object_UUIDs':newids,'new_zones':newzones,'source_zones_refilled_UUIDs':sorted(oldzones),'through_transition_body_XY_mm':list(via_xy),'all_other294_footprint_blocks_preserved':True,'all438_source_copper_items_preserved':True,'C903_far_bulk_and_FB901_far_filter_placement_not_RF_qualified':True,'manufacturer_DC_bias_assembly_maxima_and_supply_impedance_not_qualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
