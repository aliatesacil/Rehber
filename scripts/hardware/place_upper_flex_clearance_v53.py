import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Real native two-part relocation to clear a static FPC flap; no port claim."""
from pathlib import Path
import xml.etree.ElementTree as E
import json,shutil,re,subprocess,copy
import pcbnew as p
from power_host_native_utils import sha,copper,blocks
from core_power_graph_v49 import uuid_groups
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/core-power-routing';O=R/'hardware/v10/research/upper-flex-clearance';H=O/'host';H.mkdir(parents=True,exist_ok=True)
old='rehber-v49-core-power';name='rehber-v53-upper-flex';cp=json.loads((S/'checkpoint-check.json').read_text())
for f,h in cp['deliverables_sha256'].items():assert sha(R/f)==h
for f in(S/'host').iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True)
 elif f.suffix in['.kicad_sch','.kicad_sym']or f.name in['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
source=S/'host'/(old+'.kicad_pcb');target=H/(name+'.kicad_pcb');b=p.LoadBoard(str(source));before=uuid_groups(b);cu=copper(b)
raw=source.read_text();nodes={}
for start,end,t in blocks(raw):
 if t.startswith('(footprint '):
  node=parse(t);ref=next(q[2]for q in children(node,'property')if q[1]=='Reference');nodes[ref]=(start,end,node)
oldcap=nodes['C23'][2];d=copy.deepcopy(nodes['C1101'][2]);d[1]='RehberCore48:TDK_C0603_0201_PA030_PB030_PC025'
uuidmap={child(d,'uuid')[1]:child(oldcap,'uuid')[1]}
oldpads={q[1]:q for q in children(oldcap,'pad')}
for q in children(d,'pad'):
 uuidmap[child(q,'uuid')[1]]=child(oldpads[q[1]],'uuid')[1];child(q,'net')[:]=copy.deepcopy(child(oldpads[q[1]],'net'))
def remap(x):
 if not isinstance(x,list):return
 if x and x[0]=='uuid':x[1]=uuidmap.get(x[1],ident('upper53/C23/'+x[1]))
 else:
  for q in x:remap(q)
remap(d)
for q in children(d,'property'):
 if q[1]=='Reference':q[2]='C23'
if children(d,'path'):child(d,'path')[1]=child(oldcap,'path')[1]
start0,end0,_=nodes['C1101'];text=raw[start0:end0];changes=[]
for a0,z0,t0 in blocks(text):
 if t0.startswith('(pad '):
  pp=parse(t0);net=child(oldpads[pp[1]],'net');replacement='(net '+net[1]+' '+json.dumps(net[2])+')'
  changes.append((a0,z0,re.sub(r'\(net \d+ "[^"\n]*"\)',lambda m:replacement,t0)))
for a0,z0,t0 in reversed(changes):text=text[:a0]+t0+text[z0:]
text=text.replace('(property "Reference" "C1101"','(property "Reference" "C23"')
text=re.sub(r'\(uuid "([^"\n]+)"\)',lambda m:'(uuid "'+uuidmap.get(m[1],ident('upper53/C23/'+m[1]))+'")',text)
if children(oldcap,'path'):text=re.sub(r'\(path "[^"\n]*"\)',lambda m:'(path '+json.dumps(child(oldcap,'path')[1])+')',text)
start,end,_=nodes['C23'];target.write_text(raw[:start]+text+raw[end:]);b=p.LoadBoard(str(target));assert b is not None
for sheet in H.glob('*.kicad_sch'):
 doc=parse(sheet.read_text());changed=False
 for sym in children(doc,'symbol'):
  props=children(sym,'property')
  if next((q[2]for q in props if q[1]=='Reference'),None)!='C23':continue
  for key,val in [('Value','100nF 16V X5R'),('Footprint',d[1]),('Datasheet','https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1C104K030BC'),('Manufacturer','TDK'),('MPN','C0603X5R1C104K030BC')]:
   q=next((q for q in props if q[1]==key),None)
   if q is None:q=copy.deepcopy(next(q for q in props if q[1]=='Datasheet'));q[1]=key;sym.append(q)
   q[2]=val
  changed=True
 if changed:sheet.write_text(emit(doc)+'\n')
fps={f.GetReference():f for f in b.GetFootprints()};poses={}
for ref,xy in [('U101',(25.482,21.984)),('R403',(27.4,22.5)),('C23',(27.4,23.65))]:
 f=fps[ref];poses[ref]={'before_XY_mm':[p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100],'before_side':f.GetLayerName()}
 if ref!='C23' and f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 if ref=='R403':f.SetOrientationDegrees(90)
 f.SetPosition(p.VECTOR2I(p.FromMM(100+xy[0]),p.FromMM(100+xy[1])));poses[ref].update(after_XY_mm=list(xy),after_side=f.GetLayerName(),orientation_degrees=f.GetOrientationDegrees())
 if ref=='C23':poses[ref].update(before_XY_mm=[float(v)-100 for v in child(oldcap,'at')[1:3]],before_side=child(oldcap,'layer')[1])
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(target),b);assert copper(b)==cu
# All other footprint blocks must remain byte-identical, not just ref counts.
def fpblocks(path):
 return{re.search(r'\(property "Reference" "([^"\n]+)"',t)[1]:t for a,z,t in blocks(path.read_text())if t.startswith('(footprint ')}
a,z=fpblocks(source),fpblocks(target);assert set(a)==set(z)and len(a)==284
assert all(a[ref]==z[ref]for ref in a if ref not in poses)
after=uuid_groups(b);splits={net:g for net,gs in before.items()for g in gs if not any(set(g)<=set(h)for h in after[net])};assert not splits
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('drc',['pcb','drc','--all-track-errors','--schematic-parity','--format','json','-o',str(O/'native-all-tracks.json'),str(target)]),('erc',['sch','erc','--format','json','-o',str(H/'erc.json'),str(target.with_suffix('.kicad_sch'))]),('netlist',['sch','export','netlist','--format','kicadxml','-o',str(H/'netlist.xml'),str(target.with_suffix('.kicad_sch'))])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=180);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
j=json.loads((O/'native-all-tracks.json').read_text());ids={fps[ref].m_Uuid.AsString()for ref in poses}|{q.m_Uuid.AsString()for ref in poses for q in fps[ref].Pads()};selected=[q for q in j['violations']if any(v['uuid']in ids for v in q['items'])]
def contract(path):
 root=E.parse(path).getroot();return {n.get('name'):sorted((q.get('ref'),q.get('pin'))for q in n.findall('node'))for n in root.findall('./nets/net')}
assert contract(S/'host/netlist.xml')==contract(H/'netlist.xml')
source_drc=json.loads((S/'native-all-tracks.json').read_text())
signatures=lambda v:sorted((q['type'],sorted(x['uuid']for x in q['items']))for q in v)
assert signatures(j['violations'])==signatures(source_drc['violations'])
erc=json.loads((H/'erc.json').read_text());ev=[q for sheet in erc.get('sheets',[])for q in sheet.get('violations',[])]
assert not any(q.get('severity')=='error'for q in ev)
report={'all_schematic_logical_net_contracts_exact':True,'all334_source_DRC_signatures_exact':True,'ERC_errors_warnings':[sum(q.get('severity')=='error'for q in ev),sum(q.get('severity')=='warning'for q in ev)],'C23_real_MPN':'C0603X5R1C104K030BC','C23_nominal_capacitance_retained_nF':100,'C23_voltage_rating_before_after_V':[10,16],'status':'TWO_FRONT_MOVES_AND_REAL0201_C23_REPLACEMENT_NOT_COMPLETE_HOST','poses':poses,'all281_other_footprint_blocks_exact':True,'all545_source_copper_exact':True,'assigned_physical_pad_group_splits':splits,'selected_DRC':selected,'native_whole_DRC_ratsnest':[len(j['violations']),b.GetConnectivity().GetUnconnectedCount(False)],'schematic_parity':len(j['schematic_parity']),'source_sha256':{str(q.relative_to(R)):sha(q)for q in[source,target,O/'native-all-tracks.json',H/'netlist.xml',H/'erc.json',Path(__file__).resolve(),R/'scripts/common/core_power_graph_v49.py',R/'scripts/common/power_host_native_utils.py',R/'scripts/common/kicad_sexpr.py',R/'scripts/common/kicad_sheet_writer.py']},'physical_test':False,'goal_complete':False}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['source_sha256']},indent=2));assert not selected and not j['schematic_parity']
