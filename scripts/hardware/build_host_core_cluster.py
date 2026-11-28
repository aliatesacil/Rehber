import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Real v48 KiCad package/MPN/geometry delta for the MCU's16 local capacitors."""
from pathlib import Path
import copy,json,re,shutil,subprocess,csv
import pcbnew as p
from power_host_native_utils import sha,blocks,copper,partition
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/host-mcu-inside';O=R/'hardware/v10/research/host-core-cluster';H=O/'host';assert not(O/'review-manifest.json').exists();H.mkdir(parents=True,exist_ok=True);old='rehber-v47-mcu-inside';name='rehber-v48-core-cluster';checkpoint=json.loads((S/'checkpoint-check.json').read_text())
for row in checkpoint['current_reports']:
 f=R/row['report'];assert sha(f)==row['sha256'];assert all(sha(R/a)==h for a,h in json.loads(f.read_text())['source_sha256'].items())
planfile=S/'cap-probes/mcu37p5-bypass0201.json';plan=json.loads(planfile.read_text());assert plan['status']in['OPTIMAL','FEASIBLE'];poses=copy.deepcopy(plan['selected_NOT_applied']);poses['C1110']['body_XY_mm']=[35.8,23.4] # actual PA/PB/PC0402 pin offset .40 rather than generic .48
for f in (S/'host').iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True)
 elif f.suffix in['.kicad_sch','.kicad_sym']or f.name in['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
def pcb_emit(node):return re.sub(r'"(smd|rect|roundrect)"',lambda m:m[1],emit(node))
parturl=lambda mpn:'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no='+mpn
specs={
 '0201':dict(lib='TDK_C0603_0201_PA030_PB030_PC025',land=[.30,.25,.30],court=[.60,.35],body=[.60,.30,.30],tolerance=.03,MPN='C0603X5R1C104K030BC',value='100nF 16V X5R',capacity_uF=.1,voltage_V=16),
 '2u2':dict(lib='TDK_C1005_0402_PA040_PB040_PC050',land=[.40,.50,.40],court=[.75,.425],body=[1,.5,.5],tolerance=.05,MPN='C1005X5R1A225K050BC',value='2.2uF 10V X5R',capacity_uF=2.2,voltage_V=10),
 '1u':dict(lib='TDK_C1005_0402_PA040_PB040_PC050',land=[.40,.50,.40],court=[.75,.425],body=[1,.5,.5],tolerance=.05,MPN='C1005X5R1E105K050BC',value='1uF 25V X5R',capacity_uF=1,voltage_V=25)}
spec={r:specs['2u2'if r in['C1111','C1112']else'1u'if r in['C1108','C1110']else'0201']for r in poses};qualification='Candidate: effective capacitance, ESR, PDN/HDI and assembly require qualification'
def graphics(s):
 cx,cy=s['court'];x,y=s['body'][:2];return[['fp_rect',['start',str(-cx),str(-cy)],['end',str(cx),str(cy)],['stroke',['width','.05'],['type','default']],['fill','none'],['layer','F.CrtYd'],['uuid',ident('core48/lib/'+s['lib']+'/court')]],['fp_rect',['start',str(-x/2),str(-y/2)],['end',str(x/2),str(y/2)],['stroke',['width','.05'],['type','default']],['fill','none'],['layer','F.Fab'],['uuid',ident('core48/lib/'+s['lib']+'/fab')]]]
def library(s):
 le,wi,gap=s['land'];return ['footprint',s['lib'],['version','20241229'],['generator','pcbnew'],['layer','F.Cu'],['descr','TDK PA=inner gap,PB=land length,PC=land width; nominal body; process qualification pending'],['attr','smd'],*graphics(s),*[[ 'pad',n,'smd','rect',['at',str(sign*(gap+le)/2),'0'],['size',str(le),str(wi)],['layers','F.Cu','F.Paste','F.Mask']]for n,sign in[('1',-1),('2',1)]]]
libdir=H/'RehberCore48.pretty';libdir.mkdir(exist_ok=True)
for s in specs.values():(libdir/(s['lib']+'.kicad_mod')).write_text(pcb_emit(library(s))+'\n')
table=H/'fp-lib-table';d=parse(table.read_text());d.append(['lib',['name','RehberCore48'],['type','KiCad'],['uri','${KIPRJMOD}/RehberCore48.pretty'],['options',''],['descr','TDK MLCC land pattern source reviewed; process qualification pending']]);table.write_text(emit(d)+'\n')
source=S/'host'/(old+'.kicad_pcb');b=p.LoadBoard(str(source));before=partition(b);original_cu=copper(b);fs={f.GetReference():f for f in b.GetFootprints()}
for ref in spec:
 f=fs[ref]
 for q in f.Pads():assert not list(b.GetConnectivity().GetConnectedTracks(q))
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T))
normal=O/'normalized-source.kicad_pcb';p.SaveBoard(str(normal),b);raw=normal.read_text();replacements=[]
for start,end,block in blocks(raw):
 if not block.startswith('(footprint'):continue
 d=parse(block);props=children(d,'property');ref=next(q[2]for q in props if q[1]=='Reference')
 if ref not in spec:continue
 s=spec[ref];d[1]='RehberCore48:'+s['lib'];d=[q for q in d if not(isinstance(q,list)and q[0]in['fp_line','fp_rect','fp_circle','fp_poly','fp_arc','fp_text','model','descr','tags'])];d.append(['descr','TDK source dimensions; candidate for qualified reflow, no vendor STEP model']);
 def prop(k,v):
  q=next((q for q in children(d,'property')if q[1]==k),None)
  if q is None:
   q=copy.deepcopy(next(q for q in children(d,'property')if q[1]=='Datasheet'));q[1]=k
   if children(q,'uuid'):child(q,'uuid')[1]=ident('core48/'+ref+'/field/'+k)
   d.append(q)
  q[2]=v
 prop('Value',s['value']);prop('Datasheet',parturl(s['MPN']));prop('Manufacturer','TDK');prop('MPN',s['MPN']);prop('Qualification',qualification)
 for g in graphics(s):child(g,'uuid')[1]=ident('core48/'+ref+'/'+child(g,'layer')[1]);d.append(g)
 le,wi,gap=s['land']
 for q in children(d,'pad'):
  n=q[1];assert n in['1','2'];q[3]='rect';child(q,'at')[1:]=[str((1 if n=='2'else-1)*(gap+le)/2),'0'];child(q,'size')[1:]=[str(le),str(wi)];q[:]=[v for v in q if not(isinstance(v,list)and v[0]=='roundrect_rratio')]
 replacements.append((start,end,pcb_emit(d)))
