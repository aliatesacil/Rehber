#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import shutil,zipfile,hashlib,json
root=Path(__file__).resolve().parents[2];release=root/'release';release.mkdir(exist_ok=True)
for name in ['RehberBileklik.ino.hex','RehberBileklik.ino.zip']:
 shutil.copy(root/'firmware/build'/name,release/'firmware'/name)
shutil.copy(root/'apps/android/app/build/outputs/apk/debug/app-debug.apk',release/'rehber-debug.apk')
shutil.copy(root/'apps/android/app/build/intermediates/lint_intermediate_text_report/debug/lintReportDebug/lint-results-debug.txt',release/'reports/android-lint.txt')
shutil.copy(root/'apps/android/app/build/test-results/testDebugUnitTest/TEST-org.rehber.bileklik.NavigationTest.xml',release/'reports/android-tests.xml')
for f in ('erc.txt','drc.txt'):shutil.copy(root/'hardware/v02'/f,release/'reports'/f)
for f in ('erc.txt','drc.txt'):shutil.copy(root/'hardware/v02/gnss'/f,release/'reports'/('gps-'+f))
for src,dest in [('firmware-build-v02.log','firmware-build.txt'),('android-build-v02.log','android-build.txt')]:
 s=(root/'.tools'/src).read_text();s=s.replace(str(root),'[PROJECT]').replace('/tmp/rehber-build-tools','[TOOLS]');(release/'reports'/dest).write_text(s)
# Source+hardware package; SDKs, caches, ELF/debug intermediates excluded.
archive=release/'rehber-v0.2-gps-proje.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for folder in ('hardware','firmware/nrf52/RehberBileklik','archive/android-esp32-0.4','docs','mechanical','scripts','tests'):
  for f in (root/folder).rglob('*'):
   if not f.is_file() or any(s in ('.gradle','build','__pycache__') for s in f.relative_to(root).parts) or f.name=='local.properties' or f.suffix in ('.kicad_prl','.lck'):continue
   z.write(f,f.relative_to(root))
 z.write(root/'README.md','README.md')
 for f in release.rglob('*'):
  if f.is_file() and f.suffix!='.zip' and f.name!='SHA256SUMS':z.write(f,f.relative_to(root))
 # Nordic DFU ZIP is itself a deliverable, not the enclosing ZIP.
 f=release/'firmware/nrf52/RehberBileklik.ino.zip';z.write(f,f.relative_to(root))
lines=[]
for f in sorted(release.rglob('*')):
 if f.is_file() and f.name!='SHA256SUMS':lines.append(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(release)))
(release/'SHA256SUMS').write_text('\n'.join(lines)+'\n')
print('Release:',archive,archive.stat().st_size,'bytes')
