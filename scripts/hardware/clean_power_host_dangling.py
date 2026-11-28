import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Prune only new native dangling warnings, with exact filled-pad partition protection."""
from pathlib import Path
import json,subprocess,shutil,collections
import pcbnew as p
from power_host_native_utils import sha,partition,erase_copper,copper
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/merged-power-host';O=R/'hardware/v10/research/power-host-routing';H=O/'host';assert not(O/'review-manifest.json').exists();target=H/'rehber-v46-power-host.kicad_pcb';before=O/'before-cleanup.kicad_pcb';shutil.copyfile(target,before);old=p.LoadBoard(str(before));original_partition=partition(old);source_copper=copper(old);baseline=S/'source-refilled-drc.json';legacy=json.loads(baseline.read_text());legacy_ids={(v['type'],t['uuid'])for v in legacy['violations']if v['type']in ['track_dangling','via_dangling']for t in v['items']};cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';rounds=[];removed=[]
def drc(label):
 f=O/(label+'.json');q=subprocess.run([cli,'pcb','drc','--format','json','--schematic-parity','-o',str(f),str(target)],capture_output=True,text=True,timeout=180);f.with_suffix('.log').write_text(q.stdout+q.stderr);assert q.returncode==0;return json.loads(f.read_text())
initial=drc('initial-drc');assert len(initial['violations'])==366
for step in range(200):
 v=drc('cleanup-current-drc');pending=[q for q in v['violations']if q['type']in ['track_dangling','via_dangling']and any((q['type'],t['uuid'])not in legacy_ids for t in q['items'])]
 if not pending:break
 ids={t['uuid']for q in pending for t in q['items']if(q['type'],t['uuid'])not in legacy_ids};assert ids<=source_copper.keys();probe=O/'cleanup-probe.kicad_pcb';probe.write_text(erase_copper(target.read_text(),ids));new=p.LoadBoard(str(probe));p.ZONE_FILLER(new).Fill(new.Zones());actual=partition(new)
 if actual!=original_partition:
  report={'status':'REJECTED_CLEANUP_CHANGED_FILLED_PAD_PARTITION','round':step,'attempted_ids':sorted(ids),'changed_nets':[n for n in original_partition.keys()|actual.keys()if original_partition.get(n)!=actual.get(n)],'no_mutation_accepted':True};(O/'cleanup-rejection.json').write_text(json.dumps(report,indent=2)+'\n');raise AssertionError(report)
 p.SaveBoard(str(target),new);rows=[{'uuid':u,'geometry':source_copper[u]}for u in sorted(ids)];removed.extend(rows);rounds.append({'round':step,'native_dangling_items_removed':len(ids),'remaining_copper':len(new.GetTracks()),'all_host_pad_net_groups_preserved':True});print(rounds[-1],flush=True)
else:raise AssertionError('Cleanup iteration limit, do not claim complete')
final=drc('cleanup-final-drc');new=p.LoadBoard(str(target));nc=copper(new);assert all(source_copper[k]==v for k,v in nc.items())and partition(new)==original_partition;assert not final['schematic_parity'];assert not[v for v in final['violations']if any('J2101'in t['description']for t in v['items'])]
snapshot=O/'cleaned-host.kicad_pcb';shutil.copyfile(target,snapshot)
report={'status':'PASS_NEW_DANGLING_PRUNE_WITH_EXACT_HOST_PAD_PARTITION_PRESERVED_NOT_COMPLETE_LAYOUT','rounds':rounds,'removed_source_copper':removed,'source_copper_count':len(source_copper),'remaining_source_copper_count':len(nc),'new_copper_added':0,'all_remaining_source_UUIDs_widths_layers_and_nets_unchanged':True,'all_284_host_footprints_and_pad_groups_preserved':True,'source_native_violations':len(initial['violations']),'final_native_violations':len(final['violations']),'source_native_ratsnest':old.GetConnectivity().GetUnconnectedCount(False),'final_native_ratsnest':new.GetConnectivity().GetUnconnectedCount(False),'final_new_dangling_warnings':0,'final_violation_types':collections.Counter(q['type']for q in final['violations']),'new_host_port_selected_DRC':0,'host_routes_flex_and_full_body_NOT_qualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/common/power_host_native_utils.py',R/'scripts/hardware/check_power_blade_native.py',before,baseline,snapshot,O/'initial-drc.json',O/'cleanup-final-drc.json',O/'build-check.json']}};(O/'cleanup-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','remaining_source_copper_count','final_native_violations','final_native_ratsnest']},indent=2))
