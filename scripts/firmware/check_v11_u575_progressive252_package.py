#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check both snapshots contain byte-identical historical and new evidence."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-progressive252'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
v=read(O/'validation.json');files=set()
for name in v['prior_manifest_names']+['stm32u575-progressive252']:
    manifest=B/name/'validation.json';files.add(manifest)
    for rel,h in read(manifest)['source_sha256'].items():
        f=R/rel;assert sha(f)==h,rel;files.add(f)
files.update(R/n for n in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json']);archives=[]
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
    path=R/'release'/name
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        for f in files:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
        assert not any(n.endswith('/ConfigPrivate.h') or n.endswith('/.env') for n in z.namelist())
        for rel in ['release/firmware/nrf9151-compact-io-target/esp32/RehberV11CompactTarget.ino.merged.bin',
                    'hardware/v10/research/stm32u575-neighbor-release/full-candidate/rehber-v11-u575-3v3.kicad_pro',
                    'hardware/v10/research/stm32u575-radio-flex/preview/full248-hint.png',
                    'firmware/stm32u575/RehberU575Baseline/main.c',
                    'release/firmware/stm32u575-baseline/rehber-u575-baseline.elf',
                    'firmware/stm32u575/RehberU575NrfHost/main.cpp','firmware/stm32u575/RehberU575NrfHost/syscalls.cpp',
                    'release/firmware/stm32u575-nrf-host/rehber-u575-nrf-host.elf','firmware/stm32u575/RehberU575Navigation/main.cpp','release/firmware/stm32u575-navigation/rehber-u575-navigation.elf','hardware/v10/research/stm32u575-packing-checkpoints/preview/full248-hint.png','firmware/stm32u575/RehberU575Persistent/main.cpp','release/firmware/stm32u575-route-persistence/rehber-u575-persistent.elf','release/firmware/stm32u575-usb-cdc/rehber-u575-usb-cdc.elf','release/firmware/android-u575-private/rehber-u575-private-usb-debug.apk','apps/android-u575-private-delivery/app/src/main/java/org/rehber/bileklik/UsbDeviceProfile.java','hardware/v10/research/stm32u575-route-persistence/usb-service-contract.json','hardware/v10/research/stm32u575-usb-vbus/full-candidate/rehber-v11-u575-usb-vbus.kicad_pro','hardware/v10/research/stm32u575-usb-vbus/full252-problem.json']:
            assert rel in z.namelist(),rel
    archives.append(dict(archive=name,bytes=path.stat().st_size,sha256=sha(path),byte_identical_evidence_files=len(files)))
(R/'release/v11-u575-progressive252-package-check.json').write_text(json.dumps(dict(status='PASS',archives=archives,
    body_target_mm=[47,41,9.85],full_parts=252,full_ERC=0,full_DRC=262,full_unconnected=499,
    old248_hint_collisions=16,full252_hint_available=True,full252_hint_collisions=v['selected_collisions'],hint_applied=False,full_fit_proven=False,ARM_startup_baseline=True,ARM_modem_GNSS_host=True,flash_binary_bytes=91416,ARM_route_haptics=True,default_route_loaded=False,USB_route_upload=True,Android_private_test=True,product_distributable=False,route_persistence=True,physical_flash_power_failure_test=False,complete_STM32_application=False,
    physical_test=False,goal_complete=False),indent=2)+'\n')
print('Both packages PASS:',len(files),'byte-identical evidence files;invalid hint retained as research, not applied.')
