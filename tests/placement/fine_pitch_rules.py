#!/usr/bin/env python3
"""Native DRC regression probes for the two intra-footprint exceptions."""
from pathlib import Path
import hashlib,json,shutil,subprocess,tempfile
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-edge-placement';S=B/'fine-pitch-candidate';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
cases=[('U201_limit','U201',.15,False,False,False),('U201_under','U201',.13,False,False,True),('U2_nominal','U2',.17,False,False,False),('U2_under','U2',.14,False,False,True),('other_footprint','U201',.17,True,False,True),('track','U201',.17,False,True,True),('edge','U201',.4,False,False,True)]
T=B/'core-fine-pitch-candidate'
for ext in ['.kicad_pro','.kicad_dru']:assert (S/('rehber-major-fine-pitch'+ext)).read_bytes()==(T/('rehber-core-fine-pitch'+ext)).read_bytes()
results=[]
with tempfile.TemporaryDirectory(prefix='rehber-drc-probes-') as td:
 for name,ref,gap,other,track,expected in cases:
  stem=Path(td)/name;b=p.BOARD();b.SetCopperLayerCount(2)
  for x1,y1,x2,y2 in [(0,0,20,0),(20,0,20,20),(20,20,0,20),(0,20,0,0)]:
   line=p.PCB_SHAPE();line.SetShape(p.SHAPE_T_SEGMENT);line.SetLayer(p.Edge_Cuts);line.SetStart(p.VECTOR2I(p.FromMM(x1),p.FromMM(y1)));line.SetEnd(p.VECTOR2I(p.FromMM(x2),p.FromMM(y2)));line.SetWidth(p.FromMM(.05));b.Add(line)
  nets=[]
  for i in range(2):n=p.NETINFO_ITEM(b,'TEST'+str(i));b.Add(n);nets.append(n)
  fp=p.FOOTPRINT(b);fp.SetReference(ref);b.Add(fp)
  x=.5+gap if name=='edge' else 8
  def pad(parent,num,px,net):
   a=p.PAD(parent);a.SetNumber(str(num));a.SetAttribute(p.PAD_ATTRIB_SMD);a.SetShape(p.PAD_SHAPE_RECT);a.SetSize(p.VECTOR2I(p.FromMM(1),p.FromMM(1)));layers=p.LSET();layers.AddLayer(p.F_Cu);a.SetLayerSet(layers);a.SetPosition(p.VECTOR2I(p.FromMM(px),p.FromMM(10)));a.SetNet(net);parent.Add(a)
  pad(fp,1,x,nets[0])
  if name!='edge':
   if track:
    t=p.PCB_TRACK(b);t.SetLayer(p.F_Cu);t.SetWidth(p.FromMM(.2));t.SetStart(p.VECTOR2I(p.FromMM(x+.5+gap+.1),p.FromMM(9.5)));t.SetEnd(p.VECTOR2I(p.FromMM(x+.5+gap+.1),p.FromMM(10.5)));t.SetNet(nets[1]);b.Add(t)
   else:
    second=fp
    if other:second=p.FOOTPRINT(b);second.SetReference('J999');b.Add(second)
    pad(second,2,x+1+gap,nets[1])
  p.SaveBoard(str(stem.with_suffix('.kicad_pcb')),b)
  for ext in ['.kicad_pro','.kicad_dru']:shutil.copyfile(S/('rehber-major-fine-pitch'+ext),stem.with_suffix(ext))
  report=stem.with_suffix('.json');run=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(report),str(stem.with_suffix('.kicad_pcb'))],capture_output=True,text=True);assert run.returncode==0,run.stderr
  d=json.loads(report.read_text());v=[q for q in d['violations'] if q['type'] in ['clearance','copper_edge_clearance']]
  assert bool(v)==expected,(name,v)
  results.append(dict(name=name,gap_mm=gap,expected_clearance_error=expected,observed=v))
files=[Path(__file__),S/'rehber-major-fine-pitch.kicad_pro',S/'rehber-major-fine-pitch.kicad_dru',T/'rehber-core-fine-pitch.kicad_pro',T/'rehber-core-fine-pitch.kicad_dru']
(B/'reports/fine-pitch-probes.json').write_text(json.dumps(dict(status='PASS',native_kicad_version=p.Version(),cases=results,source_sha256={str(f.relative_to(R)):sha(f) for f in files}),indent=2)+'\n')
print('PASS: seven native DRC boundary/scope probes; other parts, tracks and edge rule retained.')
