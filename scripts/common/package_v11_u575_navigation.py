#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Include the new route/haptic STM32 target in both preserved envelopes."""
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parents[2]
subprocess.run([sys.executable,str(R/'scripts/common/package_v11_u575_nrf_host.py')],check=True)
print('STM32 route/haptic target included; no default route, USB/persistence/full product incomplete.')
