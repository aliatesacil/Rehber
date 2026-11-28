import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Correct two record labels without changing geometry or numeric results."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-guard-interface';p=O/'guard-interface-check.json';old=O/'producer-report-original.json';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not old.exists();old.write_bytes(p.read_bytes());d=json.loads(old.read_text())
d['sphere_fn']=d.pop('sphere_facet_count');d['moving_seam_corner_mm']=d.pop('moving_bottom_seam_corner_mm')
d['metadata_normalization']='sphere_fn is OpenSCAD$fn,notnumberoftriangularfaces;movingseamhasfrontupperandotherslowercorners.'
d['source_sha256'].update({str(old.relative_to(R)):sha(old),str(Path(__file__).relative_to(R)):sha(Path(__file__))})
p.write_text(json.dumps(d,indent=2)+'\n');print('Metadata corrected;original producer report preserved;geometry/numerics unchanged.',flush=True)
