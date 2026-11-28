import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Separate legacy camera46 from fixed main; no fit credit or routing claim."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-split-main-'+k.lower())
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/serial-bridge-host-circuit';M=R/'hardware/v10/research/compact-moving-camera';O=R/'hardware/v10/research/split-camera-main';O.mkdir(exist_ok=True)
assert not (O/'review-manifest.json').exists(),'Frozen stage'
old='rehber-v26-serial-bridge-host';name='rehber-v27-split-camera-main';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
source=E.parse(S/'netlist.xml').getroot();moving=E.parse(M/'netlist.xml').getroot()
cams={c.get('ref') for c in source.findall('./components/comp') if 'camera_' in c.find('sheetpath').get('names')}
assert len(cams)==46 and cams<={c.get('ref') for c in moving.findall('./components/comp')}
pages={c.find('sheetpath').get('names').strip('/').split('/')[-1]+'.kicad_sch' for c in source.findall('./components/comp') if c.get('ref') in cams};assert len(pages)==6
sources={Path(__file__),S/'netlist.xml',S/(old+'.kicad_pcb'),M/'netlist.xml'}
for f in S.iterdir():
 if f.is_dir() and f.name not in ['preview','sources']:
  # Only actual project libraries, never unrelated evidence directories.
  if f.name.endswith('.pretty') or f.name=='project-libraries':
   shutil.copytree(f,O/f.name,dirs_exist_ok=True);sources|={v for v in f.rglob('*') if v.is_file()}
 elif f.suffix in ['.kicad_sch','.kicad_sym'] or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:
  if f.name in pages:continue
  dst=O/f.name.replace(old,name);dst.write_text(f.read_text().replace(old,name));sources.add(f)
# Preserve all other root bytes. Locate only top-level sheet expressions with
# a lexer that observes strings/escapes; no naive regex parentheses matching.
def top_expressions(raw):
 depth=0;quoted=False;escaped=False;start=None
 for i,c in enumerate(raw):
  if quoted:
   if escaped:escaped=False
   elif c=='\\':escaped=True
   elif c=='"':quoted=False
   continue
  if c=='"':quoted=True
  elif c=='(':
   depth+=1
   if depth==2:start=i
  elif c==')':
   if depth==2:yield start,i+1,raw[start:i+1]
   depth-=1
 assert depth==0 and not quoted
root=O/(name+'.kicad_sch');raw=root.read_text();cuts=[]
for a,b,t in top_expressions(raw):
 if t.startswith('(sheet\n') or t.startswith('(sheet '):
  if any('"'+v+'"' in t for v in pages):cuts.append((a,b))
assert len(cuts)==6
for a,b in reversed(cuts):raw=raw[:a]+raw[b:]
root.write_text(raw)
raw=(S/(old+'.kicad_pcb')).read_text();cuts=[]
for a,b,t in top_expressions(raw):
 if t.startswith('(footprint '):
  if any('(property "Reference" "'+ref+'"' in t for ref in cams):cuts.append((a,b))
assert len(cuts)==46
for a,b in reversed(cuts):raw=raw[:a]+raw[b:]
(O/(name+'.kicad_pcb')).write_text(raw)
board=p.LoadBoard(str(O/(name+'.kicad_pcb')));assert len(list(board.GetFootprints()))==338
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(root)]),('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(root)]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(O/(name+'.kicad_pcb'))])]:
 proc=subprocess.run([cli,*args],text=True,capture_output=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr);assert proc.returncode==0,(label,proc.stdout,proc.stderr)
report={'status':'FIXED_MAIN_338REF_CAMERA46_MIGRATED_TO_SEPARATE_MOVING65','removed_from_fixed_not_from_product':sorted(cams),'removed_root_pages':sorted(pages),'parent_fixed_refs':384,'candidate_fixed_refs':338,'moving_refs':65,'total_board_refs_excluding_camera_module_internal_BOM':403,'no_cutout_or_part_relocation_or_routing_done':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sorted(sources)}}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
