#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""OpenSCAD Boolean intersection plus independent triangle checks of allowed contacts."""
import json, subprocess, tempfile
from pathlib import Path
import numpy as np
import trimesh
root=Path(__file__).resolve().parents[2]
folder=root/'mechanical/v06'
with tempfile.TemporaryDirectory(prefix='rehber-collision-') as work:
    output=Path(work)/'intersection.stl'
    run=subprocess.run(['openscad','-o',str(output),str(folder/'collision_check.scad')],capture_output=True,text=True)
    (folder/'reports/collision-build.txt').write_text(run.stdout+run.stderr)
    assert 'WARNING: Ignoring' not in run.stderr and 'undefined' not in run.stderr and 'ERROR:' not in run.stderr,run.stderr
    contacts=0
    if output.exists():
        assert run.returncode==0,run.stderr
        mesh=trimesh.load(output)
        for t in mesh.triangles:
            # Actual Boolean output may contain coplanar faces at designed supports.
            x,y,z=t[:,0],t[:,1],t[:,2];eps=.0001
            inrange=lambda a,lo,hi: np.all(a>=lo-eps) and np.all(a<=hi+eps)
            main=(np.allclose(z,15,atol=eps) and (inrange(x,13,14) or inrange(x,72.5,73)) and (inrange(y,16,19) or inrange(y,77,83)))
            gps=(np.allclose(z,28,atol=eps) and (inrange(x,18,20) or inrange(x,66,68)) and inrange(y,40,90))
            battery=(np.allclose(x,13,atol=eps) and inrange(y,29,67) and inrange(z,6,13))
            assert main or gps or battery, f'Unexpected structural contact/intersection: {t.tolist()}'
            contacts+=1
    else:
        assert run.returncode==1 and 'Current top level object is empty' in run.stderr,run.stderr
report={'result':'PASS within modeled scope','allowed_contact_triangles':contacts,
    'scope':'Nominal main PCB, 103 populated footprint XY courtyards at assumed heights, GNSS, battery/Qi/speaker/motor/LTE/lens envelopes vs base, lid, GPS carrier and button carriers',
    'limits':'Not a full assembly/tolerance check. Wiring, fasteners, connectors mating envelopes, adhesives, strap motion, RF and real component heights remain unverified.'}
(folder/'reports/intersections.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'PASS: only {contacts} triangles at specified zero-volume support contacts; no other modeled electronics/structure intersection.')
