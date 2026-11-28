import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Add a source-selected crystal candidate to a fresh native KiCad stage."""
from pathlib import Path
import os,shutil,re,json,subprocess,xml.etree.ElementTree as E,hashlib
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-crystal-'+k.lower())
from kicad_sexpr import parse,emit,child,children
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/motion-footprint';O=S.parent/'crystal'
old='rehber-v23-health-motion-land';name='rehber-v24-health-crystal'
assert not O.exists(),'Do not overwrite a review stage'
O.mkdir()
for f in S.iterdir():
 if f.is_dir() and f.name not in ['sources','preview']:shutil.copytree(f,O/f.name)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru'] or f.name in ['fp-lib-table','sym-lib-table']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
url='https://www.ndk.com/en/products/upload/lineup/pdf/NDKX01-00011_en.pdf'
fpname='NDK_NX1610SE_1610_REVIEW';lib=O/'RehberVitalsCrystal.pretty';lib.mkdir()
text=f'''(footprint "{fpname}" (version 20241229) (generator "rehber_project")
 (layer "F.Cu") (descr "NDKX01-00011-002 page4; solder lands0.5x1.0 gap0.6; candidate")
 (attr smd) (solder_mask_margin .025)
 (property "Reference" "REF**" (at 0 -1) (layer "F.SilkS") (effects (font (size .6 .6) (thickness .1))))
 (property "Value" "NX1610SE" (at 0 1) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))
 (fp_rect (start -.8 -.5) (end .8 .5) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))
 (fp_rect (start -1.1 -.8) (end 1.1 .8) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))
 (fp_line (start -1 -.7) (end -.7 -.7) (stroke (width .1) (type default)) (layer "F.SilkS"))
 (fp_line (start -1 -.7) (end -1 -.4) (stroke (width .1) (type default)) (layer "F.SilkS"))
 (pad "1" smd rect (at -.55 0) (size .5 1) (layers "F.Cu" "F.Mask" "F.Paste"))
 (pad "2" smd rect (at .55 0) (size .5 1) (layers "F.Cu" "F.Mask" "F.Paste"))
 (zone (net 0) (net_name "") (layer "F.Cu") (hatch edge .2)
  (connect_pads (clearance 0)) (min_thickness .01)
  (keepout (tracks allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed))
  (fill (thermal_gap .2) (thermal_bridge_width .2))
  (polygon (pts (xy -.85 -.55) (xy .85 -.55) (xy .85 .55) (xy -.85 .55))))
 (zone (net 0) (net_name "") (layer "F.Cu") (hatch edge .2)
  (connect_pads (clearance 0)) (min_thickness .01)
  (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))
  (fill (thermal_gap .2) (thermal_bridge_width .2))
  (polygon (pts (xy -.25 -.55) (xy .25 -.55) (xy .25 .55) (xy -.25 .55))))
)'''
(lib/(fpname+'.kicad_mod')).write_text(text+'\n')
table=O/'fp-lib-table';raw=table.read_text();idx=raw.rfind(')');table.write_text(raw[:idx]+' (lib (name "RehberVitalsCrystal") (type "KiCad") (uri "${KIPRJMOD}/RehberVitalsCrystal.pretty") (options "") (descr "NDK 1610 candidate"))\n'+raw[idx:])
sch=O/'health-hub.kicad_sch';doc=parse(sch.read_text());u=next(s for s in children(doc,'symbol') if any(v[1:3]==['Reference','Y1501'] for v in children(s,'property')))
for key,value in [('Value','NX1610SE / 32.768kHz / STD-MUD-6'),('Footprint','RehberVitalsCrystal:'+fpname),('Datasheet',url)]:next(v for v in children(u,'property') if v[1]==key)[2]=value
for key,value in [('Manufacturer','NDK / Nihon Dempa Kogyo'),('MPN','NX1610SE'),('Manufacturer_Specification','STD-MUD-6'),('Order_Identity','NX1610SE; 32.768 kHz; STD-MUD-6; -40..85C; CL6pF'),('Qualification','candidate; C0max1.85pF from catalog2003B; current datasheet omitsC0; deliveryspec/startup/drive/PCB fit unverified')]:u.append(['property',key,value,['at',*child(u,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
sch.write_text(emit(doc)+'\n')
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';run=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/'netlist.log').write_text(run.stdout+run.stderr);assert run.returncode==0,run.stderr
xml=E.parse(O/'netlist.xml').getroot();c=next(c for c in xml.findall('./components/comp') if c.get('ref')=='Y1501');nets={n.get('pin'):(net.get('name'),n.get('pinfunction'),n.get('pintype')) for net in xml.findall('./nets/net') for n in net.findall('node') if n.get('ref')=='Y1501'}
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);f=plugin.FootprintLoad(str(lib),fpname)
f.SetReference('Y1501');f.SetValue(c.findtext('value'));f.SetFPID(p.LIB_ID('RehberVitalsCrystal',fpname));f.SetPosition(p.VECTOR2I(p.FromMM(318),p.FromMM(145)));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
path=p.KIID_PATH();rootid=child(parse((O/(name+'.kicad_sch')).read_text()),'uuid')[1]
for uid in [rootid]+[v for v in c.find('sheetpath').get('tstamps').split('/') if v]+c.findtext('tstamps').split():path.push_back(p.KIID(uid))
f.SetPath(path)
for q in f.Pads():
 net,func,typ=nets[q.GetNumber()];q.SetNet(b.FindNet(net));q.SetPinFunction(func);q.SetPinType(typ)
tmp=O/'temporary-native.kicad_pcb';p.SaveBoard(str(tmp),b);raw=tmp.read_text();start=raw.index('\n\t(footprint "RehberVitalsCrystal:')+2;depth=0;quoted=False;escape=False
for i in range(start,len(raw)):
 ch=raw[i]
 if quoted:
  if escape:escape=False
  elif ch=='\\':escape=True
  elif ch=='"':quoted=False
 else:
  if ch=='"':quoted=True
  elif ch=='(':depth+=1
  elif ch==')':
   depth-=1
   if depth==0:end=i+1;break
newfp=raw[start:end];oldraw=(S/(old+'.kicad_pcb')).read_text();oldids={v[2]:v[1] for v in children(parse(oldraw),'net')};nativeids={v[1]:v[2] for v in children(parse(raw),'net')}
newfp=re.sub(r'\(net\s+(\d+)(?=[\s)])',lambda m:'(net '+(oldids[nativeids[m[1]]] if m[1]!='0' else '0'),newfp)
idx=oldraw.rfind(')');(O/(name+'.kicad_pcb')).write_text(oldraw[:idx]+'\n'+newfp+'\n'+oldraw[idx:]);tmp.unlink()
source=O/'sources';source.mkdir()
for src,dest in [('/tmp/rehber-nx1610se-current.pdf','NDKX01-00011-002.pdf'),('/tmp/rehber-nx1610se.pdf','NX1610SE-catalog2003B.pdf'),('/tmp/rehber-nx1610se-current-drawing.png','current-drawing-p4.png'),('/tmp/rehber-nx1610se-old-catalog.png','catalog2003B.png')]:shutil.copy2(src,source/dest)
review={'date':'2026-10-24','MPN':'NX1610SE','frequency_kHz':32.768,'manufacturer_specification':'STD-MUD-6','order_identity':'NX1610SE; 32.768 kHz; STD-MUD-6','current_datasheet_url':url,'catalog_url':'https://www.ndk.com/images/products/catalog/c_NX1610SE_e.pdf','hub_datasheet_url':'https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf','CL_pF':6,'ESR_max_kOhm':60,'C0_max_pF_catalog_only':1.85,'C0_current_datasheet_omitted':True,'size_max_mm':[1.7,1.1,.5],'recommended_Cu_mm':[.5,1.0],'Cu_centers_x_mm':[-.55,.55],'nominal_Cu_gap_mm':.6,'mask_margin_project_mm':.025,'paste_project_ratio':1,'visual_review_current_page4_and_catalog':True,'catalog_dimension_conflict':'catalog2003B drawing2.05x1.2x0.55 is not used; current document4/9 gives1.6x1.0x0.45 with tolerances','upper_bank_height_allocation_mm':.49,'fits_upper_bank':False,'max_height_excess_mm':.01,'physical_startup_drive_qualification':False,'delivery_spec_C0_confirmation_required':True,'source_SHA256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in source.iterdir()}}
(O/'source-review.json').write_text(json.dumps(review,indent=2)+'\n');print('Crystal candidate added outside body;354refs/354PCB expected. Native audit pending.')
