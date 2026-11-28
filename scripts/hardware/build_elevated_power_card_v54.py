import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native standalone placement prototype; source host is NOT migrated."""
from pathlib import Path
import json,shutil,subprocess,re
import pcbnew as p
from power_host_native_utils import sha
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/elevated-power-card';H=O/'card';H.mkdir(exist_ok=True);S=R/'hardware/v10/research/upper-flex-clearance/host';old='rehber-v53-upper-flex';name='rehber-v54-elevated-power';plan=json.loads((O/'packing-plan.json').read_text());assert plan['status']in['OPTIMAL','FEASIBLE']and len(plan['placements'])==30
for f,h in plan['source_sha256'].items():assert sha(R/f)==h,f
for f in S.iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True)
 elif f.suffix=='.kicad_sym'or f.name in['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
source=S/(old+'.kicad_pcb');a=p.LoadBoard(str(source));af={f.GetReference():f for f in a.GetFootprints()};b=p.BOARD();b.SetCopperLayerCount(4);b.GetDesignSettings().SetBoardThickness(p.FromMM(.6))
netnames={q.GetNetname()for ref in plan['refs']for q in af[ref].Pads()if q.GetNetname()}
for net in sorted(netnames):b.Add(p.NETINFO_ITEM(b,net))
for ref,s in plan['placements'].items():
 f=af[ref].Duplicate();f.m_Uuid.Clone(af[ref].m_Uuid)
 # Duplicate() mints fresh pad UUIDs; restore the source identities in pad order.
 for q,src in zip(f.Pads(),af[ref].Pads()):q.m_Uuid.Clone(src.m_Uuid)
 b.Add(f)
 target=p.F_Cu if s['side']=='F'else p.B_Cu
 if f.GetLayer()!=target:f.Flip(f.GetPosition(),False)
 f.SetOrientationDegrees(s['angle']);f.SetPosition(p.VECTOR2I(p.FromMM(100+s['XY_mm'][0]),p.FromMM(100+s['XY_mm'][1])))
 for q in f.Pads():q.SetNet(b.FindNet(q.GetNetname()))if q.GetNetname()else q.SetNetCode(0)
for i,(a0,c)in enumerate(zip(plan['board_outline_world_mm'],plan['board_outline_world_mm'][1:]+plan['board_outline_world_mm'][:1])):
 q=p.PCB_SHAPE();q.m_Uuid.Clone(p.KIID(ident('energy54/edge/'+str(i))));q.SetShape(p.SHAPE_T_SEGMENT);q.SetLayer(p.Edge_Cuts);q.SetStart(p.VECTOR2I(p.FromMM(100+a0[0]),p.FromMM(100+a0[1])));q.SetEnd(p.VECTOR2I(p.FromMM(100+c[0]),p.FromMM(100+c[1])));q.SetWidth(p.FromMM(.05));b.Add(q)
# Future port envelopes are drawing reservations, not invented connector pads.
for side,obs in plan['obstacles_world_mm'].items():
 for label,(x,y,X,Y)in obs:
  if 'port'not in label:continue
  for j,(aa,cc)in enumerate(zip([(x,y),(X,y),(X,Y),(x,Y)],[(X,y),(X,Y),(x,Y),(x,y)])):
   q=p.PCB_SHAPE();q.m_Uuid.Clone(p.KIID(ident('energy54/port/'+side+label+str(j))));q.SetShape(p.SHAPE_T_SEGMENT);q.SetLayer(p.Dwgs_User);q.SetStart(p.VECTOR2I(p.FromMM(100+aa[0]),p.FromMM(100+aa[1])));q.SetEnd(p.VECTOR2I(p.FromMM(100+cc[0]),p.FromMM(100+cc[1])));q.SetWidth(p.FromMM(.05));b.Add(q)
target=H/(name+'.kicad_pcb');p.SaveBoard(str(target),b)
# Explicit four-layer 1+2+1 placeholder stack, not a fabricated stack approval.
raw=target.read_text();source_raw=source.read_text();start=source_raw.index('(stackup');depth=0;quoted=False;escape=False;end=None
for i in range(start,len(source_raw)):
 ch=source_raw[i]
 if quoted:
  if escape:escape=False
  elif ch=='\\':escape=True
  elif ch=='"':quoted=False
 elif ch=='"':quoted=True
 elif ch=='(':depth+=1
 elif ch==')':
  depth-=1
  if depth==0:end=i+1;break
stack=source_raw[start:end].replace('(thickness 0.154)','(thickness 0.354)')
assert '(stackup'not in raw
raw=raw.replace('(setup','(setup\n'+stack,1);target.write_text(raw);b=p.LoadBoard(str(target));assert b
bf={f.GetReference():f for f in b.GetFootprints()};assert set(bf)==set(plan['refs'])
contracts=lambda f:{q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType(),q.GetShape(),q.GetSize().x,q.GetSize().y)for q in f.Pads()}
for ref in bf:
 assert contracts(af[ref])==contracts(bf[ref]),ref
 assert af[ref].GetFPID().GetUniStringLibId()==bf[ref].GetFPID().GetUniStringLibId()and af[ref].GetValue()==bf[ref].GetValue(),ref
 assert {q.GetName():q.GetText()for q in af[ref].GetFields()}=={q.GetName():q.GetText()for q in bf[ref].GetFields()},ref
assert len(b.GetTracks())==0
q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','drc','--all-track-errors','--format','json','-o',str(O/'native-drc.json'),str(target)],capture_output=True,text=True,timeout=180);(O/'drc.log').write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
j=json.loads((O/'native-drc.json').read_text());report={'status':'STANDALONE30PART_PLACEMENT_PROTOTYPE_NOT_HOST_MIGRATION','project':str(target.with_suffix('.kicad_pro').relative_to(R)),'source_host_unchanged':True,'all30_original_component_fields_FPID_values_padUUID_net_shape_contracts_exact':True,'native_refs_pads_copper':[len(bf),sum(len(list(f.Pads()))for f in bf.values()),len(b.GetTracks())],'native_DRC':len(j['violations']),'native_ratsnest':b.GetConnectivity().GetUnconnectedCount(False),'schematic_or_ERC_or_parity_NOT_claimed':True,'source_host31parts_NOT_removed':False,'source_host30parts_NOT_removed':True,'parts_are_NOT_additional_assembled_BOM':True,'all_routes_and_actual_ports_NOT_done':True,'stack_06mm_NOT_manufacturer_approved':True,'body_datum_B_F_mm':plan['nominal_B_F_Z_mm'],'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in[source,target,O/'packing-plan.json',O/'partition-plan.json',O/'native-drc.json',Path(__file__).resolve()]}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='source_sha256'},indent=2));assert not j['violations'],[(q['type'],q['description'])for q in j['violations']]
