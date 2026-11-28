import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Add the LIS2DW12 project land candidate without rewriting prior PCB objects."""
from pathlib import Path
import os, shutil, re, json, hashlib, subprocess, xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']: os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-motion-land-'+k.lower())
from kicad_sexpr import parse, child, children
import pcbnew as p
R=Path(__file__).resolve().parents[2]
S=R/'hardware/v10/research/wrist-vitals/rail-sense'
O=S.parent/'motion-footprint'
old='rehber-v22-health-sense'; name='rehber-v23-health-motion-land'
assert not O.exists(), 'Stage already exists; do not overwrite reviewed artifacts'
O.mkdir()
for f in S.iterdir():
 if f.is_dir() and f.name not in ['sources','preview']: shutil.copytree(f,O/f.name)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru'] or f.name in ['fp-lib-table','sym-lib-table']:
  (O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
lib=O/'RehberVitalsMotion.pretty'; lib.mkdir()
fpname='LIS2DW12_LGA12_PROJECT_CANDIDATE'
# Top view: DS11811Rev9 Fig18 is bottom view and is mirrored horizontally here.
lands=[(1,-.7625,-.75,.375,.35),(2,-.7625,-.25,.375,.35),
 (3,-.7625,.25,.375,.35),(4,-.7625,.75,.375,.35),
 (5,-.25,.7625,.35,.375),(6,.25,.7625,.35,.375),
 (7,.7625,.75,.375,.35),(8,.7625,.25,.375,.35),
 (9,.7625,-.25,.375,.35),(10,.7625,-.75,.375,.35),
 (11,.25,-.7625,.35,.375),(12,-.25,-.7625,.35,.375)]
text=f'''(footprint "{fpname}" (version 20241229) (generator "rehber_project")
 (layer "F.Cu") (descr "LIS2DW12 DS11811 Rev9 Fig18; project Cu/paste candidate, not qualified")
 (attr smd) (solder_mask_margin 0.025)
 (property "Reference" "REF**" (at 0 -1.6) (layer "F.SilkS") (effects (font (size .7 .7) (thickness .1))))
 (property "Value" "LIS2DW12TR" (at 0 1.6) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))
 (fp_rect (start -1 -1) (end 1 1) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))
 (fp_rect (start -1.3 -1.3) (end 1.3 1.3) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))
 (fp_circle (center -1.25 -1.25) (end -1.15 -1.25) (stroke (width .10) (type default)) (fill none) (layer "F.SilkS"))
'''
for num,x,y,w,h in lands:
 text+=f' (pad "{num}" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Mask"))\n'
 # Project 80% aperture area, independent paste primitive at the same centroid.
 text+=f' (pad "" smd rect (at {x} {y}) (size {w*(.8**.5):.9f} {h*(.8**.5):.9f}) (layers "F.Paste"))\n'
text+=')\n'; (lib/(fpname+'.kicad_mod')).write_text(text)
table=O/'fp-lib-table';t=table.read_text();at=t.rfind(')')
t=t[:at]+' (lib (name "RehberVitalsMotion") (type "KiCad") (uri "${KIPRJMOD}/RehberVitalsMotion.pretty") (options "") (descr "Project LIS2DW12 candidate"))\n'+t[at:];table.write_text(t)
sch=O/'health-motion.kicad_sch';doc=parse(sch.read_text())
u=next(s for s in children(doc,'symbol') if any(v[1:3]==['Reference','U1561'] for v in children(s,'property')))
foot=next(v for v in children(u,'property') if v[1]=='Footprint');assert foot[2]==''
foot[2]='RehberVitalsMotion:'+fpname
from kicad_sexpr import emit
sch.write_text(emit(doc)+'\n')
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
run=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True)
(O/'netlist.log').write_text(run.stdout+run.stderr);assert run.returncode==0,run.stderr
xml=E.parse(O/'netlist.xml').getroot();comp=next(c for c in xml.findall('./components/comp') if c.get('ref')=='U1561')
nets={n.get('pin'):(net.get('name'),n.get('pinfunction'),n.get('pintype')) for net in xml.findall('./nets/net') for n in net.findall('node') if n.get('ref')=='U1561'}
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));prior_names={n.GetNetname() for n in b.GetNetInfo().NetsByNetcode().values()}
for net,_,_ in nets.values():
 if net not in prior_names:b.Add(p.NETINFO_ITEM(b,net));prior_names.add(net)
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);f=plugin.FootprintLoad(str(lib),fpname)
f.SetReference('U1561');f.SetValue(comp.findtext('value'));f.SetFPID(p.LIB_ID('RehberVitalsMotion',fpname));f.SetPosition(p.VECTOR2I(p.FromMM(310),p.FromMM(145)))
f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
path=p.KIID_PATH();rootid=child(parse((O/(name+'.kicad_sch')).read_text()),'uuid')[1]
for uid in [rootid]+[s for s in comp.find('sheetpath').get('tstamps').split('/') if s]+comp.findtext('tstamps').split():path.push_back(p.KIID(uid))
f.SetPath(path)
for pad in f.Pads():
 if pad.GetNumber():
  net,func,typ=nets[pad.GetNumber()];pad.SetNet(b.FindNet(net));pad.SetPinFunction(func or '');pad.SetPinType(typ or '')
tmp=O/'native-temporary.kicad_pcb';p.SaveBoard(str(tmp),b)
# Extract one valid native footprint by parenthesis depth, respecting strings.
raw=tmp.read_text();start=raw.index('\n\t(footprint "RehberVitalsMotion:')+2
depth=0;quoted=False;escape=False;end=None
for i in range(start,len(raw)):
 c=raw[i]
 if quoted:
  if escape:escape=False
  elif c=='\\':escape=True
  elif c=='"':quoted=False
 else:
  if c=='"':quoted=True
  elif c=='(':depth+=1
  elif c==')':
   depth-=1
   if depth==0:end=i+1;break
assert end
newfp=raw[start:end];oldraw=(S/(old+'.kicad_pcb')).read_text();oldids={n[2]:int(n[1]) for n in children(parse(oldraw),'net')};nativeids={int(n[1]):n[2] for n in children(parse(raw),'net')}
extra=sorted(set(nets[i][0] for i in nets)-oldids.keys());ids={**oldids,**{n:max(oldids.values())+1+i for i,n in enumerate(extra)}}
newfp=re.sub(r'\(net\s+(\d+)(?=[\s)])',lambda m:'(net '+str(ids[nativeids[int(m[1])]]),newfp)
tail='\n'+''.join(f' (net {ids[n]} {json.dumps(n)})\n' for n in extra)+newfp+'\n'
idx=oldraw.rfind(')');(O/(name+'.kicad_pcb')).write_text(oldraw[:idx]+tail+oldraw[idx:]);tmp.unlink()
source=Path('/tmp/rehber-lis2dw12-rev9.pdf')
(O/'source-review.json').write_text(json.dumps({'primary':'https://www.st.com/resource/en/datasheet/lis2dw12.pdf','downloaded_mirror':'https://www.axtekic.com/web/uploads/file/20260307/iyU19R8277Bw0M7738BfZ2Ra7jA0o6gJ.pdf','document':'DS11811 Rev9 September2024 Figure18 DM00170568_7 page56; pin Table1 page4','mirror_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'visual_review':True,'top_view_mirrors_bottom':True,'Cu_dimensions_project_choice_not_ST_recommendation':True,'Cu_radial_tangential_mm':[.375,.35],'paste_area_fraction':.8,'mask_expansion_mm':.025,'minimum_nominal_adjacent_Cu_gap_mm':.15,'rules_unchanged':True,'assembly_and_fabrication_qualified':False,'physical_test':False},indent=2)+'\n')
print('New candidate created; old PCB text retained, U1561 staged outside body. Native audit required.')
