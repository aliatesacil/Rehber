import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v57 host: SW1 ship/wake button removed; BQ25628 QON left on its internal pull-up.

Decision: ship/shutdown exit by adapter plug-in (BQ25628 SLUSEG4C 8.3.9.2), firmware
hang recovery by the STM32 IWDG. One switch and one case opening fewer."""
from pathlib import Path
import json,re,shutil,subprocess
import pcbnew as p
from power_host_native_utils import sha
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/host-button-relocation/host';O=R/'hardware/v10/research/no-wake-button';H=O/'host';H.mkdir(parents=True,exist_ok=True)
old='rehber-v56-read-button';name='rehber-v57-two-buttons';cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for f in S.iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True)
 elif f.suffix in['.kicad_sch','.kicad_sym']or f.name in['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
sch=H/'power_charger.kicad_sch';lines=sch.read_text().split('\n')
def drop(pred,n):
 hit=[i for i,l in enumerate(lines)if pred(l)];assert len(hit)==n,(hit,n);return set(hit)
qon_wire=drop(lambda l:l.startswith('(wire (pts (xy 43.18 68.58) (xy 39.37 68.58))'),1)
qon_label=drop(lambda l:l.startswith('(global_label "CHG_QON" (shape input) (at 39.37 68.58 '),1)
sw=[i for i,l in enumerate(lines)if l.startswith('(symbol (lib_id "Switch:SW_Push") (at 327.65999999999997 157.48')];assert len(sw)==1;sw=sw[0]
end=sw;depth=0
while True:
 depth+=lines[end].count('(')-lines[end].count(')')
 if depth==0:break
 end+=1
assert any('"SW1"'in l for l in lines[sw:end+1])
sw_wires=drop(lambda l:l.startswith('(wire (pts (xy 322.58 157.48) (xy 318.77 157.48))')or l.startswith('(wire (pts (xy 332.74 157.48) (xy 336.55 157.48))'),2)
sw_labels=drop(lambda l:l.startswith('(global_label "CHG_QON" (shape input) (at 318.77 157.48 ')or l.startswith('(global_label "GND" (shape input) (at 336.55 157.48 '),2)
gone=qon_wire|qon_label|set(range(sw,end+1))|sw_wires|sw_labels;first=min(qon_wire)
out=[]
for i,l in enumerate(lines):
 if i==first:out.append(f'(no_connect (at 43.18 68.58) (uuid {ident("wake57/U1/QON/nc")}))')
 if i not in gone:out.append(l)
sch.write_text('\n'.join(out))
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));fs={f.GetReference():f for f in b.GetFootprints()};b.Remove(fs['SW1'])
pad=next(q for q in fs['U1'].Pads()if q.GetNumber()=='7');assert pad.GetNetname()=='CHG_QON'
nc=p.NETINFO_ITEM(b,'unconnected-(U1-QON-Pad7)');b.Add(nc);pad.SetNet(nc)
assert not any(t.GetNetname()=='CHG_QON'for t in b.GetTracks())
target=H/(name+'.kicad_pcb');p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(target),b)
def run(args,out):
 q=subprocess.run([cli,*args,'--format','json','-o',str(out)],capture_output=True,text=True,timeout=900);assert q.returncode==0,q.stderr;return json.loads(out.read_text())
erc={v:run(['sch','erc',str(d/(n+'.kicad_sch'))],O/(v+'-erc.json'))for v,d,n in[('v56',S,old),('v57',H,name)]}
drc={v:run(['pcb','drc','--schematic-parity','--all-track-errors',str(d/(n+'.kicad_pcb'))],O/(v+'-drc.json'))for v,d,n in[('v56',S,old),('v57',H,name)]}
ercn=lambda j:{s:sum(1 for sh in j['sheets']for v in sh['violations']if v['severity']==s)for s in['error','warning']}
report={'status':'V57_HOST_SW1_REMOVED','project':str(target.with_suffix('.kicad_pro').relative_to(R)),
 'decision':'SW1 removed: adapter plug-in exits ship/shutdown mode, STM32 IWDG recovers firmware hangs; QON internal 250k pull-up, no external part',
 'ERC_v56_v57':[ercn(erc['v56']),ercn(erc['v57'])],'DRC_v56_v57':[len(drc['v56']['violations']),len(drc['v57']['violations'])],
 'unconnected_v56_v57':[len(drc['v56'].get('unconnected_items',[])),len(drc['v57'].get('unconnected_items',[]))],
 'parity_v56_v57':[len(drc['v56'].get('schematic_parity',[])),len(drc['v57'].get('schematic_parity',[]))],
 'parity_v57':[(v['type'],v['description'])for v in drc['v57'].get('schematic_parity',[])],
 'energy_card_crossing_nets_after':13,'firmware_uses_QON_or_ship_mode':False,'physical_test':False,
 'source_sha256':{str(q.relative_to(R)):sha(q)for q in[Path(__file__),S/(old+'.kicad_pcb'),target,sch]}}
(O/'check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='source_sha256'},indent=2))
