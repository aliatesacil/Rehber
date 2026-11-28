import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Derive v47 host and move its unconnected MCU to the B-side; no fit claim."""
from pathlib import Path
import json,shutil,subprocess,hashlib
import pcbnew as p
from power_host_native_utils import sha,copper,partition
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/power-host-routing';O=R/'hardware/v10/research/host-mcu-inside';H=O/'host';assert not(O/'review-manifest.json').exists();H.mkdir(parents=True,exist_ok=True)
m=json.loads((S/'review-manifest.json').read_text());assert all(sha(R/f)==h for f,h in m['files'].items());old='rehber-v46-power-host';name='rehber-v47-mcu-inside'
for f in (S/'host').iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
source=S/'host'/(old+'.kicad_pcb');target=H/(name+'.kicad_pcb');b=p.LoadBoard(str(source));before=partition(b);cu=copper(b);fps={f.GetReference():f for f in b.GetFootprints()};f=fps['U201'];pads=[q for q in f.Pads()if any(p.IsCopperLayer(z)for z in q.GetLayerSet().Seq())];assert len(pads)==90 and len({q.GetNumber()for q in pads})==90
# Prove there is no attached copper before moving rather than breaking an old escape.
for q in pads:
 assert not list(b.GetConnectivity().GetConnectedTracks(q))  # KiCad tracks collection includes PCB_VIA.
orig={q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType())for q in f.Pads()};uid=f.m_Uuid.AsString();f.Flip(f.GetPosition(),False);f.SetPosition(p.VECTOR2I(p.FromMM(137.5),p.FromMM(121.2)));assert f.GetLayer()==p.B_Cu
assert orig=={q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType())for q in f.Pads()};assert uid==f.m_Uuid.AsString()and copper(b)==cu
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(target),b)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';out=O/'native-all-tracks.json';q=subprocess.run([cli,'pcb','drc','--all-track-errors','--format','json','--schematic-parity','-o',str(out),str(target)],capture_output=True,text=True,timeout=180);(O/'native.log').write_text(q.stdout+q.stderr);assert q.returncode==0
v=json.loads(out.read_text());ids={f.m_Uuid.AsString(),*[q.m_Uuid.AsString()for q in f.Pads()]};selected=[a for a in v['violations']if any(t['uuid']in ids for t in a['items'])];(O/'selected-MCU-violations.json').write_text(json.dumps(selected,indent=2)+'\n');assert not selected,selected
after=partition(b)
report={'status':'MCU_MOVED_INSIDE_XY_SELECTED_NATIVE_DRC_ZERO_MECHANICS_PENDING','source_manifest_verified_files':len(m['files']),'host_refs':len(fps),'host_pad_primitives':sum(len(list(a.Pads()))for a in fps.values()),'MCU_copper_balls':90,'MCU_non_copper_aperture_primitives':180,'MCU_old_tracks_and_vias_attached':0,'MCU_body_XY_mm':[37.5,21.2],'MCU_side':'B','MCU_all_pad_UUID_number_net_function_type_unchanged':True,'all_source_copper_unchanged':copper(b)==cu,'native_MCU_DRC_all_tracks':len(selected),'native_whole_DRC':len(v['violations']),'native_ratsnest':b.GetConnectivity().GetUnconnectedCount(False),'old_pad_groups_NO_splits':all(any(set(g)<=set(h)for h in after[net])for net,groups in before.items()for g in groups),'source_sha256':{str(a.relative_to(R)):sha(a)for a in [Path(__file__),R/'scripts/common/power_host_native_utils.py',S/'review-manifest.json',source,target,out]},'full_fit_proven':False,'MCU_supply_caps_and_escape_routing_done':False,'physical_test':False,'goal_complete':False};assert report['old_pad_groups_NO_splits'];(O/'placement-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
