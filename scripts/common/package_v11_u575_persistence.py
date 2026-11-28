#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Package complete historical evidence plus persistent-route STM32 target."""
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parents[2]
subprocess.run([sys.executable,str(R/'scripts/release/package_v11_u575_baseline.py')],check=True)
print('New STM32 persistent route source/binary included; USB/full product incomplete.')
