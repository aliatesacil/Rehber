#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Record official index checksums, cached archives and installed platform."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path('/tmp/rehber-v03-tools/data')
O=R/'hardware/v10/research/nrf9151-compact-io-target/reports'
read=lambda p:json.loads(p.read_text())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
indices=[D/'package_esp32_index.json',D/'package_index.json']
packages=[p for idx in indices for p in read(idx)['packages']]
esp=next(p for p in packages if p['name']=='esp32')
platform=next(p for p in esp['platforms'] if p['version']=='3.3.2')
records=[]
def check(label,entry,installed):
    f=D.parent/'downloads/packages'/entry['archiveFileName']
    h=sha(f);assert entry['checksum']=='SHA-256:'+h,(label,entry['checksum'],h)
    assert installed.exists(),installed
    records.append(dict(component=label,url=entry['url'],archive=entry['archiveFileName'],
        bytes=f.stat().st_size,index_checksum=entry['checksum'],verified_sha256=h,
        installed_path=str(installed)))
check('esp32:esp32@3.3.2',platform,D/'packages/esp32/hardware/esp32/3.3.2/platform.txt')
for dep in platform['toolsDependencies']:
    package=next(p for p in packages if p['name']==dep['packager'])
    tool=next(p for p in package['tools'] if p['name']==dep['name'] and p['version']==dep['version'])
    entry=next(s for s in tool['systems'] if s['host'] in ['x86_64-pc-linux-gnu','x86_64-linux-gnu'])
    check(dep['packager']+':'+dep['name']+'@'+dep['version'],entry,
        D/'packages'/dep['packager']/'tools'/dep['name']/dep['version'])
core=subprocess.run([str(R/'.tools/arduino-cli'),'core','list','--config-file',str(R/'.tools/esp32.yaml')],
    capture_output=True,text=True,check=True).stdout
assert 'esp32:esp32' in core and '3.3.2' in core
O.mkdir(parents=True,exist_ok=True)
(O/'toolchain.json').write_text(json.dumps(dict(status='PASS',platform='3.3.2',archives=records,
    official_index_sha256={p.name:sha(p) for p in indices},core_list=core,
    CLI_sha256=sha(R/'.tools/arduino-cli'),temporary_user_install=True,
    documentation='https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html',
    no_physical_flash=True),indent=2)+'\n')
print('Toolchain PASS:',len(records),'official archive SHA256 checks verified; temporary user installation.')
