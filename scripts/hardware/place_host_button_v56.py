import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v56 host: SW201 (READ) moved beside SW202 (STOP) to the only screened free pusher column.

Same orientation (90 deg), same footprint/pad UUIDs/nets; GND pours refilled.
DRC/ratsnest are compared against the same kicad-cli run on the v53 source."""
from pathlib import Path
import json,shutil,subprocess
import pcbnew as p
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/upper-flex-clearance/host';O=R/'hardware/v10/research/host-button-relocation';H=O/'host';H.mkdir(parents=True,exist_ok=True)
old='rehber-v53-upper-flex';name='rehber-v56-read-button';screen=json.loads((O/'button-screen-0p6.json').read_text())
pick=next(r for r in screen['results']if r['ref']=='SW201')['best'][0];XY=pick['XY_mm'];assert pick['rotation_deg']==90 and not pick['case_shell_below_Z8p6']
for f in S.iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True)
 elif f.suffix in['.kicad_sch','.kicad_sym']or f.name in['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
source=S/(old+'.kicad_pcb');target=H/(name+'.kicad_pcb');b=p.LoadBoard(str(source))
f=next(q for q in b.GetFootprints()if q.GetReference()=='SW201');assert f.GetOrientationDegrees()==90
contract=lambda f:sorted((q.m_Uuid.AsString(),q.GetNumber(),q.GetNetname())for q in f.Pads())
before=contract(f);src_xy=[p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100]
f.SetPosition(p.VECTOR2I(p.FromMM(100+XY[0]),p.FromMM(100+XY[1])));assert contract(f)==before
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(target),b)
def drc(pcb,tag):
 out=O/(tag+'-drc.json');q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','drc','--all-track-errors','--schematic-parity','--format','json','-o',str(out),str(pcb)],capture_output=True,text=True,timeout=600);assert q.returncode==0,q.stderr
 j=json.loads(out.read_text());return j
a,c=drc(source,'v53'),drc(target,'v56')
def touches(j,ref):
 return [v for v in j['violations']if any(ref in(i.get('description')or'')for i in v['items'])]
key=lambda v:(v['type'],tuple(sorted(i['description']for i in v['items'])))
new=[v for v in c['violations']if key(v)not in{key(w)for w in a['violations']}]
report={'status':'V56_HOST_READ_BUTTON_MOVE_CANDIDATE','project':str(target.with_suffix('.kicad_pro').relative_to(R)),'SW201_from_XY_mm':[round(v,3)for v in src_xy],'SW201_to_XY_mm':XY,'rotation_deg':90,
 'pad_uuid_net_contract_unchanged':True,'only_footprint_moved':'SW201','GND_pours_refilled':True,
 'v53_DRC':len(a['violations']),'v56_DRC':len(c['violations']),'v53_unconnected':len(a.get('unconnected_items',[])),'v56_unconnected':len(c.get('unconnected_items',[])),
 'v56_DRC_touching_SW201':[(v['type'],v['description'])for v in touches(c,'SW201')],'violations_not_in_v53':[(v['type'],v['description'],[i['description']for i in v['items']])for v in new],
 'parity_issues_v53_v56':[len(a.get('schematic_parity',[])),len(c.get('schematic_parity',[]))],
 'pusher_column_halfwidth_mm':.6,'camera_gap_mm':pick['camera_gap_mm'],'case_opening_and_pusher_NOT_designed':True,'SW1_still_under_energy_card':True,'physical_test':False,'goal_complete':False,
 'source_sha256':{str(q.relative_to(R)):sha(q)for q in[Path(__file__),source,target,O/'button-screen-0p6.json']}}
(O/'host-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='source_sha256'},indent=2))
