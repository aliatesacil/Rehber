#!/usr/bin/env python3
"""Reuse preserved packagers; the baseline wrapper includes all STM32 targets."""
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(R/'scripts/package_v11_u575_baseline.py')],check=True)
print('Both snapshots include new STM32 modem/GNSS sources and binaries; full application/fit not proven.')
