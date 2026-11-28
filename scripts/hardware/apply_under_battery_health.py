import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-health-apply-'+k.lower())
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/under-battery-health';assert not(O/'review-manifest.json').exists(),'Frozen stage';name='rehber-under-battery-health';b=p.LoadBoard(str(O/'seed.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
for q in json.loads((O/'placement.json').read_text())['placements']:
 f=fps[q['ref']];f.SetOrientationDegrees(q['rotation_deg']);bb=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==p.B_CrtYd];left=min(v.GetLeft() for v in bb);top=min(v.GetTop() for v in bb);f.Move(p.VECTOR2I(q['x']*1000-left,q['y']*1000-top))
for a,z in [((0,0),(17,0)),((17,0),(17,25)),((17,25),(0,25)),((0,25),(0,0))]:
 d=p.PCB_SHAPE(b);d.SetShape(p.SHAPE_T_SEGMENT);d.SetStart(p.VECTOR2I(p.FromMM(a[0]),p.FromMM(a[1])));d.SetEnd(p.VECTOR2I(p.FromMM(z[0]),p.FromMM(z[1])));d.SetLayer(p.Edge_Cuts);d.SetWidth(p.FromMM(.05));b.Add(d)
p.SaveBoard(str(O/(name+'.kicad_pcb')),b);cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(O/(name+'.kicad_pcb'))])]:
 proc=subprocess.run([cli,*args],capture_output=True,text=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr);assert proc.returncode==0,(label,proc.stdout,proc.stderr)
print('APPLIED45_NATIVE_B')
