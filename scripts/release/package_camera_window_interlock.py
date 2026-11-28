import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze standalone KiCad proposal and replay native ERC/DRC/XML from source archive."""
from pathlib import Path
import json,hashlib,zipfile,tempfile,subprocess,os,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-window-interlock';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen: new revision required'
parents=[]
for stage in ['camera-voltage-interlock','slider-feedback-circuit','camera-serial-sender']:
 p=R/'hardware/v10/research'/stage/'review-manifest.json';d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in ['README.md','hardware/current-requirements.json','release/v10/completion-audit.json']:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(p.relative_to(R)),'files_unchanged':count,'SHA256':sha(p)})
b=json.loads((O/'build-check.json').read_text());n=json.loads((O/'native-check.json').read_text())
assert n['unrouted_items']==49 and n['ERC_violations']==n['DRC_geometry_violations']==n['schematic_parity_violations']==0
q=json.loads((O/'threshold-area-screen.json').read_text())
inputs={**b['source_sha256'],**n['source_sha256'],**q['source_sha256']}
for f,h in inputs.items():assert sha(R/f)==h,f
files={p for p in O.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json'] and p.suffix!='.kicad_prl'and not p.name.endswith('.lck') and not (p.parent.name=='sources'and p.suffix in ['.pdf','.txt'])}
files|={R/f for f in inputs if not f.endswith('.pdf')}|{Path(__file__)}
m=O/'review-manifest.json';m.write_text(json.dumps({'stage':'window_MR_hardware_UART_interlock_review','new_refs':21,'electrical_copper_terminals':64,'standalone_clearance_exceptions':False,'selected_for_release':False,'latched_power_cut_implemented':False,'manufacturer_PDFs_external_not_embedded':True,'shared_rail_and_current_setting_accepted':False,'main358_board_or_firmware_or_mechanics_changed':False,'routed_or_full_fit_or_backfeed_or_power_or_force_qualified':False,'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-kamera-pencere-mr-kicad-inceleme.zip';assert not zpath.exists()
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen','KICAD9_SYMBOL_DIR':'/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols','XDG_CONFIG_HOME':'/tmp/rehber-camera-bridge-replay-config','XDG_CACHE_HOME':'/tmp/rehber-camera-bridge-replay-cache','XDG_DATA_HOME':'/tmp/rehber-camera-bridge-replay-data'}
def xmlmap(p):
 x=E.parse(p).getroot();return {'comps':{c.get('ref'):(c.findtext('value'),c.findtext('footprint'))for c in x.findall('./components/comp')},'nodes':{(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'),v.get('pintype'))for n in x.findall('./nets/net')for v in n.findall('node')}}
with tempfile.TemporaryDirectory(prefix='rehber-camera-window-interlock-replay-')as temp:
 root=Path(temp)
 with zipfile.ZipFile(zpath)as z:z.extractall(root)
 for f,h in json.loads((root/m.relative_to(R)).read_text())['files'].items():assert sha(root/f)==h,f
 local=root/O.relative_to(R);name='rehber-camera-window-interlock'
 def run(args):
  p=subprocess.run(args,capture_output=True,text=True,env=env);assert p.returncode==0,(args,p.stderr);return p.stdout
 run([cli,'sch','erc','--format','json','-o',str(local/'replay-erc.json'),str(local/(name+'.kicad_sch'))])
 run([cli,'pcb','drc','--format','json','--schematic-parity','-o',str(local/'replay-drc.json'),str(local/(name+'.kicad_pcb'))])
 run([cli,'sch','export','netlist','--format','kicadxml','-o',str(local/'replay-netlist.xml'),str(local/(name+'.kicad_sch'))])
 erc=json.loads((local/'replay-erc.json').read_text());drc=json.loads((local/'replay-drc.json').read_text())
 assert not [v for s in erc['sheets']for v in s['violations']]
 assert not drc['violations']and not drc['schematic_parity']and len(drc['unconnected_items'])==49
 assert xmlmap(local/'replay-netlist.xml')==xmlmap(local/'netlist.xml')
 (local/'review-manifest.json').unlink()
 stdout=run(['/usr/bin/python3',str(root/'scripts/check_camera_window_interlock.py')]);assert json.loads((local/'native-check.json').read_text())==n
 stdout+=run(['/usr/bin/python3',str(root/'scripts/screen_camera_window_interlock.py')]);assert json.loads((local/'threshold-area-screen.json').read_text())==q
replay=R/'release/rehber-kamera-pencere-mr-kicad-paket-denetimi.json';replay.write_text(json.dumps({'status':'PASS_ISOLATED_NATIVE_KICAD_AND_WINDOW_MR_THRESHOLD_AREA_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(zpath),'manifest_files_verified':len(files)-1,'ERC_violations':0,'geometry_DRC_violations':0,'schematic_parity_violations':0,'unrouted_items_preserved':49,'21refs64terminals_native_export_identical':True,'threshold_area_screen_identical':True,'no_local_clearance_exception':True,'external_PDF_hashes_verified_on_packaging_host_not_ZIP':json.loads((O/'external-source-hashes.json').read_text()),'independent_audit_report_identical':True,'physical_test':False,'goal_complete':False,'audit_stdout':stdout},indent=2)+'\n')
(O/'package-check.json').write_text(json.dumps({'status':'PASS_PARENT_HASHES_SOURCE_ARCHIVE_AND_ISOLATED_NATIVE_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'replay':str(replay.relative_to(R)),'replay_SHA256':sha(replay),'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False},indent=2)+'\n')
print(json.dumps({'files':len(files),'archive':str(zpath.relative_to(R)),'SHA256':sha(zpath),'native_replay':'PASS'}))
