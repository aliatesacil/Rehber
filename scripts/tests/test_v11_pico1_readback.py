#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Deliberate missing part, altered net and displaced bulk must fail native audit."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,tempfile
from review_folder import select_review_folder
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--review-folder');args=ap.parse_args()
OUT=select_review_folder(ROOT,ROOT/'hardware/v10/research/pico1-candidate',args.review_folder)/'joint-placement'
cases=['missing_C202','C201_wrong_net','C201_displaced']
if args.review_folder in ('esim-mff2-placement','esim-mff2-group','service-pad-candidate','supervisor-drv-candidate'):cases+=['missing_C614','U604_wrong_net','U604_copper_keepout_disabled']
if args.review_folder=='supervisor-drv-candidate':cases+=['missing_C210','U202_wrong_VDD','U202_front_side']
source=OUT/'rehber-pico1-placement.kicad_pcb';before=hashlib.sha256(source.read_bytes()).hexdigest();results=[]
with tempfile.TemporaryDirectory(prefix='rehber-pico-readback-') as tmp:
 for case in cases:
  b=p.LoadBoard(str(source));fps={f.GetReference():f for f in b.GetFootprints()}
  if case=='missing_C202':b.DeleteNative(fps['C202'])
  elif case=='C201_wrong_net':next(v for v in fps['C201'].Pads() if v.GetNumber()=='1').SetNet(b.FindNet('GND'))
  elif case=='missing_C614':b.DeleteNative(fps['C614'])
  elif case=='U604_wrong_net':next(v for v in fps['U604'].Pads() if v.GetNumber()=='8').SetNet(b.FindNet('GND'))
  elif case=='U604_copper_keepout_disabled':next(iter(fps['U604'].Zones())).SetDoNotAllowCopperPour(False)
  elif case=='missing_C210':b.DeleteNative(fps['C210'])
  elif case=='U202_wrong_VDD':next(v for v in fps['U202'].Pads() if v.GetNumber()=='1').SetNet(b.FindNet('GND'))
  elif case=='U202_front_side':fps['U202'].Flip(fps['U202'].GetPosition(),False)
  else:fps['C201'].Move(p.VECTOR2I(p.FromMM(1),0))
  path=Path(tmp)/(case+'.kicad_pcb');p.SaveBoard(str(path),b)
  run=subprocess.run([sys.executable,str(ROOT/'scripts/hardware/check_v11_pico1_placement.py'),'--board',str(path),'--output',str(Path(tmp)/'check.json')]+(['--review-folder',args.review_folder] if args.review_folder else []),capture_output=True,text=True)
  assert run.returncode!=0 and 'AssertionError' in run.stderr,(case,run.stdout,run.stderr)
  results.append(dict(case=case,rejected=True,last_error=run.stderr.strip().splitlines()[-1]))
assert hashlib.sha256(source.read_bytes()).hexdigest()==before
(OUT/'negative-check.json').write_text(json.dumps(dict(scope=f'{len(cases)} intentional native corruptions rejected; original board unchanged',cases=results,board_sha256=before),indent=2)+'\n')
print(len(cases),'intentional native corruptions rejected; original board unchanged')