assert len(replacements)==16
for a,z,s in sorted(replacements,reverse=True):raw=raw[:a]+s+raw[z:]
target=H/(name+'.kicad_pcb');target.write_text(raw);b=p.LoadBoard(str(target));fs={f.GetReference():f for f in b.GetFootprints()}
for ref,s in poses.items():
 f=fs[ref]
 if s['side']=='B':f.Flip(f.GetPosition(),False)
 f.Rotate(f.GetPosition(),p.EDA_ANGLE(s['rotation_deg'],p.DEGREES_T));f.SetPosition(p.VECTOR2I(p.FromMM(100+s['body_XY_mm'][0]),p.FromMM(100+s['body_XY_mm'][1])))
assert copper(b)==original_cu;p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(target),b)
updated=set()
for f in H.glob('*.kicad_sch'):
 d=parse(f.read_text());changed=False
 for sym in children(d,'symbol'):
  props=children(sym,'property');ref=next((q[2]for q in props if q[1]=='Reference'),None)
  if ref not in spec:continue
  s=spec[ref]
  for k,v in [('Value',s['value']),('Footprint','RehberCore48:'+s['lib']),('Datasheet',parturl(s['MPN'])),('Manufacturer','TDK'),('MPN',s['MPN']),('Qualification',qualification)]:
   q=next((q for q in props if q[1]==k),None)
   if q is None:q=copy.deepcopy(next(q for q in props if q[1]=='Datasheet'));q[1]=k;sym.append(q)
   q[2]=v
  updated.add(ref);changed=True
 if changed:f.write_text(emit(d)+'\n')
assert updated==set(spec)
rows=[]
for ref,s in spec.items():rows.append(dict(ref=ref,**s,datasheet=parturl(s['MPN']),pose=poses[ref],qualification=qualification))
(O/'component-candidates.json').write_text(json.dumps({'status':'REAL_NATIVE_LIBRARY_AND_SCHEMATIC_MPN_DELTA_APPLIED_PENDING_VALIDATION','parts':rows,'land_diagram_mapping':{'PA':'inner copper gap','PB':'pad length along part','PC':'pad width perpendicular to part'},'diagram_visually_checked_in_TDK_product_slide_2':parturl(specs['0201']['MPN']),'height_process_allowance_mm':.05,'process_allowance_IS_project_assumption':True,'electrical_effectiveC_ESR_PDN_NOT_qualified':True,'physical_test':False,'goal_complete':False},indent=2)+'\n')
with (O/'core-bom.csv').open('w')as out:
 w=csv.writer(out);w.writerow(['Reference','Value','Manufacturer','MPN','Footprint','Qualification']);w.writerows([r,s['value'],'TDK',s['MPN'],'RehberCore48:'+s['lib'],qualification]for r,s in sorted(spec.items()))
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(H/'netlist.xml'),str(target.with_suffix('.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(H/'erc.json'),str(target.with_suffix('.kicad_sch'))]),('drc',['pcb','drc','--all-track-errors','--format','json','--schematic-parity','-o',str(O/'native-all-tracks.json'),str(target)])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=180);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(label,q.stderr)
post=partition(b);dr=json.loads((O/'native-all-tracks.json').read_text());ids={q.m_Uuid.AsString()for r in spec for q in[fs[r],*list(fs[r].Pads())]};selected=[q for q in dr['violations']if any(t['uuid']in ids for t in q['items'])];(O/'selected-cap-violations.json').write_text(json.dumps(selected,indent=2)+'\n')
report={'status':'NATIVE16_CAP_CANDIDATE_APPLIED_CHECK_RESULTS_BEFORE_ACCEPTANCE','native_refs':len(fs),'native_pad_primitives':sum(len(list(f.Pads()))for f in fs.values()),'native_copper_items':len(b.GetTracks()),'all512_source_copper_unchanged':copper(b)==original_cu,'source_pad_groups_NO_splits':all(any(set(g)<=set(h)for h in post[n])for n,groups in before.items()for g in groups),'selected_cap_DRC':len(selected),'whole_DRC':len(dr['violations']),'native_ratsnest':b.GetConnectivity().GetUnconnectedCount(False),'schematic_parity':len(dr['schematic_parity']),'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),S/'checkpoint-check.json',planfile,source,target,O/'native-all-tracks.json',O/'component-candidates.json',H/'netlist.xml',H/'erc.json']},'physical_test':False,'goal_complete':False};(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
