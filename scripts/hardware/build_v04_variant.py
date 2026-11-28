#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Create the sealed-housing electrical assembly variant without changing v0.3."""
from pathlib import Path
import json,shutil,csv,re
import pcbnew as p
root=Path(__file__).resolve().parents[2];src=root/'hardware/v03';out=root/'hardware/v04';out.mkdir(exist_ok=True)
for folder in ['libraries','footprints','RehberV03.pretty']:shutil.copytree(src/folder,out/folder,dirs_exist_ok=True)
for name in ['sym-lib-table','fp-lib-table']:shutil.copy(src/name,out/name)
for path in src.glob('*.kicad_sch'):
 text=path.read_text().replace('rehber-v03','rehber-v04').replace('v0.3','v0.4').replace('0.3-draft','0.4-mechanical-draft')
 blocks=text.split('(symbol (lib_id ')
 for i in range(1,len(blocks)):
  if '(property "Reference" "R16"' in blocks[i]:blocks[i]=blocks[i].replace('3.09k 1%','4.12k 1%')
  if any(f'(property "Reference" "{r}"' in blocks[i] for r in ['SW2','SW3']):blocks[i]=blocks[i].replace('(dnp no)','(dnp yes)',1)
  if '(property "Reference" "J5"' in blocks[i]:blocks[i]=blocks[i].replace('5V adapter >=1A','Qi 5V input <=500mA')
 (out/path.name.replace('v03','v04')).write_text('(symbol (lib_id '.join(blocks))
b=p.LoadBoard(str(src/'rehber-v03.kicad_pcb'))
for f in b.GetFootprints():
 if f.GetReference()=='R16':f.SetValue('4.12k 1%')
 if f.GetReference() in ['SW2','SW3']:f.SetDNP(True)
 if f.GetReference()=='J5':f.SetValue('Qi 5V input <=500mA')
for t in b.GetDrawings():
 if isinstance(t,p.PCB_TEXT):t.SetText(t.GetText().replace('v0.3','v0.4'))
p.SaveBoard(str(out/'rehber-v04.kicad_pcb'),b)
pro=json.loads((src/'rehber-v03.kicad_pro').read_text());pro['meta']['filename']='rehber-v04.kicad_pro'
(out/'rehber-v04.kicad_pro').write_text(json.dumps(pro,indent=2))
shutil.copy(src/'rehber-v03.kicad_dru',out/'rehber-v04.kicad_dru')
parts=json.loads((src/'design.json').read_text())
for c in parts:
 if c['ref']=='R16':assert c['pins']=={'1':'CHG_ILIM','2':'GND'};c['value']='4.12k 1%'
 if c['ref'] in ['SW2','SW3']:c['dnp']=True;c['assembly_note']='Remote sealed-lid switch wired to same pads'
 if c['ref']=='J5':c['value']='Qi 5V input <=500mA'
(out/'design.json').write_text(json.dumps(parts,indent=2))
with (out/'bom.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['Reference','Part','Footprint','Assembly'])
 for c in parts:w.writerow([c['ref'],c['value'],c['footprint'],'DNP - remote switch' if c.get('dnp') else 'DRAFT'])
print('v0.4 electrical assembly variant: R16 4.12k; SW2/SW3 DNP; J5 Qi input. Board remains unrouted.')
