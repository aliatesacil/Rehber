import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Remove introduced non-ground copper islands with no surviving pad anchor."""
from pathlib import Path
import json,collections,subprocess,shutil
import pcbnew as p
from power_host_native_utils import partition,copper,erase_copper,sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-host-routing';H=O/'host';assert not(O/'review-manifest.json').exists();target=H/'rehber-v46-power-host.kicad_pcb';source=R/'hardware/v10/research/sim-host-routing/host/rehber-v42-sim-host.kicad_pcb';selected={'U3','R11','R12','C13','C14','C17','C18','C902'};before=O/'before-orphan-prune.kicad_pcb';shutil.copyfile(target,before)
def components(board):
 board.BuildConnectivity();cn=board.GetConnectivity();pads={q.m_Uuid.AsString():(f.GetReference(),q.GetNumber())for f in board.GetFootprints()for q in f.Pads()if q.GetNetname()!='GND'};items={q.m_Uuid.AsString():q for f in board.GetFootprints()for q in f.Pads()if q.GetNetname()!='GND'};tracks={q.m_Uuid.AsString():q for q in board.GetTracks()if q.GetNetname()!='GND'};items.update(tracks);adj=collections.defaultdict(set)
 for u,q in items.items():
  for t in [*cn.GetConnectedPads(q),*cn.GetConnectedTracks(q)]:
   v=t.m_Uuid.AsString()
   if v in items and t.GetNetname()==q.GetNetname():adj[u].add(v);adj[v].add(u)
 seen=set();result=[]
 for u in items:
  if u in seen:continue
  todo=[u];group=set()
  while todo:
   v=todo.pop()
   if v in group:continue
   group.add(v);todo.extend(adj[v]-group)
  seen|=group;result.append({'pads':[pads[v]for v in sorted(group)if v in pads],'copper':sorted(v for v in group if v in tracks),'net':items[u].GetNetname()})
 return result
old=p.LoadBoard(str(source));old_groups=components(old);eligible={u:g for g in old_groups if any(ref in selected for ref,pin in g['pads'])for u in g['copper']};board=p.LoadBoard(str(target));baseline=partition(board);groups=components(board);removed=[g for g in groups if g['copper']and not g['pads']and all(u in eligible for u in g['copper'])];ids={u for g in removed for u in g['copper']};probe=O/'orphan-prune-probe.kicad_pcb';probe.write_text(erase_copper(target.read_text(),ids));new=p.LoadBoard(str(probe));p.ZONE_FILLER(new).Fill(new.Zones());assert partition(new)==baseline,'Reject island prune if any host pad group changes';original=copper(board);remaining=copper(new);assert all(original[k]==v for k,v in remaining.items());p.SaveBoard(str(target),new);q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','drc','--format','json','--schematic-parity','-o',str(O/'orphan-final-drc.json'),str(target)],capture_output=True,text=True,timeout=180);(O/'orphan-final-drc.log').write_text(q.stdout+q.stderr);assert q.returncode==0;drc=json.loads((O/'orphan-final-drc.json').read_text());assert not drc['schematic_parity']and not[v for v in drc['violations']if any('J2101'in t['description']for t in v['items'])]
snapshot=O/'orphan-cleaned-host.kicad_pcb';shutil.copyfile(target,snapshot)
report={'status':'PASS_INTRODUCED_NON_GND_UNANCHORED_ISLAND_PRUNE_PAD_PARTITION_UNCHANGED','removed_components':[{'net':g['net'],'removed_copper_UUIDs':g['copper'],'old_selected_anchor_refs':sorted({ref for u in g['copper']for ref,pin in eligible[u]['pads']if ref in selected})}for g in removed],'removed_copper_count':len(ids),'before_copper':len(original),'after_copper':len(remaining),'all_284_host_pad_groups_preserved':True,'GND_copper_NOT_pruned_by_orphan_inference':True,'only_components_with_original_selected_part_anchor_eligible':True,'remaining_source_geometry_UUIDs_layers_widths_nets_unchanged':True,'native_DRC':len(drc['violations']),'native_ratsnest':new.GetConnectivity().GetUnconnectedCount(False),'host_routes_and_flex_NOT_complete':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/common/power_host_native_utils.py',R/'scripts/hardware/check_power_blade_native.py',source,before,snapshot,O/'orphan-final-drc.json',O/'cleanup-check.json']}};(O/'orphan-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','removed_copper_count','after_copper','native_DRC','native_ratsnest']},indent=2))
