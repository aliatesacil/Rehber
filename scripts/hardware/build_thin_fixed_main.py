import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Unqualified6layer0.4mm stack candidate;295refs/routing unchanged."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,re
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-thin-main-'+k.lower())
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/health-host-main';O=R/'hardware/v10/research/thin-fixed-main';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage';old='rehber-v28-health-host-main';name='rehber-v29-thin-main';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();sources={Path(__file__),S/(old+'.kicad_pcb')}
for f in S.iterdir():
 if f.is_dir() and (f.name.endswith('.pretty') or f.name=='project-libraries'):
  shutil.copytree(f,O/f.name,dirs_exist_ok=True);sources|={q for q in f.rglob('*') if q.is_file()}
 elif f.suffix in ['.kicad_sch','.kicad_sym'] or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:
  (O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name));sources.add(f)
raw=(S/(old+'.kicad_pcb')).read_text();assert '(stackup' not in raw
raw,count=re.subn(r'(\(general\s*\(thickness\s+)0\.6(\))',r'\g<1>0.4\2',raw,count=1);assert count==1
# Explicit nominal sum0.400mm including mask; copper/dielectric-only0.380.
# This is an engineering proposal, not a supplier-approved layer construction.
layers=[{'name':'F.Mask','type':'Top Solder Mask','thickness_mm':.01}]
for i,cu in enumerate(['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']):
 layers.append({'name':cu,'type':'copper','thickness_mm':.035 if i in [0,5] else .018})
 if i<5:layers.append({'name':'dielectric '+str(i+1),'type':'core' if i==2 else 'prepreg','thickness_mm':.0476,'material':'UNQUALIFIED_DIELECTRIC'})
layers.append({'name':'B.Mask','type':'Bottom Solder Mask','thickness_mm':.01});assert abs(sum(q['thickness_mm'] for q in layers)-.4)<1e-12
stack=['(stackup']
for q in layers:stack.append('(layer "'+q['name']+'" (type "'+q['type']+'") (thickness '+str(q['thickness_mm'])+')'+(' (material "'+q['material']+'")' if 'material' in q else '')+')')
stack.append('(dielectric_constraints no))');raw=raw.replace('(setup','(setup\n'+'\n'.join(stack),1);target=O/(name+'.kicad_pcb');target.write_text(raw)
board=p.LoadBoard(str(target));assert board.GetCopperLayerCount()==6 and board.GetDesignSettings().GetBoardThickness()==400000 and len(list(board.GetFootprints()))==295
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(target)])]:
 proc=subprocess.run([cli,*args],capture_output=True,text=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr);assert proc.returncode==0,(label,proc.stdout,proc.stderr)
spec={'status':'NOMINAL_STACK_PROPOSAL_NOT_SUPPLIER_APPROVED','native_general_thickness_mm':.4,'layers':layers,'all_layer_thickness_sum_mm':sum(q['thickness_mm'] for q in layers),'copper_dielectric_only_sum_mm':.38,'six_copper_layers_unchanged':True,'dielectric_material_Dk_loss_tangent_and_process_unknown':True,'no_controlled_impedance_or_via_fabrication_claim':True,'outer_thickness_tolerance_project_sensitivity_mm':.04,'tolerance_not_manufacturer_guarantee':True,'stack_geometry_safety_and_strength_unqualified':True,'source_format':'https://dev-docs.kicad.org/en/file-formats/sexpr-pcb/','physical_test':False,'goal_complete':False};(O/'stackup-proposal.json').write_text(json.dumps(spec,indent=2)+'\n')
report={'status':'NATIVE295_6LAYER0P4MM_THICKNESS_CANDIDATE_BUILT','all295_parts_and_copper_retained':True,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sorted(sources)},'physical_test':False,'goal_complete':False};(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
