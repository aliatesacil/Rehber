import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact top-level native records; only14 Dwgs.User drawing additions allowed."""
from pathlib import Path
from collections import Counter
import hashlib,json,re
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-internal-battery';src=R/'hardware/v10/research/servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pcb';dst=O/'kicad-review/rehber-v12-servo.kicad_pcb'
def children(s):
 depth=0;quoted=False;escaped=False;start=None;out=[]
 for i,ch in enumerate(s):
  if quoted:
   if escaped:escaped=False
   elif ch=='\\':escaped=True
   elif ch=='"':quoted=False
   continue
  if ch=='"':quoted=True
  elif ch=='(':
   depth+=1
   if depth==2:start=i
  elif ch==')':
   if depth==2:out.append(s[start:i+1])
   depth-=1
 assert depth==0 and not quoted
 return out
old=Counter(children(src.read_text()));new=Counter(children(dst.read_text()))
assert not old-new,'An existing native record changed or was removed'
extra=list((new-old).elements());assert len(extra)==14
for s in extra:assert s.startswith(('(gr_rect\n','(gr_text '))and '(layer "Dwgs.User")'in s
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(O/'kicad-byte-preservation.json').write_text(json.dumps(dict(status='PASS_EXACT_NATIVE_ROOT_RECORDS_PLUS14DWGS_ONLY',unchanged_existing_native_records=sum(old.values()),added_Dwgs_User_only_records=14,all_existing_footprint_track_via_zone_setup_net_and_outline_records_byte_identical=True,no_existing_record_removed=True,no_ERC_or_DRC_rerun_needed_for_drawing_only_copy=True,full_layout_applied=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in [Path(__file__),src,dst]}),indent=2)+'\n');print('PASS exact',sum(old.values()),'native root records preserved;only14Dwgs.User additions.',flush=True)
