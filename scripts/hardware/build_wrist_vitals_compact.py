import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compact two health interfaces and stage their real footprints on PCB copy."""
from pathlib import Path
import os,sys,shutil,copy,json,subprocess,hashlib,re
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-compact-config')
os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-compact-cache')
os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-compact-data')
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sexpr import parse,emit,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/main-schematic';O=R/'hardware/v10/research/wrist-vitals/compact-interfaces';O.mkdir(exist_ok=True)
old='rehber-v13-health';name='rehber-v14-health-compact';remap={'1':'A1','2':'B1','3':'C1','4':'D1','5':'D2','6':'C2','7':'B2','8':'A2'}
for p in S.iterdir():
 if p.is_dir()and p.name in ['project-libraries','RehberUSB.pretty','RehberLid.pretty']:shutil.copytree(p,O/p.name,dirs_exist_ok=True)
 elif p.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro']or p.name in ['sym-lib-table','fp-lib-table']:(O/p.name.replace(old,name)).write_text(p.read_text().replace(old,name).replace('Health candidate - PCB not updated','Health candidate - partial PCB'))
shutil.copyfile(R/'hardware/v10/research/servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_dru',O/(name+'.kicad_dru'))
fp='RehberSccb:TI_YZP0008_TCA9406';records={}
for file,ref,sku,newkind in [('health-hub.kicad_sch','U1503','TCA9406YZPR','TCA9406_YZP'),('health-control.kicad_sch','U1504','TXS0102YZPR','TXS0102_YZP')]:
 p=O/file;d=parse(p.read_text());obj=next(s for s in children(d,'symbol')if any(x[1]=='Reference'and x[2]==ref for x in children(s,'property')));oldid=child(obj,'lib_id')[1];newid=oldid.split(':')[0]+':'+newkind
 sym=next(s for s in children(child(d,'lib_symbols'),'symbol')if s[1]==oldid);oldkind=oldid.split(':')[1];sym[1]=newid
 for sub in children(sym,'symbol'):
  sub[1]=sub[1].replace(oldkind,newkind)
  for pin in children(sub,'pin'):child(pin,'number')[1]=remap[child(pin,'number')[1]]
 for prop in children(sym,'property'):
  if prop[1]=='Value':prop[2]=newkind
 child(obj,'lib_id')[1]=newid
 for prop in children(obj,'property'):
  if prop[1]=='Value':prop[2]=sku
  if prop[1]=='Footprint':prop[2]=fp
 for pin in children(obj,'pin'):pin[1]=remap[pin[1]]
 for text in children(d,'text'):
  if 'TXS0102 DCU pinout differs' in text[1]:text[1]='TXS0102YZPR: YZP ball mapping, not DCU/DQE numbering. A1=B2,D1=A2; unused D2/A2. No routing/assembly qualification.'
 p.write_text(emit(d)+'\n');records[ref]=dict(SKU=sku,footprint=fp,DCU_to_YZP=remap,body_max_mm=[.918,1.918,.5],staged_not_fitted=True)
 # Keep ERC library definition equal to embedded symbol.
 lp=O/'RehberVitalsHub.kicad_sym';lib=parse(lp.read_text());newsym=copy.deepcopy(sym);newsym[1]=newkind;lib.append(newsym);lp.write_text(emit(lib)+'\n')
# Align existing schematic footprint IDs with the actual preserved no-silkscreen PCB variants.
legacy_fp_sync={'C501':'RehberMotorSmall:C_0603_1608Metric_NoSilk','C502':'RehberMotorSmall:C_0603_1608Metric_NoSilk','C718':'RehberSccb:C_0402_1005Metric_NoSilk','C719':'RehberSccb:C_0402_1005Metric_NoSilk'}
updated=set()
for sheet in O.glob('*.kicad_sch'):
 doc=parse(sheet.read_text());changed=False
 for symbol in children(doc,'symbol'):
  props={x[1]:x for x in children(symbol,'property')};ref=props.get('Reference',[None,None,None])[2]
  if ref in legacy_fp_sync:props['Footprint'][2]=legacy_fp_sync[ref];updated.add(ref);changed=True
 if changed:sheet.write_text(emit(doc)+'\n')
assert updated==set(legacy_fp_sync)
# Label the partial PCB explicitly on project root.
p=O/(name+'.kicad_sch');s=p.read_text().replace('PCB NOT UPDATED','PARTIAL PCB:312 footprints,29 health refs missing').replace('341 partial physical symbols. Five health GPIOs bound in SCHEMATIC ONLY. No updated PCB/health optical parts/physical qualification.','341 schematic refs;312 partial PCB footprints. Two compact interfaces staged outside body;29health refs missing footprints. Full fit/route unqualified.');p.write_text(s)
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','XDG_CONFIG_HOME':'/tmp/rehber-health-compact-config','XDG_CACHE_HOME':'/tmp/rehber-health-compact-cache','XDG_DATA_HOME':'/tmp/rehber-health-compact-data'};cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for obsolete in (O/'preview').glob(name+'*.svg'):obsolete.unlink()
for mode,args in [('netlist',['--format','kicadxml','-o',str(O/'netlist.xml')]),('svg',['-o',str(O/'preview')])]:
 r=subprocess.run([cli,'sch','export',mode,*args,str(O/(name+'.kicad_sch'))],env=env,capture_output=True,text=True);(O/(mode+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
# Native PCB: old310 preserved; only five previously NC U201 pad nets change.
import pcbnew as pcb
import xml.etree.ElementTree as E
b=pcb.LoadBoard(str(R/'hardware/v10/research/servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pcb'));root=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in root.findall('./components/comp')};nodes={}
for net in root.findall('./nets/net'):
 for n in net.findall('node'):nodes[n.get('ref'),n.get('pin')]=net.get('name')
existing={f.GetReference():f for f in b.GetFootprints()};assert len(existing)==310
existing['U909'].SetFPID(pcb.LIB_ID(*cs['U909'].findtext('footprint').split(':')))
# KiCad PCB NC net names escape slash tokens; XML exports the display string.
def pcbnet(net):return net.replace('/','{slash}')if net.startswith('unconnected-')else net
for net in set(nodes.values()):
 if b.FindNet(pcbnet(net))is None:b.Add(pcb.NETINFO_ITEM(b,pcbnet(net)))
nc_updates=[];bom_updates=[];bom={}
for sheet in O.glob('*.kicad_sch'):
 for symbol in children(parse(sheet.read_text()),'symbol'):
  props={x[1]:x[2]for x in children(symbol,'property')}
  if 'Reference'in props:bom[props['Reference']]=child(symbol,'in_bom')[1]=='yes'
for ref,f in existing.items():
 expected_exclusion=not bom[ref]
 if f.IsExcludedFromBOM()!=expected_exclusion:f.SetExcludedFromBOM(expected_exclusion);bom_updates.append(ref)
 for pad in f.Pads():
  key=(ref,pad.GetNumber())
  if key in nodes and nodes[key].startswith('unconnected-'):
   pad.SetNet(b.FindNet(pcbnet(nodes[key])));nc_updates.append([ref,pad.GetNumber()])
for pad in existing['U201'].Pads():
 if pad.GetNumber()in ['H8','J9','K8','J7','C15']:pad.SetNet(b.FindNet(pcbnet(nodes['U201',pad.GetNumber()])))
plugin=pcb.PCB_IO_MGR.PluginFind(pcb.PCB_IO_MGR.KICAD_SEXP)
for i,(ref,rec)in enumerate(records.items()):
 f=plugin.FootprintLoad(str(O/'project-libraries/RehberSccb.pretty'),fp.split(':')[1]);assert f is not None
 f.SetReference(ref);f.SetValue(rec['SKU']);f.SetFPID(pcb.LIB_ID(*fp.split(':')));f.SetPosition(pcb.VECTOR2I(pcb.FromMM(250),pcb.FromMM(150+i*5)));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 path=pcb.KIID_PATH();uuids=[child(parse((O/(name+'.kicad_sch')).read_text()),'uuid')[1]]+[x for x in cs[ref].find('sheetpath').get('tstamps').split('/')if x]+cs[ref].findtext('tstamps').split()
 for uid in uuids:path.push_back(pcb.KIID(uid))
 f.SetPath(path)
 for pad in f.Pads():
  pin=pad.GetNumber()
  if pin:pad.SetNet(b.FindNet(pcbnet(nodes[ref,pin])))
text=pcb.PCB_TEXT(b);text.SetText('HEALTH WLCSP REVIEW ONLY\nU1503/U1504 staged OUTSIDE BODY\n312 PCB footprints /341 schematic refs\n29 health refs lack footprints; UNROUTED');text.SetLayer(pcb.Dwgs_User);text.SetTextSize(pcb.VECTOR2I(pcb.FromMM(.7),pcb.FromMM(.7)));text.SetPosition(pcb.VECTOR2I(pcb.FromMM(260),pcb.FromMM(142)));b.Add(text)
pcb.SaveBoard(str(O/(name+'.kicad_pcb')),b)
(O/'pcb-synchronization.json').write_text(json.dumps(dict(isolated_NC_pad_names_synchronized=nc_updates,BOM_exclusion_attributes_synchronized=bom_updates,schematic_legacy_footprint_ID_sync=legacy_fp_sync,PCB_U909_namespace_synchronized=True,unchanged_DRC_rules_source='hardware/v10/research/servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_dru'),indent=2)+'\n')
(O/'compact-package-contract.json').write_text(json.dumps(dict(parts=records,sources=['https://www.ti.com/lit/gpn/TXS0102','https://www.ti.com/lit/ds/symlink/tca9406.pdf'],shared_drawing='YZP0008/4223082A',pitch_mm=.5,copper_diameter_mm=.23,paste_size_mm=[.25,.25],paste_corner_radius_mm=.05,mask_radial_margin_project_mm=.04,courtyard_bounds_mm=[-.75,-1.25,.75,1.25],drawing_source_visual_crosscheck_pending=True,DQE_alternative='TXS0102DQER:0.4mm height,.35mm pitch;different pin numbering;not implemented',upper_bank_049mm_qualified=False,full_fit_or_assembly_qualified=False,goal_complete=False),indent=2)+'\n')
print('Compact YZP pair mapped;312-footprint partial PCB saved;29health refs still lack footprints.')
