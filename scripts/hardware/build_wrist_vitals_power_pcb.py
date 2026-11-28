import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,shutil,subprocess,hashlib,copy,xml.etree.ElementTree as E
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-power-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-power-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-power-data');os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sexpr import parse,emit,child,children
import pcbnew as pcb
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/compact-interfaces';O=R/'hardware/v10/research/wrist-vitals/power-footprints';O.mkdir(exist_ok=True);old='rehber-v14-health-compact';name='rehber-v15-health-power'
for f in S.iterdir():
 if f.is_dir()and f.name in ['project-libraries','RehberUSB.pretty','RehberLid.pretty']:shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']:
  (O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name).replace('312 footprints,29 health refs missing','315 footprints,26 health refs missing').replace('312 partial PCB footprints','315 partial PCB footprints').replace('29health refs missing footprints','26health refs missing footprints'))
subprocess.run([str(R/'.tools/placement-python/bin/python'),str(R/'scripts/hardware/build_wrist_vitals_power_lands.py')],check=True)
p=O/'fp-lib-table';d=parse(p.read_text());d.append(['lib',['name','RehberVitalsPower'],['type','KiCad'],['uri','${KIPRJMOD}/RehberVitalsPower.pretty'],['options',''],['descr','DPW/YFP candidate source lands']]);p.write_text(emit(d)+'\n')
parts={'U1505':('health-control.kicad_sch','SN74LVC1G07DPWR','RehberVitalsPower:TI_DPW0005A_LVC1G07'),'U1506':('health-power.kicad_sch','TPS7A2018PDQNR','RehberCamera:TI_DQN0004A_TPS7A20'),'U1507':('health-led.kicad_sch','TPS22916CYFPR','RehberVitalsPower:TI_YFP0004_TPS22916')}
for ref,(file,sku,fp)in parts.items():
 p=O/file;doc=parse(p.read_text());obj=next(s for s in children(doc,'symbol')if any(x[:3]==['property','Reference',ref]for x in children(s,'property')))
 for prop in children(obj,'property'):
  if prop[1]=='Value':prop[2]=sku
  if prop[1]=='Footprint':prop[2]=fp
 if ref=='U1505':
  oldid=child(obj,'lib_id')[1];newid=oldid.replace('LVC1G07_DCK','LVC1G07_DPW')
  cached=next(v for v in children(child(doc,'lib_symbols'),'symbol')if v[1]==oldid);cached[1]=newid
  for sub in children(cached,'symbol'):sub[1]=sub[1].replace('LVC1G07_DCK','LVC1G07_DPW')
  for prop in children(cached,'property'):
   if prop[1]=='Value':prop[2]='LVC1G07_DPW'
  child(obj,'lib_id')[1]=newid
  libfile=O/'RehberVitalsHub.kicad_sym';lib=parse(libfile.read_text());entry=copy.deepcopy(cached);entry[1]='LVC1G07_DPW';lib.append(entry);libfile.write_text(emit(lib)+'\n')
  for text in children(doc,'text'):
   if 'Reset buffer is open drain'in text[1]:text[1]='DPW reset buffer: pin3 is CENTRAL GND pad. Pin1 NC,2=A,4=Y,5=VCC unchanged. Reset RC/timing and physical operation unqualified.'
 p.write_text(emit(doc)+'\n')
# Source geometry requires tight intra-package pad clearances; global/trace rules unchanged.
p=O/(name+'.kicad_dru');p.write_text(p.read_text()+'''\n# Conditional new package-internal copper lands only; manufacturer fab acceptance pending.
(rule "Health DPW/DQN internal pads conditional0.10mm"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && ((A.memberOfFootprint('U1505') && B.memberOfFootprint('U1505')) || (A.memberOfFootprint('U1506') && B.memberOfFootprint('U1506')))")
 (constraint clearance (min 0.10mm)))
(rule "Health YFP internal pads conditional0.15mm"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U1507') && B.memberOfFootprint('U1507')")
 (constraint clearance (min 0.15mm)))\n''')
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for mode,args in [('netlist',['--format','kicadxml','-o',str(O/'netlist.xml')]),('svg',['-o',str(O/'preview')])]:
 result=subprocess.run([cli,'sch','export',mode,*args,str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/(mode+'.log')).write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr
root=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in root.findall('./components/comp')};nodes={}
for net in root.findall('./nets/net'):
 for n in net.findall('node'):nodes[n.get('ref'),n.get('pin')]=net.get('name')
