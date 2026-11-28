#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,os,re,subprocess
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-lid-control';F=R/'firmware/stm32u575/RehberU575LidControl';O.mkdir(exist_ok=True)
rows=[];files={Path(__file__)}
for name in ['u575_lid_motion_test','u575_lid_hall_test','u575_lid_hardware_test','u575_lid_transport_test','u575_lid_native_session_test']:
 src=R/'tests/stm32u575'/(name+'.cpp');exe=Path('/tmp')/('rehber-'+name);files.add(src)
 sources=[src]
 if name.endswith('native_session_test'):sources += [F/'lid_hardware.cpp',F/'transport_hardware.cpp']
 subprocess.run(['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-I'+str(R/'tests/stubs/u575_lid_stubs'),'-fsanitize=address,undefined','-fno-omit-frame-pointer',*[str(s)for s in sources],'-o',str(exe)],check=True)
 p=subprocess.run([str(exe)],env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'},capture_output=True,text=True);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr)
 print(p.stdout.strip(),flush=True)
 if p.stdout.startswith('{'):row=json.loads(p.stdout)
 else:
  m=re.search(r'PASS: (\d+) actual .* scenarios, (\d+) assertions',p.stdout);assert m,p.stdout;row=dict(scenarios=int(m[1]),assertions=int(m[2]),hardware_effects_mocked=True)
 rows.append(dict(test=name,**row))
files|={p for p in F.iterdir()if p.is_file()and p.suffix in ['.h','.cpp','.c']};files|={p for p in (R/'tests/stubs/u575_lid_stubs').rglob('*')if p.is_file()}
d=dict(status='PASS',tests=rows,ASan=True,UBSan=True,LSan=False,LSan_reason='ptrace sandbox; detect_leaks=0 only',actual_source_used=True,hardware_effects_mocked=True,native_owner_effects_mocked=True,physical_test=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(files)})
(O/'lid-test-check.json').write_text(json.dumps(d,indent=2)+'\n')
