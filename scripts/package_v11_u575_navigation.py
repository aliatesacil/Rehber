#!/usr/bin/env python3
"""Include the new route/haptic STM32 target in both preserved envelopes."""
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(R/'scripts/package_v11_u575_nrf_host.py')],check=True)
print('STM32 route/haptic target included; no default route, USB/persistence/full product incomplete.')