b=pcb.LoadBoard(str(S/(old+'.kicad_pcb')));assert len(list(b.GetFootprints()))==312
for n in set(nodes.values()):
 n=n.replace('/','{slash}')if n.startswith('unconnected-')else n
 if b.FindNet(n)is None:b.Add(pcb.NETINFO_ITEM(b,n))
plugin=pcb.PCB_IO_MGR.PluginFind(pcb.PCB_IO_MGR.KICAD_SEXP);table=parse((O/'fp-lib-table').read_text());libs={child(v,'name')[1]:child(v,'uri')[1].replace('${KIPRJMOD}',str(O))for v in children(table,'lib')}
for i,(ref,(file,sku,fp))in enumerate(parts.items()):
 lib,foot=fp.split(':');f=plugin.FootprintLoad(libs[lib],foot);assert f is not None;f.SetReference(ref);f.SetValue(sku);f.SetFPID(pcb.LIB_ID(lib,foot));f.SetPosition(pcb.VECTOR2I(pcb.FromMM(256),pcb.FromMM(150+i*5)));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 path=pcb.KIID_PATH();ids=[child(parse((O/(name+'.kicad_sch')).read_text()),'uuid')[1]]+[x for x in cs[ref].find('sheetpath').get('tstamps').split('/')if x]+cs[ref].findtext('tstamps').split()
 for uid in ids:path.push_back(pcb.KIID(uid))
 f.SetPath(path)
 for pad in f.Pads():
  if not pad.GetNumber():continue
  net=nodes[ref,pad.GetNumber()];net=net.replace('/','{slash}')if net.startswith('unconnected-')else net;pad.SetNet(b.FindNet(net))
text=pcb.PCB_TEXT(b);text.SetText('HEALTH POWER FOOTPRINT REVIEW\n315PCB footprints/341 schematic refs\n26health refs missing;NEW ICs outside body\nNo full placement/route/physical qualification');text.SetLayer(pcb.Dwgs_User);text.SetTextSize(pcb.VECTOR2I(pcb.FromMM(.7),pcb.FromMM(.7)));text.SetPosition(pcb.VECTOR2I(pcb.FromMM(270),pcb.FromMM(150)));b.Add(text);pcb.SaveBoard(str(O/(name+'.kicad_pcb')),b)
source=O/'sources/sn74lvc1g07.pdf';assert source.is_file()
(O/'source-review.json').write_text(json.dumps(dict(DPW=dict(url='https://www.ti.com/lit/gpn/sn74lvc1g07',PDF_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),PDF_pages_visually_reviewed=[3,23,24,25],drawing='DPW0005A4223102/D03/2022',body_max_mm=[.85,.85,.4]),DQN=dict(reused_same_part_footprint='U701 TPS7A2018PDQNR',url='https://www.ti.com/lit/ds/symlink/tps7a20.pdf',new_local_PDF_visual_review_pending=True),YFP=dict(url='https://www.ti.com/lit/ds/symlink/tps22916.pdf',drawing='YFP0004/4223507A01/2017',body_max_mm=[.81,.81,.5],text_source_reviewed=True,local_PDF_visual_review_pending=True),failed_other_PDF_downloads='DNS resolution error for ti.com and ti.com.cn;not auto-review rejection',assembly_fab_and_fullfit_qualified=False,goal_complete=False),indent=2)+'\n')
print('Power package footprints added:315PCBfootprints/341schematic;26health footprints pending.')
