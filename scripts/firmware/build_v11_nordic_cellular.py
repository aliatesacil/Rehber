#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Build the actual custom nRF9151 nonsecure application and TF-M via sysbuild.
Requires the pinned NCS modules and Zephyr SDK; performs no download or flashing.
"""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys
R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/nrf9151-cellular';P=O/'reports';P.mkdir(parents=True,exist_ok=True)
p=argparse.ArgumentParser();p.add_argument('--sdk',default='/tmp/rehber-ncs-sdk');p.add_argument('--toolchain',default='/tmp/zephyr-sdk-0.17.0');args=p.parse_args()
S=Path(args.sdk).resolve();T=Path(args.toolchain).resolve();B=R/'.tools/build-nrf9151-cellular'
lock=json.loads((R/'hardware/v10/research/nrf9151-application/sdk-lock.json').read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
for rel,h in lock['critical_sdk_files_sha256'].items():assert sha(S/rel)==h,rel
assert (T/'sdk_version').read_text().strip()=='0.17.0'
modules=[S/'nrf']+[S/m['path'] for m in lock['modules']]
assert all(f.is_dir() for f in modules)
env=os.environ|{'PATH':str(Path(sys.executable).parent)+':'+os.environ['PATH'],
    'ZEPHYR_BASE':str(S/'zephyr'),'ZEPHYR_SDK_INSTALL_DIR':str(T),'ZEPHYR_TOOLCHAIN_VARIANT':'zephyr'}
cmd=['cmake','-S',str(S/'zephyr/share/sysbuild'),'-DAPP_DIR='+str(R/'firmware/nrf91/RehberNrf91Cell'),
    '-DBOARD_ROOT='+str(R/'firmware/nrf91'),'-B',str(B),'-GNinja','-DBOARD=rehber_nrf9151/nrf9151/ns',
    '-DZEPHYR_MODULES='+';'.join(map(str,modules)),'-DPython3_EXECUTABLE='+sys.executable]
for label,command in [('configure',cmd),('build',['cmake','--build',str(B),'-j4'])]:
    with (P/(label+'.log')).open('w') as log:subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
A=B/'RehberNrf91Cell';Z=A/'zephyr';D=R/'release/firmware/nrf9151-cellular/nordic';D.mkdir(parents=True,exist_ok=True)
for name,src in {'rehber-nrf9151-combined.hex':B/'merged.hex',**{'rehber-nrf9151-app.'+e:Z/('zephyr.'+e) for e in ['bin','hex','elf','map']},
    **{'tfm_s.'+e:A/'tfm/bin'/('tfm_s.'+e) for e in ['bin','hex','elf','map']}}.items():shutil.copy2(src,D/name)
for name,src in {'generated.dts':Z/'zephyr.dts','application.config':Z/'.config','partitions.yml':B/'partitions.yml',
    'tfm-cache.txt':A/'tfm/CMakeCache.txt'}.items():shutil.copy2(src,P/name)
# ELF identity and actual sections, not a host-compiled proxy.
from elftools.elf.elffile import ELFFile
from intelhex import IntelHex
import yaml
images={}
for name in ['rehber-nrf9151-app','tfm_s']:
    with (D/(name+'.elf')).open('rb') as f:
        elf=ELFFile(f);assert elf['e_machine']=='EM_ARM' and elf.elfclass==32
        ram=sum(s['sh_size'] for s in elf.iter_sections() if (s['sh_flags']&3)==3 and 0x20000000<=s['sh_addr']<0x20040000)
        images[name]=dict(machine='EM_ARM',entry=elf['e_entry'],flash_binary_bytes=(D/(name+'.bin')).stat().st_size,allocated_RAM_bytes=ram)
part=yaml.safe_load((P/'partitions.yml').read_text());assert part['tfm']['address']==0 and part['app']['address']==0x8000
merged=IntelHex(str(D/'rehber-nrf9151-combined.hex'));addresses=set()
for name,partition in [('tfm_s','tfm'),('rehber-nrf9151-app','app')]:
    hexfile=IntelHex(str(D/(name+'.hex')));used=set(hexfile.addresses());assert not (used&addresses)
    assert min(used)>=part[partition]['address'] and max(used)<part[partition]['end_address']
    assert all(merged[a]==hexfile[a] for a in used);addresses|=used
assert addresses==set(merged.addresses())
for name in ['main.c','protocol.c','cell.c']:assert name in (D/'rehber-nrf9151-app.map').read_text()
# Record the compiler actually used and all application inputs and outputs.
compiler=subprocess.run([str(T/'arm-zephyr-eabi/bin/arm-zephyr-eabi-gcc'),'--version'],capture_output=True,text=True,check=True).stdout.splitlines()[0]
files=[f for f in (R/'firmware/nrf91').rglob('*') if f.is_file()]+list(D.iterdir())+[Path(__file__),R/'hardware/v10/research/nrf9151-application/sdk-lock.json',R/'firmware/protocol/NrfPositionWire.h',R/'firmware/protocol/NrfCellWire.h',R/'firmware/protocol/NrfCellPolicy.h']
result=dict(status='PASS',board='rehber_nrf9151/nrf9151/ns',NCS='3.2.4',Zephyr_SDK='0.17.0',compiler=compiler,
    images=images,combined_hex_exact_union=True,secure_flash_start=0,application_flash_start=0x8000,
    Nordic_application_built=True,flashed=False,physical_test=False,ESP32_GNSS_integration=True,cellular_TLS_stream_RPC=True,complete_firmware=False,
    modem_firmware_included=False,modem_firmware_candidate='2.0.4; SDK3.2.4 compatibility inferred from Nordic patch rule, not tested on board',
    source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(P/'target-build.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS: actual nRF9151 + TF-M ARM build; exact merged HEX; no flashing.',images)
