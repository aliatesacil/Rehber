#!/usr/bin/env python3
"""Package complete historical evidence plus persistent-route STM32 target."""
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(R/'scripts/package_v11_u575_baseline.py')],check=True)
print('New STM32 persistent route source/binary included; USB/full product incomplete.')
