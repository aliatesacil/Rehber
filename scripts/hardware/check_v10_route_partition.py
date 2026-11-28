#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check the generated partition table, not just the input CSV."""
import hashlib, json, struct
from pathlib import Path
base=Path('release/firmware/v10')
data=(base/'RehberV10.ino.partitions.bin').read_bytes()
entries=[]
for at in range(0,len(data),32):
    row=data[at:at+32]
    magic=struct.unpack_from('<H',row)[0]
    if magic==0xebeb:
        assert row[16:]==hashlib.md5(data[:at]).digest()
        break
    assert magic==0x50aa
    _,kind,sub,offset,size,label,flags=struct.unpack('<HBBII16sI',row)
    entries.append(dict(name=label.rstrip(b'\0').decode(),kind=kind,subtype=sub,offset=offset,size=size,flags=flags))
else:raise AssertionError('missing partition checksum')
assert [e['name'] for e in entries]==['nvs','otadata','app0','app1','routes','coredump']
end=0x9000
for e in entries:
    assert e['offset']>=end and e['offset']%4096==0 and e['size']%4096==0
    if e['kind']==0:assert e['offset']%65536==0
    end=e['offset']+e['size']
assert end==4*1024*1024
route=entries[4]
assert (route['kind'],route['subtype'],route['offset'],route['size'])==(1,2,0x3e0000,0x10000)
assert entries[0]['offset']==0x9000 and entries[0]['size']==0x5000
app=(base/'RehberV10.ino.bin').read_bytes()
assert len(app)<min(e['size'] for e in entries if e['kind']==0)
merged=(base/'RehberV10.ino.merged.bin').read_bytes()
assert len(merged)==4*1024*1024 and merged[0x8000:0x8000+len(data)]==data
assert merged[0x10000:0x10000+len(app)]==app
report=dict(passed=True,entries=entries,application_bytes=len(app),scope='compiled partition/merged image consistency; no flashing or OTA test')
Path('hardware/v10/electrical/reports/route-partition.json').write_text(json.dumps(report,indent=2)+'\n')
print('4 MiB route partition and merged image checks PASS')
