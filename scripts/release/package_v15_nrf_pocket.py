import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,shutil,tempfile,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-nrf-pocket';M=R/'mechanical/v15-nrf-pocket';v=json.loads((O/'validation.json').read_text());files={R/n for n in v['source_sha256']}|{O/'validation.json'};mutable={'README.md','docs/versions/V11.md','release/v10/completion-audit.json'}
for n,h in v['source_sha256'].items():assert hashlib.sha256((R/n).read_bytes()).hexdigest()==h,n
for ver,name in [('v11','rehber-v0.11-47x41x9p85-yerlesim.zip'),('v10','rehber-v0.10-47x41x10p7-yerlesim.zip')]:
 dest=R/'release'/name
 with tempfile.TemporaryDirectory(prefix='rehber-rearpocket-',dir='/tmp')as tmp:
  temp=Path(tmp)/name;shutil.copyfile(dest,temp)
  with zipfile.ZipFile(temp,'a',zipfile.ZIP_DEFLATED)as z:
   assert len(z.namelist())==len(set(z.namelist()))
   z.filelist=[a for a in z.filelist if a.filename not in mutable]
   for a in mutable:z.NameToInfo.pop(a,None)
   for f in sorted(files|{R/n for n in mutable}):
    rel=f.relative_to(R).as_posix();assert not any(q in ['.env','.git','ConfigPrivate.h','local.properties']for q in f.relative_to(R).parts)
    if rel in z.NameToInfo:assert z.read(rel)==f.read_bytes(),rel
    else:z.write(f,rel)
  with zipfile.ZipFile(temp)as z:
   assert len(z.namelist())==len(set(z.namelist()))
   for f in files|{R/n for n in mutable}:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
  shutil.copyfile(temp,dest)
 (R/'release'/(ver+'-SHA256SUMS')).write_text(hashlib.sha256(dest.read_bytes()).hexdigest()+'  '+name+'\n');print(name,'rear pocket/native options appended;fullproduct incomplete.',flush=True)
focus={f for f in files if f.is_relative_to(O)or f.is_relative_to(M)or (f.is_relative_to(R/'scripts')and f.name in ['build_v15_nrf_rear_options.py','build_v15_nrf_pocket_geometry.py','screen_v15_nrf_pocket.py','check_v15_nrf_pocket.py','check_v15_connected_polymer.py','render_v15_nrf_probe.py','validate_v15_nrf_pocket.py','package_v15_nrf_pocket.py','check_v15_nrf_pocket_package.py'])}
focus|={R/'mechanical/v11/rehber_mini.scad',R/'mechanical/v11/components.scad'}
dest=R/'release/rehber-arka-modem-cebi-inceleme.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED)as z:
 for f in sorted(focus):z.write(f,f.relative_to(R).as_posix())
print('Focused rearpocket CAD/native orientation review archive written;notcompletecircuit/product.',flush=True)
