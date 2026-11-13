#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(R/'scripts/package_v11_u575_baseline.py')],check=True)
print('New252part USB VBUS candidate included;new parts staged,USB/fullproduct incomplete.')
