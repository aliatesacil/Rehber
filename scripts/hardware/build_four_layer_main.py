import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Remove only unused inner copper layers; preserve occupied copper by mapping."""
from pathlib import Path
import os,json,hashlib,shutil,re,subprocess,copy
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-four-main-'+k.lower())
from kicad_sexpr import parse,child,children
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/thin-fixed-main';O=R/'hardware/v10/research/four-layer-thin-main';O.mkdir(exist_ok=True);assert (S/'review-manifest.json').exists() and not(O/'review-manifest.json').exists();old='rehber-v29-thin-main';name='rehber-v30-four-layer-main';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();sources={Path(__file__),R/'scripts/common/kicad_sexpr.py',S/(old+'.kicad_pcb')}
source=p.LoadBoard(str(S/(old+'.kicad_pcb')));assert source.GetCopperLayerCount()==6
removed={p.In2_Cu,p.In3_Cu};assert not [t for t in source.GetTracks() if t.GetLayer() in removed]
for z in source.Zones():
 if not z.GetIsRuleArea():assert not any(z.IsOnLayer(l) for l in removed)
all_layers='"F.Cu" "B.Cu" "In1.Cu" "In2.Cu" "In3.Cu" "In4.Cu"';remaining_layers='"F.Cu" "B.Cu" "In1.Cu" "In4.Cu"'
changed_libraries=[]
for f in S.iterdir():
 if f.is_dir() and (f.name.endswith('.pretty') or f.name=='project-libraries'):
  shutil.copytree(f,O/f.name,dirs_exist_ok=True);sources|={q for q in f.rglob('*') if q.is_file()}
  for q in (O/f.name).rglob('*.kicad_mod'):
   raw=q.read_text()
   if all_layers in raw:
    raw=raw.replace(all_layers,remaining_layers).replace('"In4.Cu"','"In2.Cu"');q.write_text(raw);changed_libraries.append(str(q.relative_to(O)))
 elif f.suffix in ['.kicad_sch','.kicad_sym'] or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:
  (O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name));sources.add(f)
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
   if depth==3:start=i
  elif ch==')':
   if depth==3:yield start,i+1,raw[start:i+1]
   depth-=1
raw=(S/(old+'.kicad_pcb')).read_text();oldstack=[(a,b,t) for a,b,t in blocks(raw) if t.startswith('(stackup')];assert len(oldstack)==1;a,b,_=oldstack[0];raw=raw[:a]+raw[b:]
for number,layer in [(6,'In2.Cu'),(8,'In3.Cu')]:
 raw,count=re.subn(r'\('+str(number)+r' "'+layer+r'" signal\)\s*','',raw,count=1);assert count==1
raw=raw.replace(all_layers,remaining_layers);assert '"In2.Cu"' not in raw and '"In3.Cu"' not in raw
raw,count=re.subn(r'\(10 "In4.Cu" signal\)',r'(6 "In4.Cu" signal)',raw,count=1);assert count==1;raw=raw.replace('"In4.Cu"','"In2.Cu"')
layers=[('F.Mask','Top Solder Mask',.01),('F.Cu','copper',.035),('dielectric 1','prepreg',.06),('In1.Cu','copper',.018),('dielectric 2','core',.154),('In2.Cu','copper',.018),('dielectric 3','prepreg',.06),('B.Cu','copper',.035),('B.Mask','Bottom Solder Mask',.01)];assert abs(sum(q[2] for q in layers)-.4)<1e-12
stack='(stackup\n'+'\n'.join('(layer "'+ln+'"(type "'+kind+'")(thickness '+str(t)+')'+('(material "UNQUALIFIED_DIELECTRIC")' if ln.startswith('dielectric') else '')+')' for ln,kind,t in layers)+'\n(dielectric_constraints no))';raw=raw.replace('(setup','(setup\n'+stack,1);target=O/(name+'.kicad_pcb');target.write_text(raw)
board=p.LoadBoard(str(target));assert board.GetCopperLayerCount()==4 and len(list(board.GetFootprints()))==295 and board.GetDesignSettings().GetBoardThickness()==400000
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)])]:
 proc=subprocess.run([cli,*args],capture_output=True,text=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr);assert proc.returncode==0,(label,proc.stdout,proc.stderr)
report={'status':'FOUR_COPPER_LAYER0P4MM295REF_CANDIDATE_BUILT','removed_original_empty_inner_layers':['In2.Cu','In3.Cu'],'occupied_layer_mapping':{'F.Cu':'F.Cu','In1.Cu':'In1.Cu','In4.Cu':'In2.Cu','B.Cu':'B.Cu'},'footprint_keepout_lists_restricted_to_remaining_layers_not_deleted':True,'changed_local_keepout_libraries':sorted(changed_libraries),'physical_layers':[{'name':ln,'type':kind,'thickness_mm':t} for ln,kind,t in layers],'nominal_outer_sum_mm':.4,'manufacturer_finished_thickness_and_material_not_approved':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sorted(sources)}}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
