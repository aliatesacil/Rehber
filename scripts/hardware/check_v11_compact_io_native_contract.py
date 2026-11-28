#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Inspect addresses and Agile control bytes in the actual Xtensa ELF."""
from pathlib import Path
import hashlib,json,re,struct,subprocess
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-compact-io-target/reports'
E=R/'release/firmware/nrf9151-compact-io-target/esp32/RehberV11CompactTarget.ino.elf'
T=Path('/tmp/rehber-v03-tools/data/packages/esp32/tools/esp-x32/2507/bin')
def command(tool,args):return subprocess.run([str(T/tool)]+args,capture_output=True,text=True,check=True).stdout
symbols=command('xtensa-esp32s3-elf-nm',['-S',str(E)])
names=dict(writeVerify='_ZN10rehber_v1111NrfExpander11writeVerifyEhh',
    inputs='_ZN10rehber_v1111NrfExpander6inputsERt',
    expect='_ZN10rehber_v1111NrfExpander6expectEhh$isra$0',
    HAL_read='_ZN10rehber_v1113Esp32NrfBoard12readRegisterEhhRh',
    HAL_write='_ZN10rehber_v1113Esp32NrfBoard13writeRegisterEhhh')
asm={}
for label,name in names.items():
    assert re.search(r'\b'+re.escape(name)+r'$',symbols,re.M),name
    text=command('xtensa-esp32s3-elf-objdump',['-d','--disassemble='+name,str(E)])
    assert '<'+name+'>:' in text,name
    (O/(label+'-disassembly.txt')).write_text(text);asm[label]=text
# Xtensa windowed ABI: a11 is the first argument after the HAL object's a10.
for label,count in [('writeVerify',1),('inputs',2),('expect',1)]:
    assert len(re.findall(r'\bmovi(?:\.n)?\s+a11, 32\b',asm[label]))==count,label
    assert not re.search(r'\bmovi(?:\.n)?\s+a11, 116\b',asm[label]),label
    assert 'callx8' in asm[label],label
for label in ['HAL_read','HAL_write']:
    # Same verified register pair is compared in both methods: a3=address,
    # branch for 32, otherwise subtract117 and reject a nonzero result.
    t=asm[label];m=re.search(r'\bbeqi\s+a3, 32, .*?\n.*?\baddi\s+a8, a3, -117\b',t,re.S)
    assert m,label
    after=t[m.end():]
    reject=re.search(r'\bbnez(?:\.n)?\s+a8, ([0-9a-f]+)',after)
    assert reject and 'callx8' in after,label
    assert int(reject.group(1),16)>int(re.search(r'^([0-9a-f]+) <',t,re.M)[1],16),label
table='_ZN10rehber_v1111NrfExpander6agile_E'
m=re.search(r'^([0-9a-f]+)\s+([0-9a-f]+)\s+\w\s+'+table+r'$',symbols,re.M)
assert m and int(m[2],16)==26
address=int(m[1],16);data=E.read_bytes();assert data[:6]==b'\x7fELF\x01\x01'
shoff=struct.unpack_from('<I',data,32)[0]
entry_size,num=struct.unpack_from('<HH',data,46)
value=None
for i in range(num):
    _,_,_,base,offset,size,*_=struct.unpack_from('<10I',data,shoff+i*entry_size)
    if base<=address and address+26<=base+size:
        value=data[offset+address-base:offset+address-base+26];break
expected=bytes([0x40,255,0x41,255,0x42,255,0x43,255,0x44,0,0x45,0,0x46,0,
                0x47,0,0x48,255,0x49,255,0x4a,255,0x4b,255,0x4f,0])
assert value==expected,(value,expected)
report=dict(status='PASS',scope='Static inspection of actual ESP32-S3 ELF, not hardware execution',
    writeVerify_address_7bit=32,inputs_address_7bit=32,expect_address_7bit=32,
    real_HAL_read_write_allowlist=[32,117],Agile_register_table_hex=value.hex(),
    Agile_register_table_bytes=26,ELF_sha256=hashlib.sha256(data).hexdigest(),
    physical_test=False,flashed=False,
    source_sha256={str(E.relative_to(R)):hashlib.sha256(data).hexdigest(),
        str(Path(__file__).relative_to(R)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
(O/'native-contract.json').write_text(json.dumps(report,indent=2)+'\n')
print('Native ELF contract PASS: IOX0x20, converter0x75, all13Agile register pairs; no hardware execution.')
